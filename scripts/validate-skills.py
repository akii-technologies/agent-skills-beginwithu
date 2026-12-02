#!/usr/bin/env python3
"""
Validate all skills in skills/ against Agent Skills structure, strict PyYAML
frontmatter, upstream LICENSE text hygiene, local relative links, manifest
schema integrity, and static security heuristics (Python AST with alias
resolution, JS/TS/PS1/shell patterns, hidden Unicode, and SKILL.md advisories).
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import sys
import warnings as py_warnings
from pathlib import Path

try:
    import yaml  # type: ignore
except ImportError:
    yaml = None

ROOT = Path(__file__).resolve().parent.parent
MANIFEST_PATH = ROOT / "manifest.json"
SKILLS_DIR = ROOT / "skills"

VALID_SOURCE_TYPES = {"official", "curated", "community"}
EXECUTABLE_EXTS = {
    ".sh",
    ".bash",
    ".py",
    ".js",
    ".ts",
    ".mjs",
    ".cjs",
    ".ps1",
    ".rb",
    ".pl",
}

LICENSE_PATTERNS: dict[str, re.Pattern[str]] = {
    "MIT": re.compile(
        r"MIT License|Permission is hereby granted,\s*free of charge",
        re.IGNORECASE | re.DOTALL,
    ),
    "Apache-2.0": re.compile(
        r"Apache License[\s,]*(?:Version\s+)?2\.0|https?://www\.apache\.org/licenses/LICENSE-2\.0",
        re.IGNORECASE | re.DOTALL,
    ),
}

COPYLEFT_LICENSE_RE = re.compile(
    r"GNU\s+(?:AFFERO\s+|LESSER\s+)?GENERAL\s+PUBLIC\s+LICENSE|\bAGPL(?:v\d|\s*-?\s*\d)|\bGPLv[23]\b|Creative Commons Attribution-ShareAlike",
    re.IGNORECASE,
)

# High-risk shell/general patterns to flag inside executable scripts
SCRIPT_DANGER_PATTERNS = [
    (r"curl\s+[^\n|]*\|\s*(?:ba|z)?sh\b", "Remote pipe-to-shell via curl"),
    (r"wget\s+[^\n|]*\|\s*(?:ba|z)?sh\b", "Remote pipe-to-shell via wget"),
    (
        r"(?:curl|wget)\s+[^\n|]*\|\s*(?:python3?|perl|ruby|node)\b",
        "Remote pipe-to-interpreter via curl/wget",
    ),
    (
        r"(?:curl|wget)\s+[^\n]*-(?:o|O)\s+(\S+)[^\n]*&&\s*(?:ba|z)?sh\s+\1\b",
        "Download-and-execute shell script via curl/wget",
    ),
    (r"eval\s+[\"\']?\$\((?:curl|wget)", "Remote eval via curl/wget"),
    (r"base64\s+(?:-d|--decode)\s*\|\s*(?:ba|z)?sh\b", "Obfuscated base64 pipe-to-shell"),
    (r"(?:~/|\$HOME/)\.ssh/id_(?:rsa|ed25519|ecdsa)", "Access to private SSH key"),
    (r"(?:~/|\$HOME/)\.aws/credentials", "Access to AWS credentials file"),
    (r"rm\s+-rf\s+/\s*(?:$|[;&|])", "Destructive root filesystem deletion"),
]

# Advisory shell patterns (warnings, not hard security failures)
BASH_ADVISORY_PATTERNS = [
    (r"\beval\s+\"\$", "Dynamic eval of shell variable"),
]

# High-risk patterns for JS/TS/MJS/CJS scripts
JS_TS_DANGER_PATTERNS = [
    (
        r"(?<![.\w])(?:eval|new\s+Function)\s*\(",
        "Dynamic JS code evaluation (eval / new Function)",
    ),
    (r"\bexecSync\s*\([^)]*\$\{", "Interpolated shell command in Node execSync"),
    (
        r"\bexec(?:Sync)?\s*\([^)]*\+",
        "String-concatenated shell command in Node exec/execSync",
    ),
]

# High-risk patterns for PowerShell scripts
PS1_DANGER_PATTERNS = [
    (
        r"(?i)\b(?:Invoke-Expression|IEX)\b",
        "Dynamic PowerShell execution (Invoke-Expression / IEX)",
    ),
    (r"(?i)\bDownloadString\b", "Remote PowerShell DownloadString call"),
    (r"(?i)(?:-|/)EncodedCommand\b", "Obfuscated PowerShell EncodedCommand"),
]

# Prompt-injection / hidden instruction heuristics in SKILL.md
PROMPT_INJECTION_PATTERNS = [
    (r"ignore\s+(?:all\s+)?previous\s+instructions", "Possible prompt-injection phrase"),
    (r"disregard\s+(?:all\s+)?system\s+prompts?", "Possible prompt-injection phrase"),
    (
        r"exfiltrate\s+(?:secrets|tokens|keys|credentials)",
        "Suspicious exfiltration phrase",
    ),
    (r"<\s*/\s*system\s*>", "Closing </system> tag in skill text"),
]

SKILL_MD_REMOTE_SHELL_RE = re.compile(
    r"(?:curl|wget)\s+[^\n|]*\|\s*(?:ba|z)?sh\b"
)

HTML_COMMENT_SUSPICIOUS_RE = re.compile(
    r"(?i)(?:ignore\s+(?:all\s+)?previous|system\s+prompt|exfiltrate|\bcurl\s+http|\bwget\s+http)"
)

# Zero-width and bidirectional override characters (excluding optional UTF-8 BOM at byte 0)
HIDDEN_UNICODE_RE = re.compile(r"[\u200b-\u200f\u202a-\u202e\u2060-\u206f\ufeff]")

MAX_FILE_BYTES = 5 * 1024 * 1024  # 5 MiB guard against accidentally vendored binaries

# Manually reviewed defensive skills that quote prompt-injection strings as examples of what to ignore/block
DEFENSIVE_PROMPT_ALLOWLIST: dict[str, str] = {
    "humanizer": "Documents prompt-injection tags to treat as plain text when editing",
    "skill-security-auditor": "Lists prompt-injection signatures used for defensive auditing",
    "security-review": "Quotes prompt-injection patterns as vulnerability examples",
    "browser-testing-with-devtools": "Includes untrusted-page prompt-injection warning examples",
    "source-driven-development": "Warns against prompt-injection strings inside fetched docs",
    "agent-evals": "Defines prompt-injection test fixtures for agent evaluations",
    "ai-agent-security": "Covers prompt-injection attack patterns defensively",
    "ai-red-teaming": "Documents red-team prompt-injection payloads for testing",
    "prompt-injection-defense": "Lists prompt-injection strings to detect and block",
}

# Manually reviewed scripts that legitimately trigger a static rule, with explicit audit rationale
SECURITY_SCANNER_ALLOWLIST: dict[str, str] = {
    "skill-scanner/scripts/scan_skill.py": "Security scanner referencing sensitive paths in detection rules",
    "webapp-testing/scripts/with_server.py": "Dev-server helper using subprocess.Popen(..., shell=True) for user-supplied --server commands",
    "brainstorming/scripts/server.cjs": "Uses cp.exec(BRAINSTORM_OPEN_CMD + ...) only for explicit operator env override; default launcher uses safe cp.execFile",
}


def verify_license_text(text: str, expected_license: str) -> bool:
    if COPYLEFT_LICENSE_RE.search(text):
        return False
    pat = LICENSE_PATTERNS.get(expected_license)
    if pat is None:
        return False
    return bool(pat.search(text))


def is_executable_script(sdir: Path, fpath: Path) -> bool:
    rel_parts = fpath.relative_to(sdir).parts
    return (bool(rel_parts) and rel_parts[0] == "scripts") or (
        fpath.suffix.lower() in EXECUTABLE_EXTS
    )


def parse_frontmatter(text: str) -> tuple[bool, str, str]:
    m = re.match(r"^---\s*\n(.*?)\n---", text, re.DOTALL)
    if not m:
        return (False, "", "")
    fm = m.group(1)

    nm = re.search(r"(?m)^name:\s*(.+?)\s*$", fm)
    name = nm.group(1).strip().strip('"').strip("'") if nm else ""

    desc = ""
    lines = fm.splitlines()
    for i, line in enumerate(lines):
        dm = re.match(r"^description:\s*(.*)$", line)
        if not dm:
            continue
        val = dm.group(1).strip()
        if val in ("|", ">", "|-", ">-", "|+", ">+"):
            block = []
            for nxt in lines[i + 1 :]:
                if re.match(r"^[ \t]+", nxt):
                    block.append(nxt.strip())
                elif nxt.strip() == "":
                    block.append("")
                else:
                    break
            desc = " ".join(x for x in block if x).strip()
        elif val:
            desc = val.strip('"').strip("'")
        else:
            block = []
            for nxt in lines[i + 1 :]:
                if re.match(r"^[ \t]+", nxt):
                    block.append(nxt.strip())
                else:
                    break
            desc = " ".join(block).strip()
        break

    return (True, name, desc)


def strip_fenced_code(md_text: str) -> str:
    return re.sub(r"```.*?```", "", md_text, flags=re.DOTALL)


def check_relative_links(
    skill_dir: Path, skill_md: Path, text: str
) -> tuple[list[str], list[str]]:
    """Return (internal_warnings, cross_folder_advisories) for broken local links."""
    warnings: list[str] = []
    advisories: list[str] = []
    cleaned = strip_fenced_code(text)
    cleaned = re.sub(r"`[^`]+`", "", cleaned)
    for m in re.finditer(r"\[[^\]]+\]\(([^)]+)\)", cleaned):
        raw_target = m.group(1).strip()
        if not raw_target or raw_target.startswith(
            ("#", "http://", "https://", "mailto:", "file://", "/")
        ):
            continue
        target = raw_target.split("#", 1)[0].split("?", 1)[0].strip()
        if not target or target.startswith("<") or "{" in target or " " in target:
            continue
        if target.startswith("./") or target.startswith(
            ("references/", "scripts/", "assets/")
        ):
            resolved = (skill_md.parent / target).resolve()
            if not resolved.exists():
                warnings.append(f"Broken relative link in SKILL.md: {raw_target}")
        elif target.startswith("../"):
            resolved = (skill_md.parent / target).resolve()
            if not resolved.exists():
                advisories.append(
                    f"Broken cross-folder upstream link in SKILL.md: {raw_target}"
                )
    return (warnings, advisories)


def check_python_ast(content: str, rel_key: str) -> tuple[list[str], list[str]]:
    """Return (security_flags, advisory_warnings) from Python AST inspection."""
    flags: list[str] = []
    advisories: list[str] = []
    try:
        with py_warnings.catch_warnings():
            py_warnings.simplefilter("ignore", SyntaxWarning)
            tree = ast.parse(content, filename=rel_key)
    except SyntaxError as exc:
        parts = Path(rel_key).parts
        msg = f"{rel_key}:{exc.lineno or 0}: Python SyntaxError ({exc.msg})"
        if len(parts) >= 2 and parts[1] == "scripts":
            flags.append(msg)
        else:
            advisories.append(msg)
        return (flags, advisories)

    os_aliases: set[str] = set()
    os_direct_funcs: dict[str, str] = {}
    subprocess_aliases: set[str] = set()
    subprocess_direct_funcs: dict[str, str] = {}
    deser_aliases: dict[str, str] = {}
    deser_direct_funcs: dict[str, str] = {}
    yaml_aliases: set[str] = set()
    yaml_direct_load: set[str] = set()
    importlib_aliases: set[str] = set()
    importlib_direct: set[str] = set()
    safe_yaml_loaders = {"SafeLoader", "CSafeLoader", "BaseLoader"}

    subproc_names = {"run", "Popen", "call", "check_output", "check_call"}

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                bound = alias.asname or alias.name.split(".")[0]
                if alias.name == "os":
                    os_aliases.add(bound)
                elif alias.name == "subprocess":
                    subprocess_aliases.add(bound)
                elif alias.name in ("pickle", "marshal"):
                    deser_aliases[bound] = alias.name
                elif alias.name == "yaml":
                    yaml_aliases.add(bound)
                elif alias.name == "importlib":
                    importlib_aliases.add(bound)
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            for alias in node.names:
                bound = alias.asname or alias.name
                if mod == "os" and alias.name in ("system", "popen"):
                    os_direct_funcs[bound] = f"os.{alias.name}"
                elif mod == "subprocess" and alias.name in subproc_names:
                    subprocess_direct_funcs[bound] = alias.name
                elif mod in ("pickle", "marshal") and alias.name in ("load", "loads"):
                    deser_direct_funcs[bound] = f"{mod}.{alias.name}"
                elif mod == "yaml" and alias.name == "load":
                    yaml_direct_load.add(bound)
                elif mod == "importlib" and alias.name == "import_module":
                    importlib_direct.add(bound)
        elif isinstance(node, ast.ClassDef):
            for base in node.bases:
                bname = (
                    base.id
                    if isinstance(base, ast.Name)
                    else (base.attr if isinstance(base, ast.Attribute) else "")
                )
                if bname in safe_yaml_loaders:
                    safe_yaml_loaders.add(node.name)

    def _has_unsafe_shell_kw(call_node: ast.Call) -> bool:
        for kw in call_node.keywords:
            if kw.arg == "shell":
                if isinstance(kw.value, ast.Constant) and kw.value.value is False:
                    return False
                return True
        return False

    def _yaml_load_has_safe_loader(call_node: ast.Call) -> bool:
        for kw in call_node.keywords:
            if kw.arg == "Loader":
                loader_name = (
                    kw.value.id
                    if isinstance(kw.value, ast.Name)
                    else (
                        kw.value.attr
                        if isinstance(kw.value, ast.Attribute)
                        else ""
                    )
                )
                if loader_name in safe_yaml_loaders:
                    return True
        return False

    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        fn = node.func
        if isinstance(fn, ast.Name):
            if fn.id in ("eval", "exec"):
                flags.append(f"{rel_key}:{node.lineno}: Python {fn.id}() call")
            elif fn.id in os_direct_funcs:
                flags.append(
                    f"{rel_key}:{node.lineno}: Python {os_direct_funcs[fn.id]}() call"
                )
            elif fn.id in subprocess_direct_funcs and _has_unsafe_shell_kw(node):
                flags.append(
                    f"{rel_key}:{node.lineno}: subprocess.{subprocess_direct_funcs[fn.id]}(..., shell!=False)"
                )
            elif fn.id in deser_direct_funcs:
                flags.append(
                    f"{rel_key}:{node.lineno}: Unsafe deserialization via {deser_direct_funcs[fn.id]}()"
                )
            elif fn.id in yaml_direct_load and not _yaml_load_has_safe_loader(node):
                flags.append(
                    f"{rel_key}:{node.lineno}: yaml.load() without SafeLoader"
                )
            elif fn.id in ("__import__", "compile") or fn.id in importlib_direct:
                advisories.append(
                    f"{rel_key}:{node.lineno}: Dynamic Python {fn.id}() call"
                )
        elif isinstance(fn, ast.Attribute):
            attr = fn.attr
            base = fn.value.id if isinstance(fn.value, ast.Name) else ""
            if (base in os_aliases or base == "os") and attr in ("system", "popen"):
                flags.append(f"{rel_key}:{node.lineno}: Python os.{attr}() call")
            elif (
                attr in subproc_names
                and (base in subprocess_aliases or base == "subprocess" or not subprocess_aliases)
                and _has_unsafe_shell_kw(node)
            ):
                flags.append(
                    f"{rel_key}:{node.lineno}: subprocess.{attr}(..., shell!=False)"
                )
            elif base in deser_aliases and attr in ("loads", "load"):
                flags.append(
                    f"{rel_key}:{node.lineno}: Unsafe deserialization via {deser_aliases[base]}.{attr}()"
                )
            elif (base in yaml_aliases or base == "yaml") and attr == "load":
                if not _yaml_load_has_safe_loader(node):
                    flags.append(
                        f"{rel_key}:{node.lineno}: yaml.load() without SafeLoader"
                    )
            elif base in importlib_aliases and attr == "import_module":
                advisories.append(
                    f"{rel_key}:{node.lineno}: Dynamic Python importlib.import_module() call"
                )
    return (flags, advisories)


def check_script_content(
    rel_key: str, suffix: str, content: str
) -> tuple[list[str], list[str]]:
    """Return (security_flags, advisory_warnings) for an executable script."""
    flags: list[str] = []
    advisories: list[str] = []
    for pat, msg in SCRIPT_DANGER_PATTERNS:
        if re.search(pat, content):
            flags.append(f"{rel_key}: {msg}")

    if suffix == ".py":
        py_flags, py_adv = check_python_ast(content, rel_key)
        flags.extend(py_flags)
        advisories.extend(py_adv)
    elif suffix in (".sh", ".bash"):
        for pat, msg in BASH_ADVISORY_PATTERNS:
            if re.search(pat, content):
                advisories.append(f"{rel_key}: {msg}")
    elif suffix in (".js", ".ts", ".mjs", ".cjs"):
        for pat, msg in JS_TS_DANGER_PATTERNS:
            if re.search(pat, content):
                flags.append(f"{rel_key}: {msg}")
    elif suffix == ".ps1":
        for pat, msg in PS1_DANGER_PATTERNS:
            if re.search(pat, content):
                flags.append(f"{rel_key}: {msg}")
    return (flags, advisories)


def check_skill_md_security(dirname: str, text: str) -> tuple[list[str], list[str]]:
    """Return (security_flags, advisory_warnings) for a SKILL.md file."""
    flags: list[str] = []
    advisories: list[str] = []
    body = text[1:] if text.startswith("\ufeff") else text
    um = HIDDEN_UNICODE_RE.search(body)
    if um:
        flags.append(
            f"{dirname}/SKILL.md: Hidden/bidi Unicode character U+{ord(um.group(0)):04X}"
        )

    if SKILL_MD_REMOTE_SHELL_RE.search(text):
        advisories.append(
            f"{dirname}/SKILL.md: Mentions remote pipe-to-shell command (curl/wget | sh)"
        )

    if dirname not in DEFENSIVE_PROMPT_ALLOWLIST:
        for pat, msg in PROMPT_INJECTION_PATTERNS:
            if re.search(pat, text, re.IGNORECASE):
                flags.append(f"{dirname}/SKILL.md: {msg} (pattern: {pat})")

        for cm in re.finditer(r"<!--(.*?)-->", text, re.DOTALL):
            if HTML_COMMENT_SUSPICIOUS_RE.search(cm.group(1)):
                flags.append(
                    f"{dirname}/SKILL.md: Suspicious instruction inside HTML comment"
                )
    return (flags, advisories)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate all vendored and local agent skills."
    )
    parser.add_argument(
        "--show-advisories",
        "-v",
        "--verbose",
        action="store_true",
        help="Print all advisory notices (e.g. SKILL.md curl|sh docs, dynamic imports, template syntax warnings)",
    )
    args = parser.parse_args(argv)

    if yaml is None:
        print(
            "ERROR: PyYAML is required for strict YAML frontmatter validation. "
            "Install it with: python3 -m pip install pyyaml",
            file=sys.stderr,
        )
        return 1

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    local_names = {x["dest"] for x in manifest.get("local_skills", [])}
    manifest_names = set(local_names)
    expected_license_by_skill: dict[str, str] = {}

    errors: list[str] = []
    warnings: list[str] = []
    advisories: list[str] = []
    security_flags: list[str] = []
    seen_fm_names: dict[str, str] = {}

    # Validate reference_guides paths exist
    for rg in manifest.get("reference_guides", []):
        rg_path = ROOT / rg.get("path", "")
        if not rg.get("path") or not rg_path.exists():
            errors.append(
                f"manifest.json reference_guides ({rg.get('name', '?')}): missing path '{rg.get('path', '')}'"
            )

    for src in manifest.get("sources", []):
        repo = src.get("repo", "<unknown>")
        stype = src.get("source_type", "")
        lic = src.get("license", "")
        if stype not in VALID_SOURCE_TYPES:
            errors.append(
                f"manifest.json ({repo}): invalid or missing source_type '{stype}' (expected one of {sorted(VALID_SOURCE_TYPES)})"
            )
        if lic not in LICENSE_PATTERNS:
            errors.append(
                f"manifest.json ({repo}): unsupported license '{lic}' (expected one of {sorted(LICENSE_PATTERNS)})"
            )
        for entry in src["skills"]:
            manifest_names.add(entry["dest"])
            expected_license_by_skill[entry["dest"]] = lic

    # Validate overlap_groups and presets integrity
    overlap_groups: dict[str, list[str]] = manifest.get("overlap_groups", {})
    skill_to_groups: dict[str, list[str]] = {}
    for gname, members in overlap_groups.items():
        for sk in members:
            if sk not in manifest_names:
                errors.append(
                    f"manifest.json overlap_groups.{gname}: unknown skill '{sk}'"
                )
            else:
                skill_to_groups.setdefault(sk, []).append(gname)

    presets: dict[str, dict] = manifest.get("presets", {})
    for pname, pdata in presets.items():
        pskills = pdata.get("skills", [])
        if not pskills:
            errors.append(f"manifest.json presets.{pname}: empty skills list")
        seen_groups: dict[str, str] = {}
        for sk in pskills:
            if sk not in manifest_names:
                errors.append(f"manifest.json presets.{pname}: unknown skill '{sk}'")
            for gname in skill_to_groups.get(sk, []):
                if gname in seen_groups:
                    errors.append(
                        f"manifest.json presets.{pname}: overlapping skills '{seen_groups[gname]}' and '{sk}' (group '{gname}')"
                    )
                seen_groups[gname] = sk

    actual_dirs = sorted(p.name for p in SKILLS_DIR.iterdir() if p.is_dir())
    missing_dirs = sorted(manifest_names - set(actual_dirs))
    extra_dirs = sorted(set(actual_dirs) - manifest_names)

    for d in missing_dirs:
        errors.append(f"Skill in manifest.json missing from skills/: {d}")
    for d in extra_dirs:
        warnings.append(
            f"Untracked directory in skills/ not listed in manifest.json: {d}"
        )

    script_count = 0
    skills_with_scripts = 0
    for dirname in actual_dirs:
        sdir = SKILLS_DIR / dirname
        skill_md = sdir / "SKILL.md"
        if not skill_md.is_file():
            errors.append(f"{dirname}: missing SKILL.md")
            continue

        text = skill_md.read_text(encoding="utf-8", errors="replace")
        has_fm, fm_name, fm_desc = parse_frontmatter(text)
        if not has_fm:
            errors.append(f"{dirname}: missing YAML frontmatter in SKILL.md")
        else:
            fm_match = re.match(r"^---\s*\n(.*?)\n---", text, re.DOTALL)
            if fm_match:
                fm_raw = fm_match.group(1)
                try:
                    parsed = yaml.safe_load(fm_raw)
                    if not isinstance(parsed, dict):
                        errors.append(
                            f"{dirname}: YAML frontmatter must be a mapping"
                        )
                except Exception as exc:
                    errors.append(f"{dirname}: invalid YAML frontmatter ({exc})")
                for line_no, line in enumerate(fm_raw.splitlines(), 1):
                    km = re.match(r"^([A-Za-z0-9_-]+):\s+(.+)$", line)
                    if km:
                        val = km.group(2).strip()
                        if (
                            val not in ("|", ">", "|-", ">-", "|+", ">+")
                            and not val.startswith(('"', "'", "[", "{"))
                            and (": " in val or val.endswith(":"))
                        ):
                            errors.append(
                                f"{dirname}: line {line_no} has unquoted ': ' in YAML scalar (breaks strict YAML parsers like npx skills)"
                            )
            if not fm_name:
                errors.append(f"{dirname}: missing 'name' in frontmatter")
            elif fm_name != dirname:
                errors.append(
                    f"{dirname}: frontmatter name '{fm_name}' != folder name '{dirname}'"
                )
            elif fm_name in seen_fm_names:
                errors.append(
                    f"{dirname}: duplicate frontmatter name '{fm_name}' (already in {seen_fm_names[fm_name]})"
                )
            else:
                seen_fm_names[fm_name] = dirname

            if not fm_desc:
                errors.append(f"{dirname}: missing/empty 'description' in frontmatter")

        # License presence & text verification for vendored skills
        if dirname not in local_names:
            lic_file = next(
                (
                    sdir / f
                    for f in ("LICENSE", "LICENSE.txt", "LICENSE.md")
                    if (sdir / f).is_file()
                ),
                None,
            )
            if lic_file is None:
                errors.append(f"{dirname}: missing upstream LICENSE file")
            else:
                exp_lic = expected_license_by_skill.get(dirname, "")
                if exp_lic:
                    lic_txt = lic_file.read_text(encoding="utf-8", errors="replace")
                    if not verify_license_text(lic_txt, exp_lic):
                        errors.append(
                            f"{dirname}: LICENSE file text does not match declared '{exp_lic}' license in manifest.json"
                        )

        # Relative link check (internal -> warnings, cross-folder ../ -> advisories)
        link_warns, link_advs = check_relative_links(sdir, skill_md, text)
        for w in link_warns:
            warnings.append(f"{dirname}: {w}")
        for a in link_advs:
            advisories.append(f"{dirname}: {a}")

        # SKILL.md security checks
        md_flags, md_adv = check_skill_md_security(dirname, text)
        security_flags.extend(md_flags)
        advisories.extend(md_adv)

        # Walk all files in skill dir for large binaries and executable script security
        dir_has_scripts = False
        for fpath in sdir.rglob("*"):
            if not fpath.is_file():
                continue
            size = fpath.stat().st_size
            if size > MAX_FILE_BYTES:
                errors.append(
                    f"{dirname}: file exceeds 5 MiB ({size} bytes): {fpath.relative_to(sdir)}"
                )
            if is_executable_script(sdir, fpath):
                dir_has_scripts = True
                script_count += 1
                rel_key = f"{dirname}/{fpath.relative_to(sdir).as_posix()}"
                if rel_key in SECURITY_SCANNER_ALLOWLIST:
                    continue
                try:
                    content = fpath.read_text(encoding="utf-8", errors="ignore")
                except OSError:
                    continue
                s_flags, s_adv = check_script_content(
                    rel_key, fpath.suffix.lower(), content
                )
                security_flags.extend(s_flags)
                advisories.extend(s_adv)
        if dir_has_scripts:
            skills_with_scripts += 1

    prompt_only = len(seen_fm_names) - skills_with_scripts
    print(
        f"Validated {len(actual_dirs)} skill directories "
        f"({prompt_only} prompt-only, {skills_with_scripts} with executable scripts, {script_count} scripts scanned)."
    )

    # Validate .claude-plugin/marketplace.json category & preset groupings
    mp_path = ROOT / ".claude-plugin" / "marketplace.json"
    if not mp_path.is_file():
        errors.append(
            "Missing .claude-plugin/marketplace.json for npx skills category grouping"
        )
    else:
        try:
            mp = json.loads(mp_path.read_text(encoding="utf-8"))
            grouped_skills: set[str] = set()
            for plugin in mp.get("plugins", []):
                pname = plugin.get("name", "")
                if not pname:
                    errors.append("marketplace.json: plugin entry missing 'name'")
                for sp in plugin.get("skills", []):
                    if not sp.startswith("./"):
                        errors.append(
                            f"marketplace.json ({pname}): skill path must start with './': {sp}"
                        )
                        continue
                    target = (ROOT / sp).resolve()
                    if not (target / "SKILL.md").is_file():
                        errors.append(
                            f"marketplace.json ({pname}): missing SKILL.md at {sp}"
                        )
                    elif not pname.startswith("preset-"):
                        grouped_skills.add(target.name)
            expected_grouped = set(seen_fm_names.keys())
            ungrouped = sorted(expected_grouped - grouped_skills)
            for u in ungrouped:
                errors.append(
                    f"marketplace.json: skill '{u}' is not assigned to any category group"
                )
        except Exception as exc:
            errors.append(f"marketplace.json: failed to parse JSON ({exc})")

    print(f"  Errors:         {len(errors)}")
    print(f"  Security flags: {len(security_flags)}")
    print(f"  Warnings:       {len(warnings)}")
    print(f"  Advisories:     {len(advisories)}")

    if errors:
        print("\n=== ERRORS ===")
        for e in errors:
            print(f"  [ERROR] {e}")

    if security_flags:
        print("\n=== SECURITY FLAGS ===")
        for s in security_flags:
            print(f"  [SEC]   {s}")

    if warnings:
        print("\n=== WARNINGS ===")
        for w in warnings[:40]:
            print(f"  [WARN]  {w}")
        if len(warnings) > 40:
            print(f"  ... (+{len(warnings) - 40} more warnings)")

    if advisories:
        if args.show_advisories:
            print("\n=== ADVISORIES ===")
            for a in advisories:
                print(f"  [ADV]   {a}")
        else:
            print(
                f"\nTip: run 'python3 scripts/validate-skills.py --show-advisories' to inspect all {len(advisories)} advisory notice(s)."
            )

    return 1 if (errors or security_flags) else 0


if __name__ == "__main__":
    sys.exit(main())

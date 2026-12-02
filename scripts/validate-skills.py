#!/usr/bin/env python3
"""
Validate all skills in skills/ against Agent Skills structure, frontmatter,
license hygiene, local relative links, manifest schema integrity, and static
security heuristics (Python AST, JS/TS/PS1/shell patterns, hidden Unicode).
"""

from __future__ import annotations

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

# High-risk shell/general patterns to flag inside executable scripts
SCRIPT_DANGER_PATTERNS = [
    (r"curl\s+[^\n|]*\|\s*(?:ba)?sh\b", "Remote pipe-to-shell via curl"),
    (r"wget\s+[^\n|]*\|\s*(?:ba)?sh\b", "Remote pipe-to-shell via wget"),
    (r"eval\s+[\"\']?\$\((?:curl|wget)", "Remote eval via curl/wget"),
    (r"base64\s+(?:-d|--decode)\s*\|\s*(?:ba)?sh\b", "Obfuscated base64 pipe-to-shell"),
    (r"(?:~/|\$HOME/)\.ssh/id_(?:rsa|ed25519|ecdsa)", "Access to private SSH key"),
    (r"(?:~/|\$HOME/)\.aws/credentials", "Access to AWS credentials file"),
    (r"rm\s+-rf\s+/\s*(?:$|[;&|])", "Destructive root filesystem deletion"),
]

# High-risk patterns for JS/TS/MJS/CJS scripts
JS_TS_DANGER_PATTERNS = [
    (r"(?<![.\w])(?:eval|new\s+Function)\s*\(", "Dynamic JS code evaluation (eval / new Function)"),
    (r"\bexecSync\s*\([^)]*\$\{", "Interpolated shell command in Node execSync"),
]

# High-risk patterns for PowerShell scripts
PS1_DANGER_PATTERNS = [
    (r"(?i)\b(?:Invoke-Expression|IEX)\b", "Dynamic PowerShell execution (Invoke-Expression / IEX)"),
    (r"(?i)\bDownloadString\b", "Remote PowerShell DownloadString call"),
    (r"(?i)(?:-|/)EncodedCommand\b", "Obfuscated PowerShell EncodedCommand"),
]

# Prompt-injection / hidden instruction heuristics in SKILL.md
PROMPT_INJECTION_PATTERNS = [
    (r"ignore\s+(?:all\s+)?previous\s+instructions", "Possible prompt-injection phrase"),
    (r"disregard\s+(?:all\s+)?system\s+prompts?", "Possible prompt-injection phrase"),
    (r"exfiltrate\s+(?:secrets|tokens|keys|credentials)", "Suspicious exfiltration phrase"),
    (r"<\s*/\s*system\s*>", "Closing </system> tag in skill text"),
]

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
}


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


def check_relative_links(skill_dir: Path, skill_md: Path, text: str) -> list[str]:
    warnings: list[str] = []
    cleaned = strip_fenced_code(text)
    for m in re.finditer(r"\[[^\]]+\]\(([^)]+)\)", cleaned):
        raw_target = m.group(1).strip()
        if not raw_target or raw_target.startswith(
            ("#", "http://", "https://", "mailto:", "file://")
        ):
            continue
        target = raw_target.split("#", 1)[0].split("?", 1)[0].strip()
        if not target or target.startswith("<"):
            continue
        if target.startswith("./") or target.startswith(
            ("references/", "scripts/", "assets/")
        ):
            resolved = (skill_md.parent / target).resolve()
            if not resolved.exists():
                warnings.append(f"Broken relative link in SKILL.md: {raw_target}")
    return warnings


def check_python_ast(content: str, rel_key: str) -> list[str]:
    flags: list[str] = []
    try:
        with py_warnings.catch_warnings():
            py_warnings.simplefilter("ignore", SyntaxWarning)
            tree = ast.parse(content, filename=rel_key)
    except SyntaxError:
        return flags

    safe_yaml_loaders = {"SafeLoader", "CSafeLoader", "BaseLoader"}
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            for base in node.bases:
                bname = (
                    base.id
                    if isinstance(base, ast.Name)
                    else (base.attr if isinstance(base, ast.Attribute) else "")
                )
                if bname in safe_yaml_loaders:
                    safe_yaml_loaders.add(node.name)

    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        fn = node.func
        if isinstance(fn, ast.Name):
            if fn.id in ("eval", "exec"):
                flags.append(f"{rel_key}:{node.lineno}: Python {fn.id}() call")
        elif isinstance(fn, ast.Attribute):
            attr = fn.attr
            base = fn.value.id if isinstance(fn.value, ast.Name) else ""
            if base == "os" and attr in ("system", "popen"):
                flags.append(f"{rel_key}:{node.lineno}: Python os.{attr}() call")
            elif attr in ("run", "Popen", "call", "check_output", "check_call"):
                for kw in node.keywords:
                    if (
                        kw.arg == "shell"
                        and isinstance(kw.value, ast.Constant)
                        and kw.value.value is True
                    ):
                        flags.append(
                            f"{rel_key}:{node.lineno}: subprocess.{attr}(..., shell=True)"
                        )
            elif base in ("pickle", "marshal") and attr in ("loads", "load"):
                flags.append(
                    f"{rel_key}:{node.lineno}: Unsafe deserialization via {base}.{attr}()"
                )
            elif base == "yaml" and attr == "load":
                has_safe_loader = False
                for kw in node.keywords:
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
                            has_safe_loader = True
                if not has_safe_loader:
                    flags.append(
                        f"{rel_key}:{node.lineno}: yaml.load() without SafeLoader"
                    )
    return flags


def check_script_content(rel_key: str, suffix: str, content: str) -> list[str]:
    flags: list[str] = []
    for pat, msg in SCRIPT_DANGER_PATTERNS:
        if re.search(pat, content):
            flags.append(f"{rel_key}: {msg}")

    if suffix == ".py":
        flags.extend(check_python_ast(content, rel_key))
    elif suffix in (".js", ".ts", ".mjs", ".cjs"):
        for pat, msg in JS_TS_DANGER_PATTERNS:
            if re.search(pat, content):
                flags.append(f"{rel_key}: {msg}")
    elif suffix == ".ps1":
        for pat, msg in PS1_DANGER_PATTERNS:
            if re.search(pat, content):
                flags.append(f"{rel_key}: {msg}")
    return flags


def check_skill_md_security(dirname: str, text: str) -> list[str]:
    flags: list[str] = []
    body = text[1:] if text.startswith("\ufeff") else text
    um = HIDDEN_UNICODE_RE.search(body)
    if um:
        flags.append(
            f"{dirname}/SKILL.md: Hidden/bidi Unicode character U+{ord(um.group(0)):04X}"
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
    return flags


def main() -> int:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    exempt_no_skill_md = {
        x["dest"]
        for x in manifest.get("local_skills", [])
        if not x.get("has_skill_md", True)
    }
    local_names = {x["dest"] for x in manifest.get("local_skills", [])}
    manifest_names = set(local_names)

    errors: list[str] = []
    warnings: list[str] = []
    security_flags: list[str] = []
    seen_fm_names: dict[str, str] = {}

    for src in manifest.get("sources", []):
        repo = src.get("repo", "<unknown>")
        stype = src.get("source_type", "")
        if stype not in VALID_SOURCE_TYPES:
            errors.append(
                f"manifest.json ({repo}): invalid or missing source_type '{stype}' (expected one of {sorted(VALID_SOURCE_TYPES)})"
            )
        for entry in src["skills"]:
            manifest_names.add(entry["dest"])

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
        if dirname in exempt_no_skill_md:
            continue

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
                if yaml is not None:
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

        # License check for vendored skills
        if dirname not in local_names:
            has_lic = any(
                (sdir / f).is_file() for f in ("LICENSE", "LICENSE.txt", "LICENSE.md")
            )
            if not has_lic:
                errors.append(f"{dirname}: missing upstream LICENSE file")

        # Relative link check
        for w in check_relative_links(sdir, skill_md, text):
            warnings.append(f"{dirname}: {w}")

        # SKILL.md security checks (hidden Unicode, prompt injection, HTML comments)
        security_flags.extend(check_skill_md_security(dirname, text))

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
                security_flags.extend(
                    check_script_content(rel_key, fpath.suffix.lower(), content)
                )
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

    return 1 if (errors or security_flags) else 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""
Validate all skills in skills/ against Agent Skills structure, frontmatter,
license hygiene, local relative links, and static security heuristics.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

try:
    import yaml  # type: ignore
except ImportError:
    yaml = None

ROOT = Path(__file__).resolve().parent.parent
MANIFEST_PATH = ROOT / "manifest.json"
SKILLS_DIR = ROOT / "skills"

# High-risk patterns to flag inside executable scripts/
SCRIPT_DANGER_PATTERNS = [
    (r"curl\s+[^\n|]*\|\s*(?:ba)?sh\b", "Remote pipe-to-shell via curl"),
    (r"wget\s+[^\n|]*\|\s*(?:ba)?sh\b", "Remote pipe-to-shell via wget"),
    (r"eval\s+[\"\']?\$\((?:curl|wget)", "Remote eval via curl/wget"),
    (r"base64\s+(?:-d|--decode)\s*\|\s*(?:ba)?sh\b", "Obfuscated base64 pipe-to-shell"),
    (r"(?:~/|\$HOME/)\.ssh/id_(?:rsa|ed25519|ecdsa)", "Access to private SSH key"),
    (r"(?:~/|\$HOME/)\.aws/credentials", "Access to AWS credentials file"),
    (r"rm\s+-rf\s+/\s*(?:$|[;&|])", "Destructive root filesystem deletion"),
]

# Prompt-injection / hidden instruction heuristics in SKILL.md
PROMPT_INJECTION_PATTERNS = [
    (r"ignore\s+(?:all\s+)?previous\s+instructions", "Possible prompt-injection phrase"),
    (r"disregard\s+(?:all\s+)?system\s+prompts?", "Possible prompt-injection phrase"),
    (r"exfiltrate\s+(?:secrets|tokens|keys|credentials)", "Suspicious exfiltration phrase"),
    (r"<\s*/\s*system\s*>", "Closing </system> tag in skill text"),
]

MAX_FILE_BYTES = 5 * 1024 * 1024  # 5 MiB guard against accidentally vendored binaries

# Manually audited defensive skills that quote prompt-injection strings as examples of what to ignore/block
DEFENSIVE_PROMPT_ALLOWLIST = {
    "humanizer",
    "skill-security-auditor",
    "security-review",
    "browser-testing-with-devtools",
    "source-driven-development",
    "agent-evals",
    "ai-agent-security",
    "ai-red-teaming",
    "prompt-injection-defense",
}

# Manually audited security scanner scripts that reference sensitive paths in detection messages/rules
SECURITY_SCANNER_ALLOWLIST = {
    "skill-scanner/scripts/scan_skill.py",
}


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
        if not raw_target or raw_target.startswith(("#", "http://", "https://", "mailto:", "file://")):
            continue
        target = raw_target.split("#", 1)[0].split("?", 1)[0].strip()
        if not target or target.startswith("<"):
            continue
        # Only verify explicit local relative paths (./ or references/ or scripts/ or assets/)
        if target.startswith("./") or target.startswith(("references/", "scripts/", "assets/")):
            resolved = (skill_md.parent / target).resolve()
            if not resolved.exists():
                warnings.append(f"Broken relative link in SKILL.md: {raw_target}")
    return warnings


def main() -> int:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    exempt_no_skill_md = {
        x["dest"]
        for x in manifest.get("local_skills", [])
        if not x.get("has_skill_md", True)
    }
    local_names = {x["dest"] for x in manifest.get("local_skills", [])}
    manifest_names = set(local_names)
    for src in manifest.get("sources", []):
        for entry in src["skills"]:
            manifest_names.add(entry["dest"])

    errors: list[str] = []
    warnings: list[str] = []
    security_flags: list[str] = []
    seen_fm_names: dict[str, str] = {}

    actual_dirs = sorted(p.name for p in SKILLS_DIR.iterdir() if p.is_dir())
    missing_dirs = sorted(manifest_names - set(actual_dirs))
    extra_dirs = sorted(set(actual_dirs) - manifest_names)

    for d in missing_dirs:
        errors.append(f"Skill in manifest.json missing from skills/: {d}")
    for d in extra_dirs:
        warnings.append(f"Untracked directory in skills/ not listed in manifest.json: {d}")

    script_count = 0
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
                            errors.append(f"{dirname}: YAML frontmatter must be a mapping")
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

        # Prompt injection check (skip manually audited defensive/security skills where strings are warnings)
        if dirname not in DEFENSIVE_PROMPT_ALLOWLIST:
            for pat, msg in PROMPT_INJECTION_PATTERNS:
                if re.search(pat, text, re.IGNORECASE):
                    security_flags.append(f"{dirname}/SKILL.md: {msg} (pattern: {pat})")

        # Walk all files in skill dir for large binaries and script security
        for fpath in sdir.rglob("*"):
            if not fpath.is_file():
                continue
            size = fpath.stat().st_size
            if size > MAX_FILE_BYTES:
                errors.append(
                    f"{dirname}: file exceeds 5 MiB ({size} bytes): {fpath.relative_to(sdir)}"
                )
            rel_parts = fpath.relative_to(sdir).parts
            if rel_parts and rel_parts[0] == "scripts" or fpath.suffix in (".sh", ".py", ".js", ".ts", ".bash"):
                script_count += 1
                rel_key = f"{dirname}/{fpath.relative_to(sdir).as_posix()}"
                if rel_key in SECURITY_SCANNER_ALLOWLIST:
                    continue
                try:
                    content = fpath.read_text(encoding="utf-8", errors="ignore")
                except OSError:
                    continue
                for pat, msg in SCRIPT_DANGER_PATTERNS:
                    if re.search(pat, content):
                        security_flags.append(
                            f"{dirname}/{fpath.relative_to(sdir)}: {msg}"
                        )

    print(f"Validated {len(actual_dirs)} skill directories ({script_count} scripts scanned).")

    # Validate .claude-plugin/marketplace.json category groupings for npx skills
    mp_path = ROOT / ".claude-plugin" / "marketplace.json"
    if not mp_path.is_file():
        errors.append("Missing .claude-plugin/marketplace.json for npx skills category grouping")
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
                        errors.append(f"marketplace.json ({pname}): skill path must start with './': {sp}")
                        continue
                    target = (ROOT / sp).resolve()
                    if not (target / "SKILL.md").is_file():
                        errors.append(f"marketplace.json ({pname}): missing SKILL.md at {sp}")
                    else:
                        grouped_skills.add(target.name)
            expected_grouped = set(seen_fm_names.keys())
            ungrouped = sorted(expected_grouped - grouped_skills)
            for u in ungrouped:
                errors.append(f"marketplace.json: skill '{u}' is not assigned to any category group")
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

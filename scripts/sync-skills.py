#!/usr/bin/env python3
"""
Reproducibly sync curated agent skills from upstream GitHub repositories
defined in manifest.json using git sparse checkout, preserve upstream licenses,
normalize frontmatter names when renamed, and regenerate README.md & SOURCES.md.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST_PATH = ROOT / "manifest.json"
SKILLS_DIR = ROOT / "skills"

IGNORE_PATTERNS = shutil.ignore_patterns(
    ".git",
    ".DS_Store",
    "__pycache__",
    "*.pyc",
    "node_modules",
    ".venv",
    "venv",
)


def run(cmd: list[str], cwd: Path | None = None) -> str:
    res = subprocess.run(
        cmd,
        cwd=str(cwd) if cwd else None,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    if res.returncode != 0:
        raise RuntimeError(
            f"Command failed ({res.returncode}): {' '.join(cmd)}\n"
            f"STDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}"
        )
    return res.stdout.strip()


def parse_frontmatter(skill_md: Path) -> tuple[str, str]:
    """Extract (name, description) from YAML frontmatter without external deps."""
    text = skill_md.read_text(encoding="utf-8", errors="replace")
    m = re.match(r"^---\s*\n(.*?)\n---", text, re.DOTALL)
    if not m:
        return ("", "")
    fm = m.group(1)

    name = ""
    nm = re.search(r"(?m)^name:\s*(.+?)\s*$", fm)
    if nm:
        name = nm.group(1).strip().strip('"').strip("'")

    desc = ""
    lines = fm.splitlines()
    for i, line in enumerate(lines):
        dm = re.match(r"^description:\s*(.*)$", line)
        if not dm:
            continue
        val = dm.group(1).strip()
        if val in ("|", ">", "|-", ">-", "|+", ">+"):
            block: list[str] = []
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
            # Handle multi-line quoted or folded unindicated continuation
            if (val.startswith('"') and not val.endswith('"')) or (
                val.startswith("'") and not val.endswith("'")
            ):
                block = [val]
                for nxt in lines[i + 1 :]:
                    if re.match(r"^[ \t]+", nxt):
                        block.append(nxt.strip())
                    else:
                        break
                desc = " ".join(block).strip('"').strip("'")
        else:
            block = []
            for nxt in lines[i + 1 :]:
                if re.match(r"^[ \t]+", nxt):
                    block.append(nxt.strip())
                else:
                    break
            desc = " ".join(block).strip().strip('"').strip("'")
        break

    desc = re.sub(r"\s+", " ", desc).strip()
    return (name, desc)


def normalize_frontmatter_name(skill_md: Path, expected_name: str) -> None:
    text = skill_md.read_text(encoding="utf-8", errors="replace")
    m = re.match(r"^(---\s*\n)(.*?)(\n---)", text, re.DOTALL)
    if not m:
        return
    prefix, fm, suffix = m.group(1), m.group(2), m.group(3)
    rest = text[m.end() :]
    if re.search(r"(?m)^name:\s*.+$", fm):
        new_fm = re.sub(
            r"(?m)^name:\s*.+$",
            f"name: {expected_name}",
            fm,
            count=1,
        )
    else:
        new_fm = f"name: {expected_name}\n{fm}"

    # Ensure single-line scalar values containing `: ` are safely YAML-quoted
    fixed_lines: list[str] = []
    for line in new_fm.splitlines():
        km = re.match(r"^(description):\s+(.+)$", line)
        if km:
            val = km.group(2).strip()
            if (
                val not in ("|", ">", "|-", ">-", "|+", ">+")
                and not val.startswith(('"', "'"))
                and (": " in val or val.endswith(":"))
            ):
                escaped = val.replace("\\", "\\\\").replace('"', '\\"')
                line = f'{km.group(1)}: "{escaped}"'
        fixed_lines.append(line)
    new_fm = "\n".join(fixed_lines)

    if new_fm != fm:
        skill_md.write_text(prefix + new_fm + suffix + rest, encoding="utf-8")


def find_root_license(repo_dir: Path) -> Path | None:
    for candidate in (
        "LICENSE",
        "LICENSE.md",
        "LICENSE.txt",
        "COPYING",
        "license",
        "license.txt",
    ):
        p = repo_dir / candidate
        if p.is_file():
            return p
    return None


def skill_has_license(skill_dir: Path) -> bool:
    for candidate in ("LICENSE", "LICENSE.txt", "LICENSE.md"):
        if (skill_dir / candidate).is_file():
            return True
    return False


def sync_source(source: dict, local_names: set[str]) -> str:
    repo = source["repo"]
    branch = source.get("branch", "main")
    skills = source["skills"]
    url = f"https://github.com/{repo}.git"

    with tempfile.TemporaryDirectory(prefix="skill-sync-") as tmp:
        tmp_path = Path(tmp) / "repo"
        print(f"[sync] Cloning {repo} ({branch}) via sparse checkout ({len(skills)} skills)...")
        run(
            [
                "git",
                "clone",
                "--depth",
                "1",
                "--filter=blob:none",
                "--no-checkout",
                "--branch",
                branch,
                url,
                str(tmp_path),
            ]
        )
        run(["git", "sparse-checkout", "init", "--no-cone"], cwd=tmp_path)

        sparse_rules = [
            "/LICENSE",
            "/LICENSE.txt",
            "/LICENSE.md",
            "/COPYING",
        ]
        for entry in skills:
            src_rel = entry["src"].strip("/")
            sparse_rules.append(f"/{src_rel}/")

        sparse_file = tmp_path / ".git" / "info" / "sparse-checkout"
        sparse_file.write_text("\n".join(sparse_rules) + "\n", encoding="utf-8")
        run(["git", "checkout", branch], cwd=tmp_path)

        commit_sha = run(["git", "rev-parse", "HEAD"], cwd=tmp_path)
        root_license = find_root_license(tmp_path)

        for entry in skills:
            src_rel = entry["src"].strip("/")
            dest_name = entry["dest"].strip("/")
            if dest_name in local_names:
                raise RuntimeError(
                    f"Refusing to overwrite local skill '{dest_name}' from {repo}"
                )
            src_dir = tmp_path / src_rel
            if not src_dir.is_dir():
                raise RuntimeError(
                    f"Missing upstream skill path '{src_rel}' in {repo}@{commit_sha[:10]}"
                )
            if not (src_dir / "SKILL.md").is_file():
                raise RuntimeError(
                    f"Missing SKILL.md inside '{src_rel}' in {repo}@{commit_sha[:10]}"
                )

            dest_dir = SKILLS_DIR / dest_name
            if dest_dir.exists():
                shutil.rmtree(dest_dir)
            shutil.copytree(src_dir, dest_dir, ignore=IGNORE_PATTERNS)

            # Ensure upstream license is preserved inside the vendored skill folder
            if not skill_has_license(dest_dir) and root_license is not None:
                shutil.copy2(root_license, dest_dir / "LICENSE")

            # Normalize SKILL.md frontmatter name to match folder name
            normalize_frontmatter_name(dest_dir / "SKILL.md", dest_name)

        print(f"       -> synced {len(skills)} skills @ {commit_sha[:10]}")
        return commit_sha


def short_desc(text: str, limit: int = 140) -> str:
    text = text.replace("|", "\\|").strip()
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "…"


def generate_docs(manifest: dict) -> None:
    categories: dict[str, str] = manifest["categories"]
    by_cat: dict[str, list[dict]] = {k: [] for k in categories}
    all_rows: list[dict] = []

    for loc in manifest.get("local_skills", []):
        dest = loc["dest"]
        skill_md = SKILLS_DIR / dest / "SKILL.md"
        if loc.get("has_skill_md", True) and skill_md.is_file():
            _, desc = parse_frontmatter(skill_md)
            link = f"./skills/{dest}/SKILL.md"
        else:
            desc = loc.get("description", "Local reference guide.")
            link = f"./skills/{dest}/"
        row = {
            "name": dest,
            "category": loc["category"],
            "description": desc,
            "link": link,
            "repo": "local",
            "src": f"skills/{dest}",
            "commit": "-",
            "license": loc.get("license", "MIT"),
        }
        by_cat[loc["category"]].append(row)
        all_rows.append(row)

    for src in manifest.get("sources", []):
        repo = src["repo"]
        commit = src.get("commit", "")
        lic = src.get("license", "UNKNOWN")
        for entry in src["skills"]:
            dest = entry["dest"]
            skill_md = SKILLS_DIR / dest / "SKILL.md"
            _, desc = parse_frontmatter(skill_md) if skill_md.is_file() else ("", "")
            row = {
                "name": dest,
                "category": entry["category"],
                "description": desc,
                "link": f"./skills/{dest}/SKILL.md",
                "repo": repo,
                "src": entry["src"],
                "commit": commit[:10] if commit else "-",
                "license": lic,
            }
            by_cat[entry["category"]].append(row)
            all_rows.append(row)

    total_skills = len(all_rows)
    total_sources = len(manifest.get("sources", []))

    # --- Write SOURCES.md ---
    sources_lines = [
        "# Upstream Sources & License Attribution",
        "",
        "All third-party skills in this repository are vendored strictly from permissive open-source repositories (**MIT** or **Apache-2.0**) with their original `LICENSE` files preserved inside each skill directory.",
        "",
        "## Upstream Repositories",
        "",
        "| Repository | Branch | Pinned Commit | License | Skills |",
        "| :--- | :--- | :--- | :--- | :---: |",
    ]
    for src in manifest.get("sources", []):
        repo = src["repo"]
        branch = src.get("branch", "main")
        sha = src.get("commit", "")
        sha_short = f"[`{sha[:10]}`](https://github.com/{repo}/tree/{sha})" if sha else "-"
        sources_lines.append(
            f"| [`{repo}`](https://github.com/{repo}) | `{branch}` | {sha_short} | `{src['license']}` | {len(src['skills'])} |"
        )

    sources_lines += [
        "",
        "## Per-Skill Attribution",
        "",
        "| Skill | Category | Upstream Source | Upstream Path | Commit | License |",
        "| :--- | :--- | :--- | :--- | :--- | :--- |",
    ]
    for row in sorted(all_rows, key=lambda r: r["name"]):
        if row["repo"] == "local":
            repo_cell = "Local (`beginwithu/agent-skills`)"
            path_cell = f"`{row['src']}`"
        else:
            repo_cell = f"[`{row['repo']}`](https://github.com/{row['repo']})"
            path_cell = f"`{row['src']}`"
        sources_lines.append(
            f"| [`{row['name']}`]({row['link']}) | `{row['category']}` | {repo_cell} | {path_cell} | `{row['commit']}` | `{row['license']}` |"
        )

    (ROOT / "SOURCES.md").write_text("\n".join(sources_lines) + "\n", encoding="utf-8")

    # --- Write README.md ---
    readme_lines = [
        "# Agent Skills Collection",
        "",
        f"[![Skills](https://img.shields.io/badge/skills-{total_skills}-blue?style=flat-square)](#catalog-overview) "
        f"[![Categories](https://img.shields.io/badge/categories-{len(categories)}-blueviolet?style=flat-square)](#catalog-overview) "
        f"[![Sources](https://img.shields.io/badge/upstream%20repos-{total_sources}-informational?style=flat-square)](./SOURCES.md) "
        "[![License](https://img.shields.io/badge/license-MIT%20%2F%20Apache--2.0-green?style=flat-square)](./LICENSE) "
        "[![Stars](https://img.shields.io/github/stars/beginwithu/agent-skills?style=flat-square)](https://github.com/beginwithu/agent-skills/stargazers)",
        "",
        f"A curated, security-audited, multi-domain collection of **{total_skills} AI Agent Skills** (`SKILL.md`) spanning Senior Software Engineering, Programming Languages, AI/LLM & ML, Linux & Server Maintenance, Cloud & SRE, Video Generation, Image & UI/UX Design, and Security — aggregated from **{total_sources} verified open-source repositories** (100% MIT / Apache-2.0) plus local custom skills.",
        "",
        "Compatible with **Antigravity**, **Claude Code**, **OpenAI Codex**, **Cursor**, **Gemini CLI**, and any harness supporting the open [Agent Skills](https://agentskills.io) `SKILL.md` standard.",
        "",
        "## Why This Repository?",
        "",
        "- **High-signal & deduplicated:** Curated best-in-class skills instead of noisy 1,000+ skill dumps that bloat agent context.",
        "- **100% permissive open-source licenses:** Every skill is verified **MIT** or **Apache-2.0**, preserves its upstream `LICENSE` file, and is pinned to an exact commit SHA in [manifest.json](./manifest.json) and [SOURCES.md](./SOURCES.md).",
        "- **Statically audited:** Validated via `scripts/validate-skills.py` for valid YAML frontmatter, broken relative links, binary bloat, and risky shell/prompt-injection patterns across all bundled scripts.",
        "- **Install only what you need:** Pick individual categories (e.g. `senior-swe`, `server-maintenance`, `video`) with `./scripts/install.sh` so your agent stays fast and focused.",
        "",
        "## Quick Install",
        "",
        "### Option 1: Category Installer (Recommended)",
        "",
        "Clone this repository and install all skills or only the categories you need:",
        "",
        "```bash",
        "git clone https://github.com/beginwithu/agent-skills.git",
        "cd agent-skills",
        "",
        "# Install all skills into Antigravity (~/.gemini/config/skills)",
        "./scripts/install.sh --target antigravity --all",
        "",
        "# Install specific categories into Claude Code (~/.claude/skills)",
        "./scripts/install.sh --target claude --category senior-swe --category server-maintenance",
        "",
        "# Install into Codex (~/.codex/skills) or a custom project directory",
        "./scripts/install.sh --target codex --category programming --category ai-ml-agents",
        "./scripts/install.sh --dir /path/to/project/.agents/skills --copy --category video --category image-design",
        "```",
        "",
        "### Option 2: Universal Skills CLI (`npx skills` — Grouped by Category)",
        "",
        "Run the interactive picker (all 9 categories appear as selectable groups — press **Space** on a category header to toggle the whole category, or expand to pick individual skills):",
        "",
        "```bash",
        "npx skills add beginwithu/agent-skills",
        "# Or install a single skill directly:",
        "npx skills add beginwithu/agent-skills --skill senior-architect",
        "```",
        "",
        "### Option 3: Claude Code Plugin Marketplace",
        "",
        "```bash",
        "/plugin marketplace add beginwithu/agent-skills",
        "/plugin install senior-software-engineering@beginwithu-agent-skills",
        "/plugin install server-maintenance@beginwithu-agent-skills",
        "```",
        "",
        "Available categories: "
        + ", ".join(f"`{k}` ({len(by_cat[k])})" for k in categories)
        + ".",
        "",
        "## Catalog Overview",
        "",
        "| Category | ID | Skills |",
        "| :--- | :--- | :---: |",
    ]
    for cat_id, cat_title in categories.items():
        anchor = re.sub(r"[^a-z0-9 -]", "", cat_title.lower()).replace(" ", "-")
        readme_lines.append(
            f"| [{cat_title}](#{anchor}) | `{cat_id}` | {len(by_cat[cat_id])} |"
        )

    for cat_id, cat_title in categories.items():
        rows = sorted(by_cat[cat_id], key=lambda r: r["name"])
        readme_lines += [
            "",
            f"## {cat_title}",
            "",
            "| Skill | Description | Source | License |",
            "| :--- | :--- | :--- | :--- |",
        ]
        for r in rows:
            src_label = (
                "local"
                if r["repo"] == "local"
                else f"[`{r['repo']}`](https://github.com/{r['repo']})"
            )
            readme_lines.append(
                f"| [`{r['name']}`]({r['link']}) | {short_desc(r['description'])} | {src_label} | `{r['license']}` |"
            )

    readme_lines += [
        "",
        "## Maintenance & Validation",
        "",
        "- **Sync / update skills from upstream:**",
        "  ```bash",
        "  python3 scripts/sync-skills.py",
        "  ```",
        "- **Validate frontmatter, links, licenses, and run security checks:**",
        "  ```bash",
        "  python3 scripts/validate-skills.py",
        "  ```",
        "",
        "## Contributing",
        "",
        "Want to add a useful MIT or Apache-2.0 skill?",
        "1. Add the upstream repository and skill mapping to [manifest.json](./manifest.json).",
        "2. Run `python3 scripts/sync-skills.py` and `python3 scripts/validate-skills.py` (must pass with `0` errors and `0` security flags).",
        "3. Open a pull request!",
        "",
        "See [SOURCES.md](./SOURCES.md) for pinned commit SHAs and full per-skill license attribution.",
    ]

    (ROOT / "README.md").write_text("\n".join(readme_lines) + "\n", encoding="utf-8")

    # --- Write .claude-plugin/marketplace.json for npx skills category grouping & Claude Code plugins ---
    plugin_slug_map = {
        "senior-swe": "senior-software-engineering",
        "programming": "programming-languages",
        "databases-data": "databases-and-data-engineering",
        "ai-ml-agents": "ai-and-machine-learning",
        "data-science": "data-science-and-research",
        "server-maintenance": "server-maintenance",
        "linux-devops": "linux-and-devops",
        "cloud-sre": "cloud-and-sre",
        "video": "video-and-animation",
        "image-design": "image-and-ui-design",
        "security-meta": "security-and-testing",
        "product-marketing": "product-and-marketing",
    }
    plugins = []
    for cat_id, cat_title in categories.items():
        skill_paths = sorted(
            f"./skills/{r['name']}"
            for r in by_cat[cat_id]
            if (SKILLS_DIR / r["name"] / "SKILL.md").is_file()
        )
        if not skill_paths:
            continue
        plugins.append(
            {
                "name": plugin_slug_map.get(cat_id, cat_id),
                "description": cat_title,
                "source": "./",
                "skills": skill_paths,
            }
        )

    marketplace = {
        "name": "beginwithu-agent-skills",
        "owner": {"name": "beginwithu"},
        "metadata": {
            "description": f"{total_skills} audited open-source Agent Skills (MIT/Apache-2.0) grouped into {len(plugins)} categories.",
            "pluginRoot": "./",
        },
        "plugins": plugins,
    }
    mp_dir = ROOT / ".claude-plugin"
    mp_dir.mkdir(parents=True, exist_ok=True)
    (mp_dir / "marketplace.json").write_text(
        json.dumps(marketplace, indent=2) + "\n", encoding="utf-8"
    )
    print(
        f"[docs] Generated README.md, SOURCES.md, and .claude-plugin/marketplace.json ({total_skills} skills, {len(plugins)} category groups)."
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Sync curated skills from manifest.json")
    parser.add_argument(
        "--docs-only",
        action="store_true",
        help="Skip git fetching and only regenerate README.md and SOURCES.md",
    )
    parser.add_argument(
        "--repo",
        action="append",
        help="Only sync specific upstream repo(s), e.g. --repo obra/superpowers",
    )
    args = parser.parse_args()

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    local_names = {x["dest"] for x in manifest.get("local_skills", [])}

    # Check for duplicate dest names across manifest
    seen: set[str] = set(local_names)
    for src in manifest.get("sources", []):
        for entry in src["skills"]:
            d = entry["dest"]
            if d in seen:
                raise RuntimeError(f"Duplicate destination skill name in manifest.json: {d}")
            seen.add(d)

    SKILLS_DIR.mkdir(parents=True, exist_ok=True)

    if not args.docs_only:
        filter_repos = set(args.repo) if args.repo else None
        for src in manifest.get("sources", []):
            if filter_repos and src["repo"] not in filter_repos:
                continue
            sha = sync_source(src, local_names)
            src["commit"] = sha

        MANIFEST_PATH.write_text(
            json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
        )

    generate_docs(manifest)
    return 0


if __name__ == "__main__":
    sys.exit(main())

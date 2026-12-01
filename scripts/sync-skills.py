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
    ".gitignore",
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
        f"[![Skills](https://img.shields.io/badge/Skills-{total_skills}-4f46e5?style=for-the-badge&labelColor=21262d&logo=markdown&logoColor=white)](#catalog-overview) "
        f"[![Categories](https://img.shields.io/badge/Categories-{len(categories)}-30363d?style=for-the-badge&labelColor=21262d&logo=bookstack&logoColor=a5b4fc)](#catalog-overview) "
        f"[![Sources](https://img.shields.io/badge/Sources-{total_sources}-30363d?style=for-the-badge&labelColor=21262d&logo=git&logoColor=38bdf8)](./SOURCES.md) "
        "[![License](https://img.shields.io/badge/License-MIT_%2F_Apache--2.0-30363d?style=for-the-badge&labelColor=21262d&logo=opensourceinitiative&logoColor=34d399)](./LICENSE) "
        "[![Stars](https://img.shields.io/github/stars/beginwithu/agent-skills?style=for-the-badge&label=Stars&labelColor=21262d&color=30363d&logo=github&logoColor=fbbf24)](https://github.com/beginwithu/agent-skills/stargazers)",
        "",
        f"{total_skills} open-source `SKILL.md` skills collected from {total_sources} MIT and Apache-2.0 repositories, plus a few local ones. They cover software engineering, programming languages, databases, AI and data science, Linux and server maintenance, cloud, security, video, image generation, and marketing.",
        "",
        "Works with Antigravity, Claude Code, OpenAI Codex, Cursor, Gemini CLI, and other agents that follow the [Agent Skills](https://agentskills.io) format.",
        "",
        "## What makes this repo different",
        "",
        "This repo works best as a vetted catalog you cherry-pick from:",
        "",
        "- Every third-party skill is MIT or Apache-2.0, keeps its original `LICENSE` file, and is pinned to an upstream commit SHA in [manifest.json](./manifest.json) and [SOURCES.md](./SOURCES.md).",
        "- `scripts/validate-skills.py` checks every `SKILL.md` with a strict YAML parser, verifies local links, blocks files over 5 MiB, and scans bundled scripts for risky shell or prompt-injection patterns.",
        "- You can install individual skills with `./scripts/install.sh --skill <name>` or browse interactively with `npx skills add beginwithu/agent-skills`.",
        "",
        "## Quick Install",
        "",
        "> Keep your skills folder lean. Loading dozens of overlapping skills into `~/.claude/skills` (or another agent's folder) adds context overhead and makes descriptions compete for trigger priority. Install only the skills you use.",
        "",
        "### Option 1: Universal Skills CLI (`npx skills`)",
        "",
        f"Install individual skills directly, or open the interactive picker to browse all {len(categories)} category groups (use arrow keys to expand a category and pick single skills):",
        "",
        "```bash",
        "# Install a single skill (recommended)",
        "npx skills add beginwithu/agent-skills --skill senior-architect",
        "",
        "# Or browse interactively",
        "npx skills add beginwithu/agent-skills",
        "```",
        "",
        "### Option 2: Local Installer (`install.sh`)",
        "",
        "Clone the repo and symlink (default) or copy only the skills you want. Symlinked skills stay updated when you `git pull`:",
        "",
        "```bash",
        "git clone https://github.com/beginwithu/agent-skills.git",
        "cd agent-skills",
        "",
        "# List available skills (optionally filter by category)",
        "./scripts/install.sh --list-skills --category senior-swe",
        "",
        "# Install specific skills into Claude Code (~/.claude/skills)",
        "./scripts/install.sh --target claude --skill senior-architect --skill debugging-and-error-recovery",
        "",
        "# Install specific skills into Antigravity (~/.gemini/config/skills) or Codex (~/.codex/skills)",
        "./scripts/install.sh --target antigravity --skill linux-desktop-max-perf --skill humanizer",
        "./scripts/install.sh --target codex --skill senior-backend --skill postgres-patterns",
        "",
        "# Copy into a project-local skills directory instead of symlinking",
        "./scripts/install.sh --dir /path/to/project/.agents/skills --copy --skill senior-frontend",
        "",
        "# Bulk install by category (or --all) if you intentionally want a full group",
        "./scripts/install.sh --target claude --category server-maintenance",
        "```",
        "",
        "### Option 3: Claude Code Plugin Marketplace",
        "",
        "```bash",
        "/plugin marketplace add beginwithu/agent-skills",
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
        "## Upstream Updates & Validation",
        "",
        "Every third-party skill is tracked in [manifest.json](./manifest.json) with its upstream repo, path, and pinned commit SHA.",
        "",
        "Sync upstream skills with git sparse-checkout (preserves `LICENSE` files, normalizes frontmatter names, updates pinned SHAs, and errors out if an upstream path moves or disappears):",
        "",
        "```bash",
        "python3 scripts/sync-skills.py",
        "# Or sync a single upstream repository:",
        "python3 scripts/sync-skills.py --repo obra/superpowers",
        "```",
        "",
        "Validate frontmatter, links, licenses, and bundled scripts:",
        "",
        "```bash",
        "python3 scripts/validate-skills.py",
        "```",
        "",
        "Weekly sync runs via [`.github/workflows/sync-upstream.yml`](./.github/workflows/sync-upstream.yml) (or manual dispatch) and opens a pull request with upstream commit compare links for review.",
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
                "name": cat_id,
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

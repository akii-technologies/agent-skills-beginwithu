#!/usr/bin/env python3
"""
Reproducibly sync curated agent skills from upstream GitHub repositories
defined in manifest.json using git sparse checkout, preserve upstream licenses,
normalize frontmatter names when renamed, prune removed skills when requested,
and regenerate README.md, SOURCES.md, and .claude-plugin/marketplace.json.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST_PATH = ROOT / "manifest.json"
SKILLS_DIR = ROOT / "skills"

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


def count_skill_scripts(skill_dir: Path) -> int:
    if not skill_dir.is_dir():
        return 0
    count = 0
    for fpath in skill_dir.rglob("*"):
        if not fpath.is_file():
            continue
        rel_parts = fpath.relative_to(skill_dir).parts
        if (rel_parts and rel_parts[0] == "scripts") or (
            fpath.suffix.lower() in EXECUTABLE_EXTS
        ):
            count += 1
    return count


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


def sync_source(source: dict, local_names: set[str]) -> tuple[str, str]:
    repo = source["repo"]
    branch = source.get("branch", "main")
    skills = source["skills"]
    url = f"https://github.com/{repo}.git"

    with tempfile.TemporaryDirectory(prefix="skill-sync-") as tmp:
        tmp_path = Path(tmp) / "repo"
        print(
            f"[sync] Cloning {repo} ({branch}) via sparse checkout ({len(skills)} skills)..."
        )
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
        commit_date = run(["git", "show", "-s", "--format=%cs", "HEAD"], cwd=tmp_path)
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

            if not skill_has_license(dest_dir) and root_license is not None:
                shutil.copy2(root_license, dest_dir / "LICENSE")

            normalize_frontmatter_name(dest_dir / "SKILL.md", dest_name)

        print(f"       -> synced {len(skills)} skills @ {commit_sha[:10]} ({commit_date})")
        return (commit_sha, commit_date)


def prune_untracked_skills(expected_names: set[str]) -> list[str]:
    removed: list[str] = []
    if not SKILLS_DIR.is_dir():
        return removed
    for child in sorted(SKILLS_DIR.iterdir()):
        if child.is_dir() and child.name not in expected_names:
            shutil.rmtree(child)
            removed.append(child.name)
    return removed


def short_desc(text: str, limit: int = 125) -> str:
    text = text.replace("|", "\\|").strip()
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "…"


def generate_docs(manifest: dict) -> None:
    categories: dict[str, str] = manifest["categories"]
    presets: dict[str, dict] = manifest.get("presets", {})
    by_cat: dict[str, list[dict]] = {k: [] for k in categories}
    all_rows: list[dict] = []

    for loc in manifest.get("local_skills", []):
        dest = loc["dest"]
        sdir = SKILLS_DIR / dest
        skill_md = sdir / "SKILL.md"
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
            "tier": "local",
            "src": f"skills/{dest}",
            "commit": "-",
            "license": loc.get("license", "MIT"),
            "scripts": count_skill_scripts(sdir),
        }
        by_cat[loc["category"]].append(row)
        all_rows.append(row)

    for src in manifest.get("sources", []):
        repo = src["repo"]
        commit = src.get("commit", "")
        lic = src.get("license", "UNKNOWN")
        tier = src.get("source_type", "community")
        for entry in src["skills"]:
            dest = entry["dest"]
            sdir = SKILLS_DIR / dest
            skill_md = sdir / "SKILL.md"
            _, desc = parse_frontmatter(skill_md) if skill_md.is_file() else ("", "")
            row = {
                "name": dest,
                "category": entry["category"],
                "description": desc,
                "link": f"./skills/{dest}/SKILL.md",
                "repo": repo,
                "tier": tier,
                "src": entry["src"],
                "commit": commit[:10] if commit else "-",
                "license": lic,
                "scripts": count_skill_scripts(sdir),
            }
            by_cat[entry["category"]].append(row)
            all_rows.append(row)

    total_skills = len(all_rows)
    local_count = len(manifest.get("local_skills", []))
    total_sources = len(manifest.get("sources", []))
    tier_order = {"official": 0, "curated": 1, "community": 2}
    sorted_sources = sorted(
        manifest.get("sources", []),
        key=lambda s: (tier_order.get(s.get("source_type", "community"), 9), -len(s["skills"]), s["repo"].lower()),
    )
    direct_vendor_sources = [
        s for s in sorted_sources if s.get("direct_install") and s.get("skills")
    ]

    # --- Write SOURCES.md ---
    sources_lines = [
        "# Upstream sources and license attribution",
        "",
        "All third-party skills in this repository come from MIT or Apache-2.0 repositories, with their original `LICENSE` files kept inside each skill directory.",
        "",
        "Each upstream repository is tagged as `official` (first-party vendor repo), `curated` (focused author collection), or `community` (large multi-domain repo). If you only need fast-moving SDK skills from one vendor, use the direct install command listed below.",
        "",
        "## Upstream repositories",
        "",
        "| Repository | Tier | Branch | Pinned commit | Last synced | License | Skills | Direct install |",
        "| :--- | :--- | :--- | :--- | :--- | :--- | :---: | :--- |",
    ]
    for src in sorted_sources:
        repo = src["repo"]
        tier = src.get("source_type", "community")
        branch = src.get("branch", "main")
        sha = src.get("commit", "")
        sha_short = (
            f"[`{sha[:10]}`](https://github.com/{repo}/tree/{sha})" if sha else "-"
        )
        date_val = src.get("commit_date") or src.get("synced_at") or "-"
        direct_cell = (
            f"`npx skills add {repo}`" if src.get("direct_install") else "-"
        )
        sources_lines.append(
            f"| [`{repo}`](https://github.com/{repo}) | `{tier}` | `{branch}` | {sha_short} | `{date_val}` | `{src['license']}` | {len(src['skills'])} | {direct_cell} |"
        )

    sources_lines += [
        "",
        "## Per-skill attribution",
        "",
        "| Skill | Category | Tier | Scripts | Upstream source | Upstream path | Commit | License |",
        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
    ]
    for row in sorted(all_rows, key=lambda r: r["name"]):
        if row["repo"] == "local":
            repo_cell = "Local (`beginwithu/agent-skills`)"
        else:
            repo_cell = f"[`{row['repo']}`](https://github.com/{row['repo']})"
        script_cell = f"`scripts ({row['scripts']})`" if row["scripts"] else "prompt"
        sources_lines.append(
            f"| [`{row['name']}`]({row['link']}) | `{row['category']}` | `{row['tier']}` | {script_cell} | {repo_cell} | `{row['src']}` | `{row['commit']}` | `{row['license']}` |"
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
        f"{total_skills} open-source `SKILL.md` skills collected from {total_sources} MIT and Apache-2.0 repositories, plus {local_count} local ones. Each upstream source is tagged `official`, `curated`, or `community` so you can tell first-party vendor skills apart from large community repositories.",
        "",
        "Works with Antigravity, Claude Code, OpenAI Codex, Cursor, Gemini CLI, and other agents that follow the [Agent Skills](https://agentskills.io) format.",
        "",
        "## How this catalog is organized",
        "",
        "- Every third-party skill is MIT or Apache-2.0, keeps its original `LICENSE` file, and is pinned to an upstream commit SHA and sync date in [manifest.json](./manifest.json) and [SOURCES.md](./SOURCES.md).",
        "- Sources are grouped into three tiers: `official` (vendor repos such as Cloudflare, Stripe, Supabase, Docker, and Anthropic), `curated` (focused author collections), and `community` (large multi-domain repos), plus `local`.",
        "- Catalog tables show whether each skill is `prompt` only or bundles executable files (`scripts (N)`).",
        "- Start with a 4 to 6 skill preset via `./scripts/install.sh --preset <id>` or pick individual skills with `--skill <name>`. Bulk installs over 10 skills require `--force`.",
        "",
        "## Start here: lean presets",
        "",
        "Loading dozens of overlapping skills into `~/.claude/skills` (or another agent folder) bloats context and makes descriptions compete for trigger priority. Start with one small preset below, or pick a few individual skills.",
        "",
        "| Preset | Skills | Covers | Local install |",
        "| :--- | :---: | :--- | :--- |",
    ]
    for pid, pdata in presets.items():
        pskills = pdata.get("skills", [])
        readme_lines.append(
            f"| `preset-{pid}` | {len(pskills)} | {pdata.get('description', '')} | `./scripts/install.sh --target claude --preset {pid}` |"
        )

    readme_lines += [
        "",
        "## Quick install",
        "",
        "### Option 1: Universal Skills CLI (`npx skills`)",
        "",
        "Install one skill at a time, or open the interactive picker to browse presets and categories:",
        "",
        "```bash",
        "# Install a single skill (recommended)",
        "npx skills add beginwithu/agent-skills --skill systematic-debugging",
        "",
        "# Or browse interactively",
        "npx skills add beginwithu/agent-skills",
        "```",
        "",
        "### Option 2: Local installer (`install.sh`)",
        "",
        "Clone the repo, search or inspect skills first, then symlink (default) or copy only what you use. Symlinked skills update when you run `git pull`:",
        "",
        "```bash",
        "git clone https://github.com/beginwithu/agent-skills.git",
        "cd agent-skills",
        "",
        "# Search by keyword (sorted official -> curated -> community) and inspect before installing",
        "./scripts/install.sh --search postgres",
        "./scripts/install.sh --info webapp-testing",
        "",
        "# Install a lean 4-6 skill starter preset",
        "./scripts/install.sh --list-presets",
        "./scripts/install.sh --target claude --preset core-swe",
        "",
        "# Or install individual skills into Claude Code, Antigravity, or Codex",
        "./scripts/install.sh --target claude --skill spec-driven-development --skill systematic-debugging",
        "./scripts/install.sh --target antigravity --skill linux-desktop-max-perf --skill humanizer",
        "./scripts/install.sh --target codex --skill api-and-interface-design --skill supabase-postgres-best-practices",
        "",
        "# Copy into a project-local skills directory instead of symlinking",
        "./scripts/install.sh --dir /path/to/project/.agents/skills --copy --skill web-perf",
        "",
        "# Installing >10 skills (via --category or --all) requires --force",
        "./scripts/install.sh --target claude --category server-maintenance --force",
        "```",
        "",
        "### Option 3: Claude Code plugin marketplace",
        "",
        "Install one of the lean `preset-*` packs first. Full category plugins include dozens of skills and are better suited for browsing than loading all at once.",
        "",
        "```bash",
        "/plugin marketplace add beginwithu/agent-skills",
        "/plugin install preset-core-swe@beginwithu-agent-skills",
        "```",
        "",
        "## Official vendor repos",
        "",
        "Vendored skills in this repository update through a weekly sync pull request. If you only need skills for one fast-moving SDK or cloud platform, installing directly from the vendor repository keeps you closer to upstream changes.",
        "",
        "| Vendor repository | Skills here | Last synced | Direct install |",
        "| :--- | :---: | :--- | :--- |",
    ]
    for src in direct_vendor_sources:
        repo = src["repo"]
        date_val = src.get("commit_date") or src.get("synced_at") or "-"
        readme_lines.append(
            f"| [`{repo}`](https://github.com/{repo}) | {len(src['skills'])} | `{date_val}` | `npx skills add {repo}` |"
        )

    readme_lines += [
        "",
        "## Security checks and manual review",
        "",
        "`scripts/validate-skills.py` runs automated static checks on every commit and upstream sync PR: strict YAML frontmatter parsing, local relative link verification, a 5 MiB file size cap, Python AST checks (`eval`, `exec`, `os.system`, `subprocess` with `shell=True`, unsafe `pickle`/`yaml.load`), JS/TS/PowerShell/shell danger patterns, and hidden Unicode or prompt-injection scans. Upstream sync PRs also flag added or modified executable scripts for manual review.",
        "",
        "Static checks catch common risky patterns, though they cannot guarantee a skill is safe. Read `SKILL.md` and any bundled `scripts/` before enabling a skill from an unfamiliar source, or run `./scripts/install.sh --info <name>` to inspect it first.",
        "",
        "## Catalog overview",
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
            "| Skill | Description | Source | Tier | Scripts | License |",
            "| :--- | :--- | :--- | :--- | :--- | :--- |",
        ]
        for r in rows:
            src_label = (
                "local"
                if r["repo"] == "local"
                else f"[`{r['repo']}`](https://github.com/{r['repo']})"
            )
            script_label = f"`scripts ({r['scripts']})`" if r["scripts"] else "prompt"
            readme_lines.append(
                f"| [`{r['name']}`]({r['link']}) | {short_desc(r['description'])} | {src_label} | `{r['tier']}` | {script_label} | `{r['license']}` |"
            )

    readme_lines += [
        "",
        "## Upstream updates and validation",
        "",
        "Every third-party skill is tracked in [manifest.json](./manifest.json) with its upstream repo, path, tier, pinned commit SHA, and sync date.",
        "",
        "Sync upstream skills with git sparse checkout (keeps `LICENSE` files, normalizes frontmatter names, updates pinned SHAs and commit dates, and fails if an upstream path moves or disappears):",
        "",
        "```bash",
        "python3 scripts/sync-skills.py",
        "# Sync one upstream repository:",
        "python3 scripts/sync-skills.py --repo obra/superpowers",
        "# Regenerate docs and remove folders dropped from manifest.json:",
        "python3 scripts/sync-skills.py --docs-only --prune",
        "```",
        "",
        "Run the validator locally:",
        "",
        "```bash",
        "python3 scripts/validate-skills.py",
        "```",
        "",
        "A weekly workflow in [`.github/workflows/sync-upstream.yml`](./.github/workflows/sync-upstream.yml) (or manual dispatch) opens a pull request with upstream compare links and a list of any added or modified executable scripts.",
        "",
        "## Contributing",
        "",
        "Want to add a useful MIT or Apache-2.0 skill?",
        "1. Add the upstream repository (`source_type`, `license`, `skills`) to [manifest.json](./manifest.json).",
        "2. Run `python3 scripts/sync-skills.py` and `python3 scripts/validate-skills.py` (must pass with `0` errors and `0` security flags).",
        "3. Open a pull request.",
        "",
        "See [SOURCES.md](./SOURCES.md) for pinned commit SHAs, sync dates, and per-skill license attribution.",
    ]

    (ROOT / "README.md").write_text("\n".join(readme_lines) + "\n", encoding="utf-8")

    # --- Write .claude-plugin/marketplace.json (lean presets first, then categories) ---
    plugins = []
    for pid, pdata in presets.items():
        skill_paths = [
            f"./skills/{sk}"
            for sk in pdata.get("skills", [])
            if (SKILLS_DIR / sk / "SKILL.md").is_file()
        ]
        if not skill_paths:
            continue
        plugins.append(
            {
                "name": f"preset-{pid}",
                "description": f"[Preset] {pdata.get('title', pid)}: {pdata.get('description', '')}",
                "source": "./",
                "skills": skill_paths,
            }
        )

    cat_plugin_count = 0
    for cat_id, cat_title in categories.items():
        skill_paths = sorted(
            f"./skills/{r['name']}"
            for r in by_cat[cat_id]
            if (SKILLS_DIR / r["name"] / "SKILL.md").is_file()
        )
        if not skill_paths:
            continue
        cat_plugin_count += 1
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
            "description": f"{total_skills} MIT/Apache-2.0 open-source Agent Skills with automated static checks, grouped into {len(presets)} lean presets and {cat_plugin_count} categories.",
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
        f"[docs] Generated README.md, SOURCES.md, and .claude-plugin/marketplace.json "
        f"({total_skills} skills, {len(presets)} presets, {cat_plugin_count} category groups)."
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Sync curated skills from manifest.json"
    )
    parser.add_argument(
        "--docs-only",
        action="store_true",
        help="Skip git fetching and only regenerate README.md, SOURCES.md, and marketplace.json",
    )
    parser.add_argument(
        "--prune",
        action="store_true",
        help="Delete directories in skills/ that are no longer listed in manifest.json",
    )
    parser.add_argument(
        "--repo",
        action="append",
        help="Only sync specific upstream repo(s), e.g. --repo obra/superpowers",
    )
    args = parser.parse_args()

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    local_names = {x["dest"] for x in manifest.get("local_skills", [])}

    seen: set[str] = set(local_names)
    for src in manifest.get("sources", []):
        for entry in src["skills"]:
            d = entry["dest"]
            if d in seen:
                raise RuntimeError(
                    f"Duplicate destination skill name in manifest.json: {d}"
                )
            seen.add(d)

    SKILLS_DIR.mkdir(parents=True, exist_ok=True)

    if not args.docs_only:
        filter_repos = set(args.repo) if args.repo else None
        today_utc = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
        for src in manifest.get("sources", []):
            if filter_repos and src["repo"] not in filter_repos:
                continue
            sha, commit_date = sync_source(src, local_names)
            src["commit"] = sha
            src["commit_date"] = commit_date
            src["synced_at"] = today_utc

        MANIFEST_PATH.write_text(
            json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
        )

    if args.prune:
        removed = prune_untracked_skills(seen)
        print(f"[prune] Removed {len(removed)} untracked skill directory(ies).")

    generate_docs(manifest)
    return 0


if __name__ == "__main__":
    sys.exit(main())

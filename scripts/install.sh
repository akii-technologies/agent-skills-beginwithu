#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
MANIFEST="$REPO_ROOT/manifest.json"
SKILLS_ROOT="$REPO_ROOT/skills"

MAX_SAFE_SKILLS=10

TARGET_DIR=""
MODE="symlink"
INSTALL_ALL=false
DRY_RUN=false
FORCE=false
LIST_SKILLS=false
LIST_PRESETS=false
SEARCH_QUERY=""
INFO_SKILL=""
CATEGORIES=()
SKILLS=()
PRESETS=()

usage() {
  cat <<'EOF'
Usage: ./scripts/install.sh [OPTIONS]

Install curated agent skills from this repository into your AI agent's skills directory.
Keep your active skills folder lean (<= 10 skills) to avoid context bloat and trigger collisions.

Target (choose one for install):
  --target antigravity    Install to ~/.gemini/config/skills
  --target claude         Install to ~/.claude/skills
  --target codex          Install to ~/.codex/skills
  --dir <path>            Install to a custom directory

Selection (choose one or more):
  --skill <name>          Install a specific skill by name (repeatable; recommended)
  --preset <id>           Install a lean 4-6 skill starter pack (repeatable; recommended)
  --category <id>         Install all skills in a category (repeatable; requires --force if >10 skills)
  --all                   Install all skills that contain SKILL.md (requires --force; not recommended)

Discovery & Inspection:
  --list-presets          Print available lean starter presets and exit
  --list-categories       Print available categories and exit
  --list-skills           Print installable skill names (optionally filtered by --category)
  --search <query>        Search skills by name, description, category, repo, or tier
  --info <name>           Inspect a skill's source, freshness, bundled scripts, overlaps, and SKILL.md preview

Options:
  --copy                  Copy skill folders instead of symlinking (default: symlink)
  --force                 Allow installing more than 10 skills at once
  --dry-run               Show what would be installed without modifying disk
  -h, --help              Show this help message
EOF
}

require_arg() {
  if [[ -z "${2:-}" || "${2:-}" == --* ]]; then
    echo "Error: option '$1' requires a value." >&2
    exit 1
  fi
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --target)
      require_arg "$1" "${2:-}"
      case "${2:-}" in
        antigravity) TARGET_DIR="$HOME/.gemini/config/skills" ;;
        claude)      TARGET_DIR="$HOME/.claude/skills" ;;
        codex)       TARGET_DIR="$HOME/.codex/skills" ;;
        *)
          echo "Error: unknown target '${2:-}'. Use antigravity, claude, or codex." >&2
          exit 1
          ;;
      esac
      shift 2
      ;;
    --dir)
      require_arg "$1" "${2:-}"
      TARGET_DIR="${2:-}"
      shift 2
      ;;
    --all)
      INSTALL_ALL=true
      shift
      ;;
    --force)
      FORCE=true
      shift
      ;;
    --skill)
      require_arg "$1" "${2:-}"
      SKILLS+=("${2:-}")
      shift 2
      ;;
    --preset)
      require_arg "$1" "${2:-}"
      PRESETS+=("${2:-}")
      shift 2
      ;;
    --category)
      require_arg "$1" "${2:-}"
      CATEGORIES+=("${2:-}")
      shift 2
      ;;
    --list-presets)
      LIST_PRESETS=true
      shift
      ;;
    --list-categories)
      python3 - "$MANIFEST" <<'PY'
import json, sys
m = json.load(open(sys.argv[1]))
counts = {k: 0 for k in m["categories"]}
for loc in m.get("local_skills", []):
    if loc.get("has_skill_md", True):
        counts[loc["category"]] = counts.get(loc["category"], 0) + 1
for src in m.get("sources", []):
    for entry in src["skills"]:
        counts[entry["category"]] = counts.get(entry["category"], 0) + 1
for k, v in m["categories"].items():
    print(f"{k:20s} ({counts.get(k, 0):3d}) - {v}")
PY
      exit 0
      ;;
    --list-skills)
      LIST_SKILLS=true
      shift
      ;;
    --search)
      require_arg "$1" "${2:-}"
      SEARCH_QUERY="${2:-}"
      shift 2
      ;;
    --info)
      require_arg "$1" "${2:-}"
      INFO_SKILL="${2:-}"
      shift 2
      ;;
    --copy)
      MODE="copy"
      shift
      ;;
    --dry-run)
      DRY_RUN=true
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Error: unknown argument '$1'" >&2
      usage >&2
      exit 1
      ;;
  esac
done

if $LIST_PRESETS; then
  python3 - "$MANIFEST" <<'PY'
import json, sys
m = json.load(open(sys.argv[1]))
for pid, pdata in m.get("presets", {}).items():
    skills = pdata.get("skills", [])
    print(f"{pid:16s} ({len(skills)} skills) - {pdata.get('title', '')}")
    print(f"                 {pdata.get('description', '')}")
    print(f"                 skills: {', '.join(skills)}")
PY
  exit 0
fi

if [[ -n "$SEARCH_QUERY" ]]; then
  python3 - "$MANIFEST" "$SKILLS_ROOT" "$SEARCH_QUERY" <<'PY'
import json, re, sys
from pathlib import Path

manifest = json.load(open(sys.argv[1]))
skills_root = Path(sys.argv[2])
q = sys.argv[3].lower()

EXEC_EXTS = {".sh", ".bash", ".py", ".js", ".ts", ".mjs", ".cjs", ".ps1", ".rb", ".pl"}

def count_scripts(sdir: Path) -> int:
    if not sdir.is_dir():
        return 0
    c = 0
    for f in sdir.rglob("*"):
        if not f.is_file():
            continue
        rel = f.relative_to(sdir).parts
        if (rel and rel[0] == "scripts") or f.suffix.lower() in EXEC_EXTS:
            c += 1
    return c

def read_desc(skill_md: Path) -> str:
    if not skill_md.is_file():
        return ""
    txt = skill_md.read_text(encoding="utf-8", errors="replace")
    m = re.match(r"^---\s*\n(.*?)\n---", txt, re.DOTALL)
    if not m:
        return ""
    dm = re.search(r"(?m)^description:\s*(.+)$", m.group(1))
    if not dm:
        return ""
    val = dm.group(1).strip().strip('"').strip("'")
    if val in ("|", ">", "|-", ">-", "|+", ">+"):
        lines = m.group(1).splitlines()
        for i, line in enumerate(lines):
            if line.startswith("description:"):
                block = []
                for nxt in lines[i + 1 :]:
                    if re.match(r"^[ \t]+", nxt):
                        block.append(nxt.strip())
                    else:
                        break
                val = " ".join(block).strip()
                break
    return re.sub(r"\s+", " ", val).strip()

items = []
for loc in manifest.get("local_skills", []):
    if not loc.get("has_skill_md", True):
        continue
    items.append((loc["dest"], loc["category"], "local", "local"))
for src in manifest.get("sources", []):
    repo = src["repo"]
    stype = src.get("source_type", "community")
    for entry in src["skills"]:
        items.append((entry["dest"], entry["category"], stype, repo))

tier_order = {"local": 0, "official": 1, "curated": 2, "community": 3}
matches = []
for name, cat, tier, repo in items:
    sdir = skills_root / name
    desc = read_desc(sdir / "SKILL.md")
    hay = f"{name} {cat} {tier} {repo} {desc}".lower()
    if q in hay:
        sc = count_scripts(sdir)
        matches.append((tier_order.get(tier, 9), name, cat, tier, repo, sc, desc))

matches.sort(key=lambda x: (x[0], x[1]))
if not matches:
    print(f"No skills matched '{sys.argv[3]}'.")
    sys.exit(0)

print(f"Found {len(matches)} matching skill(s) (sorted by tier: local/official -> curated -> community):")
for _, name, cat, tier, repo, sc, desc in matches[:60]:
    script_tag = f"scripts:{sc}" if sc else "prompt-only"
    short = desc[:92] + ("..." if len(desc) > 92 else "")
    print(f"  {name:38s} [{tier:9s}] [{script_tag:11s}] [{cat}]")
    if short:
        print(f"      {short}  ({repo})")
if len(matches) > 60:
    print(f"  ... ({len(matches) - 60} more; narrow your query)")
PY
  exit 0
fi

if [[ -n "$INFO_SKILL" ]]; then
  python3 - "$MANIFEST" "$SKILLS_ROOT" "$INFO_SKILL" <<'PY'
import json, sys
from pathlib import Path

manifest = json.load(open(sys.argv[1]))
skills_root = Path(sys.argv[2])
target = sys.argv[3]

EXEC_EXTS = {".sh", ".bash", ".py", ".js", ".ts", ".mjs", ".cjs", ".ps1", ".rb", ".pl"}

found = None
for loc in manifest.get("local_skills", []):
    if loc["dest"] == target:
        found = {
            "name": target,
            "category": loc["category"],
            "tier": "local",
            "repo": "local (beginwithu/agent-skills)",
            "license": loc.get("license", "MIT"),
            "commit": "-",
            "commit_date": "-",
            "synced_at": "-",
            "direct_install": False,
        }
        break

if found is None:
    for src in manifest.get("sources", []):
        for entry in src["skills"]:
            if entry["dest"] == target:
                found = {
                    "name": target,
                    "category": entry["category"],
                    "tier": src.get("source_type", "community"),
                    "repo": src["repo"],
                    "src": entry["src"],
                    "license": src.get("license", "UNKNOWN"),
                    "commit": src.get("commit", ""),
                    "commit_date": src.get("commit_date", ""),
                    "synced_at": src.get("synced_at", ""),
                    "direct_install": bool(src.get("direct_install", False)),
                }
                break
        if found:
            break

if found is None:
    print(f"ERROR: unknown skill '{target}'. Use --search <query> to find skill names.", file=sys.stderr)
    sys.exit(2)

sdir = skills_root / target
scripts = []
if sdir.is_dir():
    for f in sorted(sdir.rglob("*")):
        if not f.is_file():
            continue
        rel = f.relative_to(sdir)
        if (rel.parts and rel.parts[0] == "scripts") or f.suffix.lower() in EXEC_EXTS:
            scripts.append(rel.as_posix())

overlaps = []
for gname, members in manifest.get("overlap_groups", {}).items():
    if target in members:
        peers = [x for x in members if x != target]
        overlaps.append((gname, peers))

print(f"Skill:          {found['name']}")
print(f"Category:       {found['category']}")
print(f"Source tier:    {found['tier']}")
print(f"Upstream repo:  {found['repo']}")
if found.get("src"):
    print(f"Upstream path:  {found['src']}")
print(f"License:        {found['license']}")
if found["commit"] and found["commit"] != "-":
    date_part = found["commit_date"] or f"synced {found['synced_at']}"
    print(f"Pinned commit:  {found['commit'][:10]} ({date_part})")
if found["direct_install"]:
    print(f"Direct install: npx skills add {found['repo']}  (recommended if you only need this vendor's latest SDK skills)")

if overlaps:
    for gname, peers in overlaps:
        print(f"Overlap group:  {gname} (pick one alongside: {', '.join(peers)})")

if scripts:
    print(f"Scripts:        {len(scripts)} executable file(s) - inspect before enabling:")
    for sc in scripts[:20]:
        print(f"                  - skills/{target}/{sc}")
    if len(scripts) > 20:
        print(f"                  ... (+{len(scripts) - 20} more)")
else:
    print("Scripts:        None (prompt-only SKILL.md)")

skill_md = sdir / "SKILL.md"
if skill_md.is_file():
    lines = skill_md.read_text(encoding="utf-8", errors="replace").splitlines()
    print(f"\n--- skills/{target}/SKILL.md (first 40 of {len(lines)} lines) ---")
    for ln in lines[:40]:
        print(ln)
    if len(lines) > 40:
        print(f"... ({len(lines) - 40} more lines; read skills/{target}/SKILL.md for full text)")
PY
  exit 0
fi

if $LIST_SKILLS; then
  LIST_ARGS=("$MANIFEST")
  if [[ ${#CATEGORIES[@]} -gt 0 ]]; then
    LIST_ARGS+=("${CATEGORIES[@]}")
  fi
  python3 - "${LIST_ARGS[@]}" <<'PY'
import json, sys
manifest = json.load(open(sys.argv[1]))
cats = set(sys.argv[2:])
valid_cats = set(manifest["categories"].keys())
invalid = cats - valid_cats
if invalid:
    print(f"ERROR: invalid categories: {', '.join(sorted(invalid))}", file=sys.stderr)
    sys.exit(2)

rows = []
for loc in manifest.get("local_skills", []):
    if not loc.get("has_skill_md", True):
        continue
    if not cats or loc["category"] in cats:
        rows.append((loc["dest"], loc["category"], "local"))

for src in manifest.get("sources", []):
    tier = src.get("source_type", "community")
    for entry in src["skills"]:
        if not cats or entry["category"] in cats:
            rows.append((entry["dest"], entry["category"], tier))

for name, cat, tier in sorted(set(rows)):
    print(f"{name:40s} [{tier:9s}] [{cat}]")
PY
  exit 0
fi

if [[ -z "$TARGET_DIR" ]]; then
  echo "Error: please specify --target <antigravity|claude|codex> or --dir <path>." >&2
  exit 1
fi

if ! $INSTALL_ALL && [[ ${#CATEGORIES[@]} -eq 0 ]] && [[ ${#SKILLS[@]} -eq 0 ]] && [[ ${#PRESETS[@]} -eq 0 ]]; then
  echo "Error: please specify --skill <name>, --preset <id>, --category <id>, or --all." >&2
  exit 1
fi

PY_ARGS=("$MANIFEST" "$INSTALL_ALL")
if [[ ${#CATEGORIES[@]} -gt 0 ]]; then
  for c in "${CATEGORIES[@]}"; do
    PY_ARGS+=("--category" "$c")
  done
fi
if [[ ${#SKILLS[@]} -gt 0 ]]; then
  for s in "${SKILLS[@]}"; do
    PY_ARGS+=("--skill" "$s")
  done
fi
if [[ ${#PRESETS[@]} -gt 0 ]]; then
  for p in "${PRESETS[@]}"; do
    PY_ARGS+=("--preset" "$p")
  done
fi

SELECTED_SKILLS=$(python3 - "${PY_ARGS[@]}" <<'PY'
import json, sys
manifest = json.load(open(sys.argv[1]))
install_all = sys.argv[2] == "true"

cats = set()
req_skills = set()
req_presets = set()
i = 3
while i < len(sys.argv):
    flag = sys.argv[i]
    val = sys.argv[i + 1]
    if flag == "--category":
        cats.add(val)
    elif flag == "--skill":
        req_skills.add(val)
    elif flag == "--preset":
        req_presets.add(val)
    i += 2

valid_cats = set(manifest["categories"].keys())
invalid_cats = cats - valid_cats
if invalid_cats:
    print(f"ERROR: invalid categories: {', '.join(sorted(invalid_cats))}", file=sys.stderr)
    sys.exit(2)

valid_presets = manifest.get("presets", {})
invalid_presets = req_presets - set(valid_presets.keys())
if invalid_presets:
    print(f"ERROR: unknown preset(s): {', '.join(sorted(invalid_presets))}", file=sys.stderr)
    print("Run './scripts/install.sh --list-presets' to see available presets.", file=sys.stderr)
    sys.exit(2)

available_skills = {}
for loc in manifest.get("local_skills", []):
    if not loc.get("has_skill_md", True):
        continue
    available_skills[loc["dest"]] = loc["category"]

for src in manifest.get("sources", []):
    for entry in src["skills"]:
        available_skills[entry["dest"]] = entry["category"]

invalid_skills = req_skills - set(available_skills.keys())
if invalid_skills:
    print(f"ERROR: unknown skill(s): {', '.join(sorted(invalid_skills))}", file=sys.stderr)
    print("Run './scripts/install.sh --search <query>' or '--list-skills' to find skill names.", file=sys.stderr)
    sys.exit(2)

preset_skills = set()
for pname in req_presets:
    preset_skills.update(valid_presets[pname].get("skills", []))

selected = []
for name, cat in available_skills.items():
    if install_all or cat in cats or name in req_skills or name in preset_skills:
        selected.append(name)

for n in sorted(set(selected)):
    print(n)
PY
)

SELECTED_COUNT=$(printf '%s\n' "$SELECTED_SKILLS" | sed '/^$/d' | wc -l | tr -d ' ')

if (( SELECTED_COUNT > MAX_SAFE_SKILLS )) && ! $FORCE; then
  echo "Error: refusing to install $SELECTED_COUNT skills without --force (safe threshold: $MAX_SAFE_SKILLS)." >&2
  echo "Loading too many skills bloats agent context and causes trigger collisions." >&2
  echo "Use --preset <id> (see --list-presets) or pick individual skills with --skill <name>." >&2
  echo "If you intentionally want a bulk install, re-run with --force." >&2
  exit 2
fi

# Check for overlapping skills and bundled executable scripts
python3 - "$MANIFEST" "$SKILLS_ROOT" "$TARGET_DIR" "$SELECTED_SKILLS" <<'PY'
import json, sys
from pathlib import Path

manifest = json.load(open(sys.argv[1]))
skills_root = Path(sys.argv[2])
target_dir = Path(sys.argv[3])
selected = [x for x in sys.argv[4].splitlines() if x.strip()]
selected_set = set(selected)

existing = set()
if target_dir.is_dir():
    for p in target_dir.iterdir():
        if p.is_dir() or p.is_symlink():
            existing.add(p.name)

combined = selected_set | existing
for gname, members in manifest.get("overlap_groups", {}).items():
    active = [m for m in members if m in combined]
    in_sel = [m for m in members if m in selected_set]
    if len(active) > 1 and in_sel:
        print(
            f"[warn] Overlap group '{gname}': {', '.join(active)} cover similar workflows; consider keeping only one active.",
            file=sys.stderr,
        )

EXEC_EXTS = {".sh", ".bash", ".py", ".js", ".ts", ".mjs", ".cjs", ".ps1", ".rb", ".pl"}
scripted = []
for sk in selected:
    sdir = skills_root / sk
    if not sdir.is_dir():
        continue
    cnt = 0
    for f in sdir.rglob("*"):
        if not f.is_file():
            continue
        rel = f.relative_to(sdir).parts
        if (rel and rel[0] == "scripts") or f.suffix.lower() in EXEC_EXTS:
            cnt += 1
    if cnt:
        scripted.append(f"{sk} ({cnt})")

if scripted:
    preview = ", ".join(scripted[:10])
    extra = f" (+{len(scripted) - 10} more)" if len(scripted) > 10 else ""
    print(
        f"[note] Skills with executable scripts: {preview}{extra}. Review with './scripts/install.sh --info <name>' before relying on them.",
        file=sys.stderr,
    )
PY

if ! $DRY_RUN; then
  mkdir -p "$TARGET_DIR"
fi

COUNT=0
while IFS= read -r skill; do
  [[ -z "$skill" ]] && continue
  src_path="$SKILLS_ROOT/$skill"
  dst_path="$TARGET_DIR/$skill"

  if [[ ! -f "$src_path/SKILL.md" ]]; then
    echo "[skip] $skill (missing SKILL.md)" >&2
    continue
  fi

  if $DRY_RUN; then
    echo "[dry-run] $MODE $src_path -> $dst_path"
  else
    if [[ -L "$dst_path" ]]; then
      rm -f "$dst_path"
    elif [[ -e "$dst_path" ]]; then
      rm -rf "$dst_path"
    fi

    if [[ "$MODE" == "symlink" ]]; then
      ln -s "$src_path" "$dst_path"
    else
      cp -R "$src_path" "$dst_path"
    fi
  fi
  COUNT=$((COUNT + 1))
done <<< "$SELECTED_SKILLS"

if $DRY_RUN; then
  echo "Dry-run complete: $COUNT skills would be installed into $TARGET_DIR ($MODE)."
else
  echo "Installed $COUNT skills into $TARGET_DIR ($MODE)."
fi

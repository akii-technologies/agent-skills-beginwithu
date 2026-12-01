#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
MANIFEST="$REPO_ROOT/manifest.json"
SKILLS_ROOT="$REPO_ROOT/skills"

TARGET_DIR=""
MODE="symlink"
INSTALL_ALL=false
DRY_RUN=false
LIST_SKILLS=false
CATEGORIES=()
SKILLS=()

usage() {
  cat <<'EOF'
Usage: ./scripts/install.sh [OPTIONS]

Install curated agent skills from this repository into your AI agent's skills directory.
Tip: keep your active skills folder lean by installing only the specific skills you need.

Target (choose one):
  --target antigravity    Install to ~/.gemini/config/skills
  --target claude         Install to ~/.claude/skills
  --target codex          Install to ~/.codex/skills
  --dir <path>            Install to a custom directory

Selection (choose one or more):
  --skill <name>          Install a specific skill by name (repeatable; recommended)
  --category <id>         Install all skills in a category (repeatable).
                          Categories: senior-swe, programming, databases-data,
                                      ai-ml-agents, data-science, linux-devops,
                                      server-maintenance, cloud-sre, video,
                                      image-design, security-meta,
                                      product-marketing
  --all                   Install all skills that contain SKILL.md (not recommended
                          for daily use due to context/trigger overhead)

Discovery:
  --list-categories       Print available categories and exit
  --list-skills           Print installable skill names (optionally filtered by --category)

Options:
  --copy                  Copy skill folders instead of symlinking (default: symlink)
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
    --skill)
      require_arg "$1" "${2:-}"
      SKILLS+=("${2:-}")
      shift 2
      ;;
    --category)
      require_arg "$1" "${2:-}"
      CATEGORIES+=("${2:-}")
      shift 2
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
        rows.append((loc["dest"], loc["category"]))

for src in manifest.get("sources", []):
    for entry in src["skills"]:
        if not cats or entry["category"] in cats:
            rows.append((entry["dest"], entry["category"]))

for name, cat in sorted(set(rows)):
    print(f"{name:40s} [{cat}]")
PY
  exit 0
fi

if [[ -z "$TARGET_DIR" ]]; then
  echo "Error: please specify --target <antigravity|claude|codex> or --dir <path>." >&2
  exit 1
fi

if ! $INSTALL_ALL && [[ ${#CATEGORIES[@]} -eq 0 ]] && [[ ${#SKILLS[@]} -eq 0 ]]; then
  echo "Error: please specify --skill <name>, --category <id>, or --all." >&2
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

SELECTED_SKILLS=$(python3 - "${PY_ARGS[@]}" <<'PY'
import json, sys
manifest = json.load(open(sys.argv[1]))
install_all = sys.argv[2] == "true"

cats = set()
req_skills = set()
i = 3
while i < len(sys.argv):
    flag = sys.argv[i]
    val = sys.argv[i + 1]
    if flag == "--category":
        cats.add(val)
    elif flag == "--skill":
        req_skills.add(val)
    i += 2

valid_cats = set(manifest["categories"].keys())
invalid_cats = cats - valid_cats
if invalid_cats:
    print(f"ERROR: invalid categories: {', '.join(sorted(invalid_cats))}", file=sys.stderr)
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
    print("Run './scripts/install.sh --list-skills' to see available skill names.", file=sys.stderr)
    sys.exit(2)

selected = []
for name, cat in available_skills.items():
    if install_all or cat in cats or name in req_skills:
        selected.append(name)

for n in sorted(set(selected)):
    print(n)
PY
)

if $INSTALL_ALL; then
  echo "Note: --all installs every skill in the repo. For daily use, prefer picking specific skills with --skill <name> to keep agent context lean."
fi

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

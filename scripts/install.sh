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
CATEGORIES=()

usage() {
  cat <<'EOF'
Usage: ./scripts/install.sh [OPTIONS]

Install curated agent skills from this repository into your AI agent's skills directory.

Target (choose one):
  --target antigravity    Install to ~/.gemini/config/skills
  --target claude         Install to ~/.claude/skills
  --target codex          Install to ~/.codex/skills
  --dir <path>            Install to a custom directory

Selection (choose one or more):
  --all                   Install all skills that contain SKILL.md
  --category <id>         Install skills in category (repeatable).
                          Categories: senior-swe, programming, databases-data,
                                      ai-ml-agents, data-science, linux-devops,
                                      server-maintenance, cloud-sre, video,
                                      image-design, security-meta,
                                      product-marketing
  --list-categories       Print available categories and exit

Options:
  --copy                  Copy skill folders instead of symlinking (default: symlink)
  --dry-run               Show what would be installed without modifying disk
  -h, --help              Show this help message
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --target)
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
      TARGET_DIR="${2:-}"
      shift 2
      ;;
    --all)
      INSTALL_ALL=true
      shift
      ;;
    --category)
      CATEGORIES+=("${2:-}")
      shift 2
      ;;
    --list-categories)
      python3 - "$MANIFEST" <<'PY'
import json, sys
m = json.load(open(sys.argv[1]))
for k, v in m["categories"].items():
    print(f"{k:16s} - {v}")
PY
      exit 0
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

if [[ -z "$TARGET_DIR" ]]; then
  echo "Error: please specify --target <antigravity|claude|codex> or --dir <path>." >&2
  exit 1
fi

if ! $INSTALL_ALL && [[ ${#CATEGORIES[@]} -eq 0 ]]; then
  echo "Error: please specify --all or at least one --category <id>." >&2
  exit 1
fi

SELECTED_SKILLS=$(python3 - "$MANIFEST" "$INSTALL_ALL" "${CATEGORIES[@]}" <<'PY'
import json, sys
manifest = json.load(open(sys.argv[1]))
install_all = sys.argv[2] == "true"
cats = set(sys.argv[3:])
valid_cats = set(manifest["categories"].keys())
invalid = cats - valid_cats
if invalid:
    print(f"ERROR: invalid categories: {', '.join(sorted(invalid))}", file=sys.stderr)
    sys.exit(2)

names = []
for loc in manifest.get("local_skills", []):
    if not loc.get("has_skill_md", True):
        continue
    if install_all or loc["category"] in cats:
        names.append(loc["dest"])

for src in manifest.get("sources", []):
    for entry in src["skills"]:
        if install_all or entry["category"] in cats:
            names.append(entry["dest"])

for n in sorted(set(names)):
    print(n)
PY
)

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

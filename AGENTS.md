# Repository Writing Rules

Always apply the `humanizer` skill (`skills/humanizer/SKILL.md` or `~/.gemini/config/skills/humanizer/SKILL.md`) before finalizing any human-facing prose written for this repository.

This covers:
- `README.md` and prose templates in `scripts/sync-skills.py`
- Documentation, release notes, and PR descriptions
- Replies, comments, and posts drafted for this repo

Follow the skill's full process: mark tells, draft the rewrite, check for surviving tells, and write the final text. Keep code blocks, inline code, commands, paths, YAML frontmatter, and link targets unchanged. Leave vendored third-party files under `skills/` untouched unless asked.

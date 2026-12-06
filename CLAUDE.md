# Claude Code / CLI Agent Bootstrap (Zero-Symlink Cross-Platform Entry)

Follow `AGENTS.md` strictly across Windows and Linux environments:
1. Load **ONLY** `.agents/skills/godot-framework-router/SKILL.md` at session start. Do NOT preload all files in `subskills/`, `references/`, or `templates/`.
2. Check `project-profile.yaml` (`architecture.primary_architecture`) before scaffolding gameplay modules under `Src/`; use `subskills/00-project-bootstrap.md` and `scripts/init_project.py` for Day-0 initialization.
3. Read specific `subskills/*.md`, `references/*.md`, and `templates/*.tpl` strictly on demand according to the routing table in `SKILL.md`.
4. Run `python3 .agents/skills/godot-framework-router/scripts/verify_guardrails.py` after any `Src/`, registry, or `assets/` modification.

# AI Coding Agent Entry Contract (Single-Router Protocol)

> **CRITICAL CONTEXT RULE**: To prevent context window pollution, DO NOT scan or preload all Markdown or template files under `.agents/skills/` at conversation startup.

## Mandatory Startup Sequence
1. At the start of ANY task, load **ONLY** `.agents/skills/godot-framework-router/SKILL.md`.
2. Follow the **3-Step Progressive Disclosure Protocol** inside `SKILL.md` to selectively read ONLY the specific `subskills/*.md`, `references/*.md`, and `templates/*.tpl` files relevant to the current task.
3. Read `project-profile.yaml` before initializing the project or creating gameplay modules under `Src/`. If `primary_architecture` is set to `UNSET`, pause and ask the user to specify their primary architecture (e.g., `ECS`, `Hybrid-DOD`, `MVP`, `MVVM`, `DDD`, `StateChart`), then follow `subskills/00-project-bootstrap.md` (`scripts/init_project.py`).
4. Before concluding any code (`Src/`), registry, or scene (`assets/`) task, execute:
   ```bash
   python3 .agents/skills/godot-framework-router/scripts/verify_guardrails.py
   ```
   and resolve every violation reported.

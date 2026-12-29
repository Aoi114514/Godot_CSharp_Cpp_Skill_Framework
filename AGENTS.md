# AI Coding Agent Entry Contract (Single-Router Protocol)

> **CRITICAL CONTEXT RULE**: To prevent context window pollution, DO NOT scan or preload all Markdown or template files under `.agents/skills/` at conversation startup.

## Mandatory Startup Sequence
1. At the start of ANY task, load **ONLY** `.agents/skills/godot-framework-router/SKILL.md`.
2. Route by task and observable outcome. Read-only requests never initialize or rewrite the project. Read `project-profile.yaml` before bootstrap or gameplay work; `UNSET` is not a global stop. Respect the active design index, current worktree and user scope.
3. Before delegating parallel work to subagents, read `subskills/08-workflows.md` and enforce the four hard collaboration constraints: (1) contract-first shared primitives on the lead (forbid subagents from creating ad-hoc IDs, pools, RNGs, JSON/serialization helpers, or event buses), (2) strictly disjoint `write_scopes`, (3) single-lead integration over `GameBootstrap.cs`, project/build files, `systems.json`, and the three registries, and (4) single-stage closed-loop verification before advancing.
4. Before concluding code, registry, or scene changes, run:
   ```bash
   python3 .agents/skills/godot-framework-router/scripts/verify_guardrails.py
   ```
   Resolve new violations; report pre-existing failures without unrelated rewrites. Run the applicable tests and scene/visual checks in the router. Never imply playability from a green static check.

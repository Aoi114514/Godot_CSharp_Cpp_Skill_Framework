# Non-Code Asset & Prefab Manifest (`assets/<type>/<purpose>/`)

> **AI Agent Rule**: Log every external asset pack (itch.io / Kenney / PolyHaven), AI-generated post-processed texture set, LLM-authored `.svg`, Blender `.glb` export, data table resource, and core `.tscn` prefab group here (`subskills/04-godot-prefab-scene.md` & `subskills/05-asset-blender-svg.md`). `verify_guardrails.py` checks that all active (non-example) paths exist on disk.

List each real file in backticks, relative to the repository root, without the Example marker. Reverse lookup covers `.tscn`, `.glb`, `.svg`, configuration and texture files under `assets/` except the generated `assets/scenes/boot/app_bootstrap.tscn` and metadata. The boot scene is still checked for broken external references.

## 1. External / AI / SVG / Blender / Config Asset Ledger

| Asset Path (`res://assets/...`) | Source Channel | Author / Origin URL | License | Post-Processing / Import Notes |
| :--- | :--- | :--- | :--- | :--- |
| *(Example)* `assets/svg/hud_icons/icon_shield.svg` | `LLM-SVG` | Internal (Generated) | Proprietary | `viewBox="0 0 64 64"`, pure `#FFFFFF` paths for `Modulate` tinting. |
| *(Example)* `assets/models/characters/hero_base.glb` | `Blender` | Internal (`hero_base.blend`) | Proprietary | Scale `1.0` applied, `-Z` forward, `+Y` up, ORM packed textures. |
| *(Example)* `assets/textures/ui_atlases/kenney_input_prompts.png` | `External-Free` | Kenney (`https://kenney.nl`) | `CC0 1.0` | Renamed `snake_case`, Lossless import, mipmaps disabled. |
| *(Example)* `assets/configs/gameplay_tables/weapons_table.json` | `Config-Table` | Internal (Schema) | Proprietary | Immutable weapon balance table loaded by `Data` layer repository. |

---

## 2. Modular `.tscn` Prefab Registry

| Prefab Path (`res://assets/scenes/...`) | Bound Script (`Src/CSharp/...`) | Child Sub-Prefabs Composed | Pooled? |
| :--- | :--- | :--- | :---: |
| *(Example)* `assets/scenes/boot/app_bootstrap.tscn` | `GameBootstrap.cs` (`Bootstrap`) | *(Entry Scene)* | No |
| *(Example)* `assets/scenes/prefabs_ui/health_bar_widget.tscn` | `HealthBarWidgetView.cs` | *(Atomic)* | No |
| *(Example)* `assets/scenes/prefabs_actors/projectile_spark.tscn` | `ProjectileSparkView.cs` | *(Atomic)* | Yes |

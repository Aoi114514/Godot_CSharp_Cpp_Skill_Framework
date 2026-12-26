# Subskill 05: Non-Code Asset Storage (`Type/Purpose`) & Multi-Source Production Pipeline

## 1. Non-Code Asset Directory Rule (`assets/<type>/<purpose>/`)
All non-code resources MUST be organized strictly by **`assets/<asset_type>/<usage_purpose>/`** using **all-lowercase `snake_case`** folder and file names (enforced by `verify_guardrails.py` to prevent Linux / `.pck` case-sensitivity crashes):

```text
assets/
├── scenes/          # boot/, prefabs_actors/, prefabs_ui/, prefabs_env/, prefabs_vfx/, levels_assembled/
├── configs/         # gameplay_tables/, balance_profiles/ (immutable JSON/Luban/binary/.tres tables)
├── animations/      # characters/, props/
├── materials/       # shared_pbr/, shared_ui/ (reusable ShaderMaterial / StandardMaterial3D .tres)
├── fonts/           # ui_typography/ (.ttf / .otf / .woff2)
├── models/          # characters/, weapons_props/, environment_kits/ (.glb from Blender)
├── textures/        # ui_atlases/, pbr_materials/, vfx_masks/ (.png / .webp / .ktx2 / .hdr)
├── svg/             # hud_icons/, reticles_frames/ (LLM-authored clean .svg)
├── shaders/         # canvas_ui/, spatial_world/ (.gdshader)
├── audio/           # bgm/, sfx_combat/, sfx_ui/ (.ogg / .wav)
└── native/          # win_x64/, linux_x64/, macos_universal/ (.dll / .so / .dylib)
```
> Preserve versioned `*.import` / `*.uid` metadata. Do not normalize generated sidecars or platform binary names. Vendored packs under `assets/third_party/` or `assets/external/` may retain upstream names; still record attribution and verify references. Never independently rename files with live scene references.

---

## 2. Complex 3D Models: Mandatory External Blender Pipeline
- **No CSG / Primitive Stacking in Production**: Never approximate complex characters, weapons, vehicles, or hero props inside Godot by stacking `MeshInstance3D` primitives or `CSGShape3D` nodes (blocked by `[ASSET-02]` & `[PREFAB-01]` in `verify_guardrails.py`).
- **Blender Authoring & `.glb` Export Checklist**:
  1. Model, UV-unwrap, and rig externally in **Blender**.
  2. Apply transforms (`Ctrl + A -> All Transforms`, Scale `1,1,1`), set logical pivot, orient `-Z` forward and `+Y` up.
  3. Export binary **glTF 2.0 (`.glb`)** into `assets/models/<purpose>/`, then wrap inside an inherited/composed `.tscn` prefab under `assets/scenes/prefabs_*/`.

---

## 3. Texture, Icon & UI Asset Sourcing Pipelines

### Channel A: Curated Free External Assets (itch.io, Kenney, OpenGameArt, PolyHaven)
- Allowed for rapid prototyping and production polish.
- Log source URL, author, and license (`CC0`, `CC-BY 4.0`, etc.) in `references/asset-manifest.md` and rename files to lowercase `snake_case`.

### Channel B: AI Image Generation + Mandatory Post-Processing
- Raw AI image outputs MUST NEVER be dropped directly into `assets/textures/` unprocessed.
- **Required Post-Processing**:
  1. Clean background removal & alpha edge decontamination.
  2. Power-of-two / atlas sizing (or strict `1x1` pixel-grid snapping & palette quantization for pixel art with `Nearest` filter).
  3. Proper Godot `.import` compression (`Lossless` / `VRAM Uncompressed` without mipmaps for crisp UI; `VRAM Compressed` with mipmaps for 3D PBR).

### Channel C: LLM-Authored Vector Graphics (`.svg`)
- Directly writing clean `<svg>` files via text/code models is **encouraged** for crisp scalable UI icons, reticles, emblems, and geometric HUD frames (`assets/svg/<purpose>/`).
- **Godot ThorVG `<svg>` Rules** (enforced by `[ASSET-03]` in `verify_guardrails.py`):
  1. Include explicit `xmlns="http://www.w3.org/2000/svg"` and fixed `viewBox="0 0 64 64"`.
  2. Self-contained shapes only (`<path>`, `<rect>`, `<circle>`, `<polygon>`, `<linearGradient>`); **NO** `<text>`, external `<style>` CSS, unsupported `<filter>` blurs, or `<script>`.
  3. Author single-color icons in **pure white (`#FFFFFF`)** so Godot `Modulate` / `SelfModulate` can dynamically tint states from one asset!

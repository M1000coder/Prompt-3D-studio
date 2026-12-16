# Tools map — free/open 3D ecosystem around the studio

Researched 2026-12-16 from project pages and licence summaries. **Verify on the official repo the day you use a tool: code licence ≠ model-weight licence ≠ dataset licence, and some community licences restrict region or revenue.** Nothing here is bundled or downloaded by Prompt 3D Studio.

## Built-in (this repo)

- Procedural sentence→scene engine, Python standard library only, MIT. Instant, offline, deterministic, editable JSON + GLB/glTF (lights/camera/animation) / OBJ / STL / PLY / USD / Blender script (exact meshes + keyframes).

## Optional AI generation (bring your own GPU)

| Tool | Input → output | Licence notes |
|---|---|---|
| TRELLIS (Microsoft) | text/image → mesh/Gaussians | MIT repo; verify checkpoint/dependencies |
| TripoSR | single image → mesh | MIT; about 6 GB VRAM reported |
| InstantMesh | single image → mesh | Apache-2.0 code; dependent weights have separate terms |
| Shap-E / Point-E (OpenAI) | text/image → mesh/point cloud | MIT; older, lower fidelity baseline |
| Hunyuan3D | image → textured mesh | Tencent community licence — **excludes EU/UK/South Korea; do not use from France** |
| Stable Fast 3D | image → UV mesh | Stability community licence — revenue threshold |

Free web tiers of commercial generators often restrict output use: Meshy free output is CC BY 4.0 (credit Meshy), Tripo/Rodin free tiers are effectively non-commercial prototypes — read the terms before publishing or selling a model.

## CC0 finishing kit (free, commercial, no attribution)

- **Poly Haven** — textures, HDRIs, models (assets CC0; its Blender add-on is paid, the site downloads are free).
- **ambientCG** — PBR materials and HDRIs, CC0. Base colour sRGB; roughness/normal/AO Non-Color; OpenGL normal maps.
- **Material Maker** (MIT) — procedural PBR authoring. **QuadriFlow** (in Blender) / **Instant Meshes** (BSD-3) / **xatlas** (MIT) — retopology and UV cleanup for imported AI meshes.

## Create, refine, render (free)

- **Blender** (GPL) — modelling, sculpting, geometry nodes, Cycles/EEVEE. The studio's Blender script and GLB route target it first.
- **Godot** (MIT), **Unity/Unreal** (their own terms) — import GLB/OBJ for games.
- **three.js / Babylon.js** (MIT/Apache-2.0) — web viewers; load the exported GLB.
- **MeshLab / Meshmixer alternatives, PrusaSlicer / Cura** — mesh cleanup and STL slicing for 3D printing.
- **Khronos glTF** — the open runtime format this studio exports (spec: registry.khronos.org/glTF).

## Agent connection pattern

Any AI writes one rich sentence → local API returns scene JSON → agent verifies objects/bounds → exports GLB or Blender script → human refines. Structured JSON in, standard formats out: that is what makes the studio connectable to almost any app.

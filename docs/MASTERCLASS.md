# Masterclass notes — how v2 was built (research summary)

Research method: indexed web results (titles, descriptions, chapters, snippets) across
text-to-3D models, Blender `bpy`/Geometry Nodes skills, glTF/PBR specs, agent/MCP
patterns, CC0 texture libraries, animation, retopology/UV, Three.js and Gaussian
splatting. **No video was watched in full**; TikTok is poorly indexed. Licences and
free plans change fast — re-verify on the official site the day you use a tool.

## The free, realistic pipeline (no big GPU)

`sentence → scene JSON (metres, Y-up) → procedural geometry → PBR materials →
three-point lighting → preview/QC → GLB + Blender script → refine in your DCC`

Neural text-to-3D is optional chaining, not the core: the best permissive models
(TRELLIS/TRELLIS.2 MIT, TripoSR MIT, InstantMesh Apache-2.0) still want roughly
6–24 GB of NVIDIA VRAM locally. Hunyuan3D's community licence excludes the EU/UK/
South Korea — do not use it from France. Meshy free output is CC BY 4.0 (credit
required); Tripo/Rodin free tiers are effectively non-commercial prototypes.
**Code licence ≠ weight licence ≠ dataset licence.**

## Geometry lessons applied

- Named, overlapping primitives interpenetrating slightly at joins beat fragile booleans.
- Hard surface = bevel (angle-limited) + flat shading; organic/round = smooth normals.
- Procedural recipes: lathe profiles, extruded gears/stars/prisms, helix tubes,
  heightfield terrain, arches, icospheres, rounded boxes, S-curve tubes.
- Real triangle counts, bounds in metres, deterministic output (same sentence → same scene).

## Materials (PBR metallic-roughness)

Base colour, metallic, roughness, emissive (+ `KHR_materials_emissive_strength`),
clearcoat (`KHR_materials_clearcoat`), sheen (`KHR_materials_sheen`), IOR, alpha.
For textured work: CC0 libraries Poly Haven and ambientCG; base colour in sRGB,
roughness/normal/AO in Non-Color, OpenGL normal maps for Blender/glTF.
An environment/HDRI matters: bare metal without an environment renders black.

## Lighting

Three-point rig everywhere (preview, glTF `KHR_lights_punctual`, Blender, USD):
warm/cool key, weaker fill, saturated rim for separation — the thumbnail trick.
Presets: studio, sunset, night, forest, neon, snow. Judge separation by value
(desaturated test), not colour alone. Blender lights are physical (watts; shadow
softness = emitter size); AgX desaturates highlights, PBR Neutral keeps product colour.

## Animation

Object motion = TRS keyframes (glTF animation channels, Blender keyframes):
spin, bounce, float, wave/dance, pulse — looped, phase-offset per object.
Faces need shape keys/visemes and rigs (Rigify built-in; Mixamo is a manual,
humanoid-only step) — out of scope for the procedural core, documented honestly.

## Agents

Verifiable loop: validated spec → headless script → one machine line
(`AGENT_OK`/`AGENT_FAIL`) → visual QC render → correction. Few tools, helpers by
module, skills loaded on demand. Never execute a third-party `bpy` script unaudited:
it runs with your machine's permissions.

## Pre-delivery checklist

Scale in metres · origin sensible · transforms explicit · normals correct ·
triangle budget known · UVs present · materials named · animations named ·
lights/camera exported · preview re-read before calling it done.

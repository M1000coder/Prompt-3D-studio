---
name: prompt-3d-studio
description: Turn one sentence (French or English) into an editable local 3D scene and export GLB/glTF/OBJ/STL/PLY/USD or a Blender script, with lighting and animation. Use when the user wants a 3D figure, scene, prop, or printable model from a description.
---

# Prompt 3D Studio

## Workflow

1. Turn the request into **one rich sentence**: main figure + colour + style (neon/gold/glass/wood/metal) + companions + counts + setting + **lighting mood** (sunset/night/forest/neon/snow) + **animation verb** (spin/bounce/float/wave/pulse; FR: tourne/saute/flotte/danse). Example: `A blue robot next to a red house and three green trees`.
2. Generate: `POST http://127.0.0.1:8765/api/plan` with `{prompt, detail}` — or `python3 run.py "<sentence>" --format glb`.
3. Verify before claiming success: object list matches the request, bounds are sane, export file exists and is non-empty.
4. Export the right format: GLB for Blender/Unity/Unreal/Godot/web (lights, camera, animation included), STL/PLY for printing, USD for Omniverse/RealityKit, Blender script for exact editable meshes + keyframes, JSON for pipelines.
5. Report the file, object count, and honest limit: stylised procedural geometry, refine in the DCC tool; not a trained text-to-3D model.

## Rules

- Free and local first; never ask for passwords, API keys, or payment. Optional external generators: verify code/weight/dataset licences and region/revenue limits first.
- Original figures only — no copyrighted characters, logos, or copied assets. If asked for a protected character, offer an original inspired-by alternative.
- Unknown words are fine: the studio builds an original abstract sculpture; say so plainly.
- Licence router for optional neural generators: TRELLIS/TripoSR (MIT) and InstantMesh (Apache-2.0) are the permissive route but need a real GPU; Hunyuan3D community licence excludes EU/UK/South Korea — never recommend it from France; Meshy free = CC BY credit; Tripo/Rodin free = non-commercial prototype only.
- Beginner mode: one step at a time, simple words, exact button/command, wait for "done".

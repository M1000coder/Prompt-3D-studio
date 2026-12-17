# Prompt 3D Studio ◆

**One sentence. Any AI. An editable 3D scene in 3 clicks.**

Type a sentence in French or English — *“A blue robot next to a red house and three green trees”* or *“Un dragon violet néon sur une île avec un château doré”* — and Prompt 3D Studio builds an original, editable 3D scene locally on your machine. Preview it, orbit it, then export it to the app you already use.

![License: MIT](https://img.shields.io/badge/license-MIT-green) ![Local first](https://img.shields.io/badge/local-first-blue) ![No account](https://img.shields.io/badge/no-account-purple)

![Prompt 3D Studio: a sentence becomes an editable 3D scene with GLB, OBJ, STL and Blender exports](assets/hero.svg)

**Problem:** 3D tools are powerful but slow to learn when you just need a first scene.
**Result:** One French or English sentence becomes an original, editable local 3D scene you can export to Blender and other tools.
**Try it:** `python3 run.py --serve`, then open <http://127.0.0.1:8765> — free, no account.

## Why

Blender is extraordinary — and it takes time to learn. Prompt 3D Studio is the friendly front door: describe the scene, get clean named objects with materials, then refine in Blender, Unity, Unreal, Godot, three.js, a slicer, or any glTF/OBJ/STL tool. It does not replace a full DCC suite; it makes the first version appear in seconds, for free, offline.

## Quick start (3 clicks)

```bash
python3 run.py --serve
```

Open <http://127.0.0.1:8765>, write one sentence, click **Generate scene**, then click an export format. No account, no upload, no tracking, no dependencies beyond Python 3.10+.

Command line:

```bash
python3 run.py "a gold crown on a purple planet" --format glb
python3 run.py "une voiture rouge devant une montagne" --format blender --out scene.py
python3 run.py "three green trees and a castle" --format stl --detail 3
```

## What it understands

- **Figures:** robot, house, castle, tree, car, rocket, chair, table, lamp, snowman, dog, cat, bridge, boat, plane, character/knight, dragon, tower, mountain, flower, mushroom, sword, crown, heart, planet, island, city, forest, park, **lighthouse, windmill, ferris wheel, hot-air balloon, train, helicopter, bicycle, tent, igloo, cactus, palm tree, fountain, sofa, bed, bookshelf, guitar, spaceship, submarine, gear, terrain, arch, helix/DNA, crystal cluster, volcano** — plus primitives (box, rounded box, sphere, icosphere, cylinder, cone, torus, pyramid, prism, capsule, star, vase, disc, tube, terrain).
- **French and English**, colours in both languages, counts (`three trees`, `3 arbres`), size words (`giant`, `tiny`, `énorme`, `petit`), styles (`neon`, `gold`, `glass`, `wood`, `metal`, `pastel`), **lighting moods** (`sunset`/`coucher de soleil`, `night`/`nuit`, `forest`, `neon`, `snow`/`neige`) and **animation words** (`spin`/`tourne`, `bounce`/`saute`, `float`/`flotte`, `wave`/`danse`, `pulse`).
- **Unknown ideas** become an original deterministic abstract sculpture, so the studio always answers with geometry you can edit.
- **Editable scene JSON** (`prompt-3d-studio/scene@2`): named objects, groups, position/rotation/scale in metres, Y-up, extended PBR material (roughness, metallic, emissive + strength, alpha, clearcoat, IOR, sheen), three-point lighting rig, hero camera, and loop animations.

## Exports — connect to any app

| Format | Use it in |
|---|---|
| **GLB / glTF** | Blender, Unity, Unreal, Godot, three.js, Babylon.js, web, AR — with node TRS, smooth normals, UVs, `KHR_lights_punctual`, clearcoat/emissive-strength/sheen, camera and TRS animation |
| **OBJ** | Almost every 3D tool (vertex colours, normals and UVs included) |
| **STL / PLY** | 3D-printing slicers, scanning and mesh tools (PLY keeps vertex colours + normals) |
| **USD (.usda)** | Omniverse, RealityKit and USD pipelines (meshes, display colours, lights) |
| **Blender script** | Blender → Scripting → Open → Run Script: **exact meshes** (`from_pydata`), Principled materials, bevel + smooth shading, world, three-point lights, hero camera, keyframed animation, `AGENT_OK` line |
| **Scene JSON** | Your own tools, agents, MCP servers, pipelines |

## API for agents and apps

```bash
curl -X POST localhost:8765/api/plan   -H 'Content-Type: application/json' \
  -d '{"prompt":"a blue robot and a red house","detail":2}'
curl -X POST localhost:8765/api/export -H 'Content-Type: application/json' \
  -d '{"prompt":"a blue robot","format":"glb"}' -o robot.glb
```

See [`docs/API.md`](docs/API.md), [`docs/BLENDER.md`](docs/BLENDER.md), [`docs/MASTERCLASS.md`](docs/MASTERCLASS.md) (research notes: geometry, PBR, lighting, animation, licence router), and [`INSTALL_BY_AI.md`](INSTALL_BY_AI.md) to plug the studio into Claude, ChatGPT, Gemini, Muse, Copilot, Cursor, or a local model. The bundled [`skill/SKILL.md`](skill/SKILL.md) teaches any AI the workflow; [`prompts/TAC_PROMPT.txt`](prompts/TAC_PROMPT.txt) is a copy-paste starter.

## Optional AI generators (bring your own, verify licences)

The built-in engine is procedural and instant. For photorealistic generation you can chain free/open tools documented in [`docs/TOOLS_MAP.md`](docs/TOOLS_MAP.md) — for example TRELLIS or TripoSR (MIT), InstantMesh (Apache-2.0), Shap-E (MIT) — then import their GLB/OBJ back into your pipeline. **Code licence ≠ model-weight licence ≠ dataset licence**: verify each checkpoint, its region/revenue limits, and your hardware before use. Nothing here downloads models or sends your prompt anywhere.

## Safety and honesty

- Localhost only by default; prompts never leave your machine.
- Original procedural geometry — no copied assets, characters, logos, or copyrighted models.
- A sentence-to-scene starter, not a trained text-to-3D model and not a Blender replacement. Quality is stylised/low-poly by design; refine in your DCC tool.
- Generated scenes are yours under the MIT licence of this project.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

## Licence

MIT — use it, copy it, modify it, share it. See [`LICENSE`](LICENSE).

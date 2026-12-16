# API

Local server: `python3 run.py --serve` → `http://127.0.0.1:8765` (localhost only).

| Endpoint | Body | Returns |
|---|---|---|
| `GET /api/health` | — | `{ok, service, version, local}` |
| `GET /api/examples` | — | example prompts |
| `POST /api/plan` | `{prompt, detail 0-3}` | editable scene JSON (`prompt-3d-studio/scene@1`) |
| `POST /api/export` | `{prompt, detail, format}` | file download: `glb`, `gltf`, `obj`, `stl`, `blender`, `json` |

Scene JSON objects: `name`, `group`, `kind`, `position`/`rotation_deg`/`scale` (metres, Y-up), `color` (linear-ish RGB 0-1), `material` (`roughness`, `metallic`, `emissive`, `alpha`), `params`. Edit the JSON and re-export through your own pipeline, or feed it to an agent/MCP server as structured scene state.

CLI equivalents: `python3 run.py "<sentence>" --format glb|gltf|obj|stl|blender|json --detail 0..3 --out file`.

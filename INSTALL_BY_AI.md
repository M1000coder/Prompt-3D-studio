# Install by AI — connect Prompt 3D Studio to any assistant

The studio is a local tool plus an instruction sheet. Any AI can drive it through the HTTP API or the CLI; no API key is required for the built-in engine.

## Universal (30 seconds)

Paste [`prompts/TAC_PROMPT.txt`](prompts/TAC_PROMPT.txt) into your AI, then ask for a scene. The AI writes the sentence, calls the local API/CLI if it has tool access, or gives you the exact command to run.

## Claude / Muse / skills-capable agents

Install [`skill/SKILL.md`](skill/SKILL.md) as a skill, or paste it into project instructions. The skill teaches: clarify only if needed → one rich sentence → `POST /api/plan` → verify object list/bounds → export GLB or Blender script → report file and limits.

## ChatGPT / Gemini / DeepSeek / Grok / Mistral / Qwen / Perplexity

Create a project/Gem/custom instructions with `skill/SKILL.md` + this file. Without local tool access, the assistant outputs the sentence and the `python3 run.py "..." --format glb` command; you run it and get the file. Never paste passwords, stream keys, or API keys into the chat.

## Copilot / Cursor / Windsurf / Continue / Aider / Codex / Claude Code

Add `skill/SKILL.md` to the repo instructions (for example `.github/muse-instructions.md` or `.cursor/rules/`). The agent can then call `run.py`, read `docs/API.md`, and generate assets inside your project.

## Local models (Ollama, LM Studio, llama.cpp…)

Use the TAC prompt as the system prompt. The model only needs to produce one good scene sentence; geometry, materials, and exports are deterministic local code — ideal for small models.

## Blender

Export **Blender script**, then in Blender: **Scripting → Open → Run Script (Alt+P)**. You get a `Prompt 3D Studio` collection with named editable objects and Principled BSDF materials. See [`docs/BLENDER.md`](docs/BLENDER.md).

## Menus, quotas, memory — honest limits

Instruction files do not train the model, add permanent memory, or remove a free plan's quotas. Menu names change; if an upload button is missing, paste the TAC prompt instead — it carries the whole workflow.

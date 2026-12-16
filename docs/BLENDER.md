# Blender bridge

Two ways in, both free:

1. **GLB/glTF** — export GLB, then Blender → File → Import → glTF 2.0. Named meshes and PBR materials arrive ready to refine, rig, light, and render.
2. **Blender script** — export the script, then Blender → Scripting workspace → Open → Run Script (Alt+P). It creates a new `Prompt 3D Studio` collection (safe to re-run), one editable object per scene part, Principled BSDF materials, converting the studio's Y-up coordinates to Blender's Z-up.

The script uses only `bpy` data/primitive operators from Blender's Python API — no add-on, no network, no external assets. Star/vase/lathe parts arrive as editable starting blocks in the script route; use GLB when you need their exact generated geometry.

Refinement ideas once inside Blender: bevel/subdivision modifiers, sculpting, UV unwrapping, texture painting, geometry nodes scattering, HDRI lighting, and Cycles/EEVEE rendering.

import json, struct, sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from prompt3d.parser import plan_scene
from prompt3d.exporters import EXPORTERS

class ParserTests(unittest.TestCase):
    def test_english_scene(self):
        s = plan_scene("A blue robot next to a red house and three green trees")
        groups = [o["group"] for o in s["objects"]]
        self.assertIn("robot", groups); self.assertIn("house", groups)
        self.assertEqual(groups.count("tree") > 3, True)  # 3 trees, several parts each
        self.assertGreater(s["bounds"]["size"][0], 4)
    def test_french_scene(self):
        s = plan_scene("Un dragon violet néon sur une île avec un château doré")
        groups = {o["group"] for o in s["objects"]}
        self.assertTrue({"dragon", "island", "castle"} <= groups)
        self.assertTrue(any(any(o["material"]["emissive"]) for o in s["objects"]))
    def test_unknown_becomes_sculpture(self):
        s = plan_scene("a quantum banana cathedral of dreams")
        self.assertGreaterEqual(s["object_count"], 6)
    def test_deterministic(self):
        self.assertEqual(plan_scene("a red car"), plan_scene("a red car"))

class ExportTests(unittest.TestCase):
    def setUp(self): self.scene = plan_scene("a blue robot and a gold crown")
    def test_obj_stl(self):
        self.assertIn(b"\nv ", b"\n" + EXPORTERS["obj"](self.scene))
        self.assertTrue(EXPORTERS["stl"](self.scene).startswith(b"solid"))
    def test_gltf(self):
        g = json.loads(EXPORTERS["gltf"](self.scene))
        self.assertEqual(g["asset"]["version"], "2.0")
        self.assertEqual(len(g["nodes"]), self.scene["object_count"] + 4)  # + 3 lights + camera
        self.assertTrue(g["buffers"][0]["uri"].startswith("data:"))
    def test_glb(self):
        data = EXPORTERS["glb"](self.scene)
        magic, version, length = struct.unpack("<III", data[:12])
        self.assertEqual((magic, version, length), (0x46546C67, 2, len(data)))
    def test_blender_script(self):
        script = EXPORTERS["blender"](self.scene).decode()
        self.assertIn("import bpy", script); self.assertIn("Prompt 3D Studio", script)
    def test_json_roundtrip(self):
        self.assertEqual(json.loads(EXPORTERS["json"](self.scene))["object_count"], self.scene["object_count"])

if __name__ == "__main__":
    unittest.main()

class V2Tests(unittest.TestCase):
    def test_new_figures_and_moods(self):
        s = plan_scene("Un phare rouge qui tourne au coucher de soleil")
        self.assertIn("lighthouse", {o["group"] for o in s["objects"]})
        self.assertEqual(s["environment"]["preset"], "sunset")
        self.assertEqual(s["animations"][0]["type"], "spin")
        self.assertEqual(s["schema"], "prompt-3d-studio/scene@2")
        self.assertGreater(s["triangle_estimate"], 100)
    def test_gltf_lights_animation_camera(self):
        s = plan_scene("a neon spaceship floating at night")
        g = json.loads(EXPORTERS["gltf"](s))
        self.assertIn("KHR_lights_punctual", g["extensionsUsed"])
        self.assertEqual(len(g["extensions"]["KHR_lights_punctual"]["lights"]), 3)
        self.assertTrue(g["animations"] and g["animations"][0]["channels"])
        self.assertTrue(g["cameras"])
        self.assertIn("rotation", g["nodes"][0])
        attrs = g["meshes"][0]["primitives"][0]["attributes"]
        self.assertTrue({"POSITION", "NORMAL", "TEXCOORD_0"} <= set(attrs))
    def test_ply_usda(self):
        s = plan_scene("un engrenage doré et une hélice")
        self.assertTrue(EXPORTERS["ply"](s).startswith(b"ply"))
        self.assertTrue(EXPORTERS["usda"](s).startswith(b"#usda 1.0"))
    def test_blender_exact_and_keyframes(self):
        s = plan_scene("un robot bleu qui danse la nuit")
        script = EXPORTERS["blender"](s).decode()
        compile(script, "blender_script", "exec")
        for needle in ("from_pydata", "keyframe_insert", "AGENT_OK", "Hero Camera", "BEVEL"):
            self.assertIn(needle, script)
    def test_obj_normals_uvs(self):
        obj = EXPORTERS["obj"](plan_scene("a red car")).decode()
        self.assertIn("\nvn ", obj); self.assertIn("\nvt ", obj)

class AuditFixTests(unittest.TestCase):
    def test_orientation_positive_volume(self):
        from prompt3d.geometry import local_mesh, _signed_volume
        for kind in ["box","sphere","cylinder","cone","torus","capsule","gear","star"]:
            v,f = local_mesh({"kind":kind},2)
            self.assertGreater(_signed_volume(v,f),0.05,kind)
    def test_count_with_adjective(self):
        s = plan_scene("three green trees")
        self.assertEqual(sum(1 for o in s["objects"] if o["name"]=="trunk"),3)
    def test_on_relation_and_negation_and_local_style(self):
        s = plan_scene("a gold crown on a purple planet")
        crown_y = min(o["position"][1] for o in s["objects"] if o["group"]=="crown")
        planet_y = min(o["position"][1] for o in s["objects"] if o["group"]=="planet")
        self.assertGreater(crown_y, planet_y)
        s = plan_scene("a robot with no trees")
        self.assertNotIn("tree", {o["group"] for o in s["objects"]})
        s = plan_scene("a glass vase and a pink flower")
        alphas = {o["group"]:o["material"]["alpha"] for o in s["objects"] if o["group"] in ("vase","flower")}
        self.assertLess(alphas["vase"],1); self.assertEqual(alphas["flower"],1)

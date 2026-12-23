# Copyright (c) STUDIO MeowToon. All rights reserved.
# Licensed under the MIT License. See LICENSE in the project root for license information.

"""
The tests of the operations for the comic (docs/comic_ops.md). Run with the Python that has bpy:
python -I ops/tests/test_comic_ops.py. The base is taken from the folder of WEBIO_OPS, or from opinio beside this project.
"""

import json
import math
import os
import shutil
import sys
import unittest

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BASE = os.environ.get("WEBIO_OPS") or os.path.join(os.path.dirname(os.path.dirname(ROOT)), "opinio", "blender")
WORK = os.path.join(bpy.app.tempdir, "comic_ops_tests")
FONT = os.environ.get("COMIC_FONT") or "/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc"


def put_in():
    files = {}
    for folder, names in ((BASE, ("webio_ops.py", "common_ops.py", "common_ops.json")), (ROOT, ("clip_ops.py", "clip_ops.json", "comic_ops.py", "comic_ops.json"))):
        for name in names:
            with open(os.path.join(folder, name), encoding="utf-8") as file:
                files[name] = file.read()
    space = {"__name__": "loader"}
    exec(compile(files["webio_ops.py"], "webio_ops.py", "exec"), space)
    return space["put_in"](files)


def picture(name, color, size=(8, 8)):
    """A picture of one colour in the folder of the test."""
    path = os.path.join(WORK, name)
    image = bpy.data.images.new(name, size[0], size[1], alpha=True)
    image.pixels.foreach_set(np.tile(np.array(color, np.float32) / 255, size[0] * size[1]))
    image.filepath_raw, image.file_format = path, "PNG"
    image.save()
    bpy.data.images.remove(image)
    return path


def pixels(path):
    """The pixels of a picture from the top, 0 to 255."""
    image = bpy.data.images.load(path)
    wide, high = image.size
    flat = np.empty(wide * high * 4, np.float32)
    image.pixels.foreach_get(flat)
    bpy.data.images.remove(image)
    return np.round(flat.reshape(high, wide, 4)[::-1] * 255).astype(int)


def model(name="Toy", turned=False):
    """A small character: 3 bones and a ball for a head, saved as a model."""
    bpy.ops.wm.read_homefile(use_empty=True)
    picture("toy_skin.png", (255, 0, 0, 255))
    rig = bpy.data.objects.new(name, bpy.data.armatures.new(name))
    bpy.context.scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    last = None
    for bone, low, high in (("Hips", 0.0, 0.5), ("Head", 0.5, 0.9), ("Head_end", 0.9, 1.0)):
        new = rig.data.edit_bones.new(bone)
        new.head, new.tail, new.parent = (0, 0, low), (0, 0, high), last
        last = new
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=0.2, location=(0, 0, 0.7))
    ball = bpy.context.object
    ball.name = "toy_Head"
    ball.data.polygons.foreach_set("use_smooth", [True] * len(ball.data.polygons))
    skin = bpy.data.materials.new("toy_skin")
    skin.use_nodes = True
    node = skin.node_tree.nodes.new("ShaderNodeTexImage")
    node.image = bpy.data.images.load(os.path.join(WORK, "toy_skin.png"))
    shader = next(x for x in skin.node_tree.nodes if x.type == "BSDF_PRINCIPLED")
    skin.node_tree.links.new(node.outputs["Color"], shader.inputs["Base Color"])
    ball.data.materials.append(skin)
    ball.vertex_groups.new(name="Head").add(range(len(ball.data.vertices)), 1.0, "REPLACE")
    bpy.ops.mesh.primitive_cube_add(size=0.05, location=(0.25, 0, 0.7))
    hair = bpy.context.object
    hair.name = "toy_Whisker"
    hair.vertex_groups.new(name="Head").add(range(8), 1.0, "REPLACE")
    for part in (ball, hair):
        part.modifiers.new("Rig", "ARMATURE").object = rig
        part.parent = rig
    if turned:
        rig.pose.bones["Head"].rotation_mode = "XYZ"
        rig.pose.bones["Head"].rotation_euler = (0.5, 0, 0)
    path = os.path.join(WORK, "toy.fbx")
    bpy.ops.export_scene.fbx(filepath=path, add_leaf_bones=False, bake_anim=False, path_mode="STRIP", mesh_smooth_type="FACE")
    return path


def pose_file(turns):
    path = os.path.join(WORK, "toy.xml")
    with open(path, "w", encoding="utf-8") as file:
        file.write("<?xml version='1.0' encoding='UTF-8'?>\n<PoseSet>\n")
        for bone, (h, p, b) in turns.items():
            file.write('<Pose name="%s" mvX="0" mvY="0" mvZ="0" rotB="%s" rotH="%s" rotP="%s" scX="1" scY="1" scZ="1"/>\n' % (bone, b, h, p))
        file.write("</PoseSet>\n")
    return path


class ComicCase(unittest.TestCase):
    CAMERA = {"spot": [0, -3, 0.7], "turn": [math.pi / 2, 0, 0], "lens": 50}

    def setUp(self):
        shutil.rmtree(WORK, ignore_errors=True)
        os.makedirs(WORK)
        os.environ["WEBIO_FOLDER"] = WORK
        self.toy = model()
        sys.modules.pop("webio_ops", None)  # each test has parts of its own
        self.ops = put_in()
        self.step = 0

    def run_op(self, name, /, **given):
        self.step += 1
        # In the real Blender there is no window at hand after a file was opened by code, so no test may lean on it.
        with bpy.context.temp_override(window=None):
            return self.ops.run(name, given, ask="20261223-000000-cccc", step=self.step)

    def fault_of(self, name, /, **given):
        with self.assertRaises(self.ops.OpFault) as caught:
            self.run_op(name, **given)
        return json.loads(str(caught.exception))

    def at(self, name):
        return os.path.join(WORK, name)

    def start(self, size=(192, 120)):
        self.run_op("comic.start", size=list(size), camera=self.CAMERA)
        bpy.context.scene.render.engine = "CYCLES"  # the drawing of the real engine is too slow with no graphics card
        bpy.context.scene.cycles.samples = 1

    def call(self, **more):
        return self.run_op("comic.call", name="Toy", model=self.toy, pictures=[WORK], **more)

    def join(self, name, layers, size=(60, 40), **more):
        out = self.at(name)
        self.run_op("comic.join", path=out, size=list(size), layers=layers, **more)
        return pixels(out)


class CharacterTests(ComicCase):
    def test_start_gives_the_fixed_look(self):
        self.start()
        scene = bpy.context.scene
        self.assertTrue(scene.render.film_transparent)
        self.assertEqual((scene.view_settings.view_transform, scene.view_settings.exposure), ("Standard", 1.0))
        self.assertAlmostEqual(scene.camera.data.lens, 50)
        lines = bpy.context.view_layer.freestyle_settings
        self.assertAlmostEqual(lines.crease_angle, 2.3462472, 5)
        self.assertEqual(lines.linesets[0].linestyle.thickness, 2.0)

    def test_a_called_character_has_the_flat_look(self):
        self.start()
        self.call()
        skin = bpy.data.objects["toy_Head"].material_slots[0].material
        shader = next(x for x in skin.node_tree.nodes if x.type == "BSDF_PRINCIPLED")
        self.assertAlmostEqual(shader.inputs["Roughness"].default_value, 0.776, 5)
        self.assertEqual((shader.inputs["Metallic"].default_value, shader.inputs["Specular IOR Level"].default_value, shader.inputs["Alpha"].default_value), (0, 0, 1))

    def test_a_called_character_is_round(self):
        """A model has few points, and the comics are drawn with one more level of them, after the bones have moved it."""
        self.start()
        self.call()
        last = bpy.data.objects["toy_Head"].modifiers[-1]
        self.assertEqual((last.type, last.levels, last.render_levels), ("SUBSURF", 1, 1))
        self.assertEqual([x.type for x in bpy.data.objects["toy_Whisker"].modifiers], ["ARMATURE"], "a part with flat faces stays as it is")

    def test_a_called_character_stands_as_it_was_built(self):
        """A model may have the pose of an old panel in it. A new panel starts from the bare shape."""
        bpy.ops.wm.read_homefile(use_empty=True)
        self.toy = model(turned=True)
        self.start()
        self.call()
        for bone in bpy.data.objects["Toy"].pose.bones:
            self.assertLess(max(abs(bone.matrix_basis[i][j] - (i == j)) for i in range(4) for j in range(4)), 1e-5, bone.name)

    def test_no_lines_marks_the_faces(self):
        self.start()
        self.call(no_lines=["toy_Head"])
        marks = bpy.data.objects["toy_Head"].data.attributes["freestyle_face"]
        self.assertTrue(all(x.value for x in marks.data))
        self.assertEqual(self.fault_of("comic.call", name="Second", model=self.toy, pictures=[WORK], no_lines=["toy_Hat"])["fault"], "B003")

    def test_a_pose_turns_the_bone_about_the_axes_of_the_file(self):
        """Heading 90 about the way up: what looked to the front looks to the left side of the character."""
        self.start()
        self.call()
        self.run_op("comic.pose", name="Toy", path=pose_file({"Toy": (0, 0, 0), "Hips": (0, 0, 0), "Head": (90, 0, 0)}))
        rig = bpy.data.objects["Toy"]
        bone = rig.pose.bones["Head"]
        turn = (rig.matrix_world @ bone.matrix @ bone.bone.matrix_local.inverted() @ rig.matrix_world.inverted()).to_3x3().normalized()
        self.assertLess((turn @ Vector((0, -1, 0)) - Vector((1, 0, 0))).length, 1e-4)

    def test_heading_then_pitch_then_bank(self):
        self.start()
        self.call()
        self.run_op("comic.pose", name="Toy", turns={"Head": [30, 20, 10]})
        rig = bpy.data.objects["Toy"]
        bone = rig.pose.bones["Head"]
        turn = (rig.matrix_world @ bone.matrix @ bone.bone.matrix_local.inverted() @ rig.matrix_world.inverted()).to_3x3().normalized()
        up = Matrix.Rotation(math.radians(90), 3, "X")
        want = up @ Matrix.Rotation(math.radians(30), 3, "Y") @ Matrix.Rotation(math.radians(20), 3, "X") @ Matrix.Rotation(math.radians(10), 3, "Z") @ up.inverted()
        self.assertLess(max(abs(turn[i][j] - want[i][j]) for i in range(3) for j in range(3)), 1e-4)

    def test_a_bone_that_is_not_there_is_told(self):
        self.start()
        self.call()
        self.assertEqual(self.fault_of("comic.pose", name="Toy", turns={"Wing": [1, 2, 3]})["fault"], "B003")

    def test_place_by_the_head(self):
        self.start((1920, 1200))
        self.call()
        for want in ({"at": [600, 500], "tall": 300, "face": 0, "nod": 0, "tilt": 0}, {"at": [1500, 900], "tall": 150, "face": 40, "nod": -10, "tilt": 15}):
            self.run_op("comic.place", name="Toy", head=want)
            import comic_ops
            seen = comic_ops.head_of("Toy")
            self.assertLess(math.dist(seen["at"], want["at"]), 0.1)
            for key in ("tall", "face", "nod", "tilt"):
                self.assertAlmostEqual(seen[key], want[key], 1, key)

    def test_the_face_looks_into_the_camera_at_0(self):
        import comic_ops
        self.start((1920, 1200))
        self.call()
        self.run_op("comic.place", name="Toy", head={"at": [960, 600], "tall": 300})
        rig = bpy.data.objects["Toy"]
        front = rig.matrix_world.to_3x3().normalized() @ comic_ops._start_of(rig).inverted() @ Vector((0, -1, 0))
        self.assertLess((front - Vector((0, -1, 0))).length, 1e-3)

    def test_draw_gives_the_character_with_lines_on_a_clear_ground(self):
        self.start()
        self.call()
        self.run_op("comic.place", name="Toy", head={"at": [96, 90], "tall": 60})
        self.run_op("comic.draw", path=self.at("drawn.png"))
        got = pixels(self.at("drawn.png"))
        self.assertEqual(got[2, 2, 3], 0)
        solid = got[got[:, :, 3] == 255]
        self.assertTrue(((solid[:, 0] > 150) & (solid[:, 1] < 60)).any(), "no red skin")
        self.assertTrue((solid[:, :3].max(1) < 40).any(), "no black line")

    def test_an_empty_drawing_is_a_fault(self):
        self.start()
        self.assertEqual(self.fault_of("comic.draw", path=self.at("none.png"))["fault"], "B012")


class LayerTests(ComicCase):
    def test_fill_and_picture(self):
        red = picture("red.png", (255, 0, 0, 255), (10, 10))
        got = self.join("a.png", [{"fill": [255, 255, 255]}, {"picture": red, "at": [5, 7]}])
        self.assertEqual(got.shape, (40, 60, 4))
        self.assertEqual(list(got[7, 5]), [255, 0, 0, 255])
        self.assertEqual(list(got[6, 5]), [255, 255, 255, 255])
        self.assertEqual(list(got[16, 14]), [255, 0, 0, 255])
        self.assertEqual(list(got[17, 14]), [255, 255, 255, 255])

    def test_a_picture_may_go_over_the_side(self):
        red = picture("red.png", (255, 0, 0, 255), (10, 10))
        got = self.join("a.png", [{"fill": [255, 255, 255]}, {"picture": red, "at": [-5, 35]}])
        self.assertEqual(list(got[39, 4, :3]), [255, 0, 0])
        self.assertEqual(list(got[39, 5, :3]), [255, 255, 255])

    def test_strength_and_overlay(self):
        dark = picture("dark.png", (64, 64, 64, 255), (60, 40))
        half = self.join("a.png", [{"fill": [200, 100, 200]}, {"picture": dark, "strength": 0.5}])
        self.assertTrue((abs(half[0, 0, :3] - [132, 82, 132]) <= 1).all(), half[0, 0])
        over = self.join("b.png", [{"fill": [200, 100, 200]}, {"picture": dark, "mode": "overlay"}])
        self.assertTrue((abs(over[0, 0, :3] - [173, 50, 173]) <= 1).all(), over[0, 0])

    def test_color_power(self):
        blue = picture("blue.png", (100, 150, 250, 255), (60, 40))
        got = self.join("a.png", [{"picture": blue, "color_power": -100}])
        self.assertTrue((abs(got[0, 0, :3] - 175) <= 1).all(), got[0, 0])

    def test_edge(self):
        red = picture("red.png", (255, 0, 0, 255), (10, 10))
        got = self.join("a.png", [{"fill": [255, 255, 255]}, {"picture": red, "at": [20, 20], "edge": 3, "edge_color": [51, 51, 51]}])
        self.assertEqual(list(got[25, 25, :3]), [255, 0, 0])
        self.assertEqual(list(got[25, 17, :3]), [51, 51, 51])
        self.assertEqual(list(got[25, 16, :3]), [255, 255, 255])

    def test_text_starts_at_its_place(self):
        got = self.join("a.png", [{"fill": [255, 255, 255]}, {"text": "好き\n嫌い？", "font": FONT, "letter": 40, "line": 60, "at": [30, 20], "color": [255, 0, 93]}], size=(300, 200))
        ys, xs = np.nonzero((got[:, :, 1] < 128))
        self.assertLessEqual(abs(xs.min() - 30), 1)
        self.assertLessEqual(abs(ys.min() - 20), 1)
        self.assertGreater(ys.max(), 80)
        self.assertEqual(list(got[ys[len(ys) // 2], xs[len(xs) // 2], ::2]), [255, 93])

    def test_text_faults(self):
        text = {"text": "好き嫌い", "font": FONT, "letter": 40, "at": [200, 20]}
        side = self.fault_of("comic.join", path=self.at("a.png"), size=[300, 200], layers=[{"fill": [255, 255, 255]}, text])
        self.assertEqual((side["fault"], side["want"]), ("B012", "all of it in the picture"))
        self.assertEqual(self.fault_of("comic.join", path=self.at("b.png"), size=[300, 200], layers=[dict(text, font="C:/none.otf")])["fault"], "B004")
        self.assertFalse(os.path.exists(self.at("a.png")))

    def test_a_letter_that_the_font_has_not_is_told(self):
        got = self.fault_of("comic.join", path=self.at("a.png"), size=[300, 200], layers=[{"text": "好\ue123", "font": FONT, "letter": 40, "at": [20, 20]}])
        self.assertEqual((got["fault"], got["thing"]), ("B012", "\ue123"))

    def test_a_letter_may_come_from_the_next_font(self):
        """The main font of the comics has no shape for the three points, so they come from the second."""
        first = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
        words = {"text": "A好", "letter": 60, "at": [20, 20]}
        self.assertEqual(self.fault_of("comic.join", path=self.at("a.png"), size=[300, 200], layers=[dict(words, font=first)])["thing"], "好")
        got = self.join("b.png", [{"fill": [255, 255, 255]}, dict(words, font=[first, FONT])], size=(300, 200))
        dark = got[:, :, 0] < 128
        self.assertTrue(dark[:, 20:50].any() and dark[:, 75:120].any())
        self.assertEqual(self.fault_of("comic.join", path=self.at("c.png"), size=[300, 200], layers=[dict(words, font=[])])["fault"], "B002")

    def test_inside(self):
        ball = {"name": "balloon", "picture": picture("ball.png", (255, 255, 255, 255), (30, 30)), "at": [10, 5]}
        dot = {"picture": picture("dot.png", (0, 0, 0, 255), (6, 6)), "inside": "balloon"}
        self.join("a.png", [{"fill": [0, 0, 255]}, ball, dict(dot, at=[15, 10])])
        out = self.fault_of("comic.join", path=self.at("b.png"), size=[60, 40], layers=[{"fill": [0, 0, 255]}, ball, dict(dot, at=[37, 10])])
        self.assertEqual((out["fault"], out["want"]), ("B012", "all of it in balloon"))
        none = self.fault_of("comic.join", path=self.at("c.png"), size=[60, 40], layers=[dict(dot, at=[1, 1])])
        self.assertEqual((none["fault"], none["thing"]), ("B003", "balloon"))

    def test_small(self):
        got = self.join("a.png", [{"fill": [10, 20, 30]}], small=[30, 20])
        self.assertEqual(got.shape, (20, 30, 4))
        self.assertEqual(self.fault_of("comic.join", path=self.at("b.png"), size=[60, 40], small=[25, 20], layers=[{"fill": [1, 2, 3]}])["fault"], "B002")

    def test_a_key_that_is_not_known_is_told(self):
        for layer in ({"fill": [1, 2, 3], "edgee": 3}, {"at": [1, 2]}, {"fill": [1, 2]}, {"fill": [1, 2, 3], "picture": "x"}, {"fill": [1, 2, 3], "mode": "multiply"}):
            self.assertEqual(self.fault_of("comic.join", path=self.at("a.png"), size=[60, 40], layers=[layer])["fault"], "B002", layer)


class PanelTests(ComicCase):
    def setUp(self):
        super().setUp()
        import comic_ops
        real = comic_ops.comic_start

        def quick(**given):
            real(**given)
            bpy.context.scene.render.engine = "CYCLES"  # the drawing of the real engine is too slow with no graphics card
            bpy.context.scene.cycles.samples = 1

        comic_ops.comic_start = quick

    def panel(self, **more):
        toy = {"name": "Toy", "model": self.toy, "pictures": [WORK], "head": {"at": [60, 95], "tall": 60}}
        ball = {"name": "balloon", "picture": picture("ball.png", (255, 255, 255, 255), (60, 50)), "at": [120, 10], "clear_of_faces": True, "edge": 2, "edge_color": [51, 51, 51]}
        words = {"text": "OK", "font": FONT, "letter": 24, "at": [135, 22], "inside": "balloon"}
        return dict({"size": [192, 120], "camera": self.CAMERA, "characters": [toy], "layers": [{"fill": [0, 200, 255]}, {"drawing": True}, ball, words]}, **more)

    def test_a_whole_panel_from_one_file(self):
        got = self.run_op("comic.panel", panel=self.panel(small=[96, 60]), out=self.at("out"))
        self.assertEqual(pixels(got["path"]).shape, (60, 96, 4))
        self.assertEqual(sorted(os.listdir(self.at("out"))), ["drawing.png", "panel.json", "panel.png", "panel_small.png"])
        whole = pixels(self.at("out/panel.png"))
        self.assertEqual(list(whole[2, 2, :3]), [0, 200, 255])
        self.assertTrue(((whole[:, :100, 0] > 150) & (whole[:, :100, 1] < 60)).any(), "no character")

    def test_a_balloon_over_a_face_is_a_fault(self):
        bad = self.panel()
        bad["layers"][2]["at"] = [20, 20]
        bad["layers"][3]["at"] = [30, 35]
        got = self.fault_of("comic.panel", panel=bad, out=self.at("out"))
        self.assertEqual((got["fault"], got["thing"]), ("B012", "balloon"))
        self.assertIn("Toy", got["saw"])

    def test_a_folder_that_is_there_is_not_used(self):
        os.makedirs(self.at("out"))
        self.assertEqual(self.fault_of("comic.panel", panel=self.panel(), out=self.at("out"))["fault"], "B009")

    def test_keys_of_the_panel_are_looked_at_first(self):
        self.assertEqual(self.fault_of("comic.panel", panel=self.panel(layer=[]), out=self.at("out"))["fault"], "B002")
        bad = self.panel()
        bad["characters"][0]["poze"] = "x"
        self.assertEqual(self.fault_of("comic.panel", panel=bad, out=self.at("out"))["thing"], "poze")


if __name__ == "__main__":
    sys.argv = sys.argv[:1]
    unittest.main(verbosity=1)

# Copyright (c) STUDIO MeowToon. All rights reserved.
# Licensed under the MIT License. See LICENSE in the project root for license information.

"""The operations that make a panel of a comic from numbers (docs/comic_ops.md). What they take is in comic_ops.json."""

import json
import math
import os
import xml.etree.ElementTree as ElementTree

import blf
import bpy
import common_ops
import imbuf
import numpy as np
import webio_ops as ops
from mathutils import Matrix, Vector

# The look of the comics of 2026-12 (section 4).
WORLD_GREY, WORLD_STRENGTH = 0.38005632, 1.3
ROUGHNESS = 0.776
ROUND_LEVEL = 1
LINE_THICKNESS, LINE_POWER = 1.5, 2.0
STROKE_FROM, STROKE_TO = 0.5, 1.75
CREASE_ANGLE = 2.3462472
SENSOR = (50.0, 24.0)
SIZE = (1920, 1200)

NO_LETTER = "\U0010fffd"  # no font has a shape for it
HEAD, HEAD_END = "Head", "Head_end"
START = "comic_start"  # the turn of the rig just after its model was read
UP = Matrix.Rotation(math.radians(-90), 3, "X")  # from the world of Blender (Z up) to the world of a pose file (Y up)

SHARED = {"name": str, "edge": float, "edge_color": 3, "strength": float, "mode": str, "inside": str, "clear_of_faces": bool}
KINDS = {
    "fill": {"fill": 3},
    "picture": {"picture": str, "at": 2, "size": 2, "color_power": float},
    "drawing": {"drawing": bool},
    "text": {"text": str, "at": 2, "font": (str, list), "letter": float, "line": float, "gap": float, "turn": float, "color": 3, "grow": dict},
}
NEEDED = {"fill": (), "picture": (), "drawing": (), "text": ("at", "font", "letter")}
PANEL = {"size": 2, "camera": dict, "characters": list, "layers": list, "small": 2}
CHARACTER = {"name": str, "model": str, "pictures": list, "no_lines": list, "pose": str, "turns": dict, "spot": 3, "turn": 3, "head": dict}
CAMERA = {"spot": 3, "turn": 3, "lens": float}
HEAD_KEYS = {"at": 2, "tall": float, "face": float, "nod": float, "tilt": float}


# ------------------------------------------------------------------------------- the input


def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _look_at(given, rules, needed, where):
    """B002 when a key is not known, not given, or of the wrong kind. A number as a rule is a list of that many numbers."""
    if not isinstance(given, dict):
        raise ops.Fault("B002", thing=where, saw=repr(given)[:200], want="a map")
    for key, value in given.items():
        if key not in rules:
            raise ops.Fault("B002", thing=key, saw="not known in " + where, want=", ".join(rules))
        rule = rules[key]
        if isinstance(rule, int):
            good, want = isinstance(value, list) and len(value) == rule and all(_is_number(x) for x in value), "%d numbers" % rule
        elif rule is float:
            good, want = _is_number(value), "a number"
        else:
            good, want = isinstance(value, rule), " or ".join(x.__name__ for x in (rule if isinstance(rule, tuple) else (rule,)))
        if not good:
            raise ops.Fault("B002", thing=key, saw=json.dumps(value, ensure_ascii=False)[:200] + " in " + where, want=want)
    for key in needed:
        if key not in given:
            raise ops.Fault("B002", thing=key, saw="not given in " + where, want=", ".join(needed))


def _look_at_layers(layers):
    for number, layer in enumerate(layers):
        where = "layer %d" % number
        kinds = [x for x in KINDS if isinstance(layer, dict) and x in layer]
        if len(kinds) != 1:
            raise ops.Fault("B002", thing=where, saw=", ".join(kinds) or "no kind", want="one of " + ", ".join(KINDS))
        _look_at(layer, {**SHARED, **KINDS[kinds[0]]}, NEEDED[kinds[0]], where)
        if layer.get("mode", "normal") not in ("normal", "overlay"):
            raise ops.Fault("B002", thing="mode", saw=layer["mode"] + " in " + where, want="normal, overlay")


# --------------------------------------------------------------------------- the characters


def _rig(name):
    rig = ops.thing_of(name, "ARMATURE")
    if START not in rig:
        raise ops.Fault("B011", thing=name, saw="not read by comic.call", want="comic.call")
    return rig


def _start_of(rig):
    flat = list(rig[START])
    return Matrix([flat[0:3], flat[3:6], flat[6:9]])


def _bone(rig, name):
    bone = rig.pose.bones.get(name)
    if bone is None:
        raise ops.Fault("B003", thing=name, saw="no such bone in " + rig.name, want=", ".join(x.name for x in rig.pose.bones)[:600])
    return bone


def _turn_bone(rig, bone, heading, pitch, bank):
    """Section 5: the turns of a pose file become the turn of the bone in its own axes."""
    turn = Matrix.Rotation(math.radians(heading), 3, "Y") @ Matrix.Rotation(math.radians(pitch), 3, "X") @ Matrix.Rotation(math.radians(bank), 3, "Z")
    axes = UP @ _start_of(rig)
    rest = bone.bone.matrix_local.to_3x3().normalized()
    bone.rotation_mode = "QUATERNION"
    bone.rotation_quaternion = (rest.inverted() @ axes.inverted() @ turn @ axes @ rest).to_quaternion()


def _camera():
    """The turn of the camera, its spot, its pixels for one unit at a distance of 1, and the size."""
    scene = bpy.context.scene
    if scene.camera is None:
        raise ops.Fault("B011", thing="camera", saw="the scene has no camera", want="comic.start")
    bpy.context.view_layer.update()
    wide, high = scene.render.resolution_x, scene.render.resolution_y
    world = scene.camera.matrix_world
    return world.to_3x3().normalized(), world.translation.copy(), scene.camera.data.lens / SENSOR[0] * max(wide, high), (wide, high)


def _head_height(rig):
    bones = rig.data.bones
    for name in (HEAD, HEAD_END):
        _bone(rig, name)
    return (bones[HEAD_END].head_local - bones[HEAD].head_local).length * rig.matrix_world.to_scale().x


def _pixel(point):
    turn, spot, power, (wide, high) = _camera()
    seen = turn.inverted() @ (point - spot)
    return [wide / 2 + seen.x / -seen.z * power, high / 2 - seen.y / -seen.z * power], -seen.z


def head_of(name):
    """Where the head of a character is in the picture, in the words of section 6, and the circle of its face."""
    rig = _rig(name)
    turn, _, power, _ = _camera()
    low, high = (rig.matrix_world @ _bone(rig, x).head for x in (HEAD, HEAD_END))
    at, depth = _pixel(low)
    tall = power * _head_height(rig) / depth
    whole = rig.matrix_world.to_3x3().normalized() @ _start_of(rig).inverted()
    angles = ((turn @ UP).inverted() @ whole).to_euler("YXZ")
    middle, _ = _pixel((low + high) / 2)
    return {"at": at, "tall": tall, "face": math.degrees(angles.z), "nod": math.degrees(angles.x), "tilt": math.degrees(angles.y), "circle": [middle[0], middle[1], tall / 4]}


def comic_start(camera, size=None):
    _look_at(camera, CAMERA, ("spot", "turn", "lens"), "camera")
    ops.do(bpy.ops.wm.read_homefile, use_empty=True, use_splash=False, load_ui=False)
    scene = bpy.context.scene
    render, view = scene.render, scene.view_settings
    render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 64
    render.resolution_x, render.resolution_y = [int(x) for x in size or SIZE]
    render.resolution_percentage = 100
    render.film_transparent = True
    render.use_compositing = render.use_sequencer = False
    scene.display_settings.display_device = "sRGB"
    view.view_transform, view.look, view.exposure, view.gamma = "Standard", "None", 1.0, 1.0

    world = bpy.data.worlds.new("comic")
    world.use_nodes = True
    ground = next((x for x in world.node_tree.nodes if x.type == "BACKGROUND"), None)
    if ground is None:
        ground = world.node_tree.nodes.new("ShaderNodeBackground")
        out = next((x for x in world.node_tree.nodes if x.type == "OUTPUT_WORLD"), None) or world.node_tree.nodes.new("ShaderNodeOutputWorld")
        world.node_tree.links.new(ground.outputs[0], out.inputs[0])
    ground.inputs["Color"].default_value = (WORLD_GREY, WORLD_GREY, WORLD_GREY, 1)
    ground.inputs["Strength"].default_value = WORLD_STRENGTH
    scene.world = world

    data = bpy.data.cameras.new("comic")
    data.sensor_width, data.sensor_height, data.sensor_fit, data.lens = SENSOR[0], SENSOR[1], "AUTO", camera["lens"]
    look = bpy.data.objects.new("comic_camera", data)
    look.location, look.rotation_euler = camera["spot"], camera["turn"]
    scene.collection.objects.link(look)
    scene.camera = look

    render.use_freestyle, render.line_thickness_mode, render.line_thickness = True, "ABSOLUTE", LINE_THICKNESS
    lines = bpy.context.view_layer.freestyle_settings
    lines.crease_angle, lines.as_render_pass = CREASE_ANGLE, False
    for old in list(lines.linesets):
        lines.linesets.remove(old)
    one = lines.linesets.new("comic")
    one.select_silhouette = one.select_border = one.select_contour = True
    one.select_crease = False
    one.select_by_face_marks, one.face_mark_negation, one.face_mark_condition = True, "EXCLUSIVE", "ONE"
    style = one.linestyle or bpy.data.linestyles.new("comic")
    one.linestyle = style
    style.color, style.thickness = (0, 0, 0), LINE_POWER
    along = style.thickness_modifiers.new("along", "ALONG_STROKE")
    along.blend, along.mapping, along.value_min, along.value_max = "MULTIPLY", "CURVE", STROKE_FROM, STROKE_TO
    return {"size": [render.resolution_x, render.resolution_y]}


def comic_call(name, model, pictures, no_lines=None):
    if bpy.context.scene.camera is None:
        raise ops.Fault("B011", thing=name, saw="nothing is ready", want="comic.start")
    if name in bpy.data.objects:
        raise ops.Fault("B002", thing="name", saw=name + " is in the scene", want="a name that is not used")
    read = common_ops.file_read_fbx(path=model, pictures=pictures)
    new = [bpy.data.objects[x] for x in read["new"]]
    rigs = sorted((x for x in new if x.type == "ARMATURE"), key=lambda x: -len(x.data.bones))
    if not rigs:
        raise ops.Fault("B012", thing=os.path.basename(model), saw="no bones", want="a model with bones")
    rig = rigs[0]
    rig.name = name
    rig.animation_data_clear()
    for bone in rig.pose.bones:  # a model may have the pose of an old panel in it
        bone.matrix_basis = Matrix()
    bpy.context.view_layer.update()
    rig[START] = [x for row in rig.matrix_world.to_3x3().normalized() for x in row]
    skins = {slot.material for thing in new if thing.type == "MESH" for slot in thing.material_slots if slot.material}
    for skin in skins:
        for shader in [x for x in skin.node_tree.nodes if x.type == "BSDF_PRINCIPLED"]:
            for key, value in (("Metallic", 0.0), ("Roughness", ROUGHNESS), ("Specular IOR Level", 0.0), ("Alpha", 1.0)):
                shader.inputs[key].default_value = value
    parts = {x.name: x for x in new if x.type == "MESH"}
    for part in parts.values():
        if any(x.use_smooth for x in part.data.polygons) and not any(x.type == "SUBSURF" for x in part.modifiers):
            part.modifiers.new("round", "SUBSURF")
        for more in [x for x in part.modifiers if x.type == "SUBSURF"]:
            more.levels = more.render_levels = ROUND_LEVEL
    for part in no_lines or []:
        if part not in parts:
            raise ops.Fault("B003", thing=part, saw="not a part of " + name, want=", ".join(sorted(parts)))
        data = parts[part].data
        marks = data.attributes.get("freestyle_face") or data.attributes.new("freestyle_face", "BOOLEAN", "FACE")
        marks.data.foreach_set("value", [True] * len(data.polygons))
    return {"bones": len(rig.data.bones), "parts": sorted(parts), "skins": sorted(x.name for x in skins), "pictures": sorted(read["pictures"])}


def comic_pose(name, path=None, turns=None):
    rig = _rig(name)
    not_there = []
    if path:
        for one in ElementTree.parse(ops.file_of(path)).getroot().iter("Pose"):
            bone = rig.pose.bones.get(one.get("name"))
            if bone is None:
                not_there.append(one.get("name"))  # a pose file has a line for the parts with no bone too
                continue
            _turn_bone(rig, bone, *(float(one.get(x)) for x in ("rotH", "rotP", "rotB")))
    for bone, turn in (turns or {}).items():
        _look_at({bone: turn}, {bone: 3}, (), "turns")
        _turn_bone(rig, _bone(rig, bone), *turn)
    bpy.context.view_layer.update()
    return {"no_bone": not_there}


def comic_place(name, spot=None, turn=None, head=None):
    rig = _rig(name)
    if (head is None) == (spot is None or turn is None):
        raise ops.Fault("B002", thing="head", saw="spot with turn, and head: " + ("both" if head else "none"), want="one of the two")
    if head is None:
        rig.rotation_mode = "XYZ"
        rig.location, rig.rotation_euler = spot, turn
    else:
        _look_at(head, HEAD_KEYS, ("at", "tall"), "head")
        look, eye, power, (wide, high) = _camera()
        face, nod, tilt = (math.radians(head.get(x, 0)) for x in ("face", "nod", "tilt"))
        whole = look @ UP @ Matrix.Rotation(face, 3, "Z") @ Matrix.Rotation(nod, 3, "X") @ Matrix.Rotation(tilt, 3, "Y")
        rig.rotation_mode = "QUATERNION"
        rig.rotation_quaternion = (whole @ _start_of(rig)).to_quaternion()
        bpy.context.view_layer.update()
        depth = power * _head_height(rig) / head["tall"]
        want = eye + look @ Vector(((head["at"][0] - wide / 2) / power * depth, -(head["at"][1] - high / 2) / power * depth, -depth))
        rig.location += want - rig.matrix_world @ _bone(rig, HEAD).head
    bpy.context.view_layer.update()
    if HEAD in rig.pose.bones and HEAD_END in rig.pose.bones:
        return {"head": head_of(name)}
    return {}


def comic_draw(path):
    got = common_ops.view_draw(path=path)
    if not (_picture(got["path"])[:, :, 3] > 0).any():
        os.remove(got["path"])  # it was made just now
        raise ops.Fault("B012", thing=path, saw="the picture is empty", want="a character in front of the camera")
    return got


# ------------------------------------------------------------------------------- the layers


def _picture(path, size=None):
    """The pixels of a picture from the top, as numbers from 0 to 1."""
    image = bpy.data.images.load(ops.file_of(path), check_existing=False)
    try:
        if size and list(image.size) != [int(x) for x in size]:
            image.scale(int(size[0]), int(size[1]))
        wide, high = image.size
        flat = np.empty(wide * high * 4, np.float32)
        image.pixels.foreach_get(flat)
    finally:
        bpy.data.images.remove(image)
    return flat.reshape(high, wide, 4)[::-1].copy()


def _write(path, pixels):
    full = ops.new_file(path)
    high, wide = pixels.shape[:2]
    image = bpy.data.images.new("comic_out", wide, high, alpha=True)
    try:
        image.pixels.foreach_set(np.ascontiguousarray(pixels[::-1], np.float32).ravel())
        image.filepath_raw, image.file_format = full, "PNG"
        image.save()
    finally:
        bpy.data.images.remove(image)
    return full


def _box_of(alpha):
    ys, xs = np.flatnonzero((alpha > 0.02).any(1)), np.flatnonzero((alpha > 0.02).any(0))
    return (xs[0], ys[0], xs[-1] + 1, ys[-1] + 1) if len(ys) else None


def _letters(fonts, words, letter, line, gap, turn, grow):
    """The words as one alpha, with nothing around them. fonts gives the font of each letter."""
    lines = words.split("\n")
    long = max(len(x) for x in lines)
    big = max([letter] + [letter * x for x in (grow or {}).values()])
    wide, high = int((big + abs(gap)) * (long + 4)), int(line * (len(lines) + 2) + big * 2)
    spots = []
    for row, text in enumerate(lines):
        x = big * 2
        for sign in text:
            font, size = fonts[sign], letter * (grow or {}).get(str(len(spots)), 1)
            blf.size(font, size)
            spots.append((font, size, x, high - big * 1.5 - row * line, sign))
            x += blf.dimensions(font, sign + "|")[0] - blf.dimensions(font, "|")[0] + gap
    canvas = imbuf.new((wide, high))
    for font in dict.fromkeys(x[0] for x in spots):
        with blf.bind_imbuf(font, canvas):
            blf.color(font, 1, 1, 1, 1)
            for _, size, x, y, sign in [x for x in spots if x[0] == font]:
                blf.size(font, size)
                blf.position(font, x, y, 0)
                blf.draw_buffer(font, sign)
    with canvas.with_buffer() as view:
        alpha = np.array(view, np.uint8)[::-1, :, 0].astype(np.float32) / 255
    canvas.free()
    if turn:
        alpha = _turned(alpha, math.radians(turn))
    box = _box_of(alpha)
    return alpha[box[1]:box[3], box[0]:box[2]] if box else alpha[:0, :0]


def _turned(alpha, angle):
    """Turned to the left about its middle, on a ground that holds all of it."""
    side = int(math.hypot(*alpha.shape)) + 4
    ys, xs = np.mgrid[0:side, 0:side].astype(np.float32) - side / 2
    c, s = math.cos(angle), math.sin(angle)
    fx, fy = xs * c - ys * s + alpha.shape[1] / 2, xs * s + ys * c + alpha.shape[0] / 2
    x, y = np.floor(fx).astype(int), np.floor(fy).astype(int)
    fx, fy = fx - x, fy - y
    wide = np.pad(alpha, 1)

    def at(yy, xx):
        return wide[np.clip(yy + 1, 0, wide.shape[0] - 1), np.clip(xx + 1, 0, wide.shape[1] - 1)]

    return at(y, x) * (1 - fx) * (1 - fy) + at(y, x + 1) * fx * (1 - fy) + at(y + 1, x) * (1 - fx) * fy + at(y + 1, x + 1) * fx * fy


def _font_of_each(words, paths):
    """The first font that has a shape for the letter, for each letter."""
    fonts = {}
    for path in paths:
        font = blf.load(ops.file_of(path))
        if font < 0:
            raise ops.Fault("B012", thing=path, saw="not a font", want="a font")
        blf.enable(font, blf.NO_FALLBACK)
        none = _letters({NO_LETTER: font}, NO_LETTER, 40, 40, 0, 0, None)
        for sign in dict.fromkeys(words.replace("\n", "")):
            if sign not in fonts:
                shape = _letters({sign: font}, sign, 40, 40, 0, 0, None)
                if sign.isspace() or (shape.size and not np.array_equal(shape, none)):
                    fonts[sign] = font
    lost = [x for x in dict.fromkeys(words.replace("\n", "")) if x not in fonts]
    if lost:
        raise ops.Fault("B012", thing="".join(lost), saw="no font has a shape for it", want="a letter of " + ", ".join(os.path.basename(x) for x in paths))
    return fonts


def _text(layer, size):
    paths = [layer["font"]] if isinstance(layer["font"], str) else layer["font"]
    if not paths or not all(isinstance(x, str) for x in paths):
        raise ops.Fault("B002", thing="font", saw=repr(paths)[:200], want="a path, or a list of paths")
    fonts = _font_of_each(layer["text"], paths)
    alpha = _letters(fonts, layer["text"], layer["letter"], layer.get("line", layer["letter"]), layer.get("gap", 0), layer.get("turn", 0), layer.get("grow"))
    x, y = (int(round(v)) for v in layer["at"])
    high, wide = alpha.shape
    if x < 0 or y < 0 or x + wide > size[0] or y + high > size[1]:
        raise ops.Fault("B012", thing=layer["text"], saw="it is from %d, %d to %d, %d" % (x, y, x + wide, y + high), want="all of it in the picture")
    color = np.array(layer.get("color", [0, 0, 0]), np.float32) / 255
    return np.dstack([np.broadcast_to(color, (high, wide, 3)), alpha]), (x, y)


def _on_canvas(pixels, at, size):
    """The pixels on a clear ground of the size; what goes over the side is cut."""
    out = np.zeros((size[1], size[0], 4), np.float32)
    x, y = (int(round(v)) for v in at)
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + pixels.shape[1], size[0]), min(y + pixels.shape[0], size[1])
    if x0 < x1 and y0 < y1:
        out[y0:y1, x0:x1] = pixels[y0 - y:y1 - y, x0 - x:x1 - x]
    return out


def _with_edge(layer, width, color):
    """A line of this width around the shape."""
    alpha = layer[:, :, 3]
    high, wide = alpha.shape
    reach = int(math.ceil(width))
    wider = np.zeros_like(alpha)
    for dy in range(-reach, reach + 1):
        for dx in range(-reach, reach + 1):
            power = min(1.0, width + 1 - math.hypot(dx, dy))
            if power <= 0:
                continue
            to = (slice(max(dy, 0), high + min(dy, 0)), slice(max(dx, 0), wide + min(dx, 0)))
            of = (slice(max(-dy, 0), high + min(-dy, 0)), slice(max(-dx, 0), wide + min(-dx, 0)))
            np.maximum(wider[to], alpha[of] * power, out=wider[to])
    below = wider * (1 - alpha)
    whole = alpha + below
    out = np.empty_like(layer)
    out[:, :, :3] = (layer[:, :, :3] * alpha[:, :, None] + (np.array(color, np.float32) / 255) * below[:, :, None]) / np.maximum(whole, 1e-6)[:, :, None]
    out[:, :, 3] = whole
    return out


def _with_color_power(pixels, power):
    color = pixels[:, :, :3]
    middle = (color.max(2, keepdims=True) + color.min(2, keepdims=True)) / 2
    pixels[:, :, :3] = np.clip(middle + (color - middle) * (1 + power / 100), 0, 1)
    return pixels


def _shape(layer, size, drawing):
    if "fill" in layer:
        return np.broadcast_to(np.array(layer["fill"] + [255], np.float32) / 255, (size[1], size[0], 4)).copy()
    if "text" in layer:
        pixels, at = _text(layer, size)
    elif "drawing" in layer:
        if drawing is None:
            raise ops.Fault("B002", thing="drawing", saw="no drawing is given", want="the path of a drawing")
        pixels, at = _picture(drawing), (0, 0)
    else:
        pixels, at = _picture(layer["picture"], layer.get("size")), layer.get("at", (0, 0))
        if "color_power" in layer:
            pixels = _with_color_power(pixels, layer["color_power"])
    return _on_canvas(pixels, at, size)


def _check_place(layer, alpha, before, faces):
    called = layer.get("name") or layer.get("text") or layer.get("picture")
    if "inside" in layer:
        if layer["inside"] not in before:
            raise ops.Fault("B003", thing=layer["inside"], saw="no layer with this name below " + called, want=", ".join(before) or "a layer with a name")
        out = int(((alpha > 0.5) & (before[layer["inside"]] < 0.5)).sum())
        if out:
            raise ops.Fault("B012", thing=called, saw="%d pixels are out of it" % out, want="all of it in " + layer["inside"])
    if layer.get("clear_of_faces"):
        ys, xs = np.mgrid[0:alpha.shape[0], 0:alpha.shape[1]]
        for name, (x, y, reach) in (faces or {}).items():
            over = int(((xs - x) ** 2 + (ys - y) ** 2 <= reach * reach)[alpha > 0.5].sum())
            if over:
                raise ops.Fault("B012", thing=called, saw="%d pixels are over the face of %s" % (over, name), want="no face under it")


def _join(layers, size, drawing, faces):
    ground = np.zeros((size[1], size[0], 4), np.float32)
    named = {}
    for layer in layers:
        shape = _shape(layer, size, drawing)
        _check_place(layer, shape[:, :, 3], named, faces)
        if "name" in layer:
            named[layer["name"]] = shape[:, :, 3].copy()
        if layer.get("edge"):
            shape = _with_edge(shape, layer["edge"], layer.get("edge_color", [0, 0, 0]))
        below, color = ground[:, :, :3], shape[:, :, :3]
        if layer.get("mode") == "overlay":
            color = np.where(below < 0.5, 2 * below * color, 1 - 2 * (1 - below) * (1 - color))
        alpha = shape[:, :, 3:] * layer.get("strength", 1)
        under = ground[:, :, 3:] * (1 - alpha)
        whole = alpha + under
        ground = np.dstack([(color * alpha + below * under) / np.maximum(whole, 1e-6), whole])
    return ground


def _smaller(pixels, small):
    high, wide = pixels.shape[:2]
    step = wide / small[0]
    if step != int(step) or step != high / small[1]:
        raise ops.Fault("B002", thing="small", saw=json.dumps(small), want="a whole part of %d by %d" % (wide, high))
    step = int(step)
    return pixels.reshape(high // step, step, wide // step, step, 4).mean((1, 3))


def comic_join(path, size, layers, drawing=None, small=None):
    _look_at_layers(layers)
    whole = _join(layers, [int(x) for x in size], drawing, None)
    return {"path": _write(path, _smaller(whole, small) if small else whole)}


def comic_panel(panel, out):
    _look_at(panel, PANEL, ("camera", "characters", "layers"), "panel")
    _look_at_layers(panel["layers"])
    for one in panel["characters"]:
        _look_at(one, CHARACTER, ("name", "model", "pictures"), "characters")
    if os.path.exists(bpy.path.abspath(out)):
        raise ops.Fault("B009", thing=out, saw="the folder is there", want="a name that is not used")
    size = [int(x) for x in panel.get("size", SIZE)]
    comic_start(camera=panel["camera"], size=size)
    faces = {}
    for one in panel["characters"]:
        comic_call(name=one["name"], model=one["model"], pictures=one["pictures"], no_lines=one.get("no_lines"))
        comic_pose(name=one["name"], path=one.get("pose"), turns=one.get("turns"))
        placed = comic_place(name=one["name"], spot=one.get("spot"), turn=one.get("turn"), head=one.get("head"))
        if "head" in placed:
            faces[one["name"]] = placed["head"]["circle"]
    drawing = comic_draw(path=os.path.join(out, "drawing.png"))["path"]
    whole = _join(panel["layers"], size, drawing, faces)
    made = _write(os.path.join(out, "panel.png"), whole)
    if panel.get("small"):
        made = _write(os.path.join(out, "panel_small.png"), _smaller(whole, panel["small"]))
    with open(ops.new_file(os.path.join(out, "panel.json")), "x", encoding="utf-8") as file:
        json.dump(panel, file, ensure_ascii=False, indent=2)
    return {"path": made, "faces": faces}


OPS = {
    "comic.start": comic_start,
    "comic.call": comic_call,
    "comic.pose": comic_pose,
    "comic.place": comic_place,
    "comic.draw": comic_draw,
    "comic.join": comic_join,
    "comic.panel": comic_panel,
}

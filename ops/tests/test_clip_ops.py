# Copyright (c) STUDIO MeowToon. All rights reserved.
# Licensed under the MIT License. See LICENSE in the project root for license information.

"""The tests of the reader of the files of CLIP STUDIO PAINT (docs/comic_ops.md, section 9). The files are made here."""

import json
import os
import sqlite3
import struct
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import test_comic_ops as base

TILE = 256


def wide(text):
    return text.encode("utf-16-be")


def clip(path, layers, size=(300, 200)):
    """
    A small file with the same form as a real one. A layer is (number, name, color, place) for a picture
    of 300 by 200 where only the first tile is there, or (number, name, None, place) for one with no picture.
    """
    data = os.path.join(base.WORK, "made.sqlite")
    db = sqlite3.connect(data)
    db.executescript("""
        create table Canvas (CanvasWidth real, CanvasHeight real, CanvasRootFolder integer);
        create table Layer (MainId integer, LayerName text, LayerVisibility integer, LayerOpacity integer, LayerComposite integer, LayerRenderMipmap integer,
            LayerOffsetX integer, LayerOffsetY integer, LayerRenderOffscrOffsetX integer, LayerRenderOffscrOffsetY integer, LayerFirstChildIndex integer, LayerNextIndex integer);
        create table Mipmap (MainId integer, BaseMipmapInfo integer);
        create table MipmapInfo (MainId integer, Offscreen integer);
        create table Offscreen (MainId integer, Attribute blob, BlockData blob);
    """)
    db.execute("insert into Canvas values (?, ?, 1)", size)
    db.execute("insert into Layer values (1, '', 1, 256, 0, 0, 0, 0, 0, 0, ?, 0)", (layers[0][0],))
    chunks = []
    for index, (number, name, color, (x, y)) in enumerate(layers):
        after = layers[index + 1][0] if index + 1 < len(layers) else 0
        db.execute("insert into Layer values (?, ?, 1, 128, 0, ?, ?, ?, 0, 0, 0, ?)", (number, name, number if color else 0, x, y, after))
        if not color:
            continue
        outside = b"extrnlid%032d" % number
        db.execute("insert into Mipmap values (?, ?)", (number, number))
        db.execute("insert into MipmapInfo values (?, ?)", (number, number))
        attribute = struct.pack(">I", 9) + wide("Parameter") + struct.pack(">4I", 300, 200, 2, 1) + struct.pack(">16I", 33, 1, 4, 5, *[0] * 12)
        db.execute("insert into Offscreen values (?, ?, ?)", (number, attribute, outside))
        red, green, blue, alpha = color
        body = b""
        for tile in range(2):
            begin = struct.pack(">I", 19) + wide("BlockDataBeginChunk")
            packed = zlib.compress(bytes([alpha]) * TILE * TILE + bytes([blue, green, red, 0]) * TILE * TILE) if tile == 0 else b""
            head = struct.pack(">5I", tile, TILE * TILE * 5, TILE, TILE, 1 if packed else 0)
            inner = begin + head + (struct.pack(">I", len(packed) + 4) + struct.pack("<I", len(packed)) + packed if packed else b"")
            end = struct.pack(">I", 17) + wide("BlockDataEndChunk")
            body += struct.pack(">I", 4 + len(inner) + len(end)) + inner + end
        chunks.append((b"CHNKExta", struct.pack(">Q", len(outside)) + outside + struct.pack(">Q", len(body)) + body))
    db.commit()
    db.close()
    with open(data, "rb") as file:
        chunks.append((b"CHNKSQLi", file.read()))
    with open(path, "wb") as file:
        file.write(b"CSFCHUNK" + bytes(16))
        for kind, body in chunks:
            file.write(kind + struct.pack(">Q", len(body)) + body)
    return path


class ClipTests(base.ComicCase):
    def test_the_layers_are_told_in_their_order(self):
        path = clip(self.at("a.clip"), [(5, "paper", (1, 2, 3, 255), (0, 0)), (3, "枠", None, (0, 0))])
        got = self.run_op("clip.list", path=path)
        self.assertEqual(got["size"], [300, 200])
        self.assertEqual([(x["id"], x["name"], x["picture"]) for x in got["layers"]], [(5, "paper", True), (3, "枠", False)])

    def test_a_layer_comes_out_as_a_picture_with_its_place(self):
        path = clip(self.at("a.clip"), [(5, "red", (255, 0, 9, 200), (20, 30)), (6, "over", (0, 255, 0, 255), (-250, 0))])
        with open(path, "rb") as file:
            before = file.read()
        got = self.run_op("clip.take", path=path, layers=[5, 6], out=self.at("parts"))["parts"]
        self.assertEqual([(x["id"], x["at"], x["size"], x["strength"]) for x in got], [(5, [20, 30], [256, 170], 0.5), (6, [0, 0], [6, 200], 0.5)])
        self.assertEqual(list(base.pixels(got[0]["path"])[0, 0]), [255, 0, 9, 200])
        with open(self.at("parts/parts.json"), encoding="utf-8") as file:
            self.assertEqual(json.load(file)[1]["name"], "over")
        with open(path, "rb") as file:
            self.assertEqual(file.read(), before)

    def test_faults(self):
        path = clip(self.at("a.clip"), [(5, "red", (255, 0, 0, 255), (0, 0)), (3, "none", None, (0, 0))])
        self.assertEqual(self.fault_of("clip.take", path=path, layers=[9], out=self.at("p1"))["fault"], "B003")
        self.assertEqual(self.run_op("clip.take", path=path, layers=[3], out=self.at("p2"))["parts"], [{"id": 3, "name": "none", "empty": True}])
        os.makedirs(self.at("p3"))
        self.assertEqual(self.fault_of("clip.take", path=path, layers=[5], out=self.at("p3"))["fault"], "B009")
        with open(self.at("bad.clip"), "wb") as file:
            file.write(b"not one")
        self.assertEqual(self.fault_of("clip.list", path=self.at("bad.clip"))["fault"], "B012")


if __name__ == "__main__":
    sys.argv = sys.argv[:1]
    base.unittest.main(verbosity=1)

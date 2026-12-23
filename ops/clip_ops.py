# Copyright (c) STUDIO MeowToon. All rights reserved.
# Licensed under the MIT License. See LICENSE in the project root for license information.

"""Reads the layers of a file of CLIP STUDIO PAINT, and never writes to it (docs/comic_ops.md, section 9)."""

import json
import os
import sqlite3
import struct
import zlib

import bpy
import numpy as np
import webio_ops as ops

BEGIN = "BlockDataBeginChunk".encode("utf-16-be")
PARAMETER = "Parameter".encode("utf-16-be")
TILE = 256
PLANES = 5  # one of alpha, then blue, green, red and one that is not used
WHOLE = 256  # the strength of a layer goes from 0 to 256


class _Clip:
    """The file has parts of two kinds: the pictures, and a small database that says what they are."""

    def __init__(self, path):
        full = ops.file_of(path)
        self.file = open(full, "rb")
        try:
            if self.file.read(24)[:8] != b"CSFCHUNK":
                raise ops.Fault("B012", thing=os.path.basename(full), saw="not a file of CLIP STUDIO PAINT", want="a .clip file")
            self.places, data = {}, None
            while len(head := self.file.read(16)) == 16:
                kind, size = head[:8], struct.unpack(">Q", head[8:])[0]
                at = self.file.tell()
                if kind == b"CHNKExta":
                    length = struct.unpack(">Q", self.file.read(8))[0]
                    self.places[self.file.read(length)] = (at + 16 + length, size - 16 - length)
                elif kind == b"CHNKSQLi":
                    data = self.file.read(size)
                self.file.seek(at + size)
            if data is None:
                raise ops.Fault("B012", thing=os.path.basename(full), saw="it has no database", want="a whole .clip file")
            self.db = sqlite3.connect(":memory:")
            self.db.deserialize(data)
        except BaseException:
            self.file.close()
            raise
        self.db.text_factory = lambda x: x.decode("utf-8", "replace")
        self.db.row_factory = sqlite3.Row

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.db.close()
        self.file.close()

    def row(self, table, number):
        return self.db.execute("select * from %s where MainId=?" % table, (number,)).fetchone()

    def size(self):
        got = self.db.execute("select CanvasWidth, CanvasHeight from Canvas").fetchone()
        return [int(got[0]), int(got[1])]

    def layers(self):
        """Each layer with how deep it is, from the back to the front."""
        found = []

        def go(number, deep):
            while number:
                row = self.row("Layer", number)
                found.append((row, deep))
                go(row["LayerFirstChildIndex"], deep + 1)
                number = row["LayerNextIndex"]

        root = self.row("Layer", self.db.execute("select CanvasRootFolder from Canvas").fetchone()[0])
        go(root["LayerFirstChildIndex"], 0)
        return found

    def _tiles(self, name):
        at, size = self.places[name]
        self.file.seek(at)
        data = self.file.read(size)
        here = 0
        while data[here + 8:here + 8 + len(BEGIN)] == BEGIN:
            length = struct.unpack(">I", data[here:here + 4])[0]
            body = here + 8 + len(BEGIN)
            number, _, _, _, there = struct.unpack(">5I", data[body:body + 20])
            if there:
                yield number, zlib.decompress(data[body + 28:here + length])
            here += length

    def picture(self, mipmap):
        """The pixels of a layer from the top: red, green, blue, alpha."""
        info = self.row("MipmapInfo", self.row("Mipmap", mipmap)["BaseMipmapInfo"])
        off = self.row("Offscreen", info["Offscreen"])
        at = off["Attribute"].index(PARAMETER) + len(PARAMETER)
        wide, high, across, _ = struct.unpack(">4I", off["Attribute"][at:at + 16])
        out = np.zeros((high, wide, 4), np.uint8)
        for number, data in self._tiles(off["BlockData"]):
            if len(data) != TILE * TILE * PLANES:
                raise ops.Fault("B012", thing="a tile", saw="%d bytes" % len(data), want="a layer in full colour")
            left, top = number % across * TILE, number // across * TILE
            across_now, down_now = min(TILE, wide - left), min(TILE, high - top)
            alpha = np.frombuffer(data, np.uint8, TILE * TILE).reshape(TILE, TILE)
            color = np.frombuffer(data, np.uint8, offset=TILE * TILE).reshape(TILE, TILE, 4)
            place = out[top:top + down_now, left:left + across_now]
            place[:, :, :3] = color[:down_now, :across_now, 2::-1]
            place[:, :, 3] = alpha[:down_now, :across_now]
        return out


def _save(path, pixels):
    full = ops.new_file(path)
    high, wide = pixels.shape[:2]
    image = bpy.data.images.new("clip_part", wide, high, alpha=True)
    try:
        image.pixels.foreach_set((pixels[::-1].astype(np.float32) / 255).ravel())
        image.filepath_raw, image.file_format = full, "PNG"
        image.save()
    finally:
        bpy.data.images.remove(image)
    return full


def clip_list(path):
    with _Clip(path) as clip:
        return {"size": clip.size(), "layers": [
            {"id": row["MainId"], "name": row["LayerName"], "deep": deep, "seen": bool(row["LayerVisibility"]), "strength": row["LayerOpacity"] / WHOLE, "picture": bool(row["LayerRenderMipmap"])}
            for row, deep in clip.layers()]}


def clip_take(path, layers, out):
    if os.path.exists(bpy.path.abspath(out)):
        raise ops.Fault("B009", thing=out, saw="the folder is there", want="a name that is not used")
    parts = []
    with _Clip(path) as clip:
        wide, high = clip.size()
        rows = [(number, clip.row("Layer", number)) for number in layers]
        lost = [str(number) for number, row in rows if row is None]
        if lost:
            raise ops.Fault("B003", thing=", ".join(lost), saw="no such layer", want="an id of clip.list")
        for number, row in rows:
            one = {"id": number, "name": row["LayerName"]}
            pixels = clip.picture(row["LayerRenderMipmap"]) if row["LayerRenderMipmap"] else np.zeros((1, 1, 4), np.uint8)
            left, top = (row["LayerOffset" + x] + row["LayerRenderOffscrOffset" + x] for x in ("X", "Y"))
            x0, y0 = max(0, -left), max(0, -top)
            pixels = pixels[y0:max(y0, high - top), x0:max(x0, wide - left)]
            there = pixels[:, :, 3] > 0
            if not there.any():
                parts.append({**one, "empty": True})
                continue
            ys, xs = np.flatnonzero(there.any(1)), np.flatnonzero(there.any(0))
            pixels = pixels[ys[0]:ys[-1] + 1, xs[0]:xs[-1] + 1]
            at = [int(left + x0 + xs[0]), int(top + y0 + ys[0])]
            full = _save(os.path.join(out, "%d.png" % number), pixels)
            parts.append({**one, "path": full, "at": at, "size": [pixels.shape[1], pixels.shape[0]], "strength": row["LayerOpacity"] / WHOLE, "mode": row["LayerComposite"]})
    with open(ops.new_file(os.path.join(out, "parts.json")), "x", encoding="utf-8") as file:
        json.dump(parts, file, ensure_ascii=False, indent=1)
    return {"parts": parts}


OPS = {
    "clip.list": clip_list,
    "clip.take": clip_take,
}

# Operations for the comic

- [1. What it is for](#1-what-it-is-for)
- [2. The operations](#2-the-operations)
- [3. The file of a panel](#3-the-file-of-a-panel)
- [4. Fixed values](#4-fixed-values)
- [5. The turns of a pose file](#5-the-turns-of-a-pose-file)
- [6. A place by the head](#6-a-place-by-the-head)
- [7. Checks](#7-checks)
- [8. Limits](#8-limits)
- [9. The files of CLIP STUDIO PAINT](#9-the-files-of-clip-studio-paint)
- [10. What was seen](#10-what-was-seen)
- [11. How to run the tests](#11-how-to-run-the-tests)

## 1. What it is for

One panel of a comic is made from one file of numbers: the
characters, their poses, the camera, and the layers with the balloons
and the words. Nothing is made by hand on the way. The code is
`ops/comic_ops.py`, and what each operation takes is in
`ops/comic_ops.json`. The base under it (faults, logs, the places
where a file may be made) is `webio_ops.py` of `opinio`.

The end to get to is a finished comic from the rough drawing of the
owner. These operations are the second half of that way: from numbers to
the picture. The first half, from the rough to the numbers, has its
spec in [rough_to_panel.md](rough_to_panel.md), and is not made yet.

The real comics of the owner are never opened and never written to.
A copy of what is needed is used.

## 2. The operations

| No. | Name | What it does |
| --- | --- | --- |
| 1 | `comic.start` | An empty scene with the camera and the look of section 4 |
| 2 | `comic.call` | Reads the model of a character, joins its pictures, and gives it the flat look |
| 3 | `comic.pose` | Puts a pose file on a character, then the turns that are given for single bones |
| 4 | `comic.place` | Puts a character in its place: by numbers, or by where its head is in the picture |
| 5 | `comic.draw` | Draws the characters with their lines on a clear ground |
| 6 | `comic.join` | Puts the layers one over the other, and makes the picture of the panel |
| 7 | `comic.panel` | Does 1 to 6 from one file of a panel |

## 3. The file of a panel

| No. | Key | What it is |
| --- | --- | --- |
| 1 | `size` | Width and height in pixels. `[1920, 1200]` when left out |
| 2 | `camera` | `spot`, `turn` (radians), `lens` |
| 3 | `characters` | A list. Each has `name`, `model`, `pictures`, `pose`, `turns`, `no_lines`, and `spot` with `turn`, or `head` |
| 4 | `layers` | A list, from the back to the front |
| 5 | `small` | The size of the picture to put out, `[640, 400]`. It has to be a whole part of `size` |

A layer has one of these keys, which says its kind.

| No. | Kind | Value | More keys |
| --- | --- | --- | --- |
| 1 | `fill` | A colour | |
| 2 | `picture` | A path | `at`, `size`, `color_power` (-100 to 100) |
| 3 | `drawing` | `true` | The characters |
| 4 | `text` | The words. A line end makes a new line | `at`, `font`, `letter`, `line`, `gap`, `turn`, `color`, `grow` |

Keys that every kind may have:

| No. | Key | What it is |
| --- | --- | --- |
| 1 | `name` | A name for the checks |
| 2 | `edge`, `edge_color` | A line around the shape, in pixels |
| 3 | `strength` | 0 to 1 |
| 4 | `mode` | `normal` or `overlay` |
| 5 | `inside` | The name of the layer that has to hold all of this one |
| 6 | `clear_of_faces` | `true`: it may not cover a face |

`at` is the left top of the seen part of a text, and the left top of a
picture. A colour is three numbers from 0 to 255. `font` is a path or a
list of paths: a letter that the first font does not have comes from the
next one. `line` is from one line of words to the next, and is the same as
`letter` when left out, as in the finished comics.

## 4. Fixed values

They were read from the comics of 2026-12, so a new panel looks like
those.

| No. | What | Value |
| --- | --- | --- |
| 1 | Engine | EEVEE, 64 samples, clear ground |
| 2 | View | Standard, exposure 1.0, gamma 1.0 |
| 3 | World | Grey 0.38005632, strength 1.3, no lamp |
| 4 | Material | Metallic 0, roughness 0.776, specular 0 |
| 5 | Lines | Silhouette, border and contour, thickness 2.0 by 1.5, black, along the stroke from 0.5 to 1.75 |
| 6 | Crease angle | 2.3462472 |
| 7 | Camera | Sensor 50 by 24, `AUTO` |
| 8 | Round shape | Subdivision of 1 level (Catmull-Clark) on every part with smooth faces, after the bones. A whisker has flat faces and stays as it is |

## 5. The turns of a pose file

A pose file has the turns `rotH`, `rotP` and `rotB` in degrees for each
bone. They are turns about the axes Y, X and Z of a world with Y up, in
this order, before the parent moves the bone.

```text
R = turn(Y, rotH) * turn(X, rotP) * turn(Z, rotB)
A = turn(X, -90) * (turn of the rig just after the model is read)
bone = inverse(rest) * inverse(A) * R * A * rest
```

Checked on 2026-12-23 against the bones of three characters of a
finished panel: 165 of 166 bones are the same to 0.0002. The last one had
been turned by hand after the pose file was put on.

## 6. A place by the head

`head` has `at` (the pixel of the bone `Head`), `tall` (the pixels from
`Head` to `Head_end`, seen from the front), and `face`, `nod`, `tilt` in
degrees. With all three at 0, the character looks into the camera. A
`face` over 0 looks to the right side of the picture.

## 7. Checks

| No. | Fault | When |
| --- | --- | --- |
| 1 | `B002` | A key of the file is not known, or its value is of the wrong kind |
| 2 | `B003` | A bone or a layer with this name is not there |
| 3 | `B004` | A model, a pose, a picture or a font is not there |
| 4 | `B012` | A text goes over the side of the picture |
| 5 | `B012` | A layer goes out of the one named in `inside` |
| 6 | `B012` | A layer with `clear_of_faces` covers a face |
| 7 | `B012` | The drawing is empty |
| 8 | `B012` | No font of the text has a shape for a letter |

A face is the circle about the middle of the head, half as wide as the
head is tall.

## 8. Limits

1. A line that was mended by hand in a finished panel is not made again.
2. A letter of its own size is made with `grow` only: the first letters
   of a line, by number.
3. The shade on one side of a cat is put on by hand in the finished
   comics. No operation makes it yet.

## 9. The files of CLIP STUDIO PAINT

`ops/clip_ops.py` reads a `.clip` file and never writes to it. It is used
on a copy, to get the balloons, the marks and the grounds of the comics.

| No. | Name | What it does |
| --- | --- | --- |
| 1 | `clip.list` | The size, and the layers from the back to the front |
| 2 | `clip.take` | Takes layers out as pictures into a new folder, with their places in `parts.json` |

A `.clip` file has a head of 24 bytes, then parts with a name of 8 letters
and a length. `CHNKSQLi` is a small database that names the layers.
`CHNKExta` has the pixels, in squares of 256 by 256: first the alpha, then
blue, green, red and a byte that is not used. Only layers in full colour
are read; another kind gives `B012`.

## 10. What was seen

On 2026-12-23, on the PC of the owner:

| No. | What | Result |
| --- | --- | --- |
| 1 | 37 layers of a finished comic | 33 came out, and 4 have nothing in them |
| 2 | One finished panel made again from its numbers | The shape of the characters is the same for 98.95% of the pixels |

The numbers of row 2 were read from the finished panel. So it shows that
the drawing is right, and nothing about how to get the numbers from a rough.

## 11. How to run the tests

```text
set WEBIO_OPS=<folder of opinio>\blender
python -I ops/tests/test_comic_ops.py
python -I ops/tests/test_clip_ops.py
```

The Python has to have the module `bpy` of Blender 5.3. With no
`WEBIO_OPS`, the folder of `opinio` beside this project is used.
`COMIC_FONT` is a font with Japanese letters for the tests.

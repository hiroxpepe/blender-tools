# From the rough to the panel

- [1. The goal](#1-the-goal)
- [2. What may be used](#2-what-may-be-used)
- [3. The way](#3-the-way)
- [4. What is read in the rough](#4-what-is-read-in-the-rough)
- [5. How each thing is decided](#5-how-each-thing-is-decided)
- [6. When not all can be true](#6-when-not-all-can-be-true)
- [7. The rounds, and when they end](#7-the-rounds-and-when-they-end)
- [8. Faults and what is done](#8-faults-and-what-is-done)
- [9. The operations](#9-the-operations)
- [10. Tests](#10-tests)
- [11. The order of the work](#11-the-order-of-the-work)
- [12. What the first try taught](#12-what-the-first-try-taught)
- [13. Open points](#13-open-points)

Status: a draft of 2026-12-23, put on hold by the owner on the same day. No
work is done on it till he says so. He said that the table of section 5 and the
rounds of section 7 are right. The values in this paper are proposals. No code
of section 9 is in the project.

## 1. The goal

A rough drawing by the owner goes in, and a finished panel comes out. The
numbers of the panel are decided from the rough. They are not taken from a
finished panel.

This paper is the first half of the way: from the rough to the file of
numbers. The second half, from the numbers to the picture, is made
([comic_ops.md](comic_ops.md)).

The owner is the judge of the picture. No number of this paper is a pass
by itself.

## 2. What may be used

| No. | Thing | May be used | Why |
| --- | --- | --- | --- |
| 1 | The rough of the panel | Yes | It is the order of the owner |
| 2 | The words of the panel, when he gives them | Yes | A word by hand may be hard to read |
| 3 | The models | Yes | |
| 4 | Poses, eyes, mouths, balloons, marks and grounds of past comics | Yes | They have the hand of the owner in them |
| 5 | The finished panel of the same rough | No, till the end of a test | With the answer in sight, a test tells nothing |
| 6 | The real folders of the comics | Never | A copy in `webio_works` is used |

## 3. The way

| No. | Step | Who | What comes out |
| --- | --- | --- | --- |
| 1 | Read the rough | LLM, by eye | `rough.json` (section 4) |
| 2 | Pick the past pose, the eyes and the mouth that are nearest | LLM, from a sheet of pictures | Their names in `rough.json` |
| 3 | Work out the place, the turn and the pose | Code | `panel.json`, the file of numbers |
| 4 | Draw the characters, and lay the rough over them | Code | One picture |
| 5 | Look at the picture, and put right what is not good | LLM, by eye | A changed `rough.json`, then back to step 3 |
| 6 | Draw the panel with the real font and engine | Code, on the PC | The panel |
| 7 | Judge | The owner | Good, or what is wrong |

Every drawing is made by Blender on the PC, by its MCP server and through
Webio. That is the goal of the owner. One ask draws more than one version, so a
round does not need many asks. The Blender in the work place of the LLM is only
for the tests of the code: two faults of 2026-12-23 came up on the PC only.

## 4. What is read in the rough

All places are in pixels of a picture 640 wide. A thing that is not drawn is
left out. It is never made up.

| No. | Key | What | Needed |
| --- | --- | --- | --- |
| 1 | `characters_order` | The names, from left to right | Yes |
| 2 | `head` | The circle of the head: middle and half width | Yes |
| 3 | `face` | Nose, mouth, middle of each eye, tip of each ear | As drawn |
| 4 | `body` | Middle of the neck, of the chest and of the belly line at the low side of the picture; each shoulder | As drawn |
| 5 | `hands` | Middle, half width, and the side that is seen: `back`, `palm` or `edge` | As drawn |
| 6 | `arms` | Elbow, or where the arm leaves the picture | As drawn |
| 7 | `tail` | Three points from the root to the tip | As drawn |
| 8 | `texts` | For each: `character`, `text`, `emojis`, `symbols`, and the box of its balloon with the point of its tail | As drawn |
| 9 | `background` | What is drawn behind, in words | As drawn |

Rows 1, 8 and 9 have the names of the form of an episode that the owner
made (`4koma_episode_schema.jsonc`), so one file can feed the other.

Each point has a `sure` of 1.0 (one clear line), 0.5 (many lines, or part
of it is hidden) or 0.2 (only a guess from the lines near it).

A word that cannot be read is written as `null` with its place. The owner is
asked for it, one time, before step 6. A guess is not put in the picture.

## 5. How each thing is decided

### 5.1 Place and size

The middle and the width of the head circle give the place and the distance.
`comic.place` puts the character there by its head. How wide the head of a
character is beside `tall` is measured one time from its model.

The camera is the same for a start in every panel: lens 53.61, looking
straight ahead. One panel has one camera for all of its characters.

### 5.2 The turn of the face and of the body

These are two things, and each is decided by itself.

| No. | Thing | From |
| --- | --- | --- |
| 1 | The face | How far the nose is from the middle of the head circle, and the line through the two eyes |
| 2 | The body | The neck, the chest and the shoulders. With none of them drawn, the body turns half as far as the face |

A body stands upright when the rough has no lean in it. It is never leaned
to bring another point nearer.

### 5.3 The pose

A pose is never made from the bare shape of the model. It starts from the
nearest past pose of the owner, and changes little.

1. The past poses are drawn one time as a sheet of small pictures, each with
   its name.
2. The one with the same work for the hands is taken: a hand at the mouth,
   arms down, arms folded, and so on. When two are alike, the one with the
   nearer turn of the body is taken.
3. The points of the rough then move the bones, within these limits.

| No. | Bones | Most change from the past pose |
| --- | --- | --- |
| 1 | Spine, chest, neck | 10 degrees |
| 2 | Head | 25 degrees |
| 3 | Shoulders | 10 degrees |
| 4 | Upper arm, lower arm | 30 degrees |
| 5 | Hand | 15 degrees, and the side that is seen stays right |
| 6 | Fingers | None. They come with the past pose |
| 7 | Tail | 45 degrees at the root, 30 after it |

When the points ask for more than that, the past pose was the wrong one.
Another is taken. When none is good, the owner is told which pose is missing.

### 5.4 The face

The eyes and the mouth are pictures of past panels. A sheet shows all of them
with their names. One pair is picked by the drawn brow, eyelid and mouth.
When none is the same, the nearest is used, and the owner is told.

### 5.5 Balloons, words and marks

The place and the size come from the rough. The shape is the past balloon
with its tail on the same side. These rules of the owner stay:

| No. | Rule |
| --- | --- |
| 1 | It is read from left to right. The first words are up, and the second down |
| 2 | Balloons do not cover each other, and no balloon covers a face |
| 3 | The tail points to the one who talks |
| 4 | A character keeps its side in all four panels |
| 5 | Words with no balloon have a white edge |

When the rough is not the same as a rule, the rough wins, and the owner is
told.

### 5.6 Ground and shade

| No. | In the rough | Ground |
| --- | --- | --- |
| 1 | A place is drawn (a room, a door, a tree) | A past ground of that place. With none, the owner is told, and the plain blue is used for now |
| 2 | Lines that come from one point | The past effect lines, with their middle at that point |
| 3 | Nothing | The plain blue |

The shade is put on by code: one step darker on the side away from the
light, with a hard edge. The light comes from the left side, up. This is not
made yet.

## 6. When not all can be true

A rough is not drawn to the size of the model. A tail may be longer than the
model has, or a hand bigger. Then the first of these wins:

| No. | What | If it cannot be reached |
| --- | --- | --- |
| 1 | The body looks natural | Nothing goes before this |
| 2 | Place, size and turn of the head | |
| 3 | The hands, and what they do | |
| 4 | The lean and the shoulders of the body | |
| 5 | Elbows | The point is let go |
| 6 | Tail | Its direction is kept, and the place of its tip is let go |

A point that is farther from the root of its limb than the limb is long is
let go before the work starts. If it stays in, it pulls the whole body.

## 7. The rounds, and when they end

Each round draws the characters, lays the rough over them, and looks at two
things. Both have to be good.

**By number** (in pixels of a picture 640 wide):

| No. | What | Limit |
| --- | --- | --- |
| 1 | Middle of the head | 6 |
| 2 | Width of the head | 5% |
| 3 | Nose, mouth, eyes | 8 |
| 4 | Middle of a hand | 8 |
| 5 | Tips of the ears | 18 |
| 6 | Lean of the body | 5 degrees |

**By eye**, on a picture of the character alone, at 1280 or wider, with no
rough on it:

| No. | Look |
| --- | --- |
| 1 | The body stands as the rough does |
| 2 | The neck is under the head, and the collar goes around it |
| 3 | Both arms are there, and come out of the shoulders |
| 4 | The right side of each hand is seen |
| 5 | No part goes through another |
| 6 | The one who looks at it knows at once what the character does and feels |

One `no` by eye is a fault, however good the numbers are.

| No. | State | What is done |
| --- | --- | --- |
| 1 | Both are good | Step 6 of section 3 |
| 2 | A number is over its limit | Read that point of the rough again, then go on |
| 3 | The eye says no | Put right the past pose, or let a point go |
| 4 | The same fault is there after 3 rounds | Take another past pose |
| 5 | 8 rounds | Stop, show the best, and say what is still wrong |

## 8. Faults and what is done

| No. | When | What is done |
| --- | --- | --- |
| 1 | No head circle can be read | Stop, and ask the owner |
| 2 | A character has no model | Stop, and say which |
| 3 | A head is cut by the side of the picture | The circle is filled in from the part that is seen, with `sure` 0.5 |
| 4 | A character is seen from behind | The face is left out. The ears and the body give the turn |
| 5 | One character hides part of another | The hidden points are left out |
| 6 | A character holds a thing (flowers, a bowl) | The thing has to have a model. With none, the owner is told |
| 7 | The words do not go in the balloon | `B012`. The letters are made smaller, down to 80%. Then the owner is told |
| 8 | Two characters need cameras that are not the same | One camera, and the one in front is made right first |

## 9. The operations

To be made in `ops/rough_ops.py`, on the same base as the others.

| No. | Name | What it does |
| --- | --- | --- |
| 1 | `rough.sheet` | Draws all past poses, or all eyes and mouths, as one sheet with names |
| 2 | `rough.fit` | Takes `rough.json`, gives the numbers of `panel.json`, and says how far each point is |
| 3 | `rough.over` | Draws the character alone, and with the rough over it |

`rough.fit` makes the sum of the squares of all gaps small. Each gap is
weighed by `sure`. The way back to the past pose is weighed by the limits of
5.3, and the limits are never passed.

`comic.call` puts away the pose that a model has in it, so nothing of an old
panel comes in without a word.

## 10. Tests

| No. | Test | Good when |
| --- | --- | --- |
| 1 | A small model is put in a known pose, its points are taken, and `rough.fit` gets them | The same numbers come back, to 1 degree |
| 2 | The same, with a tail tip that is too far | The body does not move |
| 3 | A change over a limit is asked for | The bone stops at the limit, and it is told |
| 4 | A point is left out | No fault, and the past pose stays there |
| 5 | The rough of a real panel | The owner says it is good |

Row 5 is done with panels whose finished picture is not opened till the end.

## 11. The order of the work

| No. | Panel | What is new in it |
| --- | --- | --- |
| 1 | One character, no thing in the hands (#96 panel 2) | Section 5.1 to 5.5 |
| 2 | Two characters (#96 panel 3) | Emily, and one camera for two |
| 3 | All four panels of #96 | Sides that are kept, grounds, shade |
| 4 | A rough that has no finished comic yet | The real use |

The next row starts only when the owner says that the one before it is good.

## 12. What the first try taught

#96 panel 2 was tried on 2026-12-23, before this paper. The owner failed it.
The numbers were near the rough, and the picture was still bad.

| No. | What was wrong | Why | Rule |
| --- | --- | --- | --- |
| 1 | The body leaned 20 degrees to one side | The tail of the rough is longer than that of the model, and pulled the body | 5.2, 6 |
| 2 | One arm was lost behind the body, and the neck was not under the head | The pose was made from the bare shape | 5.3 |
| 3 | It was shown as good | Only the numbers were looked at | 7, by eye |

A second try from a past pose, with the tail let go, has an upright body
(2.8 degrees), both arms, and the neck under the head. The owner has not
judged it yet. Both tries were made with no Webio, which is not the way of
section 3.

The numbers of the second try, to go on from. The past pose under them is
that of Orange in #97 panel 2. The camera is at 0, -4, 0.6 and looks straight
ahead. The head is at 1231.9, 914.2 with `tall` 287.4, `face` -18.18, `nod` 2.22 and
`tilt` -2.81, in a picture 1920 wide.

| No. | Bone | Turns: heading, pitch, bank |
| --- | --- | --- |
| 1 | `Spine` | -3.54, -9.41, 0.25 |
| 2 | `Chest` | -2.75, 1.71, 0.45 |
| 3 | `Neck` | -1.47, 1.22, -1.8 |
| 4 | `Head` | -0.21, 7.87, -5.25 |
| 5 | `RightUpperArm` | 17.17, -13.37, 46.43 |
| 6 | `RightLowerArm` | 98.65, -7.42, -21.62 |
| 7 | `RightHand` | 146.71, -79.05, -119.0 |
| 8 | `LeftUpperArm` | -18.38, -29.49, -44.09 |
| 9 | `LeftLowerArm` | -32.06, 5.08, -40.16 |
| 10 | `TailBase` | -76.97, 35.5, 6.63 |
| 11 | `TailCenter` | -0.93, 6.7, -8.08 |
| 12 | `TailMid` | -1.95, -1.35, 1.69 |
| 13 | `TailTop` | -0.23, 4.7, -0.0 |

## 13. Open points

| No. | Point | Now |
| --- | --- | --- |
| 1 | The side of the mark of the studio | The owner chose the right side, down (2026-11-30). In #97 panel 2 it is on the left. It is not known if that is by hand, for each panel |
| 2 | The light for the shade | Read from one panel only |
| 3 | The things that are held | No model of flowers or of a bowl was looked for yet |
| 4 | The past poses of comics other than #97 | Not read yet |

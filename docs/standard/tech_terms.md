# Technical Terms

> The one place where the technical terms are given their sense.
> The writing standard turns off the simple-word rule only for words in this
> list. If a term is not here, do not use it in a document — add it here first.
> The sense of each term is given in simple words, so a reader whose first
> language is not English, and an agent too, can take it in.

Each entry has a short sense, and where it helps, a note on how the term is
used in real work. This list is tuned to this repository: it keeps the terms
that any repository needs, and adds the terms of 3D character and motion work.

---

## Version control (Git)

**repository** — The place where all the files of a project are kept, together
with the full record of their changes over time. Often said in the short form
"repo".

**commit** — To put a set of changes into the record of the repository, as one
step with a note on what changed. Also the name of that one saved step.
*In use: each commit is one point you can come back to later.*

**push** — To send the commits made on your own machine up to the shared
repository, so others (and agents) get them too.

**pull** — To get the newest commits from the shared repository down to your
own machine.

**clone** — To make a full copy of a repository onto a machine for the first
time.

**branch** — A line of commits that goes its own way, apart from the main line,
so work can go on without touching the main line. The main line is often named
`master` or `main`.

**merge** — To bring the commits of one branch into another branch.

**PAT** — Short for "personal access token". A secret key that lets a tool act
on a repository in your name, without a password each time.
*In use: keep it out of the repository; never commit it.*

---

## Language models and agents

**LLM** — Short for "large language model". A model that takes in words and
gives back words. It is not sure or fixed: the same input may give a different
output. For this reason its work is kept to judgment, not to sure steps.

**agent** — An LLM set up to do work on its own: it reads, it makes a choice,
it takes an act (such as running a tool), and it goes on by steps toward an
end.

**model** — One named LLM among the many (for example, one may be fast and
cheap, another slow and strong). The agent may be told which model to use, and
this may be changed.

**prompt** — The words given to an LLM to set it to work.

---

## Programs and interfaces

**CLI** — Short for "command-line interface". A program run by typing a line,
not by clicking. It does one clear thing and gives a clear result, the same way
each time.

**API** — Short for "application programming interface". A fixed way for one
program to ask another program (or a web service) to do something or give data.

**Blender** — A free program for making 3D things: shapes, characters, and
their movement. The tools in this repository run inside it.

**Python** — The language the tools in this repository are written in. Blender
runs Python, so the tools drive Blender by code, not by hand.

---

## 3D characters

**mesh** — The surface of a 3D thing: many small flat faces joined at their
edges to make a shape. It is what the eye sees.

**rig** — The set of bones put inside a mesh so it can be moved. Move a bone
and the mesh near it moves with it.

**bone** — One movable part of a rig. Bones are joined in a tree (for example,
the hand bone hangs off the arm bone), so moving one moves the ones below it.

**rest pose** — The still pose a rig has before any movement is put on it, with
each bone at its start point. All movement is measured from here.

**texture** — A flat picture laid over a mesh to give its colour and look. The
same mesh with a new texture reads as a new character.

**base mesh** — A plain mesh made to be the start point for many characters.
New characters come from it by a new texture and a few new parts, not by a new
mesh each time.

**humanoid** — A rig shape with the bones of a person (hips, spine, arms,
legs), named in the way a game engine looks for, so its movement can be read
by the engine.

---

## Motion

**motion** — The change of a rig's pose over time. A walk and a run are
motions.

**key pose** — One pose set at one point in time. A motion is built from a few
key poses; the frames between them are filled in from those.

**frame** — One still step of time in a motion. Many frames played in order
give movement. Their rate is the frames shown each second.

**cycle motion** — A motion that repeats with no seam, such as a walk or a run:
the last frame leads back into the first.

**one-shot motion** — A motion that plays once and does not repeat, such as a
hit or a jump. It has a start and an end, not a loop.

**FBX** — A file kind that holds a mesh, its rig, and its motion together, so
the work made in Blender can be taken into a game engine.

---

## How to keep this list

- One term, one sense. Give the sense in one place only — here.
- Keep the sense in simple words, by the writing standard.
- Add a term **before** it is first used in any document.
- When a term is no longer used anywhere, it may be taken out.

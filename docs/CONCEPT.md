# movio Concept

movio makes the characters and their motion for STUDIO MeowToon. It is the
name proposed for this repository, which is now called `blender-tools`. Every
work the studio shows the world, a game, a short, or a scene, has a character
in it. movio builds that character and gives it motion. This note keeps the
plan, so the work can start again after any stop.

## Role in the stack

Each repository in the studio owns one question. movio owns the actor.

+ germio owns what: the framework that drives how a game goes.
+ briko owns where: the tool that lays out a scene from blocks.
+ animo owns why: the core that chooses what a character wants.
+ signo owns sound.
+ stemic is the game that proves the framework.
+ movio owns who: the actor that moves on top of all of these.

A game plan means nothing until an actor walks through it. movio gives that
actor.

```mermaid
flowchart TD
    movio[movio: the actor] --> stemic[stemic: the game]
    germio[germio: what] --> stemic
    briko[briko: where] --> stemic
    animo[animo: why] --> stemic
    signo[signo: sound] --> stemic
```

## Pete, the base actor

Pete is a grey doll. The grey is the point, not a gap to fill. Pete is the
base mesh and the rig that every other character comes from. To make a new
character, you give Pete a new texture and a few new parts. You do not build a
new mesh each time.

Three old ideas guide this.

+ A plain body that can turn into any character.
+ A doll or a machine that still holds the lead part, and that people come to
  like.
+ The same body used again across many works, told apart by its colour, so one
  actor grows into a name people know.

Because Pete is the shared base, one motion made once fits every character.
Orange and the other named characters are the skins. Pete is the body under
them.

## Motion policy

The walk, the run, and other motions are meant to be sold. That one fact sets
a hard rule: a reference motion may be looked at, but it may not be put into a
work that ships or sells. The free motion sets let you bake motion into a
game, but they do not let you sell the motion itself, even after you change
its form. So Pete's motion is made from nothing but our own hands.

The look aims at the feel of the old Nintendo 64 and PlayStation games. That
aim helps us. Motion in those games was made by hand with few key poses, not
from real people. So a true-to-life look is not the goal, and not wanted. A
small set of clear key poses reads as right. This fits the engine already in
this repository, where the breathing motion is made from a few numbers per
bone, not by hand.

## Existing foundation

This repository already holds the parts a motion system needs. That is why the
plan goes on from here, not from zero.

+ The rig uses humanoid bone names, so a game engine can read its motion.
+ The breathing motion is made from a few numbers per bone.
+ There is a way to load a pose from an outside file while the tool runs.
+ There is a rename step and a character list, proven on two characters, that
  makes a new actor cheap to add.

The walk and the run grow from the breathing motion, with wider swing and more
rise and fall at the hips. A block-break motion is a one-shot motion, not a
cycle motion, so it goes on the outside-pose path, not the cycle path.

## Next step

Look at a reference walk only to learn its timing and its shape. Then make a
simple walk in the old-game feel, set as a few key poses per bone, in the way
the engine already works. The breathing numbers already in the engine give the
rig's own scale and sign, so the first numbers have a ground and are not a
guess.

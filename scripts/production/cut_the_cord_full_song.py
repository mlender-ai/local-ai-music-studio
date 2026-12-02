"""Cut The Cord — Full-Song Native YuE2 Arrangement & Continuation Pipeline.

Preserves 0:00–57.66s of 04_Just_RefDNA_v2_VocalRock_Verse1.wav BIT-EXACT (SHA-256 verified),
then performs a structured 2-stage native Metal continuation:
  - Stage 1 (58.88s -> ~1:55): Stripped-back Verse 2 groove -> Pre-Chorus ramp -> Explosive Chorus 2 -> Turnaround
  - Stage 2 (~1:52 -> ~2:55): Vocal+Drums Bridge Breakdown -> Motif-Based Guitar Solo -> Final Chorus -> Iconic Riff Outro & Natural Ending
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import time
from pathlib import Path

import numpy as np
import soundfile as sf

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.yue2_studio import (
    YuE2EditingEngine,
    YuE2StudioStore,
    sha256_file,
    verify_protected_regions,
)

SRC_CTC_PROJECT = REPO_ROOT / "outputs" / "exports" / "Phase060_YuE2_Native_Studio" / "cut_the_cord_project"
OUT_DIR = REPO_ROOT / "outputs" / "exports" / "Cut_The_Cord_Full_Song"

STAGE1_STYLE = (
    "British, English, 1995 raw urgent alternative rock and post-punk rock band studio recording, "
    "172 BPM, 4/4, G minor, dynamic contrast: stripped-back Verse 2 with dry punchy live rock drums, "
    "growling bass, and frantic raw high-tenor British male vocal with sparse guitar space, "
    "exploding back into twin distorted chromatic electric guitars for Chorus 2"
)

STAGE1_LYRICS = """[Intro]

[Verse 1]
You built the cage and swallowed the key
Blaming the glass for the cracks you see
Every warning hangs in the wire
While you pour cold oil on your own small fire

[Chorus]
Cut the cord and watch it spin
You let the static crawl right in
Cut the cord and watch it fall
Nobody pushed you against the wall

[Verse 2]
You painted rust across the door
And swore the ceiling was the floor
Every alibi is wearing thin
You talk in circles till you cave right in
Count the sparks along the floor
You keep on kicking at an open door

[Chorus]
Cut the cord and watch it spin
You let the static crawl right in
Cut the cord and watch it fall
Nobody pushed you against the wall
"""

# Stage 1 ABC ends right after Chorus 2 turnaround — ZERO [Guitar Solo] or [Final Chorus] yet,
# and V:Ins = z8 across Verse 2 bars 1-8 so YuE2 immediately drops guitar & starts Verse 2 vocals at 1:00!
STAGE1_ABC = """X:1
T:Cut The Cord
M:4/4
L:1/8
Q:1/4=172
V:Vocal
V:Ins
K:Gm
% intro
V:Vocal
z8 | z8 | z8 | z8 |
V:Ins
"Gm" G2 GD G2 GD | "Gb" ^F2 ^FD ^F2 ^FD | "F" F2 FC F2 FC | "Eb" E2 EB, E2 EB, |
% intro
V:Vocal
z8 | z8 | z8 | z8 |
V:Ins
"Gm" g2 gd g2 fg | "Ebaug" g2 ^f=e d2 cB | "Dbdim" _d2 cB A2 GF | "D" ^F2 GA d2 z2 |
% verse
V:Vocal
"Gm" z2 d2 d2 cB | "F" c2 A2 z4 | "Eb" z2 B2 B2 AG | "D" A2 ^F2 z4 |
V:Ins
"Gm" G2 z2 z2 d2 | "F" F2 z2 z2 c2 | "Eb" E2 z2 z2 B2 | "D" D2 z2 z2 A2 |
V:Vocal
"Gm" z2 d2 e2 dc | "Gb" ^c2 ^A2 z4 | "F" z2 c2 d2 cB | "Eb" B2 G2 z4 |
V:Ins
"Gm" G2 z2 d2 z2 | "Gb" ^F2 z2 ^c2 z2 | "F" F2 z2 c2 z2 | "Eb" E2 z2 B2 z2 |
% chorus
V:Vocal
"Gm" g2 g2 f2 d2 | "Eb" e2 e2 d2 B2 | "F" f2 f2 e2 c2 | "D" d4 z4 |
V:Ins
"Gm" g2 gg d2 gd | "Eb" e2 ee B2 eB | "F" f2 ff c2 fc | "D" d2 dd A2 dA |
V:Vocal
"Gm" g2 a2 g2 f2 | "Ebaug" g2 ^f2 d2 B2 | "Eb" e2 f2 e2 d2 | "D" d4 z4 |
V:Ins
"Gm" g2 gg a2 gf | "Ebaug" g2 ^f2 d2 B2 | "Eb" e2 ee f2 ed | "D" d2 dd ^f2 a2 |
% interlude
V:Vocal
z8 | z8 | z8 | z8 |
V:Ins
"Gm" g2 gd g2 fg | "Gb" ^f2 ^fd ^f2 e^f | "F" f2 fc f2 ef | "Eb" e2 eB e2 de |
V:Vocal
z8 | z8 | z8 | z8 |
V:Ins
"Gm" G2 GD G2 GD | "Gb" ^F2 ^FD ^F2 ^FD | "F" F2 FC F2 FC | "D" ^F2 GA d2 z2 |
% verse
V:Vocal
"Gm" z2 d2 d2 cB | "F" c2 A2 z4 | "Eb" z2 B2 B2 AG | "D" A2 ^F2 z4 |
V:Ins
z8 | z8 | z8 | z8 |
V:Vocal
"Gm" z2 d2 e2 dc | "Gb" ^c2 ^A2 z4 | "F" z2 c2 d2 cB | "Eb" B2 G2 z4 |
V:Ins
z8 | z8 | z8 | z8 |
V:Vocal
"Gm" z2 d2 d2 cB | "F" c2 A2 z2 G2 | "Eb" B2 B2 c2 BG | "D" A4 z4 |
V:Ins
"Gm" G2 z4 d2 | "F" F2 z4 c2 | "Eb" E2 z4 B2 | "D" D2 DD ^F2 A2 |
V:Vocal
"Ab" z2 e2 e2 dc | "G" d2 B2 z2 G2 | "Dbdim" _d2 c2 B2 A2 | "D" d4 z4 |
V:Ins
"Ab" _A2 _A_A e2 _A2 | "G" G2 GG d2 G2 | "Dbdim" _D2 _D_D _A2 _D2 | "D" D2 z6 |
% chorus
V:Vocal
"Gm" g2 g2 f2 d2 | "Eb" e2 e2 d2 B2 | "F" f2 f2 e2 c2 | "D" d4 z4 |
V:Ins
"Gm" g2 gg d2 gd | "Eb" e2 ee B2 eB | "F" f2 ff c2 fc | "D" d2 dd A2 dA |
V:Vocal
"Gm" g2 a2 g2 f2 | "Ebaug" g2 ^f2 d2 B2 | "Eb" e2 f2 e2 d2 | "D" d4 z4 |
V:Ins
"Gm" g2 gg a2 gf | "Ebaug" g2 ^f2 d2 B2 | "Eb" e2 ee f2 ed | "D" d2 dd ^f2 a2 |
V:Vocal
"Gm" g2 g2 f2 d2 | "Eb" e2 e2 d2 B2 | "F" c2 d2 c2 A2 | "Gm" G6 z2 |
V:Ins
"Gm" g2 gg d2 gd | "Eb" e2 ee B2 eB | "F" f2 ff c2 fc | "Gm" g4 z4 |
"""


FULL_STYLE = (
    "British, English, 1995 raw urgent alternative rock and post-punk rock band studio recording, "
    "172 BPM, 4/4, G minor, chromatic descending twin distorted electric guitars, "
    "slamming live rock drums, growling electric bass, frantic urgent high-tenor British male rock vocal, "
    "dynamic arrangement with stripped-back drum-and-vocal breakdown and explosive full-band choruses"
)

FULL_LYRICS = """[Intro]

[Verse 1]
You built the cage and swallowed the key
Blaming the glass for the cracks you see
Every warning hangs in the wire
While you pour cold oil on your own small fire

[Chorus]
Cut the cord and watch it spin
You let the static crawl right in
Cut the cord and watch it fall
Nobody pushed you against the wall

[Interlude]

[Verse 2]
You painted rust across the door
And swore the ceiling was the floor
Every alibi is wearing thin
You talk in circles till you cave right in
Count the sparks along the floor
You keep on kicking at an open door

[Chorus]
Cut the cord and watch it spin
You let the static crawl right in
Cut the cord and watch it fall
Nobody pushed you against the wall

[Bridge]
Hands off the wire, step back from the edge
You hear the hum inside your head
No one is coming to pull you out
Pull it down, tear it out!

[Guitar Solo]

[Chorus]
Cut the cord and watch it spin
You let the static crawl right in
Cut the cord and watch it fall
Nobody pushed you against the wall
Cut the cord! Cut the cord!
Watch it spin and watch it fall!

[Outro]
"""

# Stage 2 FULL_ABC matches the ACTUAL 101.0s audio timeline of song_36832a9b39 to within 0.5s:
#   Intro (12 bars) + Verse 1 (8) + Chorus 1 (8) + Interlude (24) + Verse 2 (12) + Chorus 2 (8) = 72 bars (100.5s!)
#   Then appends: Bridge (16) + Guitar Solo (12) + Final Chorus (16) + Outro (12) = 56 bars (78.1s) -> ~2:59 total!
FULL_ABC = """X:1
T:Cut The Cord
M:4/4
L:1/8
Q:1/4=172
V:Vocal
V:Ins
K:Gm
% intro
V:Vocal
z8 | z8 | z8 | z8 |
V:Ins
"Gm" G2 GD G2 GD | "Gb" ^F2 ^FD ^F2 ^FD | "F" F2 FC F2 FC | "Eb" E2 EB, E2 EB, |
V:Vocal
z8 | z8 | z8 | z8 |
V:Ins
"Gm" g2 gd g2 fg | "Ebaug" g2 ^f=e d2 cB | "Dbdim" _d2 cB A2 GF | "D" ^F2 GA d2 z2 |
V:Vocal
z8 | z8 | z8 | z8 |
V:Ins
"Gm" G2 GD G2 GD | "Gb" ^F2 ^FD ^F2 ^FD | "F" F2 FC F2 FC | "D" ^F2 GA d2 z2 |
% verse
V:Vocal
"Gm" z2 d2 d2 cB | "F" c2 A2 z4 | "Eb" z2 B2 B2 AG | "D" A2 ^F2 z4 |
V:Ins
"Gm" G2 z2 z2 d2 | "F" F2 z2 z2 c2 | "Eb" E2 z2 z2 B2 | "D" D2 z2 z2 A2 |
V:Vocal
"Gm" z2 d2 e2 dc | "Gb" ^c2 ^A2 z4 | "F" z2 c2 d2 cB | "Eb" B2 G2 z4 |
V:Ins
"Gm" G2 z2 d2 z2 | "Gb" ^F2 z2 ^c2 z2 | "F" F2 z2 c2 z2 | "Eb" E2 z2 B2 z2 |
% chorus
V:Vocal
"Gm" g2 g2 f2 d2 | "Eb" e2 e2 d2 B2 | "F" f2 f2 e2 c2 | "D" d4 z4 |
V:Ins
"Gm" g2 gg d2 gd | "Eb" e2 ee B2 eB | "F" f2 ff c2 fc | "D" d2 dd A2 dA |
V:Vocal
"Gm" g2 a2 g2 f2 | "Ebaug" g2 ^f2 d2 B2 | "Eb" e2 f2 e2 d2 | "D" d4 z4 |
V:Ins
"Gm" g2 gg a2 gf | "Ebaug" g2 ^f2 d2 B2 | "Eb" e2 ee f2 ed | "D" d2 dd ^f2 a2 |
% interlude
V:Vocal
z8 | z8 | z8 | z8 |
V:Ins
"Gm" g2 gd g2 fg | "Gb" ^f2 ^fd ^f2 e^f | "F" f2 fc f2 ef | "Eb" e2 eB e2 de |
V:Vocal
z8 | z8 | z8 | z8 |
V:Ins
"Gm" g2 a2 b2 ag | "Eb" e2 f2 g2 fe | "F" f2 g2 a2 gf | "D" d2 ^f2 a2 d2 |
V:Vocal
z8 | z8 | z8 | z8 |
V:Ins
"Gm" g2 gd g2 fg | "Gb" ^f2 ^fd ^f2 e^f | "F" f2 fc f2 ef | "Eb" e2 eB d2 cB |
V:Vocal
z8 | z8 | z8 | z8 |
V:Ins
"Gm" G2 GD G2 GD | "Gb" ^F2 ^FD ^F2 ^FD | "F" F2 FC F2 FC | "Eb" E2 EB, E2 EB, |
V:Vocal
z8 | z8 | z8 | z8 |
V:Ins
"Gm" G2 GD G2 GD | "Gb" ^F2 ^FD ^F2 ^FD | "F" F2 FC F2 FC | "D" ^F2 GA d2 z2 |
V:Vocal
z8 | z8 | z8 | z8 |
V:Ins
"Gm" g2 gd g2 fg | "Gb" ^f2 ^fd ^f2 e^f | "F" f2 fc f2 ef | "D" d2 dd ^f2 a2 |
% verse
V:Vocal
"Gm" z2 d2 d2 cB | "F" c2 A2 z4 | "Eb" z2 B2 B2 AG | "D" A2 ^F2 z4 |
V:Ins
"Gm" G2 z6 | "F" F2 z6 | "Eb" E2 z6 | "D" D2 z4 A2 |
V:Vocal
"Gm" z2 d2 e2 dc | "Gb" ^c2 ^A2 z4 | "F" z2 c2 d2 cB | "Eb" B2 G2 z4 |
V:Ins
"Gm" G2 z6 | "Gb" ^F2 z6 | "F" F2 z6 | "Eb" E2 z4 B2 |
V:Vocal
"Ab" z2 e2 e2 dc | "G" d2 B2 z2 G2 | "Dbdim" _d2 c2 B2 A2 | "D" d4 z4 |
V:Ins
"Ab" _A2 _A_A e2 _A2 | "G" G2 GG d2 G2 | "Dbdim" _D2 _D_D _A2 _D2 | "D" D2 z6 |
% chorus
V:Vocal
"Gm" g2 g2 f2 d2 | "Eb" e2 e2 d2 B2 | "F" f2 f2 e2 c2 | "D" d4 z4 |
V:Ins
"Gm" g2 gg d2 gd | "Eb" e2 ee B2 eB | "F" f2 ff c2 fc | "D" d2 dd A2 dA |
V:Vocal
"Gm" g2 a2 g2 f2 | "Ebaug" g2 ^f2 d2 B2 | "Eb" e2 f2 e2 d2 | "D" d4 z4 |
V:Ins
"Gm" g2 gg a2 gf | "Ebaug" g2 ^f2 d2 B2 | "Eb" e2 ee f2 ed | "D" d2 dd ^f2 a2 |
% bridge
V:Vocal
"Gm" z2 d2 d2 z2 | "Gm" d2 c2 B2 z2 | "Eb" z2 B2 B2 AG | "D" A2 ^F2 z4 |
V:Ins
"Gm" G2 z6 | "Gm" G2 z6 | "Eb" E2 z6 | "D" D2 z4 A2 |
V:Vocal
"Gm" z2 d2 e2 dc | "F" c2 A2 z4 | "Eb" z2 B2 c2 d2 | "D" d4 z4 |
V:Ins
"Gm" G2 z6 | "F" F2 z6 | "Eb" E2 z6 | "D" D2 z6 |
V:Vocal
"Gm" z2 d2 d2 cB | "F" c2 A2 z2 G2 | "Eb" B2 B2 c2 d2 | "D" d4 z4 |
V:Ins
"Gm" G2 GG d2 G2 | "F" F2 FF c2 F2 | "Eb" E2 EE B2 E2 | "D" D2 DD ^F2 A2 |
V:Vocal
"Eb" e2 e2 f2 g2 | "F" f2 f2 g2 a2 | "Gb" ^f2 ^f2 g2 a2 | "D" a4 d4 |
V:Ins
"Eb" E2 EE B2 EE | "F" F2 FF c2 FF | "Gb" ^F2 ^F^F ^c2 ^F^F | "D" D2 DD ^F2 A2 |
% guitar solo
V:Vocal
z8 | z8 | z8 | z8 |
V:Ins
"Gm" g2 gd g2 fg | "Gb" ^f2 ^fd ^f2 e^f | "F" f2 fc f2 ef | "Eb" e2 eB d2 cB |
V:Vocal
z8 | z8 | z8 | z8 |
V:Ins
"Gm" g2 a2 b2 ag | "Ebaug" g2 ^f2 a2 ^fd | "Eb" e2 f2 g2 fe | "D" d2 ^f2 a2 d'2 |
V:Vocal
z8 | z8 | z8 | z8 |
V:Ins
"Gm" b2 ag g2 fd | "Eb" e2 fg e2 dB | "F" f2 ga f2 ec | "D" d2 dd ^f2 a2 |
% chorus
V:Vocal
"Gm" g2 g2 f2 d2 | "Eb" e2 e2 d2 B2 | "F" f2 f2 e2 c2 | "D" d4 z4 |
V:Ins
"Gm" g2 gg d2 gd | "Eb" e2 ee B2 eB | "F" f2 ff c2 fc | "D" d2 dd A2 dA |
V:Vocal
"Gm" g2 a2 g2 f2 | "Ebaug" g2 ^f2 d2 B2 | "Eb" e2 f2 e2 d2 | "D" d4 z4 |
V:Ins
"Gm" g2 gg a2 gf | "Ebaug" g2 ^f2 d2 B2 | "Eb" e2 ee f2 ed | "D" d2 dd ^f2 a2 |
V:Vocal
"Gm" g2 g2 f2 d2 | "Eb" e2 e2 d2 B2 | "F" f2 f2 e2 c2 | "D" d4 z4 |
V:Ins
"Gm" g2 gg d2 gd | "Eb" e2 ee B2 eB | "F" f2 ff c2 fc | "D" d2 dd A2 dA |
V:Vocal
"Gm" b2 b2 a2 g2 | "Eb" g2 g2 f2 e2 | "F" f2 g2 a2 f2 | "Gm" g6 z2 |
V:Ins
"Gm" g2 gg b2 ag | "Eb" e2 ee g2 fe | "F" f2 ff a2 gf | "Gm" g2 gg d2 gd |
% outro
V:Vocal
z8 | z8 | z8 | z8 |
V:Ins
"Gm" G2 GD G2 GD | "Gb" ^F2 ^FD ^F2 ^FD | "F" F2 FC F2 FC | "Eb" E2 EB, E2 EB, |
V:Vocal
z8 | z8 | z8 | z8 |
V:Ins
"Gm" g2 gd g2 fg | "Gb" ^f2 ^fd ^f2 e^f | "F" f2 fc f2 ef | "Eb" e2 eB d2 cB |
V:Vocal
z8 | z8 | z8 | z8 |
V:Ins
"Gm" G2 GD G2 GD | "Ebaug" g2 ^f=e d2 cB | "D" ^F2 GA d2 A2 | "Gm" G2 z6 |
"""

# Keep FULL_LYRICS aligned with STAGE1_LYRICS (without extra [Interlude] tag)
FULL_LYRICS = (
    STAGE1_LYRICS.rstrip()
    + """

[Bridge]
Hands off the wire, step back from the edge
You hear the hum inside your head
No one is coming to pull you out
Pull it down, tear it out!

[Guitar Solo]

[Chorus]
Cut the cord and watch it spin
You let the static crawl right in
Cut the cord and watch it fall
Nobody pushed you against the wall
Cut the cord! Cut the cord!
Watch it spin and watch it fall!

[Outro]
"""
)

# Legacy placeholder removed
_UNUSED_OLD_ABC = """X:1
T:Cut The Cord
M:4/4
L:1/8
Q:1/4=172
V:Vocal
V:Ins
K:Gm
% intro
V:Vocal
z8 | z8 | z8 | z8 |
V:Ins
"Gm" G2 GD G2 GD | "Gb" ^F2 ^FD ^F2 ^FD | "F" F2 FC F2 FC | "Eb" E2 EB, E2 EB, |
% intro
V:Vocal
z8 | z8 | z8 | z8 |
V:Ins
"Gm" g2 gd g2 fg | "Ebaug" g2 ^f=e d2 cB | "Dbdim" _d2 cB A2 GF | "D" ^F2 GA d2 z2 |
V:Vocal
z8 | z8 | z8 | z8 |
V:Ins
"Gm" G2 GD G2 GD | "Gb" ^F2 ^FD ^F2 ^FD | "F" F2 FC F2 FC | "D" ^F2 GA d2 z2 |
% verse
V:Vocal
"Gm" z2 d2 d2 cB | "F" c2 A2 z4 | "Eb" z2 B2 B2 AG | "D" A2 ^F2 z4 |
V:Ins
"Gm" G2 z2 z2 d2 | "F" F2 z2 z2 c2 | "Eb" E2 z2 z2 B2 | "D" D2 z2 z2 A2 |
V:Vocal
"Gm" z2 d2 e2 dc | "Gb" ^c2 ^A2 z4 | "F" z2 c2 d2 cB | "Eb" B2 G2 z4 |
V:Ins
"Gm" G2 z2 d2 z2 | "Gb" ^F2 z2 ^c2 z2 | "F" F2 z2 c2 z2 | "Eb" E2 z2 B2 z2 |
% chorus
V:Vocal
"Gm" g2 g2 f2 d2 | "Eb" e2 e2 d2 B2 | "F" f2 f2 e2 c2 | "D" d4 z4 |
V:Ins
"Gm" g2 gg d2 gd | "Eb" e2 ee B2 eB | "F" f2 ff c2 fc | "D" d2 dd A2 dA |
V:Vocal
"Gm" g2 a2 g2 f2 | "Ebaug" g2 ^f2 d2 B2 | "Eb" e2 f2 e2 d2 | "D" d4 z4 |
V:Ins
"Gm" g2 gg a2 gf | "Ebaug" g2 ^f2 d2 B2 | "Eb" e2 ee f2 ed | "D" d2 dd ^f2 a2 |
% interlude
V:Vocal
z8 | z8 | z8 | z8 |
V:Ins
"Gm" g2 gd g2 fg | "Gb" ^f2 ^fd ^f2 e^f | "F" f2 fc f2 ef | "Eb" e2 eB e2 de |
V:Vocal
z8 | z8 | z8 | z8 |
V:Ins
"Gm" g2 a2 b2 ag | "Eb" e2 f2 g2 fe | "F" f2 g2 a2 gf | "D" d2 ^f2 a2 d2 |
V:Vocal
z8 | z8 | z8 | z8 |
V:Ins
"Gm" G2 GD G2 GD | "Gb" ^F2 ^FD ^F2 ^FD | "F" F2 FC F2 FC | "D" ^F2 GA d2 z2 |
% verse
V:Vocal
"Gm" z2 d2 d2 cB | "F" c2 A2 z4 | "Eb" z2 B2 B2 AG | "D" A2 ^F2 z4 |
V:Ins
"Gm" G2 z6 | "F" F2 z6 | "Eb" E2 z6 | "D" D2 z4 A2 |
V:Vocal
"Gm" z2 d2 e2 dc | "Gb" ^c2 ^A2 z4 | "F" z2 c2 d2 cB | "Eb" B2 G2 z4 |
V:Ins
"Gm" G2 z6 | "Gb" ^F2 z6 | "F" F2 z6 | "Eb" E2 z4 B2 |
V:Vocal
"Gm" z2 d2 d2 cB | "F" c2 A2 z2 G2 | "Eb" B2 B2 c2 BG | "D" A4 z4 |
V:Ins
"Gm" G2 GG d2 cB | "F" F2 FF c2 BA | "Eb" E2 EE B2 AG | "D" D2 DD ^F2 A2 |
V:Vocal
"Ab" z2 e2 e2 dc | "G" d2 B2 z2 G2 | "Dbdim" _d2 c2 B2 A2 | "D" d4 z4 |
V:Ins
"Ab" _A2 _A_A e2 _A2 | "G" G2 GG d2 G2 | "Dbdim" _D2 _D_D _A2 _D2 | "D" D2 z2 z4 |
% chorus
V:Vocal
"Gm" g2 g2 f2 d2 | "Eb" e2 e2 d2 B2 | "F" f2 f2 e2 c2 | "D" d4 z4 |
V:Ins
"Gm" g2 gg d2 gd | "Eb" e2 ee B2 eB | "F" f2 ff c2 fc | "D" d2 dd A2 dA |
V:Vocal
"Gm" g2 a2 g2 f2 | "Ebaug" g2 ^f2 d2 B2 | "Eb" e2 f2 e2 d2 | "D" d4 z4 |
V:Ins
"Gm" g2 gg a2 gf | "Ebaug" g2 ^f2 d2 B2 | "Eb" e2 ee f2 ed | "D" d2 dd ^f2 a2 |
V:Vocal
"Gm" g2 g2 f2 d2 | "Eb" e2 e2 d2 B2 | "F" c2 d2 c2 A2 | "Gm" G6 z2 |
V:Ins
"Gm" g2 gg d2 gd | "Eb" e2 ee B2 eB | "F" f2 ff c2 fc | "Gm" g4 z4 |
% bridge
V:Vocal
"Gm" z2 d2 d2 z2 | "Gm" d2 c2 B2 z2 | "Eb" z2 B2 B2 AG | "D" A2 ^F2 z4 |
V:Ins
z8 | z8 | z8 | z8 |
V:Vocal
"Gm" z2 d2 e2 dc | "F" c2 A2 z4 | "Eb" z2 B2 c2 d2 | "D" d4 z4 |
V:Ins
z8 | z8 | z8 | z8 |
V:Vocal
"Eb" e2 e2 f2 g2 | "F" f2 f2 g2 a2 | "Gb" ^f2 ^f2 g2 a2 | "D" a4 d4 |
V:Ins
"Eb" E2 EE B2 EE | "F" F2 FF c2 FF | "Gb" ^F2 ^F^F ^c2 ^F^F | "D" D2 DD ^F2 A2 |
% guitar solo
V:Vocal
z8 | z8 | z8 | z8 |
V:Ins
"Gm" g2 gd g2 fg | "Gb" ^f2 ^fd ^f2 e^f | "F" f2 fc f2 ef | "Eb" e2 eB d2 cB |
V:Vocal
z8 | z8 | z8 | z8 |
V:Ins
"Gm" g2 a2 b2 ag | "Ebaug" g2 ^f2 a2 ^fd | "Eb" e2 f2 g2 fe | "D" d2 ^f2 a2 d'2 |
V:Vocal
z8 | z8 | z8 | z8 |
V:Ins
"Gm" b2 ag g2 fd | "Eb" e2 fg e2 dB | "F" f2 ga f2 ec | "D" d2 dd ^f2 a2 |
% chorus
V:Vocal
"Gm" g2 g2 f2 d2 | "Eb" e2 e2 d2 B2 | "F" f2 f2 e2 c2 | "D" d4 z4 |
V:Ins
"Gm" g2 gg d2 gd | "Eb" e2 ee B2 eB | "F" f2 ff c2 fc | "D" d2 dd A2 dA |
V:Vocal
"Gm" g2 a2 g2 f2 | "Ebaug" g2 ^f2 d2 B2 | "Eb" e2 f2 e2 d2 | "D" d4 z4 |
V:Ins
"Gm" g2 gg a2 gf | "Ebaug" g2 ^f2 d2 B2 | "Eb" e2 ee f2 ed | "D" d2 dd ^f2 a2 |
V:Vocal
"Gm" b2 b2 a2 g2 | "Eb" g2 g2 f2 e2 | "F" f2 g2 a2 f2 | "Gm" g6 z2 |
V:Ins
"Gm" g2 gg b2 ag | "Eb" e2 ee g2 fe | "F" f2 ff a2 gf | "Gm" g2 gg d2 gd |
% outro
V:Vocal
z8 | z8 | z8 | z8 |
V:Ins
"Gm" G2 GD G2 GD | "Gb" ^F2 ^FD ^F2 ^FD | "F" F2 FC F2 FC | "Eb" E2 EB, E2 EB, |
V:Vocal
z8 | z8 | z8 | z8 |
V:Ins
"Gm" g2 gd g2 fg | "Ebaug" g2 ^f=e d2 cB | "D" ^F2 GA d2 A2 | "Gm" G2 z6 |
"""


def _slice_wav(src: Path, dst: Path, start_sec: float, end_sec: float) -> dict:
    data, sr = sf.read(str(src), dtype="float64", always_2d=True)
    a = max(0, int(round(start_sec * sr)))
    b = min(len(data), int(round(end_sec * sr)))
    sf.write(dst, data[a:b], sr, format="WAV", subtype="PCM_16")
    return {"path": str(dst), "startSec": start_sec, "endSec": round(b / sr, 2)}


def _print_rms_map(wav_path: Path, start_s: int, end_s: int, step_s: int = 2) -> None:
    data, sr = sf.read(str(wav_path), dtype="float64", always_2d=True)
    dur = len(data) / sr
    print(f"\n[RMS Map] {wav_path.name} (total {dur:.2f}s):")
    for s in range(start_s, min(end_s, int(dur) + 1), step_s):
        a = s * sr
        b = min(len(data), (s + step_s) * sr)
        if b <= a:
            break
        rms = float(np.sqrt(np.mean(data[a:b] ** 2)))
        db = 20.0 * np.log10(max(rms, 1e-9))
        print(f"  {s:3d}s-{min(s+step_s, int(dur)):3d}s (f={s*25:4d}): {db:6.1f} dBFS")


def run_stage1(seed: int, start_frame: int, target_frames: int, cfg: float = 1.40) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    studio_dir = OUT_DIR / "studio_project"

    # Seed cleanly from Phase 06.0 recovered Cut The Cord root song (never mutating Phase 06.0)
    src_store = YuE2StudioStore.open(SRC_CTC_PROJECT)
    root_song = src_store.get_song(src_store.root_song_id)

    if not (studio_dir / YuE2StudioStore.MANIFEST_NAME).is_file():
        dst_store = YuE2StudioStore(studio_dir, project_id="cut_the_cord_full_song")
        dst_store.register_song(root_song, set_active=True)
    else:
        dst_store = YuE2StudioStore.open(studio_dir)

    engine = YuE2EditingEngine(dst_store, max_seq=16384)
    print(
        f"[CTC Full Stage 1] Extending root {root_song.song_id} from frame {start_frame} "
        f"({start_frame/25:.2f}s) by ~{target_frames} frames (~{target_frames/25:.1f}s), seed={seed}, cfg={cfg}",
        flush=True,
    )
    t0 = time.time()
    s1_song, s1_edit, s1_prot = engine.retake_section(
        root_song.song_id,
        start_frame_override=start_frame,
        stop_frame_override=root_song.frame_count,
        target_length=target_frames,
        search_width=0,
        earliest=target_frames - 25,
        longest=target_frames + 25,
        allow_end=False,
        lm_seed=seed,
        style_override=STAGE1_STYLE,
        lyrics_override=STAGE1_LYRICS,
        abc_override=STAGE1_ABC,
        temperature=1.0,
        cfg_scale=cfg,
        op_name="extend_stage1_v2_c2",
        edit_scope_label="full_song_continuation_stage1_v2_c2",
        take_version=f"CTC_Stage1_seed{seed}",
        set_active=True,
        allow_low_confidence=True,
        match_legacy_window_gain=True,
    )
    elapsed = round(time.time() - t0, 2)
    out_wav = OUT_DIR / f"stage1_v2_c2_seed{seed}.wav"
    shutil.copy2(s1_song.master_wav_path, out_wav)

    # Create audition slices (~30s each) so we can listen directly via read_file
    aud_dir = OUT_DIR / "audition_slices"
    aud_dir.mkdir(exist_ok=True)
    _slice_wav(out_wav, aud_dir / f"s1_seed{seed}_052s_088s.wav", 52.0, 88.0)
    _slice_wav(out_wav, aud_dir / f"s1_seed{seed}_086s_122s.wav", 86.0, 122.0)

    # Verify bit-exact preservation of root original prefix
    orig_audit = verify_protected_regions(
        root_song.master_wav_path,
        out_wav,
        protected_prefix_samples=s1_prot.protected_prefix_samples,
        protected_suffix_start_sample=s1_prot.protected_suffix_start_sample,
        sample_shift=s1_prot.sample_shift,
    )
    _print_rms_map(out_wav, 52, int(s1_song.duration_sec) + 1, step_s=2)

    meta = {
        "stage": 1,
        "seed": seed,
        "songId": s1_song.song_id,
        "durationSec": round(s1_song.duration_sec, 3),
        "frameCount": s1_song.frame_count,
        "protectedPrefixSec": s1_prot.protected_prefix_sec,
        "protectedPcmExact": s1_prot.protected_pcm_exact,
        "origAudit": orig_audit,
        "leftOverlapCorr": s1_prot.left_overlap_corr,
        "windowGainApplied": s1_prot.window_gain_applied,
        "endedNaturally": s1_edit.metrics.get("endedNaturally"),
        "wallSec": elapsed,
        "wavPath": str(out_wav),
        "sha256": sha256_file(out_wav),
    }
    (OUT_DIR / f"stage1_seed{seed}_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print("\n[CTC Full Stage 1 DONE]", json.dumps(meta, indent=2), flush=True)


def run_stage2(parent_song_id: str, start_frame: int, seed: int, earliest: int, longest: int, cfg: float) -> None:
    studio_dir = OUT_DIR / "studio_project"
    store = YuE2StudioStore.open(studio_dir)
    root_song = store.get_song(store.root_song_id)
    parent = store.get_song(parent_song_id)
    engine = YuE2EditingEngine(store, max_seq=16384)

    print(
        f"[CTC Full Stage 2] Extending {parent.song_id} ({parent.duration_sec:.2f}s) from frame {start_frame} "
        f"({start_frame/25:.2f}s), earliest={earliest} ({earliest/25:.1f}s), longest={longest} ({longest/25:.1f}s), seed={seed}",
        flush=True,
    )
    t0 = time.time()
    s2_song, s2_edit, s2_prot = engine.retake_section(
        parent.song_id,
        start_frame_override=start_frame,
        stop_frame_override=parent.frame_count,
        target_length=longest,
        search_width=0,
        earliest=earliest,
        longest=longest,
        allow_end=True,
        lm_seed=seed,
        style_override=FULL_STYLE,
        lyrics_override=FULL_LYRICS,
        abc_override=FULL_ABC,
        temperature=1.0,
        cfg_scale=cfg,
        op_name="extend_stage2_bridge_solo_finale",
        edit_scope_label="full_song_continuation_stage2_finale",
        take_version=f"CTC_Full_seed{seed}",
        set_active=True,
        allow_low_confidence=True,
        match_legacy_window_gain=False,  # parent is already PCM_24 native scale from Stage 1!
    )
    elapsed = round(time.time() - t0, 2)
    out_wav = OUT_DIR / f"Cut_The_Cord_Full_Song_seed{seed}.wav"
    shutil.copy2(s2_song.master_wav_path, out_wav)

    # Verify original root 0:00..57.66s is STILL bit-exact to original 04_Just_RefDNA_v2_VocalRock_Verse1.wav!
    orig_data, sr = sf.read(root_song.master_wav_path, dtype="float64", always_2d=True)
    full_data, _ = sf.read(out_wav, dtype="float64", always_2d=True)
    check_samples = int(round(57.5 * sr))
    root_prefix_bit_exact = bool(np.array_equal(orig_data[:check_samples], full_data[:check_samples]))

    # Create audition slices for Stage 2 (~35s each)
    aud_dir = OUT_DIR / "audition_slices"
    aud_dir.mkdir(exist_ok=True)
    t_start = max(0.0, start_frame / 25.0 - 5.0)
    cur = t_start
    idx = 1
    while cur < s2_song.duration_sec - 2.0:
        nxt = min(s2_song.duration_sec, cur + 36.0)
        _slice_wav(out_wav, aud_dir / f"s2_seed{seed}_part{idx}_{int(cur)}s_{int(nxt)}s.wav", cur, nxt)
        cur = nxt - 2.0
        idx += 1

    _print_rms_map(out_wav, int(t_start), int(s2_song.duration_sec) + 1, step_s=2)

    meta = {
        "stage": 2,
        "seed": seed,
        "parentSongId": parent.song_id,
        "songId": s2_song.song_id,
        "durationSec": round(s2_song.duration_sec, 3),
        "frameCount": s2_song.frame_count,
        "protectedPrefixSec": s2_prot.protected_prefix_sec,
        "protectedPcmExactToParent": s2_prot.protected_pcm_exact,
        "rootFirst57_5sBitExactToOriginal04": root_prefix_bit_exact,
        "leftOverlapCorr": s2_prot.left_overlap_corr,
        "endedNaturally": s2_edit.metrics.get("endedNaturally"),
        "wallSec": elapsed,
        "wavPath": str(out_wav),
        "sha256": sha256_file(out_wav),
    }
    (OUT_DIR / f"stage2_seed{seed}_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print("\n[CTC Full Stage 2 DONE]", json.dumps(meta, indent=2), flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", type=int, required=True, choices=[1, 2])
    ap.add_argument("--seed", type=int, default=801995)
    ap.add_argument("--start-frame", type=int, default=1472)
    ap.add_argument("--target-frames", type=int, default=1450)
    ap.add_argument("--parent-song-id", type=str, default="")
    ap.add_argument("--earliest", type=int, default=1200)
    ap.add_argument("--longest", type=int, default=2000)
    ap.add_argument("--cfg", type=float, default=1.15)
    args = ap.parse_args()

    if args.stage == 1:
        run_stage1(args.seed, args.start_frame, args.target_frames, cfg=args.cfg)
    else:
        if not args.parent_song_id:
            raise ValueError("--parent-song-id is required for stage 2")
        run_stage2(args.parent_song_id, args.start_frame, args.seed, args.earliest, args.longest, args.cfg)


if __name__ == "__main__":
    main()

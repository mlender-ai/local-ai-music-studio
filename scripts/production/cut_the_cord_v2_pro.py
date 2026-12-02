"""Cut The Cord v2 (PRO) — Real Musical Variation, Screaming Guitar Solo & Explosive Drum Fills.

Fixes every flaw from v1:
- Switches ABC score to L:1/16 (16th-note resolution) for real guitar solo runs & syncopated riffs
- Breaks out of the repetitive Gm-Gb-F-Eb loop immediately after 0:58 into a NEW dark chord progression (Cm - Ab - Bb - D7)
- Uses 3 role-dedicated stages with distinct style prompts so YuE2 delivers:
  * Stage 1 (0:58.7 -> ~1:44): Half-time booming tom/kick Verse 2 (new chords!) -> frantic Pre-Chorus drum-roll stop -> explosive Chorus 2
  * Stage 2 (~1:42 -> ~2:32): Tense Bridge breakdown -> REAL high-register 16th-note shredding Guitar Solo + wild tom/crash drum fills
  * Stage 3 (~2:30 -> ~3:08): Final maximum-energy Chorus + screaming climax + wild drum-fill rock finale (<eos>)
- Preserves 0:00-57.4s of original 04_Just_RefDNA_v2_VocalRock_Verse1.wav BIT-EXACT!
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
OUT_DIR = REPO_ROOT / "outputs" / "exports" / "Cut_The_Cord_v2_Pro"

# --- Stage 1: Immediate New Chord Verse 2 + Heavy Booming Kick/Tom Drums + Pre-Chorus Stop + Chorus 2 ---
S1_STYLE = (
    "British, English, 1995 explosive raw alternative rock and post-punk studio recording, "
    "172 BPM, 4/4, G minor, MASSIVE THUNDEROUS PUNCHY LIVE ROCK DRUMS with deep chest-thumping kick drum, "
    "booming floor-tom grooves, wild rapid tom-tom drum fills, loud crashing cymbals, "
    "growling distorted bass, dramatic arrangement shift into dark half-time stomp Verse 2 with raw manic British male vocal, "
    "building through a frantic snare-and-tom drum fill into an explosive crashing twin-guitar Chorus 2"
)

S1_LYRICS = """[Intro]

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
Step out of the smoke, look down at your hands
You burned every bridge to the promised land
The floor is shaking under every lie
I hear the thunder rolling across the sky

[Pre-Chorus]
Hold your breath, count to three
Tear the static off of me!

[Chorus]
Cut the cord and watch it spin
You let the static crawl right in
Cut the cord and watch it fall
Nobody pushed you against the wall
"""

# Compact L:1/16 ABC matching 0:00-58.7s prefix, then IMMEDIATELY breaking into NEW chords (Cm - Ab - Bb - D7)
# with half-time heavy chord stabs + ascending Pre-Chorus + full-band Chorus 2!
S1_ABC = """X:1
T:Cut The Cord
M:4/4
L:1/16
Q:1/4=172
V:Vocal
V:Ins
K:Gm
% intro
V:Vocal
z16|z16|z16|z16|
V:Ins
"Gm"G4G2D2G4G2D2|"Gb"^F4^F2D2^F4^F2D2|"F"F4F2C2F4F2C2|"Eb"E4E2B,2E4E2B,2|
V:Vocal
z16|z16|z16|z16|
V:Ins
"Gm"g4g2d2g4f2g2|"Ebaug"g4^f2=e2d4c2B2|"Dbdim"_d4c2B2A4G2F2|"D"^F4G2A2d4z4|
% verse
V:Vocal
"Gm"z4d4d4c2B2|"F"c4A4z8|"Eb"z4B4B4A2G2|"D"A4^F4z8|
V:Ins
"Gm"G4z4z4d4|"F"F4z4z4c4|"Eb"E4z4z4B4|"D"D4z4z4A4|
V:Vocal
"Gm"z4d4e4d2c2|"Gb"^c4^A4z8|"F"z4c4d4c2B2|"Eb"B4G4z8|
V:Ins
"Gm"G4z4d4z4|"Gb"^F4z4^c4z4|"F"F4z4c4z4|"Eb"E4z4B4z4|
% chorus
V:Vocal
"Gm"g4g4f4d4|"Eb"e4e4d4B4|"F"f4f4e4c4|"D"d8z8|
V:Ins
"Gm"g4g2g2d4g2d2|"Eb"e4e2e2B4e2B2|"F"f4f2f2c4f2c2|"D"d4d2d2A4d2A2|
V:Vocal
"Gm"g4a4g4f4|"Ebaug"g4^f4d4B4|"Eb"e4f4e4d4|"D"d8z8|
V:Ins
"Gm"g4g2g2a4g2f2|"Ebaug"g4^f4d4B4|"Eb"e4e2e2f4e2d2|"D"d4d2d2^f4a4|
% interlude
V:Vocal
z16|z16|z16|z16|
V:Ins
"Gm"g4g2d2g4f2g2|"Gb"^f4^f2d2^f4e2^f2|"F"f4f2c2f4e2f2|"D"^F4G2A2d4z4|
% verse
V:Vocal
"Cm"z4c4e4g4|"Ab"f4e4c4z4|"Bb"z4d4f4d2c2|"Gm"d4B4z8|
V:Ins
"Cm"C4z4z4G2C2|"Ab"_A,4z4z4E2_A,2|"Bb"B,4z4z4F2B,2|"Gm"G,4z8G,4|
V:Vocal
"Cm"z4c4e4g2f2|"Ab"e4c4_A4z4|"Eb"z4e4g4f2e2|"D7"d4^f4a4z4|
V:Ins
"Cm"C4C2z2G4C2z2|"Ab"_A,4_A,2z2E4_A,2z2|"Eb"E4E2z2B4E2z2|"D7"D4D2D2^F4A4|
% pre-chorus
V:Vocal
"Eb"e4e4g4e4|"F"f4f4a4f4|"G"g4g4b4a4|"D7"a8d'4z4|
V:Ins
"Eb"E2E2B2E2E2E2B2E2|"F"F2F2c2F2F2F2c2F2|"G"G2G2d2G2G2G2d2G2|"D7"D4z4^F2A2d2z2|
% chorus
V:Vocal
"Gm"g4g4f4d4|"Eb"e4e4d4B4|"F"f4f4e4c4|"D"d8z8|
V:Ins
"Gm"g4g2g2d4g2d2|"Eb"e4e2e2B4e2B2|"F"f4f2f2c4f2c2|"D"d4d2d2A4d2A2|
V:Vocal
"Gm"g4a4g4f4|"Ebaug"g4^f4d4B4|"Eb"e4f4e4d4|"D"d8z8|
V:Ins
"Gm"g4g2g2a4g2f2|"Ebaug"g4^f4d4B4|"Eb"e4e2e2f4e2d2|"D"d4d2d2^f4a4|
"""

# --- Stage 2: Half-Time Drum Breakdown Bridge + REAL VIRTUOSO 16TH-NOTE SCREAMING GUITAR SOLO + WILD DRUM FILLS! ---
S2_STYLE = (
    "British, English, 1995 explosive alternative rock and hard rock GUITAR SOLO SHOWCASE, "
    "172 BPM, 4/4, G minor, MASSIVE PUNCHY LIVE ROCK DRUMS with thunderous booming kick drum, "
    "wild rapid floor-tom and rack-tom fills, huge crashing cymbals, growling distorted bass, "
    "starts with a stark half-time booming tom-drum and vocal breakdown, then ERUPTS into an INSANE "
    "VIRTUOSO SCREAMING HIGH-GAIN LEAD ELECTRIC GUITAR SOLO with blistering fast 16th-note runs, "
    "soaring high-octave screaming bends, dramatic melodic phrasing, and manic explosive drum fills!"
)

S2_LYRICS = (
    S1_LYRICS.rstrip()
    + """

[Bridge]
Hands off the wire! Step back from the edge!
Feel the kick drum pounding in your chest!
No one is coming to pull you out!
Break the lock and scream it out!

[Guitar Solo]
"""
)

# Stage 2 prefix aligned to ACTUAL 100.8s elapsed timeline of v2_stage1_seed910172 (72 bars @ 172 BPM = 100.5s!)
# Then unleashes: [Bridge] (8 bars half-time vocal+toms) -> [Guitar Solo] (20 bars blazing 16th-note shredding + wild drum fills!)
S2_PREFIX_ALIGNED_ABC = """X:1
T:Cut The Cord
M:4/4
L:1/16
Q:1/4=172
V:Vocal
V:Ins
K:Gm
% intro
V:Vocal
z16|z16|z16|z16|
V:Ins
"Gm"G4G2D2G4G2D2|"Gb"^F4^F2D2^F4^F2D2|"F"F4F2C2F4F2C2|"Eb"E4E2B,2E4E2B,2|
V:Vocal
z16|z16|z16|z16|
V:Ins
"Gm"g4g2d2g4f2g2|"Ebaug"g4^f2=e2d4c2B2|"Dbdim"_d4c2B2A4G2F2|"D"^F4G2A2d4z4|
V:Vocal
z16|z16|z16|z16|
V:Ins
"Gm"G4G2D2G4G2D2|"Gb"^F4^F2D2^F4^F2D2|"F"F4F2C2F4F2C2|"D"^F4G2A2d4z4|
% verse
V:Vocal
"Gm"z4d4d4c2B2|"F"c4A4z8|"Eb"z4B4B4A2G2|"D"A4^F4z8|
V:Ins
"Gm"G4z4z4d4|"F"F4z4z4c4|"Eb"E4z4z4B4|"D"D4z4z4A4|
V:Vocal
"Gm"z4d4e4d2c2|"Gb"^c4^A4z8|"F"z4c4d4c2B2|"Eb"B4G4z8|
V:Ins
"Gm"G4z4d4z4|"Gb"^F4z4^c4z4|"F"F4z4c4z4|"Eb"E4z4B4z4|
% chorus
V:Vocal
"Gm"g4g4f4d4|"Eb"e4e4d4B4|"F"f4f4e4c4|"D"d8z8|
V:Ins
"Gm"g4g2g2d4g2d2|"Eb"e4e2e2B4e2B2|"F"f4f2f2c4f2c2|"D"d4d2d2A4d2A2|
V:Vocal
"Gm"g4a4g4f4|"Ebaug"g4^f4d4B4|"Eb"e4f4e4d4|"D"d8z8|
V:Ins
"Gm"g4g2g2a4g2f2|"Ebaug"g4^f4d4B4|"Eb"e4e2e2f4e2d2|"D"d4d2d2^f4a4|
% interlude
V:Vocal
z16|z16|z16|z16|
V:Ins
"Gm"g4g2d2g4f2g2|"Gb"^f4^f2d2^f4e2^f2|"F"f4f2c2f4e2f2|"Eb"e4e2B2d4c2B2|
V:Vocal
z16|z16|z16|z16|
V:Ins
"Gm"g4a4b4a2g2|"Eb"e4f4g4f2e2|"F"f4g4a4g2f2|"D"d4^f4a4d4|
V:Vocal
z16|z16|z16|z16|
V:Ins
"Gm"G4G2D2G4G2D2|"Gb"^F4^F2D2^F4^F2D2|"F"F4F2C2F4F2C2|"D"^F4G2A2d4z4|
V:Vocal
z16|z16|
V:Ins
"Gm"G4G2D2G4G2D2|"D"^F4G2A2d4z4|
% verse
V:Vocal
"Cm"z4c4e4g4|"Ab"f4e4c4z4|"Bb"z4d4f4d2c2|"Gm"d4B4z8|
V:Ins
"Cm"C4z4z4G2C2|"Ab"_A,4z4z4E2_A,2|"Bb"B,4z4z4F2B,2|"Gm"G,4z8G,4|
V:Vocal
"Cm"z4c4e4g2f2|"Ab"e4c4_A4z4|"Eb"z4e4g4f2e2|"D7"d4^f4a4z4|
V:Ins
"Cm"C4C2z2G4C2z2|"Ab"_A,4_A,2z2E4_A,2z2|"Eb"E4E2z2B4E2z2|"D7"D4D2D2^F4A4|
V:Vocal
"Cm"z4c4e4g4|"Ab"f4e4c4z4|"Bb"z4d4f4d2c2|"D7"d4^f4a4z4|
V:Ins
"Cm"C4z4G4C4|"Ab"_A,4z4E4_A,4|"Bb"B,4z4F4B,4|"D7"D4D2D2^F4A4|
% pre-chorus
V:Vocal
"Eb"e4e4g4e4|"F"f4f4a4f4|"G"g4g4b4a4|"D7"a8d'4z4|
V:Ins
"Eb"E2E2B2E2E2E2B2E2|"F"F2F2c2F2F2F2c2F2|"G"G2G2d2G2G2G2d2G2|"D7"D4z4^F2A2d2z2|
% chorus
V:Vocal
"Gm"g4g4f4d4|"Eb"e4e4d4B4|"F"f4f4e4c4|"D"d8z8|
V:Ins
"Gm"g4g2g2d4g2d2|"Eb"e4e2e2B4e2B2|"F"f4f2f2c4f2c2|"D"d4d2d2A4d2A2|
V:Vocal
"Gm"g4a4g4f4|"Ebaug"g4^f4d4B4|"Eb"e4f4e4d4|"D"d8z8|
V:Ins
"Gm"g4g2g2a4g2f2|"Ebaug"g4^f4d4B4|"Eb"e4e2e2f4e2d2|"D"d4d2d2^f4a4|
% interlude
V:Vocal
z16|z16|z16|z16|
V:Ins
"Gm"g4g2d2g4f2g2|"Gb"^f4^f2d2^f4e2^f2|"F"f4f2c2f4e2f2|"D"^F4G2A2d4z4|
"""

# Notice the REAL 20-bar 16th-note virtuoso screaming guitar solo in V:Ins with ZERO repetition of the intro riff!
# High-register bends, fast 16th-note G-minor pentatonic / harmonic minor shred runs, modulation Cm-F-Bb-Eb-A-D7!
S2_ABC = (
    S2_PREFIX_ALIGNED_ABC.rstrip()
    + """
% bridge
V:Vocal
"Cm"c4z4c4e4|"Ab"e4c4z8|"F"f4z4f4a4|"D7"a4^f4z8|
V:Ins
"Cm"C4z12|"Ab"_A,4z12|"F"F,4z12|"D7"D4z4^F2A2d2^f2|
V:Vocal
"Eb"e4g4b4g4|"F"f4a4c'4a4|"Gb"^f4a4^c'4a4|"D7"d'8z8|
V:Ins
"Eb"E4z4E2E2B4|"F"F4z4F2F2c4|"Gb"^F4z4^F2^F2^c4|"D7"D2D2^F2A2d2^f2a2d'2|
% guitar solo
V:Vocal
z16|z16|z16|z16|
V:Ins
"Cm"g4a2b2c'4b2a2|"F"a4g2f2c'2a2f2c2|"Bb"d4f2b2d'4c'2b2|"Eb"b4g2e2b2g2e2B2|
V:Vocal
z16|z16|z16|z16|
V:Ins
"Cm"c2d2e2f2g2a2b2c'2|"D7"d'2c'2b2a2^f2g2a2d'2|"Gm"g'2f'2d'2c'2b2a2g2f2|"Eb"e2f2g2a2b2c'2d'2e'2|
V:Vocal
z16|z16|z16|z16|
V:Ins
"Cm"c'4c'2d'2e'4d'2c'2|"F"f'4e'2d'2c'2a2f2e2|"D7"d'c'ba^fgad'c'ba^fgad'2|"D7"^f'4d'4a4^f4|
V:Vocal
z16|z16|z16|z16|
V:Ins
"Gm"g'2f'2d'2b2g'2f'2d'2b2|"Eb"e'2d'2b2g2e'2d'2b2g2|"F"f'2e'2c'2a2f'2e'2c'2a2|"D7"d'c'ba^fgad'^f'4d'4|
V:Vocal
z16|z16|z16|z16|
V:Ins
"Cm"e'4d'2c'2b2a2g2f2|"F"a4g2f2e2d2c2A2|"D7"d2^f2a2d'2^f'2d'2a2^f2|"D7"d'8z8|
"""
)

# --- Stage 3: Final Maximum-Climax Chorus + Screaming Tag + Wild Drum-Fill Finale & Hard Stop Ending ---
S3_STYLE = (
    "British, English, 1995 explosive alternative rock CLIMACTIC FINALE, "
    "172 BPM, 4/4, G minor, MAXIMUM FULL-BAND ENERGY, MASSIVE THUNDEROUS KICK DRUM AND SNARE, "
    "CONSTANT EXPLOSIVE CRASH CYMBALS AND WILD RAPID TOM-TOM DRUM FILLS, "
    "screaming twin distorted guitars, frantic soaring high-register British male rock vocal belting the final chorus, "
    "slamming into a dramatic syncopated drum-and-guitar finale and hard sudden ending!"
)

S3_LYRICS = (
    S2_LYRICS.rstrip()
    + """

[Chorus]
Cut the cord and watch it spin!
You let the static crawl right in!
Cut the cord and watch it fall!
Nobody pushed you against the wall!
Cut the cord! Cut the cord!
Watch it spin and watch it fall!

[Outro]
Cut the cord!
"""
)

S3_ABC = (
    S2_ABC.rstrip()
    + """
% chorus
V:Vocal
"Gm"b4b4a4g4|"Eb"g4g4f4e4|"F"a4a4g4f4|"D7"^f8d'4z4|
V:Ins
"Gm"g2g2d2g2b2g2d2g2|"Eb"e2e2B2e2g2e2B2e2|"F"f2f2c2f2a2f2c2f2|"D7"d2d2A2d2^f2a2d'2a2|
V:Vocal
"Gm"d'4d'4c'4b4|"Eb"b4b4a4g4|"F"c'4b4a4f4|"D7"d'8z8|
V:Ins
"Gm"g2g2b2d'2g2g2b2d'2|"Eb"e2e2g2b2e2e2g2b2|"F"f2f2a2c'2f2f2a2c'2|"D7"d2d2^f2a2d'2a2^f2d2|
V:Vocal
"Gm"d'4z4d'4z4|"Eb"b4z4b4z4|"F"c'4d'4c'4a4|"Gm"g8z8|
V:Ins
"Gm"g4z4g4z4|"Eb"e4z4e4z4|"F"f2f2a2c'2f2f2a2c'2|"Gm"g4d4g4d4|
% outro
V:Vocal
z16|z16|z16|z16|
V:Ins
"Gm"G4G2D2G4G2D2|"Gb"^F4^F2D2^F4^F2D2|"F"F4F2C2F4F2C2|"Eb"E4E2B,2E4E2B,2|
V:Vocal
z16|z16|z16|"Gm"g4z12|
V:Ins
"Gm"g2g2d2g2"Gb"^f2^f2^c2^f2|"F"f2f2c2f2"Eb"e2e2B2e2|"D7"d2d2^f2a2d'2a2^f2d2|"Gm"G4z12|
"""
)


def _slice_wav(src: Path, dst: Path, start_sec: float, end_sec: float) -> None:
    data, sr = sf.read(str(src), dtype="float64", always_2d=True)
    a = max(0, int(round(start_sec * sr)))
    b = min(len(data), int(round(end_sec * sr)))
    sf.write(dst, data[a:b], sr, format="WAV", subtype="PCM_16")


def _print_rms_and_punch(wav_path: Path, start_s: int, end_s: int, step_s: int = 2) -> None:
    data, sr = sf.read(str(wav_path), dtype="float64", always_2d=True)
    dur = len(data) / sr
    print(f"\n[RMS + Peak Map] {wav_path.name} (total {dur:.2f}s):")
    for s in range(start_s, min(end_s, int(dur) + 1), step_s):
        a = s * sr
        b = min(len(data), (s + step_s) * sr)
        if b <= a:
            break
        seg = data[a:b]
        rms = float(np.sqrt(np.mean(seg ** 2)))
        pk = float(np.max(np.abs(seg)))
        print(f"  {s:3d}s-{min(s+step_s, int(dur)):3d}s (f={s*25:4d}): rms={20*np.log10(max(rms,1e-9)):6.1f}  peak={20*np.log10(max(pk,1e-9)):5.1f} dB")


def run_stage1(seed: int, start_frame: int, target_frames: int, cfg: float) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    studio_dir = OUT_DIR / "studio_project"
    src_store = YuE2StudioStore.open(SRC_CTC_PROJECT)
    root_song = src_store.get_song(src_store.root_song_id)

    if not (studio_dir / YuE2StudioStore.MANIFEST_NAME).is_file():
        dst_store = YuE2StudioStore(studio_dir, project_id="cut_the_cord_v2_pro")
        dst_store.register_song(root_song, set_active=True)
    else:
        dst_store = YuE2StudioStore.open(studio_dir)

    engine = YuE2EditingEngine(dst_store, max_seq=16384)
    print(f"[CTC v2 Stage 1] start={start_frame} ({start_frame/25:.2f}s) target={target_frames} ({target_frames/25:.1f}s) seed={seed} cfg={cfg}", flush=True)
    t0 = time.time()
    song, edit, prot = engine.retake_section(
        root_song.song_id,
        start_frame_override=start_frame,
        stop_frame_override=root_song.frame_count,
        target_length=target_frames,
        search_width=0,
        earliest=target_frames - 25,
        longest=target_frames + 25,
        allow_end=False,
        lm_seed=seed,
        style_override=S1_STYLE,
        lyrics_override=S1_LYRICS,
        abc_override=S1_ABC,
        temperature=1.05,
        cfg_scale=cfg,
        op_name="ctc_v2_stage1",
        edit_scope_label="ctc_v2_pro_stage1_v2_pc_c2",
        take_version=f"CTC_v2_S1_seed{seed}",
        set_active=True,
        allow_low_confidence=True,
        match_legacy_window_gain=True,
    )
    elapsed = round(time.time() - t0, 2)
    out_wav = OUT_DIR / f"v2_stage1_seed{seed}.wav"
    shutil.copy2(song.master_wav_path, out_wav)

    aud_dir = OUT_DIR / "audition"
    aud_dir.mkdir(exist_ok=True)
    _slice_wav(out_wav, aud_dir / f"s1_seed{seed}_054s_090s.wav", 54.0, 90.0)
    _slice_wav(out_wav, aud_dir / f"s1_seed{seed}_088s_120s.wav", 88.0, min(120.0, song.duration_sec))
    _print_rms_and_punch(out_wav, 54, int(song.duration_sec) + 1)

    meta = {
        "stage": 1,
        "seed": seed,
        "songId": song.song_id,
        "durationSec": round(song.duration_sec, 3),
        "frameCount": song.frame_count,
        "protectedPrefixSec": prot.protected_prefix_sec,
        "protectedPcmExact": prot.protected_pcm_exact,
        "leftOverlapCorr": prot.left_overlap_corr,
        "wallSec": elapsed,
        "wavPath": str(out_wav),
    }
    (OUT_DIR / f"v2_stage1_seed{seed}.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print("\n[CTC v2 Stage 1 DONE]", json.dumps(meta, indent=2), flush=True)


def run_stage2(parent_song_id: str, start_frame: int, target_frames: int, seed: int, cfg: float) -> None:
    studio_dir = OUT_DIR / "studio_project"
    store = YuE2StudioStore.open(studio_dir)
    parent = store.get_song(parent_song_id)
    engine = YuE2EditingEngine(store, max_seq=16384)
    print(f"[CTC v2 Stage 2 - Bridge + REAL Guitar Solo] parent={parent.song_id} start={start_frame} ({start_frame/25:.2f}s) target={target_frames} ({target_frames/25:.1f}s) seed={seed} cfg={cfg}", flush=True)
    t0 = time.time()
    song, edit, prot = engine.retake_section(
        parent.song_id,
        start_frame_override=start_frame,
        stop_frame_override=parent.frame_count,
        target_length=target_frames,
        search_width=0,
        earliest=target_frames - 25,
        longest=target_frames + 25,
        allow_end=False,
        lm_seed=seed,
        style_override=S2_STYLE,
        lyrics_override=S2_LYRICS,
        abc_override=S2_ABC,
        temperature=1.08,
        cfg_scale=cfg,
        op_name="ctc_v2_stage2_solo",
        edit_scope_label="ctc_v2_pro_stage2_bridge_and_16th_solo",
        take_version=f"CTC_v2_S2_seed{seed}",
        set_active=True,
        allow_low_confidence=True,
        match_legacy_window_gain=False,
    )
    elapsed = round(time.time() - t0, 2)
    out_wav = OUT_DIR / f"v2_stage2_solo_seed{seed}.wav"
    shutil.copy2(song.master_wav_path, out_wav)

    aud_dir = OUT_DIR / "audition"
    aud_dir.mkdir(exist_ok=True)
    t_s = max(0.0, start_frame / 25.0 - 4.0)
    _slice_wav(out_wav, aud_dir / f"s2_seed{seed}_part1.wav", t_s, min(song.duration_sec, t_s + 34.0))
    _slice_wav(out_wav, aud_dir / f"s2_seed{seed}_part2.wav", max(t_s, song.duration_sec - 36.0), song.duration_sec)
    _print_rms_and_punch(out_wav, int(t_s), int(song.duration_sec) + 1)

    meta = {
        "stage": 2,
        "seed": seed,
        "parentSongId": parent.song_id,
        "songId": song.song_id,
        "durationSec": round(song.duration_sec, 3),
        "frameCount": song.frame_count,
        "protectedPrefixSec": prot.protected_prefix_sec,
        "protectedPcmExact": prot.protected_pcm_exact,
        "leftOverlapCorr": prot.left_overlap_corr,
        "wallSec": elapsed,
        "wavPath": str(out_wav),
    }
    (OUT_DIR / f"v2_stage2_seed{seed}.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print("\n[CTC v2 Stage 2 DONE]", json.dumps(meta, indent=2), flush=True)


def run_stage3(parent_song_id: str, start_frame: int, earliest: int, longest: int, seed: int, cfg: float) -> None:
    studio_dir = OUT_DIR / "studio_project"
    store = YuE2StudioStore.open(studio_dir)
    root_song = store.get_song(store.root_song_id)
    parent = store.get_song(parent_song_id)
    engine = YuE2EditingEngine(store, max_seq=16384)
    print(f"[CTC v2 Stage 3 - Final Chorus & Wild Drum Finale] parent={parent.song_id} start={start_frame} ({start_frame/25:.2f}s) earliest={earliest} longest={longest} seed={seed} cfg={cfg}", flush=True)
    t0 = time.time()
    song, edit, prot = engine.retake_section(
        parent.song_id,
        start_frame_override=start_frame,
        stop_frame_override=parent.frame_count,
        target_length=longest,
        search_width=0,
        earliest=earliest,
        longest=longest,
        allow_end=True,
        lm_seed=seed,
        style_override=S3_STYLE,
        lyrics_override=S3_LYRICS,
        abc_override=S3_ABC,
        temperature=1.05,
        cfg_scale=cfg,
        op_name="ctc_v2_stage3_finale",
        edit_scope_label="ctc_v2_pro_stage3_final_chorus_outro",
        take_version=f"CTC_v2_Full_seed{seed}",
        set_active=True,
        allow_low_confidence=True,
        match_legacy_window_gain=False,
    )
    elapsed = round(time.time() - t0, 2)
    out_wav = OUT_DIR / f"v2_stage3_full_seed{seed}.wav"
    shutil.copy2(song.master_wav_path, out_wav)

    orig_data, sr = sf.read(root_song.master_wav_path, dtype="float64", always_2d=True)
    full_data, _ = sf.read(out_wav, dtype="float64", always_2d=True)
    check_n = int(round(57.4 * sr))
    root_exact = bool(np.array_equal(orig_data[:check_n], full_data[:check_n]))

    aud_dir = OUT_DIR / "audition"
    aud_dir.mkdir(exist_ok=True)
    t_s = max(0.0, start_frame / 25.0 - 4.0)
    _slice_wav(out_wav, aud_dir / f"s3_seed{seed}_part1.wav", t_s, min(song.duration_sec, t_s + 36.0))
    if song.duration_sec > t_s + 34.0:
        _slice_wav(out_wav, aud_dir / f"s3_seed{seed}_part2.wav", max(t_s, song.duration_sec - 36.0), song.duration_sec)
    _print_rms_and_punch(out_wav, int(t_s), int(song.duration_sec) + 1)

    meta = {
        "stage": 3,
        "seed": seed,
        "parentSongId": parent.song_id,
        "songId": song.song_id,
        "durationSec": round(song.duration_sec, 3),
        "frameCount": song.frame_count,
        "protectedPrefixSec": prot.protected_prefix_sec,
        "protectedPcmExact": prot.protected_pcm_exact,
        "rootFirst57_4sBitExact": root_exact,
        "leftOverlapCorr": prot.left_overlap_corr,
        "endedNaturally": edit.metrics.get("endedNaturally"),
        "wallSec": elapsed,
        "wavPath": str(out_wav),
        "sha256": sha256_file(out_wav),
    }
    (OUT_DIR / f"v2_stage3_seed{seed}.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print("\n[CTC v2 Stage 3 DONE]", json.dumps(meta, indent=2), flush=True)


S4_OUTRO_STYLE = (
    "British, English, 1995 explosive alternative rock FINAL INSTRUMENTAL OUTRO AND HARD ENDING, "
    "172 BPM, 4/4, G minor, NO MORE VOCALS, iconic descending chromatic twin distorted guitar riff reprise, "
    "WILD CRAZY TOM-TOM AND CRASH CYMBAL DRUM FILL FINALE, slamming into ONE FINAL MASSIVE FULL-BAND "
    "G-MINOR POWER CHORD HIT with ringing crash cymbal decaying cleanly to complete silence!"
)


def run_stage4_outro(parent_song_id: str, start_frame: int, earliest: int, longest: int, seed: int, cfg: float) -> None:
    studio_dir = OUT_DIR / "studio_project"
    store = YuE2StudioStore.open(studio_dir)
    root_song = store.get_song(store.root_song_id)
    parent = store.get_song(parent_song_id)
    engine = YuE2EditingEngine(store, max_seq=16384)
    print(f"[CTC v2 Stage 4 - Clean Instrumental Outro Finale] parent={parent.song_id} start={start_frame} ({start_frame/25:.2f}s) earliest={earliest} longest={longest} seed={seed} cfg={cfg}", flush=True)
    t0 = time.time()
    song, edit, prot = engine.retake_section(
        parent.song_id,
        start_frame_override=start_frame,
        stop_frame_override=parent.frame_count,
        target_length=longest,
        search_width=0,
        earliest=earliest,
        longest=longest,
        allow_end=True,
        lm_seed=seed,
        style_override=S4_OUTRO_STYLE,
        lyrics_override=S3_LYRICS,
        abc_override=S3_ABC,
        temperature=1.0,
        cfg_scale=cfg,
        op_name="ctc_v2_stage4_outro_ending",
        edit_scope_label="ctc_v2_pro_stage4_clean_rock_outro",
        take_version=f"CTC_v2_FINAL_seed{seed}",
        set_active=True,
        allow_low_confidence=True,
        match_legacy_window_gain=False,
    )
    elapsed = round(time.time() - t0, 2)
    out_wav = OUT_DIR / f"Cut_The_Cord_v2_PRO_Full_seed{seed}.wav"
    shutil.copy2(song.master_wav_path, out_wav)

    orig_data, sr = sf.read(root_song.master_wav_path, dtype="float64", always_2d=True)
    full_data, _ = sf.read(out_wav, dtype="float64", always_2d=True)
    check_n = int(round(57.4 * sr))
    root_exact = bool(np.array_equal(orig_data[:check_n], full_data[:check_n]))

    aud_dir = OUT_DIR / "audition"
    aud_dir.mkdir(exist_ok=True)
    _slice_wav(out_wav, aud_dir / f"s4_seed{seed}_outro.wav", max(0.0, start_frame / 25.0 - 6.0), song.duration_sec)
    _print_rms_and_punch(out_wav, max(0, int(start_frame / 25.0) - 4), int(song.duration_sec) + 1, step_s=1)

    meta = {
        "stage": 4,
        "seed": seed,
        "parentSongId": parent.song_id,
        "songId": song.song_id,
        "durationSec": round(song.duration_sec, 3),
        "frameCount": song.frame_count,
        "protectedPrefixSec": prot.protected_prefix_sec,
        "protectedPcmExact": prot.protected_pcm_exact,
        "rootFirst57_4sBitExact": root_exact,
        "leftOverlapCorr": prot.left_overlap_corr,
        "endedNaturally": edit.metrics.get("endedNaturally"),
        "wallSec": elapsed,
        "wavPath": str(out_wav),
        "sha256": sha256_file(out_wav),
    }
    (OUT_DIR / f"v2_stage4_seed{seed}.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print("\n[CTC v2 Stage 4 DONE]", json.dumps(meta, indent=2), flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", type=int, required=True, choices=[1, 2, 3, 4])
    ap.add_argument("--seed", type=int, default=910172)
    ap.add_argument("--start-frame", type=int, default=1468)
    ap.add_argument("--target-frames", type=int, default=1150)
    ap.add_argument("--earliest", type=int, default=900)
    ap.add_argument("--longest", type=int, default=1450)
    ap.add_argument("--cfg", type=float, default=1.45)
    ap.add_argument("--parent-song-id", type=str, default="")
    args = ap.parse_args()

    if args.stage == 1:
        run_stage1(args.seed, args.start_frame, args.target_frames, args.cfg)
    elif args.stage == 2:
        run_stage2(args.parent_song_id, args.start_frame, args.target_frames, args.seed, args.cfg)
    elif args.stage == 3:
        run_stage3(args.parent_song_id, args.start_frame, args.earliest, args.longest, args.seed, args.cfg)
    else:
        run_stage4_outro(args.parent_song_id, args.start_frame, args.earliest, args.longest, args.seed, args.cfg)


if __name__ == "__main__":
    main()

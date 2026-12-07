"""Phase 06.2 STEP 08 v6 (Stage 1) — Strict 4-Bar Chord-Locked 24-Bar Male Vocal Arcs on F2.

Fixes BOTH root causes identified in forensic audit:
  1. Strict 4-bar phrase symmetry (`4 intro + 4 groove build + 8 Verse + 8 Chorus = 24 bars = 53.33s`):
     - Previous 5-line verse took 10 bars, pushing the Chorus onto Bar 18 (Cmaj7) instead of Bar 17 (Em9)!
     - Now Verse is STRICTLY 4 lines (8 bars) so Chorus lands DEAD-ON Em9 (cyc 0) with 100% harmonic lock!
  2. ZERO artificial Python/FluidSynth chord overlays fighting the vocal session!
  3. Generates 2 full 24-bar candidates (`v6_arc_a`, `v6_arc_b`) directly continuing locked F2 (`song_89826d564e`),
     so Stage 2 can then extend expressive bendy Moog/Prophet solos + lush live session layers + male ad-libs
     DIRECTLY from the winning take in the exact same 1985 analog studio room!
"""

from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
from scipy import signal

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.generation.adapters.yue2_adapter import run_panns_audio_tags
from engine.yue2_studio import YuE2EditingEngine, YuE2StudioStore
from scripts.production.phase062_after_hours_step1_dabeull_disco_house import _load_stereo_48k, _rms
from scripts.production.phase062_after_hours_step8_f2_conditioned_candidates import (
    F2_SONG_ID,
    SR,
    STUDIO_DIR,
    audit_harmonic_consonance,
)

OUT_DIR = REPO_ROOT / "outputs" / "exports" / "Phase062_After_Hours"
WORK_V6 = OUT_DIR / "work" / "step08_v6_unified_analog"

V6_MALE_STYLE = (
    "108 BPM romantic 1985 Los Angeles & Parisian Modern-Funk, 80s Boogie, and Deep Disco-Soul analog tape studio "
    "recording in E minor, 4/4 (Dabeull 'Analog Love' & 'Fabulous Kisses' feat. Jordan Lee & Rude Jude style), "
    "strictly following the 4-bar chord cycle Em9 -> A13 -> Cmaj9 -> B7#9 with seamless harmonic unity between vocal and band. "
    "HERO VOCAL: a silky, velvety, soulful MALE R&B tenor gliding effortlessly into romantic falsetto on the chorus "
    "(Jordan Lee / Michael Jackson / DeBarge 80s soul style), tightly locked to the exact Em9-A13-Cmaj9-B7 chord tones "
    "and 108 BPM pocket, layered with lush warm stacked 80s male harmonies and dreamy call-and-response ad-libs "
    "answering phrase endings, blended organically INSIDE the warm analog tape mix with glossy hardware reverb and delay. "
    "BAND SESSION: fat bouncy gliding Minimoog bass, crisp punchy LinnDrum groove, warm shimmering Fender Rhodes Mk1 & DX7 "
    "chords, subtle palm-muted funk guitar, and silky Oberheim analog pads breathing smoothly with the singer — "
    "strictly natural soulful MALE vocal, ZERO out-of-key notes, ZERO female voice."
)

# STRICT 4-LINE VERSE (8 bars = 2 bars/line) + STRICT 4-LINE CHORUS (8 bars = 2 bars/line)!
# Guarantees Chorus starts DEAD-ON Em9 (cyc 0) with zero 2-bar chord drift!
V6_LYRICS_V1_CH = """[Verse]
Two nights alone, now back in town
Meet me at midnight when the lights go down
Every melody plays inside my mind
Feeling a groove that is one of a kind

[Chorus]
After hours, show me the way (the way)
Real love, my life, night and day (night and day)
Hold me closer in the velvet light (velvet light)
After hours, stay right here tonight (tonight)
"""

V6_LYRICS_V2_CH = """[Verse]
City lights glowing down the avenue
Every shadow softly pulling me to you
Hear the soul moving through the midnight air
Close your eyes, baby, nothing can compare

[Chorus]
After hours, show me the way (the way)
Real love, my life, night and day (night and day)
Hold me closer in the velvet light (velvet light)
After hours, stay right here tonight (tonight)
"""

# 24-Bar Symmetric ABC:
#   Bars 1-4  (% intro):   Frozen F2 Em7|A7|Cmaj7|B7
#   Bars 5-8  (% pre):     4-bar groove build (V:Vocal rests -> clean bar-9 entrance!)
#   Bars 9-16 (% verse):   8 exact bars Em7|A7|Cmaj7|B7 x2 (4 lines, 2 bars/line)
#   Bars 17-24 (% chorus): 8 exact bars Em7|A7|Cmaj7|B7 x2 (starts DEAD-ON Em9!)
V6_24BAR_ABC = """X:1
T:After Hours 24-Bar Chord-Locked Male Vocal
M:4/4
L:1/16
Q:1/4=108
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:Em
% intro
V: Vocal
"Em7"z16|"A7"z16|"Cmaj7"z16|"B7"z16|
V: Ins
E2z1e1 z2d2 B2A2 G1A1B2|A2z1^c1 z2e2 ^c2B2 A1B1^c2|c2z1e1 z2g2 e2d2 c1B1A2|B2z1^d1 z2f2 a2f2 ^d1^c1B2|
% groove_build
V: Vocal
"Em7"z16|"A7"z16|"Cmaj7"z16|"B7"z16|
V: Ins
E2z1e1 z2d2 B2A2 G1A1B2|A2z1^c1 z2e2 ^c2B2 A1B1^c2|c2z1e1 z2g2 e2d2 c1B1A2|B2z1^d1 z2f2 a2f2 ^d1^c1B2|
% verse
V: Vocal
"Em7"z2G2 B2d2 B2G2 E4|"A7"z2A2 ^c2e2 ^c2A2 E4|"Cmaj7"z2G2 B2d2 B2G2 E2G2|"B7"F4 ^D2F2 B4 z4|
V: Ins
E2z1e1 z2d2 B2A2 G1A1B2|A2z1^c1 z2e2 ^c2B2 A1B1^c2|c2z1e1 z2g2 e2d2 c1B1A2|B2z1^d1 z2f2 a2f2 ^d1^c1B2|
V: Vocal
"Em7"z2B2 d2e2 d2B2 G4|"A7"z2^c2 e2f2 e2^c2 A4|"Cmaj7"z2B2 d2e2 g2e2 d2B2|"B7"B4 A2F2 B4 z4|
V: Ins
E2z1e1 z2d2 B2A2 G1A1B2|A2z1^c1 z2e2 ^c2B2 A1B1^c2|c2z1e1 z2g2 e2d2 c1B1A2|B2z1^d1 z2f2 a2f2 ^d1^c1B2|
% chorus
V: Vocal
"Em7"e4 d2B2 G2B2 d4|"A7"e4 ^c2A2 E2A2 ^c2e2|"Cmaj7"d4 B2G2 E2G2 B2d2|"B7"F4 ^D2F2 B4 z4|
V: Ins
E2z1e1 z2d2 B2A2 G1A1B2|A2z1^c1 z2e2 ^c2B2 A1B1^c2|c2z1e1 z2g2 e2d2 c1B1A2|B2z1^d1 z2f2 a2f2 ^d1^c1B2|
V: Vocal
"Em7"g4 e2d2 B2d2 e4|"A7"f4 e2^c2 A2^c2 e4|"Cmaj7"g4 e2d2 B2G2 E2G2|"B7"F4 B4 ^D4 z4|
V: Ins
E2z1e1 z2d2 B2A2 G1A1B2|A2z1^c1 z2e2 ^c2B2 A1B1^c2|c2z1e1 z2g2 e2d2 c1B1A2|B2z1^d1 z2f2 a2f2 ^d1^c1B2|
"""


def main() -> None:
    WORK_V6.mkdir(parents=True, exist_ok=True)
    store = YuE2StudioStore(STUDIO_DIR)
    engine = YuE2EditingEngine(store)
    existing = {e.edit_scope_label: e for e in store.list_edits()}

    # 24 bars = 1333 frames (prefix 222 frozen F2 + 1111 generated = 53.33s!)
    specs = [
        ("v6_male_arc_v1ch", V6_MALE_STYLE, V6_LYRICS_V1_CH, 961011),
        ("v6_male_arc_v2ch", V6_MALE_STYLE, V6_LYRICS_V2_CH, 961037),
    ]

    results = []
    for label, style, lyrics, seed in specs:
        print(f"\n================ 24-BAR CHORD-LOCKED MALE ARC: {label} (seed={seed}) ================", flush=True)
        if label in existing:
            song = store.get_song(existing[label].result_song_id)
            print(f"  Reusing {song.song_id} ({song.duration_sec:.2f}s)", flush=True)
        else:
            t0 = time.time()
            song, _, prot = engine.retake_section(
                F2_SONG_ID,
                start_bar=5,
                end_bar=16,
                start_frame_override=222,
                stop_frame_override=889,
                target_length=1111,
                search_width=0,
                earliest=1111,
                longest=1111,
                join_frames=0,
                allow_end=True,
                lm_seed=seed,
                noise_seed=seed,
                style_override=style,
                lyrics_override=lyrics,
                abc_override=V6_24BAR_ABC,
                temperature=0.90,
                steps=32,
                cfg_scale=1.0,
                op_name="extend_v6_male_24bar",
                edit_scope_label=label,
                take_version=label,
                requested_changes={"stage": "v6_24bar_chord_locked", "label": label},
                set_active=False,
                allow_low_confidence=True,
            )
            print(f"  Generated {song.song_id} in {time.time()-t0:.1f}s | dur={song.duration_sec:.2f}s | prefix_eq={prot.protected_prefix_exact}", flush=True)

        stems_dir = WORK_V6 / label / "stems"
        voc_p = stems_dir / "aligned_48k" / "vocals.wav"
        if not voc_p.is_file():
            audit = engine.separate_stems(song.master_wav_path, stems_dir, model="htdemucs_6s")
            voc_p = Path(audit["stems"]["vocals"])

        voc_48k = _load_stereo_48k(voc_p)
        harm = audit_harmonic_consonance(voc_48k, start_s=17.90, n_bars=16)
        rms_db = round(20.0 * math.log10(_rms(voc_48k[int(17.9 * SR) :])), 2)
        panns = run_panns_audio_tags(voc_48k[int(17.9 * SR) :].astype(np.float32), SR)
        rec = {
            "label": label,
            "songId": song.song_id,
            "masterWavPath": song.master_wav_path,
            "vocalsWavPath": str(voc_p),
            "durationSec": round(len(voc_48k) / SR, 2),
            "rmsDbfs": rms_db,
            "pannsVocalProb": panns.get("maxVocalProb"),
            "meanConsonancePct": harm["meanConsonancePct"],
            "meanClashPct": harm["meanClashPct"],
            "activeBars": harm["activeBars"],
        }
        results.append(rec)
        print(
            f"  [AUDIT] {label:18s} | dur={rec['durationSec']}s | RMS={rms_db} dBFS | "
            f"Cons={rec['meanConsonancePct']}% | Clash={rec['meanClashPct']}% | Active={rec['activeBars']}/16",
            flush=True,
        )

    (WORK_V6 / "stage1_arcs_audit.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print("Stage 1 complete!", flush=True)


if __name__ == "__main__":
    main()

"""Phase 06.2 STEP 08 v7 (Stage 1) — Ultra-Relaxed, Spacious, Pitch-Locked Male Verses + Chorus on F2.

Fixes v6's cramped/out-of-tune Verse completely:
  - Cuts Verse lyric density by >50% (only 3-5 simple syllables per 2 bars with generous groovy rests!).
  - Simple, clean, unmistakable E-minor pentatonic / chord-tone ABC vocal melody (E, G, B, D, A) with long holds
    and relaxed rests — ZERO cramped 8th-note word-cramming, ZERO awkward chromatic leaps!
  - Prompted for effortless, laid-back, ultra-cool, dead-on-pitch 1985 Dabeull / Jordan Lee / Parcels male tenor.
"""

from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

import numpy as np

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
WORK_V7 = OUT_DIR / "work" / "step08_v7_relaxed_pluck"

V7_RELAXED_MALE_STYLE = (
    "108 BPM ultra-cool, laid-back, spacious 1985 Parisian Modern-Funk and French Boogie studio recording in E minor, 4/4 "
    "(Dabeull 'Fabulous Kisses' feat. Jordan Lee & 'DR. Fonk' style), over Em9 -> A13 -> Cmaj9 -> B7. "
    "HERO VOCAL: an effortless, relaxed, unhurried, silky MALE R&B tenor and smooth falsetto singer (Jordan Lee / "
    "Michael Jackson / DeBarge vibe) singing SPARSE, SIMPLE, ULTRA-CHILL short phrases with generous breathing space "
    "between every line — dead-on studio pitch accuracy, smooth legato, relaxed groove pocket, warm stacked 80s male "
    "harmonies on the chorus, glossy warm 1985 studio reverb and tasteful subtle echo. "
    "NEVER rushed, NEVER wordy, NEVER off-pitch, NEVER strained! "
    "BAND GROOVE: bouncy fat Minimoog bass, crisp punchy LinnDrum groove, warm shimmering Fender Rhodes Mk1 chords, "
    "clean muted funk rhythm guitar chops, and bright playful analog synth plucks answering in the spaces — "
    "STRICTLY NO violins, NO orchestral strings, NO spooky sounds, NO female voice."
)

# SUPER SPACIOUS, LAID-BACK VERSE (half the words -> tons of groove & breathing room, effortless dead-on pitch!)
V7_LYRICS_V1 = """[Verse]
Late at night
Just you and me
Feel the groove
So endlessly

[Chorus]
After hours, show me the way (the way)
Stay with me, night and day (night and day)
Hold me close in the velvet light
After hours, all through the night
"""

V7_LYRICS_V2 = """[Verse]
City lights
Are shining slow
Take my hand
Don't let me go

[Chorus]
After hours, show me the way (the way)
Stay with me, night and day (night and day)
Hold me close in the velvet light
After hours, all through the night
"""

# 24-Bar Spacious ABC:
#   Bars 1-4:  Frozen F2 intro
#   Bars 5-8:  4-bar funky groove build (muted guitar + Rhodes + plucks)
#   Bars 9-16: ULTRA-SPACIOUS 8-bar Verse (short relaxed 3-4 syllable phrases with FULL-BAR rests between!)
#   Bars 17-24: Catchy, dead-on-pitch 8-bar Chorus landing DEAD-ON Em9!
V7_SPACIOUS_24BAR_ABC = """X:1
T:After Hours v7 Spacious Relaxed Male Vocal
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
"Em7"z4 B4 d4 B4|"A7"A8 z8|"Cmaj7"z4 G4 B4 G4|"B7"F8 z8|
V: Ins
E2z1e1 z2d2 B2A2 G1A1B2|A2z1^c1 z2e2 ^c2B2 A1B1^c2|c2z1e1 z2g2 e2d2 c1B1A2|B2z1^d1 z2f2 a2f2 ^d1^c1B2|
V: Vocal
"Em7"z4 B4 e4 d4|"A7"^c8 z8|"Cmaj7"z4 B4 G4 E4|"B7"F8 z8|
V: Ins
E2z1e1 z2d2 B2A2 G1A1B2|A2z1^c1 z2e2 ^c2B2 A1B1^c2|c2z1e1 z2g2 e2d2 c1B1A2|B2z1^d1 z2f2 a2f2 ^d1^c1B2|
% chorus
V: Vocal
"Em7"e4 d2B2 G2B2 d4|"A7"e4 ^c2A2 E4 z4|"Cmaj7"d4 B2G2 E2G2 B4|"B7"F4 ^D2F2 B4 z4|
V: Ins
E2z1e1 z2d2 B2A2 G1A1B2|A2z1^c1 z2e2 ^c2B2 A1B1^c2|c2z1e1 z2g2 e2d2 c1B1A2|B2z1^d1 z2f2 a2f2 ^d1^c1B2|
V: Vocal
"Em7"g4 e2d2 B2d2 e4|"A7"f4 e2^c2 A4 z4|"Cmaj7"d4 B2G2 E4 z4|"B7"F4 B4 z8|
V: Ins
E2z1e1 z2d2 B2A2 G1A1B2|A2z1^c1 z2e2 ^c2B2 A1B1^c2|c2z1e1 z2g2 e2d2 c1B1A2|B2z1^d1 z2f2 a2f2 ^d1^c1B2|
"""


def main() -> None:
    WORK_V7.mkdir(parents=True, exist_ok=True)
    store = YuE2StudioStore(STUDIO_DIR)
    engine = YuE2EditingEngine(store)
    existing = {e.edit_scope_label: e for e in store.list_edits()}

    specs = [
        ("v7_relaxed_v1_s1", V7_RELAXED_MALE_STYLE, V7_LYRICS_V1, 971011),
        ("v7_relaxed_v1_s2", V7_RELAXED_MALE_STYLE, V7_LYRICS_V1, 971033),
        ("v7_relaxed_v2_s1", V7_RELAXED_MALE_STYLE, V7_LYRICS_V2, 971059),
    ]

    results = []
    for label, style, lyrics, seed in specs:
        print(f"\n================ V7 SPACIOUS RELAXED MALE VOCAL: {label} (seed={seed}) ================", flush=True)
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
                abc_override=V7_SPACIOUS_24BAR_ABC,
                temperature=0.86,
                steps=32,
                cfg_scale=1.0,
                op_name="extend_v7_relaxed_male",
                edit_scope_label=label,
                take_version=label,
                requested_changes={"stage": "v7_spacious_relaxed", "label": label},
                set_active=False,
                allow_low_confidence=True,
            )
            print(f"  Generated {song.song_id} in {time.time()-t0:.1f}s | dur={song.duration_sec:.2f}s | prefix_eq={prot.protected_prefix_exact}", flush=True)

        stems_dir = WORK_V7 / label / "stems"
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
            f"  [AUDIT] {label:18s} | RMS={rms_db:6.2f} dBFS | Cons={rec['meanConsonancePct']:5.1f}% | "
            f"Clash={rec['meanClashPct']:4.1f}% | Active={rec['activeBars']}/16",
            flush=True,
        )

    (WORK_V7 / "stage1_relaxed_audit.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print("Stage 1 (v7 relaxed) complete!", flush=True)


if __name__ == "__main__":
    main()

"""Phase 06.2 STEP 08 v4 — Exact-Melody F2-Conditioned Vocal Candidates (`power_hook_phrase` Note-for-Note!).

Fixes the "different melody / floating separately" issue by:
  1. Writing AFTER HOURS's EXACT signature hook melody (`power_hook_phrase`: B4-D5-E5 / C#5-E5-F#5 / B4-D5-E5-G5 / D#5-F#5-B4)
     directly into `V: Vocal` of `yue-edit` on locked F2 (`song_89826d564e`), syllable-aligned to the bouncy 108 BPM funk groove!
  2. Prompting upbeat, bouncy, rhythmic 80s French Boogie-Funk phrasing (NOT slow droopy R&B ballad phrasing!).
  3. Measuring BOTH bar-by-bar chord consonance AND actual F0 pitch-contour match against `power_hook_phrase`!
"""

from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path
from typing import Any

import librosa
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
WORK_V4 = OUT_DIR / "work" / "step08_v4_exact_melody"

UPBEAT_BOOGIE_VOCAL_STYLE = (
    "108 BPM upbeat, bouncy, nocturnal Parisian Deep Disco House and 1980s Dabeull French Boogie-Funk studio recording "
    "in E minor, 4/4, over Em9, A13, Cmaj9, B7#9 with punchy LinnDrum four-on-the-floor groove, rubbery Minimoog bass, "
    "Fender Rhodes chords, muted funk guitar, and lush analog synth pads. "
    "LEAD VOCAL (Bars 5-12): a bright, silky, soulful, rhythmic female French-Touch Disco-Funk singer (Holybrune / Dabeull / "
    "Parcels / Daft Punk disco style) singing catchy, bouncy, syncopated 108 BPM disco-funk hooks strictly following the "
    "exact V:Vocal melody notes and crisp rhythmic pulse of the beat — clear glossy studio tone, tight funk pocket, "
    "dreamy Parisian sparkle — NEVER slow ballad singing, NEVER dragging behind the beat, NEVER ghostly humming."
)

# EXACT NOTE-FOR-NOTE `power_hook_phrase` FROM `step5_7`!
#   Bar 0 (Em9):   B4-D5-E5 .. D5-E5-B4
#   Bar 1 (A13):   C#5-E5-F#5 .. E5
#   Bar 2 (Cmaj9): B4-D5-E5-G5 .. E5
#   Bar 3 (B7#9):  D#5-F#5-B4
HOOK_EXACT_ABC = """X:1
T:After Hours Exact Hook Melody Vocal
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
% chorus
V: Vocal
"Em7"z2B1d1 e3z3 d1e1 z1B2|"A7"z6 ^c2 e2f3z1 e2|"Cmaj7"z2B2 d2e2 g4 e4|"B7"^d2f2 B4 z8|
V: Ins
E2z1e1 z2d2 B2A2 G1A1B2|A2z1^c1 z2e2 ^c2B2 A1B1^c2|c2z1e1 z2g2 e2d2 c1B1A2|B2z1^d1 z2f2 a2f2 ^d1^c1B2|
V: Vocal
"Em7"z2B1d1 e3z3 d1e1 z1B2|"A7"z6 ^c2 e2f3z1 e2|"Cmaj7"z2B2 d2e2 g4 e4|"B7"^d2f2 B4 z8|
V: Ins
E2z1e1 z2d2 B2A2 G1A1B2|A2z1^c1 z2e2 ^c2B2 A1B1^c2|c2z1e1 z2g2 e2d2 c1B1A2|B2z1^d1 z2f2 a2f2 ^d1^c1B2|
% outro
V: Vocal
"Em7"z16|"A7"z16|"Cmaj7"z16|"B7"z16|
V: Ins
E2z1e1 z2d2 B2A2 G1A1B2|A2z1^c1 z2e2 ^c2B2 A1B1^c2|c2z1e1 z2g2 e2d2 c1B1A2|B2z1^d1 z2f2 a2f2 ^d1^c1B2|
"""

HOOK_EXACT_LYRICS = """[Chorus]
After hours, in the night
Hold me closer now
In the neon light
Stay with me
"""

# Matching bouncy upbeat Verse built on the EXACT SAME rising motif (B-D-E / C#-E-F# / B-D-E-G / D#-F#-B) one notch lighter!
VERSE_MOTIF_ABC = """X:1
T:After Hours Matching Motif Verse Vocal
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
% verse
V: Vocal
"Em7"z2G1B1 d3z3 B1d1 z1B2|"A7"z6 A2 ^c2e3z1 ^c2|"Cmaj7"z2G2 B2d2 e4 d4|"B7"B2^d2 F4 z8|
V: Ins
E2z1e1 z2d2 B2A2 G1A1B2|A2z1^c1 z2e2 ^c2B2 A1B1^c2|c2z1e1 z2g2 e2d2 c1B1A2|B2z1^d1 z2f2 a2f2 ^d1^c1B2|
V: Vocal
"Em7"z2G1B1 d3z3 B1d1 z1B2|"A7"z6 A2 ^c2e3z1 ^c2|"Cmaj7"z2G2 B2d2 e4 d4|"B7"B2^d2 F4 z8|
V: Ins
E2z1e1 z2d2 B2A2 G1A1B2|A2z1^c1 z2e2 ^c2B2 A1B1^c2|c2z1e1 z2g2 e2d2 c1B1A2|B2z1^d1 z2f2 a2f2 ^d1^c1B2|
% outro
V: Vocal
"Em7"z16|"A7"z16|"Cmaj7"z16|"B7"z16|
V: Ins
E2z1e1 z2d2 B2A2 G1A1B2|A2z1^c1 z2e2 ^c2B2 A1B1^c2|c2z1e1 z2g2 e2d2 c1B1A2|B2z1^d1 z2f2 a2f2 ^d1^c1B2|
"""

VERSE_EXACT_LYRICS = """[Verse]
Midnight on the avenue
Shadows over you
Feel the midnight groove
Don't you move
"""


def measure_melody_target_score(voc_48k: np.ndarray, start_s: float = 17.907, target_pcs_per_bar: list[set[int]] | None = None) -> dict[str, Any]:
    """Measure how closely the sung vocal F0 hits the exact signature melody pitch classes per bar!"""
    # Exact pitch classes of power_hook_phrase:
    # Bar 0: B(11), D(2), E(4) | Bar 1: C#(1), E(4), F#(6) | Bar 2: B(11), D(2), E(4), G(7) | Bar 3: D#(3), F#(6), B(11)
    if target_pcs_per_bar is None:
        target_pcs_per_bar = [{11, 2, 4}, {1, 4, 6}, {11, 2, 4, 7}, {3, 6, 11}]
    m = voc_48k.mean(axis=1)
    bar_s = 4.0 * 60.0 / 108.0
    hits = []
    for i in range(4):
        s0 = int((start_s + i * bar_s) * SR)
        s1 = int((start_s + (i + 1) * bar_s) * SR)
        seg = m[s0 : min(len(m), s1)]
        if float(np.sqrt(np.mean(seg ** 2))) < 1e-3:
            continue
        seg_22k = librosa.resample(seg.astype(np.float32), orig_sr=SR, target_sr=22050)
        f0 = librosa.yin(seg_22k, fmin=150.0, fmax=950.0, sr=22050, frame_length=2048, hop_length=512)
        rms_f = librosa.feature.rms(y=seg_22k, frame_length=2048, hop_length=512)[0]
        voiced = (rms_f > 0.18 * np.max(rms_f)) & (f0 > 155.0) & (f0 < 920.0)
        if np.sum(voiced) < 4:
            continue
        midi = np.round(69.0 + 12.0 * np.log2(f0[voiced] / 440.0)).astype(int) % 12
        match = float(np.mean([1.0 if p in target_pcs_per_bar[i] else 0.0 for p in midi]))
        hits.append(match)
    return {"exactMotifMatchPct": round(float(np.mean(hits) * 100), 1) if hits else 0.0}


def main() -> None:
    WORK_V4.mkdir(parents=True, exist_ok=True)
    store = YuE2StudioStore(STUDIO_DIR)
    engine = YuE2EditingEngine(store)
    existing = {e.edit_scope_label: e for e in store.list_edits()}

    specs = [
        ("v4_hook_melody_s1", UPBEAT_BOOGIE_VOCAL_STYLE, HOOK_EXACT_LYRICS, HOOK_EXACT_ABC, 940101),
        ("v4_hook_melody_s2", UPBEAT_BOOGIE_VOCAL_STYLE, HOOK_EXACT_LYRICS, HOOK_EXACT_ABC, 940127),
        ("v4_verse_melody_s1", UPBEAT_BOOGIE_VOCAL_STYLE, VERSE_EXACT_LYRICS, VERSE_MOTIF_ABC, 940203),
        ("v4_verse_melody_s2", UPBEAT_BOOGIE_VOCAL_STYLE, VERSE_EXACT_LYRICS, VERSE_MOTIF_ABC, 940239),
    ]

    results = []
    for label, style, lyrics, abc, seed in specs:
        print(f"\n================ EXACT-MELODY yue-edit: {label} (seed={seed}) ================", flush=True)
        if label in existing:
            song = store.get_song(existing[label].result_song_id)
            print(f"  Reusing {song.song_id}", flush=True)
        else:
            t0 = time.time()
            song, _, prot = engine.retake_section(
                F2_SONG_ID,
                start_bar=5,
                end_bar=12,
                start_frame_override=222,
                stop_frame_override=667,
                target_length=445,
                lm_seed=seed,
                noise_seed=seed,
                style_override=style,
                lyrics_override=lyrics,
                abc_override=abc,
                temperature=0.88,
                steps=32,
                cfg_scale=1.0,
                join_frames=75,
                op_name="retake",
                edit_scope_label=label,
                take_version=label,
                requested_changes={"exact_melody_candidate": label},
                set_active=False,
                allow_low_confidence=True,
            )
            print(f"  Generated {song.song_id} in {time.time()-t0:.1f}s | prefix_eq={prot.protected_prefix_exact} suffix_eq={prot.protected_suffix_exact}", flush=True)

        stems_dir = WORK_V4 / label / "stems"
        voc_p = stems_dir / "aligned_48k" / "vocals.wav"
        if not voc_p.is_file():
            audit = engine.separate_stems(song.master_wav_path, stems_dir, model="htdemucs_6s")
            voc_p = Path(audit["stems"]["vocals"])

        voc_48k = _load_stereo_48k(voc_p)
        win = voc_48k[int(17.5 * SR) : int(27.0 * SR)]
        rms_db = round(20.0 * math.log10(_rms(win)), 2)
        panns = run_panns_audio_tags(win.astype(np.float32), SR)
        harm = audit_harmonic_consonance(voc_48k, start_s=17.907, n_bars=4)
        motif = measure_melody_target_score(voc_48k, start_s=17.907)
        rec = {
            "label": label,
            "songId": song.song_id,
            "masterWavPath": song.master_wav_path,
            "vocalsWavPath": str(voc_p),
            "bars9_12RmsDbfs": rms_db,
            "pannsVocalProb": panns.get("maxVocalProb"),
            "consonancePct": harm["meanConsonancePct"],
            "clashPct": harm["meanClashPct"],
            "exactMotifMatchPct": motif["exactMotifMatchPct"],
        }
        results.append(rec)
        print(
            f"  [AUDIT] {label:18s} | RMS={rms_db:6.2f} dBFS | PANNs={rec['pannsVocalProb']} | "
            f"Cons={rec['consonancePct']:5.1f}% | Clash={rec['clashPct']:4.1f}% | ExactMotif={rec['exactMotifMatchPct']:5.1f}%",
            flush=True,
        )

    out_p = WORK_V4 / "v4_candidates_audit.json"
    out_p.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nSaved v4 audit -> {out_p}", flush=True)


if __name__ == "__main__":
    main()

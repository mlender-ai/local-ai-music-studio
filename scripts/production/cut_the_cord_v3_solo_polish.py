"""Cut The Cord v3 — Targeted Native High-Gain Chord-Picking Solo & Drum-Fill Retakes.

Operates on Candidate A (candA_cotOff_seed301995, which has 100% razor-crisp Verse-1-grade vocals,
0 clips, built-in Vocal+Drums Bridge drop at 1:35-1:40 and vocal-suspense Chorus entry at 2:02-2:07).
Edits ONLY the 19-second zero-vocal instrumental break [frames 2560..3035] (102.40s - 121.40s),
leaving EVERY vocal section (0:00-1:41.5 and 2:02.0-2:38.9) and the original 04_ first 57.4s 100% BIT-EXACT!
"""

from __future__ import annotations

import json
import shutil
import sys
import time
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.yue2_studio import (
    YuE2EditingEngine,
    YuE2StudioStore,
    compute_edit_delta_metrics,
    sha256_file,
)

RES_DIR = REPO_ROOT / "outputs" / "exports" / "Cut_The_Cord_v3_Research"
OUT_DIR = REPO_ROOT / "outputs" / "exports" / "Cut_The_Cord_v3_Final"


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    cand_meta = json.loads((RES_DIR / "candA_cotOff_seed301995.json").read_text(encoding="utf-8"))
    store = YuE2StudioStore.open(RES_DIR / "studio_project")
    root_song = store.get_song(store.root_song_id)
    cand_song = store.get_song(cand_meta["songId"])
    engine = YuE2EditingEngine(store, max_seq=16384)

    # Exact zero-vocal instrumental break window verified via Demucs stem RMS:
    # Vocals drop to -81 dB at 102.0s (f=2550) and resume at 122.0s (f=3050).
    # Using [2565, 3030) = 102.60s .. 121.20s (18.6s) keeps 100% of Bridge & Final Chorus vocals bit-exact!
    START_F = 2565
    STOP_F = 3030

    takes = [
        {
            "id": "take1_fuzz_chordpick",
            "seed": 310001,
            "cfg": 1.22,
            "temp": 1.08,
            "style": (
                "British, English, 1995 raw alternative rock INSTRUMENTAL HIGH-GAIN FUZZ GUITAR CHORD-PICKING SOLO, "
                "172 BPM, 4/4, G minor, NO VOCALS, heavy saturated Marshall tube overdrive and gritty fuzz distortion "
                "twin electric guitars playing jagged dissonant chromatic chord picking, aggressive power-chord arpeggios, "
                "thick octave double-stops and raw snarling feedback bends (Radiohead Just style — thick distorted chords, "
                "NEVER clean thin single-note lead), thunderous punchy live rock drums with booming kick, crashing cymbals and wild rapid tom-tom fills"
            ),
        },
        {
            "id": "take2_heavy_octave_crunch",
            "seed": 310002,
            "cfg": 1.28,
            "temp": 1.10,
            "style": (
                "British, English, 1995 explosive grunge and post-punk HIGH-GAIN DISTORTED GUITAR BREAKDOWN AND CHORD SOLO, "
                "172 BPM, 4/4, G minor, NO VOCALS, ferocious fuzz-drenched electric guitars playing syncopated palm-muted chugs "
                "alternating with jagged dissonant chord-picking arpeggios, snarling octave power-chord slams and screaming tube-amp overdrive, "
                "massive slamming live rock drums with chest-thumping kick, sharp snare, huge crash cymbals and manic tom-tom drum fills"
            ),
        },
        {
            "id": "take3_chromatic_chord_swell",
            "seed": 310003,
            "cfg": 1.18,
            "temp": 1.06,
            "style": (
                "British, English, 1995 raw urgent alternative rock HIGH-GAIN OVERDRIVEN GUITAR CHORD-PICKING BREAK, "
                "172 BPM, 4/4, G minor, NO VOCALS, thick crunchy distorted twin electric guitars picking wide dissonant chromatic chords "
                "and heavy power-chord riffs with raw amp gain and feedback sustain, explosive live rock drumming with heavy kick, "
                "dynamic tom-tom fills and crashing cymbals building tension into a dramatic drop"
            ),
        },
    ]

    orig_data, sr = sf.read(root_song.master_wav_path, dtype="float64", always_2d=True)
    aud_dir = OUT_DIR / "audition"
    aud_dir.mkdir(exist_ok=True)
    summary = []

    for tk in takes:
        print(f"\n[v3 Solo Polish] Running {tk['id']} on frames [{START_F}, {STOP_F}) ({START_F/25:.2f}s..{STOP_F/25:.2f}s)...", flush=True)
        t0 = time.time()
        song, edit, prot = engine.retake_section(
            cand_song.song_id,
            start_frame_override=START_F,
            stop_frame_override=STOP_F,
            search_width=18,
            lm_seed=tk["seed"],
            style_override=tk["style"],
            lyrics_override=cand_song.lyrics,
            abc_override="",  # cot="off" — zero monophonic single-note ABC constraint!
            temperature=tk["temp"],
            cfg_scale=tk["cfg"],
            op_name="v3_solo_chordpick_retake",
            edit_scope_label="v3_targeted_high_gain_chordpick_solo",
            take_version=tk["id"],
            set_active=False,
            allow_low_confidence=True,
            match_legacy_window_gain=False,  # cand_song is already calibrated native PCM_24!
        )
        elapsed = round(time.time() - t0, 2)
        out_wav = OUT_DIR / f"Cut_The_Cord_v3_{tk['id']}.wav"
        shutil.copy2(song.master_wav_path, out_wav)

        # Verify 0:00..57.4s still 100% bit-exact to original 04_, and check clipping/delta inside solo window!
        d, _ = sf.read(str(out_wav), dtype="float64", always_2d=True)
        prot_n = int(round(57.4 * sr))
        root_exact = bool(np.array_equal(d[:prot_n], orig_data[:prot_n]))
        solo_seg = d[int(102.6 * sr) : int(121.2 * sr)]
        solo_clips = int(np.sum(np.abs(solo_seg) >= 0.995))
        solo_rms = round(20 * np.log10(max(float(np.sqrt(np.mean(solo_seg ** 2))), 1e-9)), 2)
        solo_pk = round(20 * np.log10(max(float(np.max(np.abs(solo_seg))), 1e-9)), 2)

        # Save focused audition clip covering Bridge exit -> Full Solo -> Final Chorus drop (96s..132s)
        aud_wav = aud_dir / f"{tk['id']}_96s_132s.wav"
        sf.write(aud_wav, d[int(96 * sr) : min(len(d), int(132 * sr))], sr, format="WAV", subtype="PCM_16")

        delta = edit.metrics.get("editDelta", {})
        rec = {
            "id": tk["id"],
            "songId": song.song_id,
            "wallSec": elapsed,
            "durationSec": round(len(d) / sr, 3),
            "rootFirst57_4sBitExact": root_exact,
            "protectedPcmExactToCandA": prot.protected_pcm_exact,
            "overlapCorr": [prot.left_overlap_corr, prot.right_overlap_corr],
            "joinScore": edit.metrics.get("joinScore"),
            "naturalJoinScore": edit.metrics.get("naturalJoinScore"),
            "soloRmsDb": solo_rms,
            "soloPeakDb": solo_pk,
            "soloClips": solo_clips,
            "editDelta": delta,
            "auditionClip": str(aud_wav),
            "wavPath": str(out_wav),
            "sha256": sha256_file(out_wav),
        }
        summary.append(rec)
        print(
            f"[DONE {tk['id']}] {elapsed}s | rootExact={root_exact} | pcmExact={prot.protected_pcm_exact} "
            f"| overlap={rec['overlapCorr']} | soloRMS={solo_rms}dB peak={solo_pk}dB clips={solo_clips} "
            f"| chromaD={delta.get('chromaDistance')} verdict={delta.get('audibilityVerdict')}",
            flush=True,
        )

    (OUT_DIR / "v3_solo_takes_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("\n[v3 Solo Polish ALL 3 TAKES COMPLETE]", flush=True)


if __name__ == "__main__":
    main()

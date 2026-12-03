"""Cut The Cord v3 — ABC-Conditioned Low-Mid High-Gain Chord-Picking Solo on Candidate A.

Keeps ALL razor-crisp vocals of Candidate A (0:00-1:41.5 and 2:02.0-2:38.9) and original 04_ first 57.4s
100% BIT-EXACT, and replaces ONLY the zero-vocal 18.6s instrumental break [2565, 3030) using a
114-bar exact-aligned ABC score with LOW-MID register (G,-d) high-gain chord-picking & power-chord arpeggios
(ZERO piccolo single-note leads, ZERO vocal mush!).
"""

from __future__ import annotations

import json
import shutil
import sys
import time
from pathlib import Path

import numpy as np
import soundfile as sf

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.yue2_studio import YuE2EditingEngine, YuE2StudioStore, sha256_file

RES_DIR = REPO_ROOT / "outputs" / "exports" / "Cut_The_Cord_v3_Research"
OUT_DIR = REPO_ROOT / "outputs" / "exports" / "Cut_The_Cord_v3_Final"

# 114-bar exact timeline match to candA (158.88s @ 172 BPM = 113.9 bars).
# Bars 75-88 (102.6s-121.2s) = % instrumental with LOW-MID guitar chord picking (C,-c, G,-g, NEVER c'-g'!)
CANDA_CHORDPICK_ABC = """X:1
T:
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
"Gm" G2 GD G2 GD | "Gb" ^F2 ^FD ^F2 ^FD | "F" F2 FC F2 FC | "Eb" E2 EB, E2 EB, |
V:Vocal
z8 | z8 | z8 | z8 |
V:Ins
"Gm" G2 GD G2 GD | "Gb" ^F2 ^FD ^F2 ^FD | "F" F2 FC F2 FC | "D" ^F2 GA d2 z2 |
V:Vocal
z8 | z8 |
V:Ins
"Gm" G2 GD G2 GD | "D" ^F2 GA d2 z2 |
% verse
V:Vocal
"Gm" z2 d2 d2 cB | "F" c2 A2 z4 | "Eb" z2 B2 B2 AG | "D" A2 ^F2 z4 |
V:Ins
"Gm" G2 z4 d2 | "F" F2 z4 c2 | "Eb" E2 z4 B2 | "D" D2 z4 A2 |
V:Vocal
"Gm" z2 d2 e2 dc | "Gb" ^c2 ^A2 z4 | "F" z2 c2 d2 cB | "Eb" B2 G2 z4 |
V:Ins
"Gm" G2 z4 d2 | "Gb" ^F2 z4 ^c2 | "F" F2 z4 c2 | "Eb" E2 z4 B2 |
V:Vocal
"Eb" z2 B2 B2 AG | "D" A2 ^F2 z4 |
V:Ins
"Eb" E2 z4 B2 | "D" D2 DD ^F2 A2 |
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
"Gm" G2 GD G2 GD | "Gb" ^F2 ^FD ^F2 ^FD | "F" F2 FC F2 FC | "Eb" E2 EB, E2 EB, |
V:Vocal
z8 | z8 |
V:Ins
"Gm" G2 GD G2 GD | "D" ^F2 GA d2 z2 |
% bridge
V:Vocal
"Gm" z2 d2 d2 cB | "F" c2 A2 z4 | "Eb" z2 B2 B2 AG | "D" A2 ^F2 z4 |
V:Ins
z8 | z8 | z8 | z8 |
V:Vocal
"Gm" z2 d2 e2 dc | "F" c2 A2 z4 | "Eb" z2 B2 c2 d2 | "D" d4 z4 |
V:Ins
z8 | z8 | z8 | "D" D2 DD ^F2 A2 |
% instrumental
V:Vocal
z8 | z8 | z8 | z8 |
V:Ins
"Cm" C2 G,C E2 G,C | "Cm/Bb" B,2 G,B, D2 G,B, | "Ab" _A,2 E,_A, C2 E,_A, | "G7" G,2 D,G, B,2 D,G, |
V:Vocal
z8 | z8 | z8 | z8 |
V:Ins
"Eb" E,2 B,E G2 B,E | "Ebaug" E,2 B,^F G2 ^FB, | "Dbdim" _D,2 _A,D F2 _A,D | "D7" D,2 A,^F A2 ^FA, |
V:Vocal
z8 | z8 | z8 | z8 |
V:Ins
"Cm" C,2 C2 G,2 G2 | "Eb" E,2 E2 B,2 B2 | "F" F,2 F2 C2 c2 | "D7" D,2 D2 A,2 ^F2 |
V:Vocal
z8 | z8 |
V:Ins
"D7" D,2 A,D ^F2 A2 | "D7" D4 z4 |
% chorus
V:Vocal
"Gm" g2 g2 f2 d2 | "Eb" e2 e2 d2 B2 | "F" f2 f2 e2 c2 | "D" d4 z4 |
V:Ins
z8 | z8 | z8 | z8 |
V:Vocal
"Gm" g2 a2 g2 f2 | "Ebaug" g2 ^f2 d2 B2 | "Eb" e2 f2 e2 d2 | "D" d4 z4 |
V:Ins
"Gm" g2 gg a2 gf | "Ebaug" g2 ^f2 d2 B2 | "Eb" e2 ee f2 ed | "D" d2 dd ^f2 a2 |
V:Vocal
"Gm" g2 g2 f2 d2 | "Eb" e2 e2 d2 B2 | "F" f2 f2 e2 c2 | "D" d4 z4 |
V:Ins
"Gm" g2 gg d2 gd | "Eb" e2 ee B2 eB | "F" f2 ff c2 fc | "D" d2 dd A2 dA |
V:Vocal
"Gm" g4 z4 | "Eb" e4 z4 | "F" f4 z4 | "Gm" G4 z4 |
V:Ins
"Gm" G2 GD G2 GD | "Gb" ^F2 ^FD ^F2 ^FD | "F" F2 FC F2 FC | "Eb" E2 EB, E2 EB, |
% outro
V:Vocal
z8 | z8 | z8 | z8 |
V:Ins
"Gm" G2 GD G2 GD | "Gb" ^F2 ^FD ^F2 ^FD | "F" F2 FC F2 FC | "Eb" E2 EB, E2 EB, |
V:Vocal
z8 | z8 | z8 | z8 |
V:Ins
"Gm" G2 GD G2 GD | "Ebaug" g2 ^f=e d2 cB | "D" ^F2 GA d2 A2 | "Gm" G4 z4 |
V:Vocal
z8 | z8 |
V:Ins
"Gm" G2 GD G2 GD | "Gm" G4 z4 |
"""


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    cand_meta = json.loads((RES_DIR / "candA_cotOff_seed301995.json").read_text(encoding="utf-8"))
    store = YuE2StudioStore.open(RES_DIR / "studio_project")
    root_song = store.get_song(store.root_song_id)
    cand_song = store.get_song(cand_meta["songId"])
    engine = YuE2EditingEngine(store, max_seq=16384)

    START_F = 2565  # 102.60s (Vocals = -83 dB)
    STOP_F = 3030   # 121.20s (Vocals resume at 122.0s)

    style_cp = (
        "British, English, 1995 raw alternative rock HIGH-GAIN FUZZ CHORD-PICKING GUITAR BREAK, "
        "172 BPM, 4/4, G minor, NO VOCALS, heavy saturated Marshall tube overdrive and gritty fuzz distortion "
        "twin electric guitars playing jagged chromatic chord picking, snarling distorted power-chord arpeggios "
        "and heavy low-mid octave double-stops (Radiohead Just / Smashing Pumpkins style, thick distorted chords, "
        "NEVER thin single-note lead), punchy live rock drums with booming kick, sharp snare, crashes and dynamic tom-tom fills"
    )

    takes = [
        {"id": "abc_chordpick_cfg10", "seed": 320101, "cfg": 1.0, "temp": 1.02},
        {"id": "abc_chordpick_cfg125", "seed": 320202, "cfg": 1.25, "temp": 1.05},
    ]

    orig_data, sr = sf.read(root_song.master_wav_path, dtype="float64", always_2d=True)
    aud_dir = OUT_DIR / "audition"
    aud_dir.mkdir(exist_ok=True)
    results = []

    for tk in takes:
        print(f"\n[v3 ABC ChordPick] Running {tk['id']} (cfg={tk['cfg']}, temp={tk['temp']})...", flush=True)
        t0 = time.time()
        song, edit, prot = engine.retake_section(
            cand_song.song_id,
            start_frame_override=START_F,
            stop_frame_override=STOP_F,
            search_width=18,
            lm_seed=tk["seed"],
            style_override=style_cp,
            lyrics_override=cand_song.lyrics,
            abc_override=CANDA_CHORDPICK_ABC,
            temperature=tk["temp"],
            cfg_scale=tk["cfg"],
            op_name="v3_abc_chordpick_solo",
            edit_scope_label="v3_abc_conditioned_high_gain_chordpick_solo",
            take_version=tk["id"],
            set_active=False,
            allow_low_confidence=True,
            match_legacy_window_gain=False,
        )
        elapsed = round(time.time() - t0, 2)
        out_wav = OUT_DIR / f"Cut_The_Cord_v3_{tk['id']}.wav"
        shutil.copy2(song.master_wav_path, out_wav)

        d, _ = sf.read(str(out_wav), dtype="float64", always_2d=True)
        prot_n = int(round(57.4 * sr))
        root_exact = bool(np.array_equal(d[:prot_n], orig_data[:prot_n]))
        solo_seg = d[int(102.6 * sr) : int(121.2 * sr)]
        solo_clips = int(np.sum(np.abs(solo_seg) >= 0.995))
        solo_rms = round(20 * np.log10(max(float(np.sqrt(np.mean(solo_seg ** 2))), 1e-9)), 2)
        solo_pk = round(20 * np.log10(max(float(np.max(np.abs(solo_seg))), 1e-9)), 2)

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
            "soloRmsDb": solo_rms,
            "soloPeakDb": solo_pk,
            "soloClips": solo_clips,
            "editDelta": delta,
            "auditionClip": str(aud_wav),
            "wavPath": str(out_wav),
            "sha256": sha256_file(out_wav),
        }
        results.append(rec)
        print(
            f"[DONE {tk['id']}] {elapsed}s | rootExact={root_exact} | pcmExact={prot.protected_pcm_exact} "
            f"| overlap={rec['overlapCorr']} | soloRMS={solo_rms}dB peak={solo_pk}dB clips={solo_clips} "
            f"| chromaD={delta.get('chromaDistance')} verdict={delta.get('audibilityVerdict')}",
            flush=True,
        )

    (OUT_DIR / "v3_abc_chordpick_summary.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    print("\n[v3 ABC ChordPick DONE]", flush=True)


if __name__ == "__main__":
    main()

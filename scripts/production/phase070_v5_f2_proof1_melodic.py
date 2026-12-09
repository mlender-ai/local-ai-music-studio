#!/usr/bin/env python3
"""Phase 07 v5 — F2-Preserved Proof 1: Real Singing Melody ('음율') DIRECTLY on Approved F2 Instrumental!

Corrects the v4 mistake (which abandoned F2 and generated a brand-new Am7-Em7 song):
- Anchors 100% SAMPLE-EXACT on the user's approved `F2` instrumental (`song_89826d564e`,
  108 BPM, Em9-A13-Cmaj9-B9 core groove, bassline, and drum pocket!).
- Uses PURE semantic-token continuation (`cot="off"`, `abc=""`) instead of stiff hand-typed
  square ABC blocks — unlocking genuine expressive singing '음율', soaring sustained
  'You~~~ and I~~~' chorus hook with lush harmonies/vocoder shimmer, and zero mechanical
  arpeggios while keeping F2's exact beat, bassline, tempo, and chord identity!

Tests 3 F2-anchored candidates (~78s: F2 Intro -> Verse 1 -> Chorus 1 -> Verse 2):
  - Cand A (`s9501`, anchor = 0..17.78s = full 8 clean instrumental bars of F2!)
  - Cand B (`s9502`, anchor = 0..17.78s = full 8 clean instrumental bars of F2, 2nd seed!)
  - Cand C (`s9503`, anchor = 0..8.89s  = 4-bar F2 core groove, faster vocal entry at 0:09!)
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.production_intelligence import (
    audit_audio_dynamic_arc,
    audit_vocal_melodic_contour,
    evaluate_production_quality_gate_v2,
    run_yue2_native_generation,
    validate_yue2_style_prompt,
)

F2_DIR = REPO_ROOT / "outputs/exports/Phase062_After_Hours/studio_project/versions/song_89826d564e"
OUT_DIR = REPO_ROOT / "outputs/exports/Phase070_Quality_Recovery/11_v5_f2_preserved_proof1"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/phase070_v5_f2_proof1")
OUT_DIR.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

BPM = 108.0
BAR_SEC = 4.0 * 60.0 / BPM  # 2.2222s -> 4 bars = 8.889s, 8 bars = 17.778s

# Strictly clean positive-only prompt preserving F2's 108 BPM Em boogie-funk identity
# while guiding YuE2's vocal melody into genuine singing '음율' & soaring sustained hook!
STYLE_F2_MELODIC_A = (
    "1980s french boogie funk, lush electro-soul R&B, dabeull and chromeo style, 108 bpm, E minor, "
    "preserving the exact deep analog synth bass groove, crisp tight drum pocket, and warm rhodes chords from the intro, "
    "catchy deeply melodic soulful male R&B lead vocal with effortless emotional phrasing and warm vibrato, "
    "soaring held octave hook notes on the chorus wrapped in dreamy wide stacked vocal harmonies and vintage vocoder shimmer, "
    "groovier rhythmic syncopated bounce in verse 2, generous breathing space between vocal phrases, "
    "clean crisp muted funk electric rhythm guitar strums, warm glossy rhodes electric piano, "
    "warm polished Parisian analog studio mix"
)

STYLE_F2_MELODIC_B = (
    "1980s french boogie funk, soulful modern R&B disco, dabeull and parcels style, 108 bpm, E minor, "
    "continuing the exact intro bassline, drum groove, and chord progression seamlessly, "
    "expressive lyrical singing smooth soulful male R&B tenor vocal with silky falsetto chorus lift, "
    "memorable emotional soaring sustained vocal melody in the chorus with lush wide stacked backing harmonies "
    "and subtle vintage talkbox color, intimate relaxed legato verse 1 phrasing and tighter groovy verse 2, "
    "clean tight muted electric funk guitar chords, warm rhodes and subtle FM electric piano, "
    "tight dry 80s linn drum groove and fat analog synth bass pocket"
)

LYRICS_PROOF1 = """[intro]

[verse]
Every night I cannot help wondering
Where you at, who you with, should I have stayed?
There was a time we were like such a chain
Good to tell that infatuation fade

[chorus]
You and I
Yeah, we were such a mess
No love or tenderness
You and I
Yeah, we made it such a mess
That the reason it didn't work out

[verse]
Driving fast in the middle of the night
I take the thrill we used to share in the past
Would you care if something turned bad?
You know me, it was still like a trap
"""


def make_slices(wav_path: Path, prefix: str) -> list[str]:
    dur = sf.info(str(wav_path)).duration
    out = []
    for tag, ss, ln in [("00_42s", 0.0, min(42.0, dur)), ("38_end", 38.0, max(1.0, dur - 38.0))]:
        if ss >= dur - 0.5:
            continue
        mp3 = AUD_DIR / f"{prefix}_{tag}.mp3"
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{ss:.2f}", "-t", f"{ln:.2f}",
             "-i", str(wav_path), "-ar", "22050", "-ac", "2", "-b:a", "64k", str(mp3)],
            check=True,
        )
        out.append(str(mp3))
    return out


def main() -> None:
    for lbl, st in [("A", STYLE_F2_MELODIC_A), ("B", STYLE_F2_MELODIC_B)]:
        ph = validate_yue2_style_prompt(st)
        assert ph["safeForYue2"], f"Prompt {lbl} failed hygiene: {ph}"
    print("[Pre-Flight] F2-Preserved prompts passed hygiene!", flush=True)

    f2_wav = F2_DIR / "master.wav"
    f2_tok = (F2_DIR / "semantic_tokens.csv").read_text().strip()
    # Check F2 peak cleanly
    f2_arr, f2_sr = sf.read(str(f2_wav), dtype="float64", always_2d=True)
    print(f"[F2 Baseline] dur={len(f2_arr)/f2_sr:.3f}s peak={np.max(np.abs(f2_arr)):.4f} sr={f2_sr}", flush=True)

    cands = [
        {"run_id": "v5_f2_proof1_A_8bar_s9501", "anchor_sec": round(8 * BAR_SEC, 3), "style": STYLE_F2_MELODIC_A, "lm_seed": 9501, "seed": 10501},
        {"run_id": "v5_f2_proof1_B_8bar_s9502", "anchor_sec": round(8 * BAR_SEC, 3), "style": STYLE_F2_MELODIC_B, "lm_seed": 9502, "seed": 10502},
        {"run_id": "v5_f2_proof1_C_4bar_s9503", "anchor_sec": round(4 * BAR_SEC, 3), "style": STYLE_F2_MELODIC_A, "lm_seed": 9503, "seed": 10503},
    ]

    chords_eval = ["Em9", "A13", "Cmaj9", "B9", "Am9", "D13", "Cmaj9", "B9"] * 5
    results = []
    for c in cands:
        rid = c["run_id"]
        anc = c["anchor_sec"]
        print(f"\n>>> Running {rid} (SAMPLE-EXACT F2 anchor={anc}s -> 78.0s, pure token continuation cot=off)...", flush=True)
        art = run_yue2_native_generation(
            run_id=rid,
            out_dir=OUT_DIR,
            style=c["style"],
            lyrics=LYRICS_PROOF1,
            abc="",
            cot="off",
            duration_sec=78.0,
            lm_seed=c["lm_seed"],
            seed=c["seed"],
            steps=32,
            source_tokens_csv=f2_tok,
            source_start_sec=0.0,
            source_end_sec=anc,
            parent_run_id="F2_song_89826d564e",
            parent_wav_for_exact_prefix=f2_wav,
            timeout_sec=720,
        )
        wav_p = Path(art.wav_path)
        mp3s = make_slices(wav_p, rid)

        # CPU Demucs 2-stem vocal check for melodic contour ('음율')!
        sep_dir = OUT_DIR / f"stems_{rid}"
        subprocess.run(
            [sys.executable, "-m", "demucs", "-n", "htdemucs", "--two-stems", "vocals", "-d", "cpu",
             "-o", str(sep_dir), str(wav_p)],
            check=True,
        )
        voc_arr, sr = sf.read(str(sep_dir / "htdemucs" / wav_p.stem / "vocals.wav"), always_2d=True)
        mix_arr, _ = sf.read(str(wav_p), always_2d=True)
        dur = len(mix_arr) / float(sr)

        s0 = int(min(anc + 1.0, dur - 5.0) * sr)
        s1 = int(min(dur - 1.0, anc + 52.0) * sr)
        mel = audit_vocal_melodic_contour(voc_arr[s0:s1], sr)
        qg = evaluate_production_quality_gate_v2(
            wav_p, expected_bpm=BPM, bar_chords=chords_eval, start_offset_sec=0.10, is_full_mix=True
        )
        dyn = audit_audio_dynamic_arc(
            mix_arr, sr,
            {
                "f2_intro": (0.1, anc),
                "verse1": (anc, min(anc + 18.0, dur - 2.0)),
                "chorus1": (min(anc + 18.0, dur - 3.0), min(anc + 38.0, dur - 1.0)),
                "verse2": (min(anc + 38.0, dur - 3.0), dur - 0.5),
            },
        )
        rec = {
            "runId": rid,
            "f2AnchorSec": anc,
            "artifact": art.to_dict(),
            "auditionMp3s": mp3s,
            "vocalMelodicContour": mel,
            "qualityGateV2": qg,
            "dynamicArc": dyn,
        }
        results.append(rec)
        print(
            f"  DONE {rid}: dur={art.duration_sec}s elapsed={art.elapsed_sec}s prefixExact={art.prefix_pcm_exact} "
            f"audioInt={qg['pillars']['audioIntegrity']['status']} harmAvoid={qg['pillars']['harmonicIntegrity']['detail']['meanAvoidClashPct']}% "
            f"melodic={mel['verdict']} (span={mel.get('pitchSpanP90P10Semitones')}st, maxSust={mel.get('maxSustainedNoteSec')}s, "
            f"rest={mel.get('restSpaceRatio')}, width={mel.get('stereoWidth')})",
            flush=True,
        )

    rep = OUT_DIR / "v5_f2_proof1_report.json"
    rep.write_text(json.dumps(results, indent=2, ensure_ascii=False))
    print(f"\n=== V5 F2-PRESERVED PROOF 1 COMPLETE: {rep} ===", flush=True)


if __name__ == "__main__":
    main()

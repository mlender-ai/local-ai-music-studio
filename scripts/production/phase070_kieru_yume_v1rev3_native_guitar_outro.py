#!/usr/bin/env python3
"""〈消えゆく夢を抱いて〉 v1-Rev3 Stage A — Native YuE2 Pure Guitar Outro Continuation from `s7604`.

User feedback on `v1-Rev2`:
  "아니마지막에 이상하잖아 뚝끊긴다고 그냥 뒤에 피아노없애고 여운가지게 기타로 마무리해
   길게빼가지고 천천히 줄어들게한다던지 ... 아니면 통기타로 바꾸던가 이상하다니까? 효과주면줄수록"

Root Cause & True Musical Fix (Phase 05.3 Native Sequential Continuation — ZERO Piano, ZERO Artificial FX):
  - `v1-Rev` and `v1-Rev2` cut `s7604` mid-climax and pasted a separate piano/Rhodes clip (`s7701`) using heavy
    cathedral reverb/pad FX, which sounded spliced and over-processed.
  - Here we continue NATIVELY out of `s7604`'s own semantic tokens (`[48.64s..64.92s]`, 16.28s ending right on
    the real climax downbeat ring-out BEFORE the 65.5s snare pickup / 66.0s vocal) so the EXACT SAME band, room,
    key (`Bb major: Ebmaj7-Dm7-Cm7-Bbmaj7`), and guitar organically unwind into a lingering guitar ending with
    ZERO piano and ZERO artificial reverb-glue FX!

Generates 3 candidates + CPU `htdemucs_6s` stem check + lightweight audition MP3s:
  - A (`s7801`, cfg=1.55): Same reverberant electric guitar unwinding & lingering long fade-out
  - B (`s7802`, cfg=1.40): Same warm electric guitar gentle organic decay & ring-out
  - C (`s7803`, cfg=1.60): Warm fingerpicked steel-string acoustic guitar (통기타) outro ring-out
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

from engine.continuity.continuation import trim_semantic_tokens_for_range
from engine.production_intelligence import (
    run_yue2_native_generation,
    validate_yue2_style_prompt,
)

REV_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev"
REV3_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev3"
OUT_CAND = REV3_DIR / "01_native_guitar_outro_candidates"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/kieru_yume_v1rev3_outro")
for d in (REV3_DIR, OUT_CAND, AUD_DIR):
    d.mkdir(parents=True, exist_ok=True)

S3A_TOKENS = REV_DIR / "03_stage3a_explosive_guitar_solo/kieru_v1rev_s3a_puresolo_D_cfg18_s7604_tokens.csv"
CTX_START = 48.64  # Exact beat 5 bars before 64.17s climax downbeat
CTX_END = 64.92    # Right after 64.17..64.80s final crash ring-out, well BEFORE 65.5s pickup & 66.0s vocal

STYLE_ELECTRIC_LINGER = (
    "pure instrumental dreamy melancholic rock electric guitar outro, "
    "Hwang Soyoon So!YoON! Hwal Hwal and Kinoko Teikoku inspired, "
    "76 bpm, Bb major (Ebmaj7-Dm7-Cm7-Bbmaj7), "
    "naturally unwinding from the roaring climax crash into a spacious lingering clean reverberant electric guitar "
    "solo melody and gentle shimmering guitar arpeggio chords, soft fading bass and subtle natural cymbal wash "
    "receding into quiet stillness, long crying sustained electric guitar notes tapering slowly with natural warm "
    "amp ring-out and unhurried decrescendo into peaceful silence, intimate live studio room"
)

STYLE_ACOUSTIC_OUTRO = (
    "pure instrumental intimate steel-string acoustic guitar outro, "
    "Hwang Soyoon So!YoON! and Kinoko Teikoku inspired, "
    "76 bpm, Bb major (Ebmaj7-Dm7-Cm7-Bbmaj7), "
    "unwinding organically from the final climax crash into a lone warm fingerpicked steel-string acoustic guitar "
    "playing delicate melancholy arpeggio chords and tender lingering top-note melody, soft natural studio room "
    "ambience, unhurried emotional ritardando, final resonant warm acoustic guitar chord ringing out slowly and "
    "decaying naturally into complete silence"
)

LYRICS_PURE_INST = "[instrumental]\n"

# 5-bar prefix (~15.8s matching 16.28s slice) + 8-bar winding-down lingering guitar outro (~25s -> total ~42-46s)
ABC_GUITAR_OUTRO = """X:1
T:Kieru Yume v1-Rev3 Native Lingering Guitar Outro
M:4/4
L:1/16
Q:1/4=76
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:Bb
% prefix_5bars_solo_climax
V: Vocal
"Ebmaj7"z16|"Dm7"z16|"Cm7"z16|"Bbmaj7"z16|"Ebmaj7"z16|
V: Ins
Z5|
% outro_wave1_unwinding_lingering_guitar_4bars
V: Vocal
"Ebmaj7"z16|"Dm7"z16|"Cm7"z16|"Bbmaj7"z16|
V: Ins
d12f4|c12d4|B12c4|f16|
% outro_wave2_slow_sparse_ringout_4bars
V: Vocal
"Ebmaj7"z16|"Dm7"z16|"Cm7"z16|"Bbmaj7"z16|
V: Ins
g8f8|f8d8|d8c8|B16|
% outro_final_hold_2bars
V: Vocal
"Bbmaj7"z16|"Bbmaj7"z16|
V: Ins
B16|z16|
"""


def audit_stems(wav_path: Path, tag: str, t0: float, t1: float) -> dict:
    sep_dir = OUT_CAND / "demucs_audit" / tag
    sroot = sep_dir / "htdemucs_6s" / wav_path.stem
    if not (sroot / "vocals.wav").is_file():
        subprocess.run(
            [sys.executable, "-m", "demucs", "-n", "htdemucs_6s", "-d", "cpu",
             "-o", str(sep_dir), str(wav_path)],
            check=True,
        )
    out = {}
    for st in ("drums", "bass", "guitar", "piano", "other", "vocals"):
        arr, sr = sf.read(str(sroot / f"{st}.wav"), dtype="float64", always_2d=True)
        seg = arr[int(t0 * sr) : min(len(arr), int(t1 * sr))]
        out[st] = round(20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2)
    # Also measure final 5s natural decay RMS
    mix, sr = sf.read(str(wav_path), dtype="float64", always_2d=True)
    dur = len(mix) / float(sr)
    out["tail5sMixDb"] = round(
        20.0 * np.log10(float(np.sqrt(np.mean(mix[int(max(0, dur - 5.0) * sr) :] ** 2) + 1e-12))), 2
    )
    out["midOutroMixDb"] = round(
        20.0 * np.log10(float(np.sqrt(np.mean(mix[int((t0 + 2.0) * sr) : int(min(dur, t0 + 14.0) * sr)] ** 2) + 1e-12))), 2
    )
    return out


def make_mp3(wav_path: Path, mp3_path: Path, ss: float, dur: float) -> str:
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{ss:.2f}", "-t", f"{dur:.2f}",
         "-i", str(wav_path), "-ar", "22050", "-ac", "2", "-b:a", "64k", str(mp3_path)],
        check=True,
    )
    return str(mp3_path)


def main() -> None:
    for nm, st in [("electric", STYLE_ELECTRIC_LINGER), ("acoustic", STYLE_ACOUSTIC_OUTRO)]:
        ph = validate_yue2_style_prompt(st)
        assert ph["safeForYue2"], f"Prompt {nm} blocked: {ph}"

    s3a_tok = S3A_TOKENS.read_text(encoding="utf-8").strip()
    ctx_tok_csv, act_s, act_e, n_toks = trim_semantic_tokens_for_range(
        s3a_tok, source_start_sec=CTX_START, source_end_sec=CTX_END
    )
    pref_dur = round(act_e - act_s, 3)
    print(f"[Native Guitar Outro Context] s7604 [{act_s}s..{act_e}s] = {n_toks} frames ({pref_dur}s)", flush=True)

    specs = [
        ("kieru_v1rev3_outro_A_elec_linger_cfg155_s7801", STYLE_ELECTRIC_LINGER, 1.55, 7801),
        ("kieru_v1rev3_outro_B_elec_linger_cfg140_s7802", STYLE_ELECTRIC_LINGER, 1.40, 7802),
        ("kieru_v1rev3_outro_C_acoustic_cfg160_s7803", STYLE_ACOUSTIC_OUTRO, 1.60, 7803),
    ]

    rows = []
    for rid, style, cfg, sd in specs:
        print(f"\n>>> Generating {rid} (cfg={cfg}, seed={sd}, dur=46s -> ~30s native guitar outro)...", flush=True)
        art = run_yue2_native_generation(
            run_id=rid,
            out_dir=OUT_CAND,
            style=style,
            lyrics=LYRICS_PURE_INST,
            abc=ABC_GUITAR_OUTRO,
            cot="off",
            duration_sec=46.0,
            lm_seed=sd,
            seed=sd + 1000,
            steps=32,
            cfg_scale=cfg,
            source_tokens_csv=ctx_tok_csv,
            source_start_sec=0.0,
            source_end_sec=pref_dur,
            parent_run_id="kieru_v1rev_s3a_s7604_climax_slice",
            parent_wav_for_exact_prefix=None,
            timeout_sec=1200,
        )
        wav = Path(art.wav_path)
        stems = audit_stems(wav, rid, t0=pref_dur + 1.0, t1=art.duration_sec - 0.5)
        mp3 = make_mp3(wav, AUD_DIR / f"{rid}_full_transition.mp3", ss=max(0.0, pref_dur - 8.0), dur=art.duration_sec)
        print(f"  {rid}: dur={art.duration_sec}s stop={art.stop_reason} stems={stems}", flush=True)
        rows.append({
            "runId": rid,
            "wavPath": str(wav),
            "prefixDurSec": pref_dur,
            "durationSec": art.duration_sec,
            "stopReason": art.stop_reason,
            "outroStemsDb": stems,
            "auditionMp3": mp3,
        })

    out_json = OUT_CAND / "kieru_v1rev3_outro_candidates_summary.json"
    out_json.write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nDONE! Saved {out_json}", flush=True)


if __name__ == "__main__":
    main()

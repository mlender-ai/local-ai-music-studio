#!/usr/bin/env python3
"""DUST SIGNAL — 01 'Frontier Command' Rev2 — Hop 4: Decisive Electric Guitar Gain Ring-Out Finale ("쫭~~~").

User Feedback Addressed:
  "그리고 마지막에는 fade로 끝나는게아니라 뭔가 기타 게인이 쫭~~하고 나오면서 제대로 마무리해주면 좋겠어."

Strategy:
  - Anchors strictly on approved Zone 2+3 Winner `z23_B_orchviolins_gainend_cfg180_s9302` (`74.00..90.50s` = 16.50s of
    soaring violins + heavy prog-rock crescendo surging right to the climax peak!).
  - Generates 3 short, laser-focused finale candidates (`dur=36s` -> `~19.5s` max new, lyrics `[outro]` ONLY) designed
    specifically to land a monumental 2-bar final cadence slamming into a HUGE sustained high-gain Marshall overdriven
    electric guitar power chord ("쫭~~~~~~") + crashing cymbals + soaring orchestral chord decaying naturally to silence!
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
    scan_audio_integrity,
    validate_yue2_style_prompt,
)

OUT_ROOT = REPO_ROOT / "outputs/exports/DUST_SIGNAL_01_Frontier_Command"
Z23_DIR = OUT_ROOT / "08_rev2_zone23_orchestral_climax_finale"
FIN_DIR = OUT_ROOT / "09_rev2_hop4_guitar_gain_finale"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_rev2_fin"
)
FIN_DIR.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

Z23_TOKENS = Z23_DIR / "z23_B_orchviolins_gainend_cfg180_s9302_tokens.csv"
CTX_START = 74.00
CTX_END = 90.50

STYLE_GAIN_FINALE = (
    "pure instrumental symphonic progressive rock grand finale definitive ending cadence, "
    "112 bpm, D minor, 4/4 powerful rock finish, "
    "immediately resolving the soaring orchestral violin and electric guitar crescendo via two thunderous heavy rock staccato power-chord hits "
    "and a dramatic live acoustic drum fill slamming forcefully onto ONE massive triumphant final sustained D minor high-gain overdriven electric guitar power chord "
    "ringing out loud and proud with warm Marshall tube amplifier gain sustain, subtle rich harmonic feedback, crashing orchestral cymbals, deep timpani strike, "
    "and final soaring orchestral violin and brass chord sustaining long and decaying naturally all the way to complete clean studio silence, "
    "conclusive dramatic rock finale, pure instrumental"
)

LYRICS_FINALE = """[outro]
"""


def audit_finale(wav_path: Path, rid: str, pref_dur: float) -> dict:
    arr, sr = sf.read(str(wav_path), dtype="float64", always_2d=True)
    dur = len(arr) / float(sr)
    peak_raw = float(np.max(np.abs(arr)))
    arr_norm = arr * (0.89 / max(peak_raw, 1e-9)) if peak_raw > 0.95 else arr
    ai = scan_audio_integrity(arr_norm, sr)

    # 1.5s RMS decay profile across the entire new finale (`pref_dur..dur`)
    rms_1p5s = {}
    for t in np.arange(pref_dur, dur - 0.2, 1.5):
        seg = arr[int(t * sr) : min(len(arr), int((t + 1.5) * sr))]
        rms_1p5s[f"{t:.1f}_{min(dur, t+1.5):.1f}s"] = round(
            20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2
        )

    sep_dir = FIN_DIR / "demucs_audit" / rid
    sroot = sep_dir / "htdemucs_6s" / wav_path.stem
    if not (sroot / "vocals.wav").is_file():
        subprocess.run(
            [sys.executable, "-m", "demucs", "-n", "htdemucs_6s", "-d", "cpu", "-o", str(sep_dir), str(wav_path)],
            check=True,
        )
    stems = {}
    for st in ("drums", "bass", "guitar", "piano", "other", "vocals"):
        s_arr, s_sr = sf.read(str(sroot / f"{st}.wav"), dtype="float64", always_2d=True)
        seg = s_arr[int((pref_dur + 0.5) * s_sr) :]
        stems[st] = round(20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2)

    tmp_norm = FIN_DIR / f"_tmp_{rid}.wav"
    sf.write(str(tmp_norm), arr_norm.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    mp3 = AUD_DIR / f"{rid}_finale.mp3"
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-ss", "8.0", "-i", str(tmp_norm),
         "-ar", "44100", "-ac", "2", "-b:a", "192k", str(mp3)],
        check=True,
    )
    tmp_norm.unlink(missing_ok=True)

    return {
        "runId": rid,
        "wavPath": str(wav_path),
        "durationSec": round(dur, 3),
        "newFinaleSec": round(dur - pref_dur, 3),
        "audioIntegrity": ai["verdict"],
        "finaleStemsDb": stems,
        "zeroVocalClean": bool(stems["vocals"] < -45.0),
        "rmsDecay1p5sDb": rms_1p5s,
        "auditionMp3": str(mp3),
    }


def main() -> None:
    ph = validate_yue2_style_prompt(STYLE_GAIN_FINALE)
    print(f"Prompt hygiene: {ph}", flush=True)
    assert ph["safeForYue2"], f"Prompt hygiene failed: {ph}"

    z23_tok = Z23_TOKENS.read_text(encoding="utf-8").strip()
    ctx_tok_csv, act_s, act_e, n_toks = trim_semantic_tokens_for_range(
        z23_tok, source_start_sec=CTX_START, source_end_sec=CTX_END
    )
    pref_dur = round(act_e - act_s, 3)
    print(f"z23_B finale context: {act_s}..{act_e}s -> {n_toks} frames ({pref_dur:.2f}s)", flush=True)

    results = []
    for rid, cfg, seed, dur in [
        ("fin_A_gainring_cfg165_s9401", 1.65, 9401, 36.0),
        ("fin_B_gainring_cfg185_s9402", 1.85, 9402, 36.0),
        ("fin_C_gainring_cfg175_s9403", 1.75, 9403, 38.0),
    ]:
        print(f"\n=== Generating Finale [{rid}] (cfg={cfg}, seed={seed}, dur={dur}s) ===", flush=True)
        art = run_yue2_native_generation(
            out_dir=FIN_DIR,
            run_id=rid,
            style=STYLE_GAIN_FINALE,
            lyrics=LYRICS_FINALE,
            abc="",
            cot="full",
            duration_sec=dur,
            lm_seed=seed,
            seed=seed + 1000,
            steps=32,
            cfg_scale=cfg,
            source_tokens_csv=ctx_tok_csv,
            source_start_sec=0.0,
            source_end_sec=pref_dur,
            parent_run_id="z23_B_orchviolins_gainend_cfg180_s9302",
            parent_wav_for_exact_prefix=None,
            timeout_sec=900,
        )
        rep = audit_finale(Path(art.wav_path), rid, pref_dur)
        rep["stopReason"] = str(art.stop_reason)
        rep["cfgScale"] = float(cfg)
        rep["seed"] = int(seed)
        results.append(rep)
        print(
            f"  RESULT [{rid}]: dur={rep['durationSec']}s | stop={rep['stopReason']} | "
            f"stems={rep['finaleStemsDb']} | decay={rep['rmsDecay1p5sDb']}",
            flush=True,
        )

    out_json = REPO_ROOT / "docs/production-tests/dust_signal_data/rev2_hop4_guitar_gain_finale_candidates.json"
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()

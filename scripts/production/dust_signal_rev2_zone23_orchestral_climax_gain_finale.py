#!/usr/bin/env python3
"""DUST SIGNAL — 01 'Frontier Command' Rev2 — Zone 2+3: Lush Symphonic Violin/Orchestra Last Stand + Conclusive Electric Guitar Gain Ring-Out Finale.

User Feedback Addressed:
  3. "그리고 라스트 스탠드에 바이올린같이 오케스트라 요소가 더 가미되면 좋겠어 풍성하게."
  4. "그리고 마지막에는 fade로 끝나는게아니라 뭔가 기타 게인이 쫭~~하고 나오면서 제대로 마무리해주면 좋겠어."

Strategy:
  - Anchors strictly on approved, 0%-vocal `Hop 2 A` (`ds01_h2_A_cfg155_s8401`, `66.24..84.24s` = 18.0s Desert Silence exit ->
    Counter Offensive Lead Electric Guitar Solo; Demucs vocals = -72.3 dB; 112.35 BPM D minor).
  - Generates 3 native YuE2 continuation candidates (`cot="full"`, ZERO vocal trigger words, ZERO fade/quiet wind-down words):
      * Lush, prominent soaring symphonic violins + full orchestral string section + heroic French horns & brass woven
        richly throughout `Last Stand` alongside the heavy Marshall electric guitars and live rock drums.
      * Decisive monumental D minor final cadence ending on a huge sustained high-gain overdriven electric guitar power chord
        ("쫭~~~") + crashing orchestral cymbals ringing out naturally to complete studio finish (NO fade-out!).
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import librosa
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
H2_DIR = OUT_ROOT / "03_stage3_hop2_silence_solo"
Z23_DIR = OUT_ROOT / "08_rev2_zone23_orchestral_climax_finale"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_rev2_z23"
)
Z23_DIR.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

H2_TOKENS = H2_DIR / "ds01_h2_A_cfg155_s8401_tokens.csv"
CTX_START = 66.24
CTX_END = 84.24

STYLE_ORCH_FINALE_A = (
    "pure instrumental symphonic progressive rock and cinematic full-orchestra sci-fi war soundtrack grand finale, "
    "112 bpm, D minor, 4/4 powerful human rock groove, "
    "continuing the soaring expressive overdriven lead electric guitar solo into a monumental, richly orchestrated Last Stand climax "
    "dominated by lush soaring high-register symphonic violins playing passionate sweeping orchestral melodies and counter-melodies, "
    "lush full orchestral string ensemble of first violins, second violins, violas, and aggressive cello ostinatos, "
    "heroic French horn fanfare, thunderous low orchestral brass trombones, and dramatic timpani rolls "
    "blending richly and prominently with heavy dual-tracked Marshall overdriven electric guitar riffs, melodic lead electric guitar, "
    "pounding live acoustic rock drums with crashing cymbals, and growling electric bass, "
    "building to a triumphant decisive final D minor cadence ending boldly on a massive sustained high-gain overdriven electric guitar power chord "
    "with warm tube amplifier gain and crash cymbal ringing out long and clean to complete natural studio decay, "
    "epic lush symphonic rock production, pure instrumental"
)

STYLE_ORCH_FINALE_B = (
    "pure instrumental cinematic symphonic metal-rock and heroic orchestral game soundtrack climax and definitive grand finale, "
    "112 bpm, D minor, 4/4 driving rock momentum, "
    "soaring emotional violin section and sweeping lush symphonic strings surging to the forefront alongside "
    "heavy overdriven progressive rock electric guitars, virtuoso expressive lead electric guitar, heroic French horns, triumphant orchestral brass, "
    "rich cello and viola harmonies, live acoustic rock drums, and tight electric bass, "
    "escalating through heroic harmonic expansion into an unmistakable thunderous final full-band and orchestral ending hit: "
    "a huge ringing high-gain distorted electric guitar D minor power chord and soaring final string chord with resonant cymbal ring-out "
    "holding proud and sustaining naturally to crisp conclusive studio silence, wide rich orchestral rock mix, pure instrumental"
)

LYRICS_SOLO_CLIMAX_END = """[guitar solo]

[instrumental]

[outro]
"""

LYRICS_CLIMAX_END = """[instrumental]

[outro]
"""


def audit_candidate(wav_path: Path, rid: str, pref_dur: float) -> dict:
    arr, sr = sf.read(str(wav_path), dtype="float64", always_2d=True)
    dur = len(arr) / float(sr)
    peak_raw = float(np.max(np.abs(arr)))
    arr_norm = arr * (0.89 / max(peak_raw, 1e-9)) if peak_raw > 0.95 else arr
    ai = scan_audio_integrity(arr_norm, sr)

    y_new = librosa.resample(
        arr[int((pref_dur + 2) * sr) : int(max(pref_dur + 10, dur - 2) * sr)].mean(axis=1),
        orig_sr=sr,
        target_sr=22050,
    )
    tempo, _ = librosa.beat.beat_track(y=y_new, sr=22050)
    bpm = round(float(np.atleast_1d(tempo)[0]), 2)

    # Check tail RMS in 3s chunks across the final 24s to see whether it ends with a decisive ring-out chord!
    tail_rms = {}
    t_start = max(pref_dur, dur - 24.0)
    for t in np.arange(t_start, dur - 0.5, 3.0):
        seg = arr[int(t * sr) : min(len(arr), int((t + 3.0) * sr))]
        tail_rms[f"{t:.0f}_{min(dur, t+3):.0f}s"] = round(
            20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2
        )

    sep_dir = Z23_DIR / "demucs_audit" / rid
    sroot = sep_dir / "htdemucs_6s" / wav_path.stem
    if not (sroot / "vocals.wav").is_file():
        subprocess.run(
            [sys.executable, "-m", "demucs", "-n", "htdemucs_6s", "-d", "cpu", "-o", str(sep_dir), str(wav_path)],
            check=True,
        )
    stems_climax = {}
    climax_end = min(dur - 4.0, pref_dur + 55.0)
    for st in ("drums", "bass", "guitar", "piano", "other", "vocals"):
        s_arr, s_sr = sf.read(str(sroot / f"{st}.wav"), dtype="float64", always_2d=True)
        seg = s_arr[int((pref_dur + 12.0) * s_sr) : int(climax_end * s_sr)]
        stems_climax[st] = round(20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2)

    # Also check vocals across entire new audio
    v_arr, v_sr = sf.read(str(sroot / "vocals.wav"), dtype="float64", always_2d=True)
    voc_all_new = round(
        20.0 * np.log10(float(np.sqrt(np.mean(v_arr[int((pref_dur + 1.0) * v_sr) :] ** 2) + 1e-12))), 2
    )

    tmp_norm = Z23_DIR / f"_tmp_{rid}.wav"
    sf.write(str(tmp_norm), arr_norm.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    c1 = AUD_DIR / f"{rid}_p1_solo_and_laststand.mp3"
    c2 = AUD_DIR / f"{rid}_p2_climax_and_finale.mp3"
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-ss", "12.0", "-t", "48.0", "-i", str(tmp_norm),
         "-ar", "44100", "-ac", "2", "-b:a", "192k", str(c1)],
        check=True,
    )
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{max(48.0, dur - 42.0):.2f}", "-i", str(tmp_norm),
         "-ar", "44100", "-ac", "2", "-b:a", "192k", str(c2)],
        check=True,
    )
    tmp_norm.unlink(missing_ok=True)

    return {
        "runId": rid,
        "wavPath": str(wav_path),
        "durationSec": round(dur, 3),
        "bpm": bpm,
        "audioIntegrity": ai["verdict"],
        "lastStandStemsDb": stems_climax,
        "allNewVocalsDb": voc_all_new,
        "zeroVocalClean": bool(voc_all_new < -45.0),
        "tailRmsProfileDb": tail_rms,
        "auditionClips": [str(c1), str(c2)],
    }


def main() -> None:
    for name, s in [("A", STYLE_ORCH_FINALE_A), ("B", STYLE_ORCH_FINALE_B)]:
        ph = validate_yue2_style_prompt(s)
        print(f"Prompt hygiene {name}: {ph}", flush=True)
        assert ph["safeForYue2"], f"Prompt hygiene failed on {name}: {ph}"

    h2_tok = H2_TOKENS.read_text(encoding="utf-8").strip()
    ctx_tok_csv, act_s, act_e, n_toks = trim_semantic_tokens_for_range(
        h2_tok, source_start_sec=CTX_START, source_end_sec=CTX_END
    )
    pref_dur = round(act_e - act_s, 3)
    print(f"Hop 2 A context slice: {act_s}..{act_e}s -> {n_toks} frames ({pref_dur:.2f}s)", flush=True)

    candidates = [
        ("z23_A_orchviolins_gainend_cfg165_s9301", STYLE_ORCH_FINALE_A, LYRICS_SOLO_CLIMAX_END, 1.65, 9301, 90.0),
        ("z23_B_orchviolins_gainend_cfg180_s9302", STYLE_ORCH_FINALE_B, LYRICS_SOLO_CLIMAX_END, 1.80, 9302, 92.0),
        ("z23_C_orchviolins_gainend_cfg170_s9303", STYLE_ORCH_FINALE_B, LYRICS_CLIMAX_END, 1.70, 9303, 86.0),
    ]

    results = []
    for rid, style, lyr, cfg, seed, dur in candidates:
        print(f"\n=== Generating [{rid}] (cfg={cfg}, seed={seed}, dur={dur}s) ===", flush=True)
        art = run_yue2_native_generation(
            out_dir=Z23_DIR,
            run_id=rid,
            style=style,
            lyrics=lyr,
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
            parent_run_id="ds01_h2_A_cfg155_s8401",
            parent_wav_for_exact_prefix=None,
            timeout_sec=1500,
        )
        rep = audit_candidate(Path(art.wav_path), rid, pref_dur)
        rep["stopReason"] = str(art.stop_reason)
        rep["cfgScale"] = float(cfg)
        rep["seed"] = int(seed)
        rep["contextStartSec"] = act_s
        rep["contextEndSec"] = act_e
        results.append(rep)
        print(
            f"  RESULT [{rid}]: dur={rep['durationSec']}s | stop={rep['stopReason']} | bpm={rep['bpm']} | "
            f"AI={rep['audioIntegrity']} | other(orch)={rep['lastStandStemsDb']['other']}dB | "
            f"gtr={rep['lastStandStemsDb']['guitar']}dB | voc={rep['allNewVocalsDb']}dB | tail={rep['tailRmsProfileDb']}",
            flush=True,
        )

    out_json = REPO_ROOT / "docs/production-tests/dust_signal_data/rev2_zone23_climax_finale_candidates.json"
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()

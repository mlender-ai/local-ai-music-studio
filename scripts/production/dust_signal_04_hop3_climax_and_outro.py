#!/usr/bin/env python3
"""DUST SIGNAL — 01 'Frontier Command' — Stage 4 / Hop 3 (Counter Offensive Peak -> Last Stand Climax -> Return to Frontier Outro).

Anchors strictly on approved Hop 2 Winner `ds01_h2_A_cfg155_s8401` (`66.24..84.24s` = 18.0s of 100% pure instrumental
Desert Silence exit -> soaring Counter Offensive Lead Electric Guitar Solo; Demucs vocals = -72.3 dB — stopping
1.76 full seconds BEFORE the 86.0s vocal hallucination!).

Zero vocal trigger words anywhere in `style` or `lyrics` (strictly `[instrumental]` + `[outro]`).
Generates 2 candidates (`dur=96s` -> `~78s` NEW music = total song `~4:22`):
  1. Counter Offensive Solo Peak (`3:06–3:26`): expressive overdriven lead electric guitar solo soaring higher with bends & vibrato
  2. Last Stand (`3:26–4:02`): monumental full orchestral progressive rock climax — dual heavy rhythm guitars, soaring lead guitar,
     pounding live acoustic rock drums & crash cymbals, growling electric bass, heroic French horns, low brass, sweeping strings
  3. Return to Frontier (`4:02–4:22`): gradual orchestral & guitar wind-down returning cleanly to the opening D-minor
     desert analog synth drone, deep cello pedal, and sparse clean electric guitar for seamless in-game looping!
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
H3_DIR = OUT_ROOT / "04_stage4_hop3_climax_outro"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_h3"
)
H3_DIR.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

H2_TOKENS = H2_DIR / "ds01_h2_A_cfg155_s8401_tokens.csv"
CTX_START = 66.24
CTX_END = 84.24  # Exact beat 84.226s, 1.76s BEFORE vocal, -72.3 dB vocals!

STYLE_HOP3 = (
    "pure instrumental cinematic progressive rock and symphonic rock sci-fi military game soundtrack climax and atmospheric ending, "
    "112 bpm, D minor, 4/4 human rock groove, "
    "continuing the expressive overdriven lead electric guitar solo with high sustained string bends, slides, and warm tube amp vibrato "
    "building via thunderous live acoustic tom fills into a monumental, heroic full-band and full-orchestra Last Stand climax, "
    "featuring massive dual-tracked distorted rhythm guitars, soaring melodic lead electric guitar, pounding human acoustic rock drums "
    "with crashing cymbals, driving growling electric bass, heroic French horn fanfare, deep low brass trombones, and sweeping symphonic strings "
    "expanding the heroic D minor theme in triumphant military harmony, "
    "then in the final 16 seconds gradually tapering the drums, distortion guitars, and brass down into a haunting desert frontier ending "
    "of wide analog synthesizer drone, deep solo cello pedal, and sparse clean electric guitar notes resolving softly onto D minor, "
    "professional game soundtrack mix, pure instrumental"
)

LYRICS_PURE_INST = """[instrumental]

[instrumental]

[outro]
"""


def audit_hop3(wav_path: Path, rid: str, pref_dur: float) -> dict:
    arr, sr = sf.read(str(wav_path), dtype="float64", always_2d=True)
    dur = len(arr) / float(sr)
    peak_raw = float(np.max(np.abs(arr)))
    arr_trim = arr * (0.89 / max(peak_raw, 1e-9)) if peak_raw > 0.95 else arr
    ai = scan_audio_integrity(arr_trim, sr)

    y_new = librosa.resample(arr[int((pref_dur + 2) * sr) : int((dur - 2) * sr)].mean(axis=1), orig_sr=sr, target_sr=22050)
    tempo, _ = librosa.beat.beat_track(y=y_new, sr=22050)
    bpm = round(float(np.atleast_1d(tempo)[0]), 2)

    rms_profile = {}
    for k, (a, b) in enumerate([
        (pref_dur, pref_dur + 20),
        (pref_dur + 20, pref_dur + 48),
        (pref_dur + 48, pref_dur + 66),
        (pref_dur + 66, dur - 0.5),
    ]):
        if a < dur - 2.0:
            seg = arr[int(a * sr) : min(len(arr), int(b * sr))]
            rms_profile[f"seg{k+1}_{int(a)}_{int(min(b, dur))}s"] = round(
                20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2
            )

    sep_dir = H3_DIR / "demucs_audit" / rid
    sroot = sep_dir / "htdemucs_6s" / wav_path.stem
    if not (sroot / "vocals.wav").is_file():
        subprocess.run(
            [sys.executable, "-m", "demucs", "-n", "htdemucs_6s", "-d", "cpu",
             "-o", str(sep_dir), str(wav_path)],
            check=True,
        )
    stems = {}
    for st in ("drums", "bass", "guitar", "piano", "other", "vocals"):
        s_arr, s_sr = sf.read(str(sroot / f"{st}.wav"), dtype="float64", always_2d=True)
        seg = s_arr[int((pref_dur + 1.0) * s_sr) : min(len(s_arr), int((dur - 1.0) * s_sr))]
        stems[st] = round(20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2)

    tmp_norm = H3_DIR / f"_tmp_{rid}_norm.wav"
    sf.write(str(tmp_norm), arr_trim.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    c1 = AUD_DIR / f"{rid}_p1_solo_and_climax.mp3"
    c2 = AUD_DIR / f"{rid}_p2_climax_and_outro.mp3"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "12.0", "-t", "46.0", "-i", str(tmp_norm), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(c1)], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "54.0", "-t", "46.0", "-i", str(tmp_norm), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(c2)], check=True)
    tmp_norm.unlink(missing_ok=True)

    return {
        "runId": rid,
        "wavPath": str(wav_path),
        "auditionClips": [str(c1), str(c2)],
        "durationSec": round(dur, 2),
        "newMusicSec": round(dur - pref_dur, 2),
        "measuredBpmNew": bpm,
        "audioIntegrityTrimmed": str(ai["verdict"]),
        "rawPeakDbfs": round(20.0 * np.log10(max(peak_raw, 1e-12)), 2),
        "rmsProfileDb": rms_profile,
        "demucsStemsNewDb": stems,
        "zeroVocalClean": bool(stems["vocals"] < -36.0),
    }


def main() -> None:
    ph = validate_yue2_style_prompt(STYLE_HOP3)
    assert ph["safeForYue2"], f"Prompt failed hygiene: {ph}"

    h2_tok = H2_TOKENS.read_text(encoding="utf-8").strip()
    ctx_tok_csv, act_s, act_e, n_toks = trim_semantic_tokens_for_range(
        h2_tok, source_start_sec=CTX_START, source_end_sec=CTX_END
    )
    pref_dur = round(act_e - act_s, 3)
    print(f"[Hop 3 Context from Hop 2 A] raw [{act_s}s..{act_e}s] = {n_toks} frames ({pref_dur}s, -72.3 dB vocals!)", flush=True)

    results = []
    for rid, cfg, sd in [
        ("ds01_h3_A_cfg150_s8501", 1.50, 8501),
        ("ds01_h3_B_cfg165_s8502", 1.65, 8502),
    ]:
        print(f"\n>>> Generating Hop 3 Candidate {rid} (cfg={cfg}, seed={sd}, total dur=96s -> ~78s new)...", flush=True)
        art = run_yue2_native_generation(
            run_id=rid,
            out_dir=H3_DIR,
            style=STYLE_HOP3,
            lyrics=LYRICS_PURE_INST,
            abc="",
            cot="full",
            duration_sec=96.0,
            lm_seed=sd,
            seed=sd + 1000,
            steps=32,
            cfg_scale=cfg,
            source_tokens_csv=ctx_tok_csv,
            source_start_sec=0.0,
            source_end_sec=pref_dur,
            parent_run_id="ds01_h2_A_cfg155_s8401",
            parent_wav_for_exact_prefix=None,
            timeout_sec=1500,
        )
        res = audit_hop3(Path(art.wav_path), rid, pref_dur)
        res["stopReason"] = str(art.stop_reason)
        res["cfgScale"] = float(cfg)
        res["seed"] = int(sd)
        res["contextStartSec"] = act_s
        res["contextEndSec"] = act_e
        results.append(res)
        print(
            f"  [{rid}] dur={res['durationSec']}s (+{res['newMusicSec']}s new) | BPM={res['measuredBpmNew']} | "
            f"arc={res['rmsProfileDb']} | stems={res['demucsStemsNewDb']} | zeroVocal={res['zeroVocalClean']}",
            flush=True,
        )

    out_json = REPO_ROOT / "docs/production-tests/dust_signal_data/stage4_hop3_candidates.json"
    out_json.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nDONE! Saved Hop 3 audit JSON: {out_json}", flush=True)


if __name__ == "__main__":
    main()

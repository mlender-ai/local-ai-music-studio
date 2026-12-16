#!/usr/bin/env python3
"""DUST SIGNAL — 01 'Frontier Command' — Stage 2 / Hop 1 Sequential Native Continuation.

Anchors strictly on approved Stage 1 Candidate D (`ds01_s1_D_symphprog_self_cfg150_s8201`, 112.35 BPM, D minor/Phrygian):
  - Slices the final 24.0s of Stage 1 (`46.56..70.56s`: heavy riff + full orchestral entry) as `source_tokens`
    so tempo (112.35 BPM), key (D minor/Phrygian), tube-amp guitar tone, live drum kit, bass, and strings stay
    100% locked while giving AR full creative space to evolve through:
      1. Iron Battalion Peak (`1:10–1:32`): heroic French horns & low brass trading phrases with heavy rock guitars
      2. Tactical Advance (`1:32–2:04`): syncopated progressive rock riff variation, driving electric bass & drum fills, cello ostinato
      3. Desert Silence (`2:04–2:36`): atmospheric de-escalation into spacious clean electric guitar arpeggios,
         deep cello ostinato, desert analog synth pad, restrained bass & steady subtle drums, swelling at the end
         with brass and tom fills ready to launch Stage 3's Lead Guitar Solo!
  - Generates 2 candidates (`cfg=1.50` & `cfg=1.65`), audits zero vocals, tempo stability, and dynamic drop in Desert Silence.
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
S1_DIR = OUT_ROOT / "01_stage1_foundation"
H1_DIR = OUT_ROOT / "02_stage2_hop1_tactical_silence"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_h1"
)
H1_DIR.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

S1_TOKENS = S1_DIR / "ds01_s1_D_symphprog_self_cfg150_s8201_tokens.csv"
CTX_START = 46.56  # Right before heavy riff explosion (47.0s) through full orchestral strings peak (70.56s)
CTX_END = 70.56    # Exact beat boundary (70.568s) right at end of orchestral climax phrase!

STYLE_HOP1 = (
    "pure instrumental cinematic progressive rock and symphonic rock sci-fi military game soundtrack, "
    "112 bpm, D minor, tight driving 4/4 human rock groove, "
    "continuing with heroic French horns, deep low brass trombones, and soaring strings answering heavy overdriven Marshall tube-amp "
    "electric guitar riffs over pounding acoustic rock drums and growling picked electric bass, "
    "developing into an evolving syncopated progressive rock tactical advance with varied guitar riffs, active melodic electric bass, "
    "dynamic drum grooves and live tom fills, and urgent cello ostinatos, "
    "then dramatically pulling back in the final third into an atmospheric desert tactical breakdown with wide shimmering clean electric guitar "
    "arpeggios, haunting deep cello ostinato, restrained bass, subtle steady drums, and vast desert analog synth pad, "
    "slowly building brass tension and drum anticipation at the very end, "
    "cohesive live human rock band and symphonic orchestra production, pure instrumental"
)

LYRICS_PURE_INST = """[instrumental]

[instrumental]

[bridge]
"""


def audit_hop1(wav_path: Path, rid: str, pref_dur: float) -> dict:
    arr, sr = sf.read(str(wav_path), dtype="float64", always_2d=True)
    dur = len(arr) / float(sr)
    peak_raw = float(np.max(np.abs(arr)))
    arr_trim = arr * (0.89 / max(peak_raw, 1e-9)) if peak_raw > 0.95 else arr
    ai = scan_audio_integrity(arr_trim, sr)

    # Measure BPM on new section (pref_dur+2 .. dur-2)
    y_new = librosa.resample(arr[int((pref_dur + 2) * sr) : int((dur - 1) * sr)].mean(axis=1), orig_sr=sr, target_sr=22050)
    tempo, _ = librosa.beat.beat_track(y=y_new, sr=22050)
    bpm = round(float(np.atleast_1d(tempo)[0]), 2)

    # 15s RMS profile across new music to verify Iron Battalion -> Tactical Advance -> Desert Silence dynamic arc!
    rms_profile = {}
    for k, (a, b) in enumerate([
        (pref_dur, pref_dur + 20),
        (pref_dur + 20, pref_dur + 45),
        (pref_dur + 45, pref_dur + 68),
        (pref_dur + 68, dur - 0.5),
    ]):
        if a < dur - 2.0:
            seg = arr[int(a * sr) : min(len(arr), int(b * sr))]
            rms_profile[f"seg{k+1}_{int(a)}_{int(min(b, dur))}s"] = round(
                20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2
            )

    # CPU Demucs 6s audit on new section
    sep_dir = H1_DIR / "demucs_audit" / rid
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

    # Export two overlapping 44.1k/192k audition clips covering the join + entire new music!
    tmp_norm = H1_DIR / f"_tmp_{rid}_norm.wav"
    sf.write(str(tmp_norm), arr_trim.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    c1 = AUD_DIR / f"{rid}_p1_join_and_tactical.mp3"
    c2 = AUD_DIR / f"{rid}_p2_silence_and_build.mp3"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "18.0", "-t", "50.0", "-i", str(tmp_norm), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(c1)], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "64.0", "-t", "52.0", "-i", str(tmp_norm), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(c2)], check=True)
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
    ph = validate_yue2_style_prompt(STYLE_HOP1)
    assert ph["safeForYue2"], f"Prompt failed hygiene: {ph}"

    s1_tok = S1_TOKENS.read_text(encoding="utf-8").strip()
    ctx_tok_csv, act_s, act_e, n_toks = trim_semantic_tokens_for_range(
        s1_tok, source_start_sec=CTX_START, source_end_sec=CTX_END
    )
    pref_dur = round(act_e - act_s, 3)
    print(f"[Hop 1 Context from Stage 1 D] raw [{act_s}s..{act_e}s] = {n_toks} frames ({pref_dur}s)", flush=True)

    results = []
    for rid, cfg, sd in [
        ("ds01_h1_A_cfg150_s8301", 1.50, 8301),
        ("ds01_h1_B_cfg165_s8302", 1.65, 8302),
    ]:
        print(f"\n>>> Generating Hop 1 Candidate {rid} (cfg={cfg}, seed={sd}, total dur=112s -> ~88s new)...", flush=True)
        art = run_yue2_native_generation(
            run_id=rid,
            out_dir=H1_DIR,
            style=STYLE_HOP1,
            lyrics=LYRICS_PURE_INST,
            abc="",
            cot="full",
            duration_sec=112.0,
            lm_seed=sd,
            seed=sd + 1000,
            steps=32,
            cfg_scale=cfg,
            source_tokens_csv=ctx_tok_csv,
            source_start_sec=0.0,
            source_end_sec=pref_dur,
            parent_run_id="ds01_s1_D_symphprog_self_cfg150_s8201",
            parent_wav_for_exact_prefix=None,
            timeout_sec=1500,
        )
        res = audit_hop1(Path(art.wav_path), rid, pref_dur)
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

    out_json = REPO_ROOT / "docs/production-tests/dust_signal_data/stage2_hop1_candidates.json"
    out_json.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nDONE! Saved Hop 1 audit JSON: {out_json}", flush=True)


if __name__ == "__main__":
    main()

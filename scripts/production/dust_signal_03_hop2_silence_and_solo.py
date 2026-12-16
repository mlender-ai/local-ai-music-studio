#!/usr/bin/env python3
"""DUST SIGNAL — 01 'Frontier Command' — Stage 3 / Hop 2 (Desert Silence 2:00-2:34 -> Counter Offensive Solo 2:34-3:10).

Anchors on approved Hop 1 Winner `ds01_h1_A_cfg150_s8301` (`55.00..73.00s` = 18.0s final Tactical Advance surge
ending cleanly on the `73.00s` dramatic turnaround release right at song `2:00.0`):
  - Generates 2 candidates (`dur=94s` -> `~76s` NEW music = song `2:00..3:16`):
      1. Desert Silence (`2:00–2:34`): dramatic dynamic pull-back into wide clean electric guitar arpeggios,
         haunting deep cello ostinato, desert analog synth pad, understated electric bass & subtle steady drums
         (never dead silence!), swelling with French horns & live tom fill.
      2. Counter Offensive (`2:34–3:12`): expressive, singing, melodic overdriven lead electric guitar solo
         (bends, slides, vibrato) developing the D-minor frontier motif, supported by full live human rock band
         + soaring orchestral strings & heroic French horns.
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
H1_DIR = OUT_ROOT / "02_stage2_hop1_tactical_silence"
H2_DIR = OUT_ROOT / "03_stage3_hop2_silence_solo"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_h2"
)
H2_DIR.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

H1_TOKENS = H1_DIR / "ds01_h1_A_cfg150_s8301_tokens.csv"
CTX_START = 55.00
CTX_END = 73.00  # Exact turnaround exit right before 73.5s silence -> song 2:00.0!

STYLE_HOP2 = (
    "pure instrumental cinematic progressive rock and symphonic rock sci-fi military game soundtrack, "
    "112 bpm, D minor, 4/4 time, "
    "releasing gently out of the heavy cadence into a spacious, haunting desert tactical breakdown for 32 seconds "
    "featuring wide shimmering clean electric guitar arpeggios, deep brooding cello ostinato, vast analog sci-fi synthesizer pad, "
    "understated melodic electric bass, and subtle steady atmospheric percussion, "
    "then gradually swelling with heroic French horns, deep orchestral brass, and a thunderous live acoustic tom fill "
    "erupting into an expressive, soaring melodic overdriven lead electric guitar solo with warm tube amp sustain, "
    "soulful string bends, slides, and singing vibrato developing the heroic D minor theme, "
    "supported tightly by full live human rock drums, driving electric bass, heavy rhythm guitars, and sweeping symphonic strings and brass, "
    "epic dynamic contrast, studio progressive rock and orchestral soundtrack mix, pure instrumental"
)

LYRICS_PURE_INST = """[bridge]

[guitar solo]
"""


def audit_hop2(wav_path: Path, rid: str, pref_dur: float) -> dict:
    arr, sr = sf.read(str(wav_path), dtype="float64", always_2d=True)
    dur = len(arr) / float(sr)
    peak_raw = float(np.max(np.abs(arr)))
    arr_trim = arr * (0.89 / max(peak_raw, 1e-9)) if peak_raw > 0.95 else arr
    ai = scan_audio_integrity(arr_trim, sr)

    y_new = librosa.resample(arr[int((pref_dur + 2) * sr) : int((dur - 1) * sr)].mean(axis=1), orig_sr=sr, target_sr=22050)
    tempo, _ = librosa.beat.beat_track(y=y_new, sr=22050)
    bpm = round(float(np.atleast_1d(tempo)[0]), 2)

    rms_profile = {}
    for k, (a, b) in enumerate([
        (pref_dur + 1, pref_dur + 20),
        (pref_dur + 20, pref_dur + 38),
        (pref_dur + 38, pref_dur + 58),
        (pref_dur + 58, dur - 0.5),
    ]):
        if a < dur - 2.0:
            seg = arr[int(a * sr) : min(len(arr), int(b * sr))]
            rms_profile[f"seg{k+1}_{int(a)}_{int(min(b, dur))}s"] = round(
                20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2
            )

    sep_dir = H2_DIR / "demucs_audit" / rid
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

    tmp_norm = H2_DIR / f"_tmp_{rid}_norm.wav"
    sf.write(str(tmp_norm), arr_trim.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    c1 = AUD_DIR / f"{rid}_p1_join_and_silence.mp3"
    c2 = AUD_DIR / f"{rid}_p2_guitar_solo.mp3"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "12.0", "-t", "46.0", "-i", str(tmp_norm), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(c1)], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "52.0", "-t", "46.0", "-i", str(tmp_norm), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(c2)], check=True)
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
    ph = validate_yue2_style_prompt(STYLE_HOP2)
    assert ph["safeForYue2"], f"Prompt failed hygiene: {ph}"

    h1_tok = H1_TOKENS.read_text(encoding="utf-8").strip()
    ctx_tok_csv, act_s, act_e, n_toks = trim_semantic_tokens_for_range(
        h1_tok, source_start_sec=CTX_START, source_end_sec=CTX_END
    )
    pref_dur = round(act_e - act_s, 3)
    print(f"[Hop 2 Context from Hop 1 A] raw [{act_s}s..{act_e}s] = {n_toks} frames ({pref_dur}s)", flush=True)

    results = []
    for rid, cfg, sd in [
        ("ds01_h2_A_cfg155_s8401", 1.55, 8401),
        ("ds01_h2_B_cfg175_s8402", 1.75, 8402),
    ]:
        print(f"\n>>> Generating Hop 2 Candidate {rid} (cfg={cfg}, seed={sd}, total dur=94s -> ~76s new)...", flush=True)
        art = run_yue2_native_generation(
            run_id=rid,
            out_dir=H2_DIR,
            style=STYLE_HOP2,
            lyrics=LYRICS_PURE_INST,
            abc="",
            cot="full",
            duration_sec=94.0,
            lm_seed=sd,
            seed=sd + 1000,
            steps=32,
            cfg_scale=cfg,
            source_tokens_csv=ctx_tok_csv,
            source_start_sec=0.0,
            source_end_sec=pref_dur,
            parent_run_id="ds01_h1_A_cfg150_s8301",
            parent_wav_for_exact_prefix=None,
            timeout_sec=1500,
        )
        res = audit_hop2(Path(art.wav_path), rid, pref_dur)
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

    out_json = REPO_ROOT / "docs/production-tests/dust_signal_data/stage3_hop2_candidates.json"
    out_json.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nDONE! Saved Hop 2 audit JSON: {out_json}", flush=True)


if __name__ == "__main__":
    main()

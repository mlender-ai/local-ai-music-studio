#!/usr/bin/env python3
"""DUST SIGNAL OST 03A (Track A — Space-Western Frontier Anthem) — Stage 4 / Hop 3.

Anchored STRICTLY PRE-VOCAL on ear-approved Track A Hop 2 winner:
  `ost03A_h2_2_frontier_symph_mobilization_cfg155_s8302` (`89.10 BPM` exact, `D# minor`):
    - Verified via per-second CPU Demucs vocal RMS: `60..79s` is `-86..-94 dB` (wordless male vocal enters at `79.6..80s`).
    - Exact 6-bar pre-vocal context slice: `61.32..77.32s` (`16.00s`, `400` frames, ending 2.2s strictly BEFORE vocal!)
      capturing the crisp military snare + staccato orchestral strings march (`61.3..74.6s`) AND the explosive
      full-band + orchestra launch (`74.65..77.32s`).

Musical Role of Track A Hop 3 (`dur=104.0s` -> `+88.0s` new music, cumulative `~4:42` of a `5:20-5:35` epic):
  - Act IV — Monumental Space-Western Rock & Symphonic Orchestra Grand Climax:
    1. Explodes directly from the military march launch into full-scale heroic symphonic brass (French horns, trumpets,
       trombones), soaring orchestral strings, heavy crunching western-rock power chords, warm bass, and thunderous live drums.
    2. Features an expressive, soaring blues-western overdriven lead electric guitar solo with soulful bends and vibrato
       trading glorious call-and-response with triumphant orchestral brass and strings.
    3. Builds to one crowning monumental frontier rock-and-orchestra summit ready for Hop 4's lone clean space-western
       guitar arpeggio bookend outro (`~5:20-5:35`)!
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

OUT_ROOT = REPO_ROOT / "outputs/exports/DUST_SIGNAL_03_Theme03/TrackA_Full_OST"
H2_DIR = OUT_ROOT / "03_hop2_military_symphonic"
H3_DIR = OUT_ROOT / "04_hop3_grand_climax"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_03A_h3"
)
DATA_DIR = REPO_ROOT / "docs/production-tests/dust_signal_03_data"
for d in (H3_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

H2_TOKENS = H2_DIR / "ost03A_h2_2_frontier_symph_mobilization_cfg155_s8302_tokens.csv"
CTX_START = 61.32  # beat[89] = 61.324s (frame 1533)
CTX_END = 77.32    # beat[113] = 77.322s (frame 1933 -> 400 frames = 16.00s = 6 bars exact, 2.2s strictly pre-vocal!)

STYLE_H3_1 = (
    "Pure instrumental monumental cinematic space-western rock and symphonic orchestra game soundtrack climax, 90 bpm, D# minor, "
    "exploding directly from the military snare march into full triumphant symphonic brass fanfares with heroic French horns, trumpets, and low trombones "
    "uniting with soaring orchestral strings, heavy crunching southern-prog rock rhythm electric guitars, punchy electric bass, and thunderous live acoustic rock drums with tom fills and crash cymbals, "
    "spotlighting a soaring expressive blues-western overdriven lead electric guitar solo with soulful bends and vibrato answering the heroic orchestral brass, "
    "developing through a wide dramatic dynamic peak into a glorious crowning space-frontier orchestral rock summit, "
    "rich warm cinema studio master, strictly instrumental band and live orchestra"
)

STYLE_H3_2 = (
    "Pure instrumental epic space-western progressive rock and heroic symphonic military game OST finale, 90 bpm, D# minor, "
    "surging powerfully out of the marching strings and snare into an authoritative grand orchestral rock anthem "
    "driven by massive live acoustic rock drums, gritty warm electric bass, chunky overdriven frontier rhythm guitars, "
    "driving orchestral string ostinatos, and bold heroic French horn and trumpet melodies, "
    "unleashing a blistering lyrical overdriven electric guitar and steel slide guitar solo soaring over the full rock band and symphonic brass, "
    "culminating in an unforgettable majestic frontier triumph with huge spacious live drum crashes and warm analog amp tone, pure instrumental"
)

LYRICS_STRICT_INST = "[instrumental]\n\n[instrumental]\n\n[instrumental]\n"


def audit_hop(wav_path: Path, rid: str, pref_dur: float) -> dict:
    arr, sr = sf.read(str(wav_path), dtype="float64", always_2d=True)
    dur = len(arr) / float(sr)
    peak_raw = float(np.max(np.abs(arr)))
    arr_n = arr * (0.89 / max(peak_raw, 1e-9)) if peak_raw > 0.95 else arr
    ai = scan_audio_integrity(arr_n, sr)

    y22 = librosa.resample(arr_n[int((pref_dur + 2) * sr) : int((dur - 2) * sr)].mean(axis=1), orig_sr=sr, target_sr=22050)
    tempo, _ = librosa.beat.beat_track(y=y22, sr=22050)
    bpm = round(float(np.atleast_1d(tempo)[0]), 2)

    arc = {}
    for k, (a, b) in enumerate([
        (pref_dur, pref_dur + 28),
        (pref_dur + 28, pref_dur + 58),
        (pref_dur + 58, dur - 0.5),
    ]):
        seg = arr_n[int(a * sr) : min(len(arr_n), int(b * sr))]
        arc[f"seg{k+1}_{int(a)}_{int(min(b, dur))}s"] = round(
            20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2
        )

    sep_dir = H3_DIR / "demucs_audit" / rid
    sroot = sep_dir / "htdemucs_6s" / wav_path.stem
    if not (sroot / "vocals.wav").is_file():
        subprocess.run(
            [sys.executable, "-m", "demucs", "-n", "htdemucs_6s", "-d", "cpu", "-o", str(sep_dir), str(wav_path)],
            check=True,
        )
    stems = {}
    vocal_first_sec = None
    for st in ("drums", "bass", "guitar", "piano", "other", "vocals"):
        sa, ssr = sf.read(str(sroot / f"{st}.wav"), dtype="float64", always_2d=True)
        seg = sa[int((pref_dur + 1) * ssr) : int((dur - 1) * ssr)]
        stems[st] = round(20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2)
        if st == "vocals":
            vm = sa.mean(axis=1)
            for sec in range(int(pref_dur), int(dur)):
                vseg = vm[sec * ssr : (sec + 1) * ssr]
                vdb = 20.0 * np.log10(float(np.sqrt(np.mean(vseg ** 2) + 1e-12)))
                if vdb > -34.0:
                    vocal_first_sec = sec
                    break

    tmp = H3_DIR / f"_tmp_{rid}.wav"
    sf.write(str(tmp), arr_n.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    c1 = AUD_DIR / f"{rid}_p1_10_60s.mp3"
    c2 = AUD_DIR / f"{rid}_p2_52_end.mp3"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "10.0", "-t", "50.0", "-i", str(tmp), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(c1)], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "52.0", "-i", str(tmp), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(c2)], check=True)
    tmp.unlink(missing_ok=True)

    return {
        "runId": rid,
        "wavPath": str(wav_path),
        "durationSec": round(dur, 3),
        "newMusicSec": round(dur - pref_dur, 3),
        "bpm": bpm,
        "audioIntegrity": ai["verdict"],
        "rmsArcDb": arc,
        "demucsStemsDb": stems,
        "vocalFirstOverMinus34dBSec": vocal_first_sec,
        "zeroVocalClean": bool(stems["vocals"] < -45.0 and vocal_first_sec is None),
        "auditionClips": [str(c1), str(c2)],
    }


def main() -> None:
    for nm, s in [("H3_1", STYLE_H3_1), ("H3_2", STYLE_H3_2)]:
        ph = validate_yue2_style_prompt(s)
        print(f"Prompt hygiene {nm}: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    h2_tok = H2_TOKENS.read_text(encoding="utf-8").strip()
    ctx_tok_csv, act_s, act_e, n_toks = trim_semantic_tokens_for_range(
        h2_tok, source_start_sec=CTX_START, source_end_sec=CTX_END
    )
    pref_dur = round(act_e - act_s, 3)
    print(f"Track A H2_2 pre-vocal context: [{act_s}..{act_e}s] -> {n_toks} frames ({pref_dur}s)", flush=True)

    results = []
    for rid, style, cfg, seed in [
        ("ost03A_h3_1_grand_frontier_climax_cfg148_s8401", STYLE_H3_1, 1.48, 8401),
        ("ost03A_h3_2_western_orch_finale_cfg152_s8402", STYLE_H3_2, 1.52, 8402),
    ]:
        print(f"\n=== Generating Track A Hop 3 [{rid}] (dur=104s, cfg={cfg}, seed={seed}) ===", flush=True)
        art = run_yue2_native_generation(
            out_dir=H3_DIR,
            run_id=rid,
            style=style,
            lyrics=LYRICS_STRICT_INST,
            abc="",
            cot="full",
            duration_sec=104.0,
            lm_seed=seed,
            seed=seed + 1000,
            steps=32,
            cfg_scale=cfg,
            source_tokens_csv=ctx_tok_csv,
            source_start_sec=0.0,
            source_end_sec=pref_dur,
            parent_run_id="ost03A_h2_2_frontier_symph_mobilization_cfg155_s8302",
            parent_wav_for_exact_prefix=None,
            timeout_sec=1200,
        )
        rep = audit_hop(Path(art.wav_path), rid, pref_dur)
        rep["stopReason"] = str(art.stop_reason)
        rep["cfgScale"] = cfg
        rep["seed"] = seed
        rep["contextStartSec"] = act_s
        rep["contextEndSec"] = act_e
        results.append(rep)
        print(
            f"  RESULT [{rid}]: dur={rep['durationSec']}s (+{rep['newMusicSec']}s) | BPM={rep['bpm']} | "
            f"AI={rep['audioIntegrity']} | arc={rep['rmsArcDb']} | stems={rep['demucsStemsDb']} | "
            f"voc1st={rep['vocalFirstOverMinus34dBSec']} | zeroVoc={rep['zeroVocalClean']}",
            flush=True,
        )

    out_json = DATA_DIR / "trackA_hop3_candidates.json"
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""DUST SIGNAL OST 03A (Track A — Space-Western Frontier Anthem) — Stage 3 / Hop 2.

Anchored on ear-approved Track A Hop 1 winner:
  `ost03A_h1_2_frontier_rock_brass_cfg155_s8202` (`89.10 BPM` exact, `D# minor`, ZERO human vocals):
    - Exact 6-bar context slice: `80.00..95.96s` (`15.96s`, `399` frames) capturing the final bars of the soaring
      bent electric guitar solo, the dramatic breath stop (`86..90s`), and the heavy chugging rock surge (`90.6..95.9s`).

Musical Role of Track A Hop 2 (`dur=96.0s` -> `+80.0s` new music, cumulative `~3:31` of a `5:20-5:45` suite):
  - Mirrors Terran Theme 4 Act II's unforgettable cinematic contrast:
    1. Rides out the heavy rock surge for a short phrase before opening into a vast atmospheric frontier canyon
       interlude with deep cello sustain, resonant reverb-soaked clean/baritone western electric guitar chords,
       and distant orchestral timpani thuds.
    2. Escalates into a crisp, commanding military spiccato orchestral string march, tight orchestral snare rolls,
       and soaring noble heroic French horn & trumpet war fanfares backed by warm frontier guitar and deep bass —
       building massive anticipation for Act IV's Grand Space-Western Rock & Full Orchestra Climax (Hop 3)!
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
H1_DIR = OUT_ROOT / "02_hop1_frontier_anthem"
H2_DIR = OUT_ROOT / "03_hop2_military_symphonic"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_03A_h2"
)
DATA_DIR = REPO_ROOT / "docs/production-tests/dust_signal_03_data"
for d in (H2_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

H1_TOKENS = H1_DIR / "ost03A_h1_2_frontier_rock_brass_cfg155_s8202_tokens.csv"
CTX_START = 80.00  # beat[104] = 79.993s (frame 2000)
CTX_END = 95.96    # frame 2399 -> 399 frames = 15.96s = 6 bars exact!

STYLE_H2_1 = (
    "Pure instrumental cinematic military sci-fi symphonic orchestra and space-western rock game soundtrack, 90 bpm, D# minor, "
    "transitioning dynamically out of the heavy electric guitar riff into a vast moody frontier canyon interlude "
    "led by deep brooding cello sustain, wide dusty reverb-drenched clean western electric guitar chords, atmospheric space pad, and resonant orchestral timpani, "
    "then building purposefully into a crisp militaristic spiccato orchestral string march with tight military snare drums, "
    "bold noble French horns, heroic soaring trumpets, and rich low brass trombones answering warm gritty frontier guitar chords, "
    "epic Hollywood cinema score scale with natural breathing dynamics and grand orchestral brass majesty, warm studio mix"
)

STYLE_H2_2 = (
    "Pure instrumental epic space-western symphonic rock and heroic military orchestral sci-fi game soundtrack, 90 bpm, D# minor, "
    "resolving the chugging rock section cleanly into an expansive atmospheric desert frontier bridge featuring shimmering clean western electric guitar arpeggios, "
    "deep warm cello harmonies, expressive low horn calls, and rolling orchestral timpani, "
    "before rising triumphantly into a driving symphonic mobilization march powered by urgent staccato strings, crisp military snare, "
    "heroic French horn and brass fanfares, deep electric bass, and warm overdriven frontier electric guitar swelling toward a massive finale, "
    "wide cinematic orchestral rock studio production"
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
        (pref_dur, pref_dur + 26),
        (pref_dur + 26, pref_dur + 54),
        (pref_dur + 54, dur - 0.5),
    ]):
        seg = arr_n[int(a * sr) : min(len(arr_n), int(b * sr))]
        arc[f"seg{k+1}_{int(a)}_{int(min(b, dur))}s"] = round(
            20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2
        )

    sep_dir = H2_DIR / "demucs_audit" / rid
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

    tmp = H2_DIR / f"_tmp_{rid}.wav"
    sf.write(str(tmp), arr_n.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    c1 = AUD_DIR / f"{rid}_p1_10_58s.mp3"
    c2 = AUD_DIR / f"{rid}_p2_50_end.mp3"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "10.0", "-t", "48.0", "-i", str(tmp), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(c1)], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "50.0", "-i", str(tmp), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(c2)], check=True)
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
    for nm, s in [("H2_1", STYLE_H2_1), ("H2_2", STYLE_H2_2)]:
        ph = validate_yue2_style_prompt(s)
        print(f"Prompt hygiene {nm}: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    h1_tok = H1_TOKENS.read_text(encoding="utf-8").strip()
    ctx_tok_csv, act_s, act_e, n_toks = trim_semantic_tokens_for_range(
        h1_tok, source_start_sec=CTX_START, source_end_sec=CTX_END
    )
    pref_dur = round(act_e - act_s, 3)
    print(f"Track A H1_2 context: [{act_s}..{act_e}s] -> {n_toks} frames ({pref_dur}s)", flush=True)

    results = []
    for rid, style, cfg, seed in [
        ("ost03A_h2_1_canyon_military_march_cfg150_s8301", STYLE_H2_1, 1.50, 8301),
        ("ost03A_h2_2_frontier_symph_mobilization_cfg155_s8302", STYLE_H2_2, 1.55, 8302),
    ]:
        print(f"\n=== Generating Track A Hop 2 [{rid}] (dur=96s, cfg={cfg}, seed={seed}) ===", flush=True)
        art = run_yue2_native_generation(
            out_dir=H2_DIR,
            run_id=rid,
            style=style,
            lyrics=LYRICS_STRICT_INST,
            abc="",
            cot="full",
            duration_sec=96.0,
            lm_seed=seed,
            seed=seed + 1000,
            steps=32,
            cfg_scale=cfg,
            source_tokens_csv=ctx_tok_csv,
            source_start_sec=0.0,
            source_end_sec=pref_dur,
            parent_run_id="ost03A_h1_2_frontier_rock_brass_cfg155_s8202",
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

    out_json = DATA_DIR / "trackA_hop2_candidates.json"
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()

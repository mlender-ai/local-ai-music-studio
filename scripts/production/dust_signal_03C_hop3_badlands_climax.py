#!/usr/bin/env python3
"""DUST SIGNAL OST 03C (Track C — Outlaw Convoy Badlands Blues-Rock & Dark Military Brass) — Stage 4 / Hop 3.

Anchored on ear-approved Track C Hop 2 winner:
  `ost03C_h2_2_badlands_standoff_march_cfg152_s9302` (`89.10 BPM` exact, `D# minor`, `vocals=-78.57 dB`).
  Exact 6-bar context slice: `79.32..95.32s` (`16.00s`, `400` frames) capturing the filthy bent outlaw slide guitar
  lead slamming into the massive dark military brass & thunderous rock crescendo!

Musical Role of Track C Hop 3 (`dur=92.0s` -> `+76.0s` new music, cumulative `~4:45` of a `5:20-5:40` suite):
  - Act IV — Monumental Badlands War Climax:
    1. Explodes directly from the dark brass & outlaw rock surge into an unforgettable all-out badlands war climax:
       massive thunderous live acoustic rock drums with crashing tom fills, snarling dual tube-overdriven outlaw convoy
       rhythm guitars, deep prowling bass, towering dark heroic military brass (French horns, trombones, trumpets), and
       driving symphonic strings.
    2. Unleashes a blistering, soulful weeping steel slide & overdriven blues-western lead electric guitar climax solo
       trading triumphant phrases with the roaring dark military brass section.
    3. Builds to a crowning monumental badlands resolution ready for Hop 4's dusty lone outlaw slide & clean space-western
       guitar epilogue (`~5:25-5:35`)!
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

OUT_ROOT = REPO_ROOT / "outputs/exports/DUST_SIGNAL_03_Theme03/TrackC_Full_OST"
H2_DIR = OUT_ROOT / "03_hop2_canyon_ambush"
H3_DIR = OUT_ROOT / "04_hop3_badlands_climax"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_03C_h3"
)
DATA_DIR = REPO_ROOT / "docs/production-tests/dust_signal_03_data"
for d in (H3_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

H2_TOKENS = H2_DIR / "ost03C_h2_2_badlands_standoff_march_cfg152_s9302_tokens.csv"
CTX_START = 79.32  # beat[108] = 79.328s (frame 1983)
CTX_END = 95.32    # beat[132] = 95.317s (frame 2383 -> 400 frames = 16.00s = 6 bars exact!)

STYLE_H3_1 = (
    "Pure instrumental monumental badlands space-western outlaw blues-rock and dark military brass war climax game soundtrack, "
    "90 bpm, D# minor, erupting directly out of the dark military brass surge into an overwhelming full-force frontier battle finale, "
    "featuring massive thunderous live acoustic rock drums with booming tom fills and wide crash cymbals, prowling heavy electric bass, "
    "filthy crunching dual overdriven southern-rock convoy guitars, towering dark heroic French horns, trombones, and brass fanfares, "
    "and intense driving low orchestral strings, spotlighting a blistering soulful weeping steel slide and bent overdriven lead electric guitar solo "
    "trading commanding heroic phrases with the dark brass section, building to a crowning triumphant outlaw frontier rock summit, "
    "rich cinema studio master, strictly instrumental"
)

STYLE_H3_2 = (
    "Pure instrumental epic outlaw frontier progressive blues-rock and dark symphonic brass military game OST climax, "
    "90 bpm, D# minor, surging relentlessly out of the heavy brass crescendo with stomping live rock drums, roaring growling electric bass, "
    "snarling tube-overdriven western rhythm guitars, powerful dark military brass stabs and majestic French horn themes, "
    "and dramatic soaring symphonic strings, unleashing a scorching expressive blues-western electric guitar and slide guitar climax solo "
    "intertwined with thunderous brass fanfares and huge live drum fills reaching a glorious monumental resolution, "
    "raw analog amp warmth and studio orchestra depth, pure instrumental"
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
        (pref_dur, pref_dur + 25),
        (pref_dur + 25, pref_dur + 52),
        (pref_dur + 52, dur - 0.5),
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
    c1 = AUD_DIR / f"{rid}_p1_10_55s.mp3"
    c2 = AUD_DIR / f"{rid}_p2_48_end.mp3"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "10.0", "-t", "45.0", "-i", str(tmp), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(c1)], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "48.0", "-i", str(tmp), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(c2)], check=True)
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
    print(f"Track C H2_2 context: [{act_s}..{act_e}s] -> {n_toks} frames ({pref_dur}s)", flush=True)

    results = []
    for rid, style, cfg, seed in [
        ("ost03C_h3_1_badlands_war_climax_cfg148_s9401", STYLE_H3_1, 1.48, 9401),
        ("ost03C_h3_2_outlaw_brass_finale_cfg152_s9402", STYLE_H3_2, 1.52, 9402),
    ]:
        print(f"\n=== Generating Track C Hop 3 [{rid}] (dur=92s, cfg={cfg}, seed={seed}) ===", flush=True)
        art = run_yue2_native_generation(
            out_dir=H3_DIR,
            run_id=rid,
            style=style,
            lyrics=LYRICS_STRICT_INST,
            abc="",
            cot="full",
            duration_sec=92.0,
            lm_seed=seed,
            seed=seed + 1000,
            steps=32,
            cfg_scale=cfg,
            source_tokens_csv=ctx_tok_csv,
            source_start_sec=0.0,
            source_end_sec=pref_dur,
            parent_run_id="ost03C_h2_2_badlands_standoff_march_cfg152_s9302",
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

    out_json = DATA_DIR / "trackC_hop3_candidates.json"
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()

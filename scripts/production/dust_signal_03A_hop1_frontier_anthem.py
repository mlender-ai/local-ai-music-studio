#!/usr/bin/env python3
"""DUST SIGNAL OST 03A (User-Selected Candidate A — Space-Western Frontier Anthem) — Stage 2 / Hop 1.

Anchored BIT-EXACT on user-selected Candidate A parent:
  `ost03_s1_A1_space_western_guitar_anthem_Am_cfg150_s8101` (actual key `D# minor`, `89.10 BPM` / `90 bpm`, `vocals = -89.9 dB`):
    - Exact 8-bar context slice: `37.56..58.88s` (`21.32s`, `533` frames) capturing both the warm reverb-drenched
      clean space-western guitar arpeggio + frontier pad swell (`37.56..48.23s`) AND the live rock drums & bass entry (`48.23..58.88s`).

Musical Role of Track A Hop 1 (`dur=96.0s` -> `+74.68s` new music, cumulative `~2:13` of a `5:20-5:45` 4-movement epic):
  - Expands seamlessly out of A1's clean space-western guitar arpeggio & steady 90 bpm acoustic rock groove,
  - Brings in warm gritty overdriven frontier rhythm electric guitar, expressive steel slide guitar melodic lines,
    and noble heroic French horns & sweeping orchestral strings lifting into a soaring space-western rock anthem!
  - 100% pure instrumental (`zero vocals`, `zero ethnic wind`, `zero EDM`).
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
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_03A_h1"
)
DATA_DIR = REPO_ROOT / "docs/production-tests/dust_signal_03_data"
for d in (H1_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

PARENT_TOKENS = (
    REPO_ROOT
    / "outputs/exports/DUST_SIGNAL_03_Theme03/Stage1_Candidates/raw_takes"
    / "ost03_s1_A1_space_western_guitar_anthem_Am_cfg150_s8101_tokens.csv"
)
CTX_START = 37.56  # beat[56] = 37.547s (frame 939)
CTX_END = 58.88    # beat[88] = 58.863s (frame 1472 -> 533 frames = 21.32s = 8 bars exact!)

STYLE_H1_1 = (
    "Pure instrumental epic cinematic space-western rock and symphonic military sci-fi game soundtrack, 90 bpm, D# minor, "
    "developing organically out of the warm reverb-drenched clean western electric guitar arpeggio and steady live acoustic rock drums, "
    "introducing warm gritty overdriven frontier rhythm guitar chords, punchy warm electric bass, expressive steel slide guitar phrases, "
    "and noble heroic French horns trading soaring frontier themes with sweeping symphonic orchestral strings, "
    "building from dusty outlaw western groove into a majestic wide-horizon orchestral rock anthem with natural drum fills and crash cymbals, "
    "warm spacious cinema studio mix, authentic human band and live symphonic orchestra"
)

STYLE_H1_2 = (
    "Pure instrumental cinematic space-western progressive rock and heroic orchestral sci-fi game soundtrack, 90 bpm, D# minor, "
    "continuing the ringing dusty clean electric guitar arpeggio, warm frontier synth pad, and heavy mid-tempo acoustic rock drums, "
    "expanding with chunky warm crunch western electric guitar riffs, lyrical melodic electric guitar bends, "
    "rich deep cello harmony, bold commanding French horns, trumpets, and soaring symphonic strings carrying a memorable heroic frontier theme, "
    "evolving dynamic live band and orchestral interplay with natural breathing phrases, wide analog studio production"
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
        (pref_dur, pref_dur + 24),
        (pref_dur + 24, pref_dur + 50),
        (pref_dur + 50, dur - 0.5),
    ]):
        seg = arr_n[int(a * sr) : min(len(arr_n), int(b * sr))]
        arc[f"seg{k+1}_{int(a)}_{int(min(b, dur))}s"] = round(
            20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2
        )

    sep_dir = H1_DIR / "demucs_audit" / rid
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

    tmp = H1_DIR / f"_tmp_{rid}.wav"
    sf.write(str(tmp), arr_n.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    c1 = AUD_DIR / f"{rid}_p1_15_60s.mp3"
    c2 = AUD_DIR / f"{rid}_p2_52_end.mp3"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "15.0", "-t", "45.0", "-i", str(tmp), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(c1)], check=True)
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
    for nm, s in [("H1_1", STYLE_H1_1), ("H1_2", STYLE_H1_2)]:
        ph = validate_yue2_style_prompt(s)
        print(f"Prompt hygiene {nm}: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    p_tok = PARENT_TOKENS.read_text(encoding="utf-8").strip()
    ctx_tok_csv, act_s, act_e, n_toks = trim_semantic_tokens_for_range(
        p_tok, source_start_sec=CTX_START, source_end_sec=CTX_END
    )
    pref_dur = round(act_e - act_s, 3)
    print(f"Approved A1 context: [{act_s}..{act_e}s] -> {n_toks} frames ({pref_dur}s)", flush=True)

    results = []
    for rid, style, cfg, seed in [
        ("ost03A_h1_1_western_anthem_horns_cfg150_s8201", STYLE_H1_1, 1.50, 8201),
        ("ost03A_h1_2_frontier_rock_brass_cfg155_s8202", STYLE_H1_2, 1.55, 8202),
    ]:
        print(f"\n=== Generating Track A Hop 1 [{rid}] (dur=96s, cfg={cfg}, seed={seed}) ===", flush=True)
        art = run_yue2_native_generation(
            out_dir=H1_DIR,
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
            parent_run_id="ost03_s1_A1_space_western_guitar_anthem_Am_cfg150_s8101",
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

    out_json = DATA_DIR / "trackA_hop1_candidates.json"
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""DUST SIGNAL OST 02 — 'Orbital Vanguard' (Rev3 Candidate B Expansion) — Stage 2 / Hop 1.

Anchored BIT-EXACT on user-selected Candidate B parent:
  `ov02_rev3_B2_dark_space_breakbeat_brass_Em_cfg150_s7201` (`D# minor`, `95.70 BPM` exact pulse, `vocals = -80.11 dB`):
    - Context slice: `38.88..58.76s` (`19.88s`, `497` frames = exact 8 bars / 32 beats!) of B2's dark, gritty,
      metallic industrial electronic sequence & brooding bass.

Musical Role of Hop 1 (`dur=84.0s` -> `+64.12s` new music, cumulative track reaches `~2:02.9`):
  - Section 11 Steps 2-3:
    1. Immediately locks punchy, crisp, syncopated 1990s industrial/electronic breakbeat drums (dry kick, sharp mechanical
       snare, offbeat metallic hi-hats, 4-bar fills) and deep moving dark analog synth bass onto B2's gritty sequence!
    2. Introduces a prominent, cold, expressive 1990s Roland/Yamaha FM digital synthesizer keyboard main melody and crisp
       rhythmic digital plucks trading tactical call-and-response with dark, bold low synthetic brass stabs & deep brass swells!
    3. Expands in the second half with an intricate new dark keyboard variation, cold metallic FM bells, and wide hollow
       outer-space reverb tension — ZERO violin, ZERO ethnic wind, ZERO 4-on-the-floor club EDM, ZERO vocals!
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

OUT_ROOT = REPO_ROOT / "outputs/exports/DUST_SIGNAL_02_Orbital_Vanguard/Rev3B_Full_OST"
H1_DIR = OUT_ROOT / "02_hop1_synth_brass_drive"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_02_rev3B_h1"
)
DATA_DIR = REPO_ROOT / "docs/production-tests/dust_signal_02_data"
for d in (H1_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

PARENT_TOKENS = (
    REPO_ROOT
    / "outputs/exports/DUST_SIGNAL_02_Orbital_Vanguard/Rev3_DarkSpace_Candidates/raw_takes"
    / "ov02_rev3_B2_dark_space_breakbeat_brass_Em_cfg150_s7201_tokens.csv"
)
CTX_START = 38.88  # Exact beat 38.895s (frame 972)
CTX_END = 58.76    # Exact beat 58.771s (frame 1469 -> 497 frames = 19.88s = 8 bars exact!)

STYLE_H1_A = (
    "Pure instrumental dark hollow deep-space 1990s sci-fi real-time strategy game soundtrack, 96 bpm, D# minor, "
    "continuing the gritty dark metallic industrial synthesizer sequence directly into a punchy syncopated 1990s electronic breakbeat drum groove "
    "with tight mechanical kick, crisp dry snare, ticking offbeat hi-hats, rhythmic industrial percussion, and deep moving dark analog synth bass, "
    "introducing a sharp cold expressive 1990s Roland and Yamaha FM digital synthesizer keyboard main melody and crisp rhythmic digital plucks "
    "trading tense tactical call-and-response with powerful dark low synthetic brass stabs and brooding ominous brass chords echoing across vast empty outer space, "
    "developing into an intricate second keyboard variation with icy metallic FM synth bells and dark spacious harmonic tension, "
    "dark cinematic sci-fi studio production"
)

STYLE_H1_B = (
    "Pure instrumental dark atmospheric 1990s sci-fi military strategy game soundtrack, 96 bpm, D# minor, "
    "building powerfully from the dark gritty metallic synth pulse as heavy punchy syncopated electronic breakbeat drums, "
    "crisp industrial snare, mechanical percussion fills, and deep resonant analog synth bass lock tightly into a menacing tactical groove, "
    "layered with prominent cold 1990s digital synthesizer keyboard riffs, intricate resonant FM keyboard melodies, and glassy digital plucks "
    "answered by deep dark synthetic brass hits and low brass swells reverberating through cold empty outer space, "
    "evolving with complex rhythmic keyboard interplay and dark minor modal chord shifts, wide spacious dark studio mix"
)

LYRICS_STRICT_INST = "[instrumental]\n\n[instrumental]\n"


def audit_hop1(wav_path: Path, rid: str, pref_dur: float) -> dict:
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
        (pref_dur, pref_dur + 21),
        (pref_dur + 21, pref_dur + 43),
        (pref_dur + 43, dur - 0.5),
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
    for st in ("drums", "bass", "guitar", "piano", "other", "vocals"):
        sa, ssr = sf.read(str(sroot / f"{st}.wav"), dtype="float64", always_2d=True)
        seg = sa[int((pref_dur + 1) * ssr) : int((dur - 1) * ssr)]
        stems[st] = round(20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2)

    tmp = H1_DIR / f"_tmp_{rid}.wav"
    sf.write(str(tmp), arr_n.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    c1 = AUD_DIR / f"{rid}_p1_12_54s.mp3"
    c2 = AUD_DIR / f"{rid}_p2_46_end.mp3"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "12.0", "-t", "42.0", "-i", str(tmp), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(c1)], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "46.0", "-i", str(tmp), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(c2)], check=True)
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
        "zeroVocalClean": bool(stems["vocals"] < -45.0),
        "auditionClips": [str(c1), str(c2)],
    }


def main() -> None:
    for nm, s in [("A", STYLE_H1_A), ("B", STYLE_H1_B)]:
        ph = validate_yue2_style_prompt(s)
        print(f"Prompt hygiene {nm}: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    p_tok = PARENT_TOKENS.read_text(encoding="utf-8").strip()
    ctx_tok_csv, act_s, act_e, n_toks = trim_semantic_tokens_for_range(
        p_tok, source_start_sec=CTX_START, source_end_sec=CTX_END
    )
    pref_dur = round(act_e - act_s, 3)
    print(f"Approved B2 context: [{act_s}..{act_e}s] -> {n_toks} frames ({pref_dur}s)", flush=True)

    results = []
    for rid, style, cfg, seed in [
        ("ov02_rev3B_h1_A_dark_breakbeat_keys_brass_cfg155_s7301", STYLE_H1_A, 1.55, 7301),
        ("ov02_rev3B_h1_B_industrial_keys_synthbrass_cfg165_s7302", STYLE_H1_B, 1.65, 7302),
    ]:
        print(f"\n=== Generating Rev3B Hop 1 [{rid}] (dur=84s, cfg={cfg}, seed={seed}) ===", flush=True)
        art = run_yue2_native_generation(
            out_dir=H1_DIR,
            run_id=rid,
            style=style,
            lyrics=LYRICS_STRICT_INST,
            abc="",
            cot="full",
            duration_sec=84.0,
            lm_seed=seed,
            seed=seed + 1000,
            steps=32,
            cfg_scale=cfg,
            source_tokens_csv=ctx_tok_csv,
            source_start_sec=0.0,
            source_end_sec=pref_dur,
            parent_run_id="ov02_rev3_B2_dark_space_breakbeat_brass_Em_cfg150_s7201",
            parent_wav_for_exact_prefix=None,
            timeout_sec=1200,
        )
        rep = audit_hop1(Path(art.wav_path), rid, pref_dur)
        rep["stopReason"] = str(art.stop_reason)
        rep["cfgScale"] = cfg
        rep["seed"] = seed
        rep["contextStartSec"] = act_s
        rep["contextEndSec"] = act_e
        results.append(rep)
        print(
            f"  RESULT [{rid}]: dur={rep['durationSec']}s (+{rep['newMusicSec']}s) | BPM={rep['bpm']} | "
            f"AI={rep['audioIntegrity']} | arc={rep['rmsArcDb']} | stems={rep['demucsStemsDb']} | zeroVoc={rep['zeroVocalClean']}",
            flush=True,
        )

    out_json = DATA_DIR / "rev3B_hop1_candidates.json"
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()

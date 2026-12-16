#!/usr/bin/env python3
"""DUST SIGNAL — OST 02 'Orbital Vanguard' — Stage 2 / Hop 1 (Orbital Fleet Electronic Drive -> Unknown Sector).

Anchors strictly on Stage 1 Winner `ov02_s1_F_workstation_symphonic_prog_cfg175_s2203` (`54.44..72.72s` = 18.28s
exact beat-aligned span where crisp syncopated electronic drums & 16th-note digital workstation arpeggios ignite
beneath the heroic French horns and symphonic orchestra; 129.20 BPM, D minor, vocals = -78.95 dB).

Generates 2 sequential native candidates (`dur=78s` -> ~60s NEW music -> song reaches ~2:12):
  1. `1:12-1:36` (Orbital Fleet Drive): punchy syncopated electronic percussion, crisp electronic kick/snare/hi-hats,
     pulsing synth bass, fast 16th-note 90s Roland/Yamaha FM digital keyboard sequences, flowing concert harp arpeggios,
     and noble heroic French horns & sweeping symphonic strings.
  2. `1:36-2:12` (Unknown Sector): shifts harmonic & timbral color into mysterious, urgent interstellar exploration —
     conversational crystalline metallic FM digital bells, resonant moving-filter synth plucks, cascading concert harp,
     clarinet and woodwind counter-melodies, staccato cello ostinatos, and intricate syncopated electronic percussion.
ZERO rock guitar yet (strictly reserved for ~70% mark in Hop 3); ZERO vocal triggers.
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

OUT_ROOT = REPO_ROOT / "outputs/exports/DUST_SIGNAL_02_Orbital_Vanguard"
S1_DIR = OUT_ROOT / "01_stage1_foundation"
H1_DIR = OUT_ROOT / "02_stage2_hop1_unknown_sector"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_02_h1"
)
DATA_DIR = REPO_ROOT / "docs/production-tests/dust_signal_02_data"
for d in (H1_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

S1_TOKENS = S1_DIR / "ov02_s1_F_workstation_symphonic_prog_cfg175_s2203_tokens.csv"
CTX_START = 54.44
CTX_END = 72.72

STYLE_HOP1 = (
    "pure instrumental symphonic progressive electronica and cinematic sci-fi strategy game soundtrack, "
    "129 bpm, D minor shifting into mysterious modal cosmic harmonies, intricate 4/4 syncopated electronic breakbeat groove, "
    "continuing the urgent momentum with punchy electronic kick, crisp tight electronic snare, detailed syncopated hi-hats, "
    "complex electronic percussion, orchestral timpani, and deep controlled pulsing synth bass, "
    "spotlighting fast interlocking 16th-note 1990s Roland and Yamaha FM digital keyboard sequences, crystalline metallic digital bells, "
    "short resonant filter-modulated synth plucks, and flowing concert harp arpeggios conversing across octaves, "
    "soaring heroic French horns and sweeping legato symphonic strings expanding the orbital fleet theme, "
    "then evolving in the second half into a mysterious urgent Unknown Sector texture where shimmering digital bells, "
    "concert harp arpeggios, expressive clarinet and orchestral woodwinds, resonant analog synth pulses, and urgent staccato cello ostinatos "
    "interplay with varied syncopated electronic percussion, rich wide studio soundtrack mix, pure instrumental"
)

LYRICS_PURE_INST = """[instrumental]

[bridge]

[instrumental]
"""


def audit_hop1(wav_path: Path, rid: str, pref_dur: float) -> dict:
    arr, sr = sf.read(str(wav_path), dtype="float64", always_2d=True)
    dur = len(arr) / float(sr)
    peak_raw = float(np.max(np.abs(arr)))
    arr_n = arr * (0.89 / max(peak_raw, 1e-9)) if peak_raw > 0.95 else arr
    ai = scan_audio_integrity(arr_n, sr)

    y22 = librosa.resample(arr[int((pref_dur + 2) * sr) : int((dur - 2) * sr)].mean(axis=1), orig_sr=sr, target_sr=22050)
    tempo, _ = librosa.beat.beat_track(y=y22, sr=22050)
    bpm = round(float(np.atleast_1d(tempo)[0]), 2)

    arc = {}
    for k, (a, b) in enumerate([
        (pref_dur, pref_dur + 20),
        (pref_dur + 20, pref_dur + 40),
        (pref_dur + 40, dur - 0.5),
    ]):
        seg = arr[int(a * sr) : min(len(arr), int(b * sr))]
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
    c1 = AUD_DIR / f"{rid}_p1_12_52s.mp3"
    c2 = AUD_DIR / f"{rid}_p2_44_end.mp3"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "12.0", "-t", "40.0", "-i", str(tmp), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(c1)], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "44.0", "-i", str(tmp), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(c2)], check=True)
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
    ph = validate_yue2_style_prompt(STYLE_HOP1)
    print(f"Prompt hygiene: {ph}", flush=True)
    assert ph["safeForYue2"], ph

    s1_tok = S1_TOKENS.read_text(encoding="utf-8").strip()
    ctx_tok_csv, act_s, act_e, n_toks = trim_semantic_tokens_for_range(
        s1_tok, source_start_sec=CTX_START, source_end_sec=CTX_END
    )
    pref_dur = round(act_e - act_s, 3)
    print(f"Stage 1 F context: [{act_s}..{act_e}s] -> {n_toks} frames ({pref_dur}s)", flush=True)

    results = []
    for rid, cfg, seed in [
        ("ov02_h1_A_unknown_sector_cfg160_s2301", 1.60, 2301),
        ("ov02_h1_B_unknown_sector_cfg175_s2302", 1.75, 2302),
    ]:
        print(f"\n=== Generating OST 02 Hop 1 [{rid}] (cfg={cfg}, seed={seed}, dur=78s) ===", flush=True)
        art = run_yue2_native_generation(
            out_dir=H1_DIR,
            run_id=rid,
            style=STYLE_HOP1,
            lyrics=LYRICS_PURE_INST,
            abc="",
            cot="full",
            duration_sec=78.0,
            lm_seed=seed,
            seed=seed + 1000,
            steps=32,
            cfg_scale=cfg,
            source_tokens_csv=ctx_tok_csv,
            source_start_sec=0.0,
            source_end_sec=pref_dur,
            parent_run_id="ov02_s1_F_workstation_symphonic_prog_cfg175_s2203",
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

    out_json = DATA_DIR / "stage2_hop1_candidates.json"
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()

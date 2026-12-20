#!/usr/bin/env python3
"""DUST SIGNAL — Original Game Soundtrack 03 (Terran Theme 4 Space-Western Symphonic Rock DNA) — Stage 1 Candidates.

Builds 3 genuinely distinct 60s pure-instrumental Stage 1 foundations (`abc=""`, `cot="full"`, `cfg=1.50` — proven organic
self-composed studio regime from OST 01 & OST 02 Rev3) inspired by the 4-act musical principles of StarCraft II Terran Theme 4
(100% original composition, ZERO copied motifs/audio, designed for a 5:00-6:00 condensed 4-movement suite!):

  - Candidate A (`A minor / Dorian`, `92 bpm`): Space-Western Outlaw Clean Electric Guitar Arpeggio & Slide Guitar ->
    Warm Live Rock Drums, Electric Bass, Gritty Frontier Crunch Guitar & Heroic French Horns / Symphonic Strings!
  - Candidate B (`E minor / Dorian`, `106 bpm`): Vast Cosmic Frontier Pad & Resonant Overdriven Baritone Western Guitar Chords ->
    Deep Timpani, Urgent Staccato Orchestral Strings & Bold Heroic Military Brass Fanfare!
  - Candidate C (`G minor / Dorian`, `96 bpm`): Dusty Frontier Convoy Groove — Gritty Twangy Space-Western Rhythm Guitar,
    Subtle Slide Guitar & Mid-Tempo Stomping Live Acoustic Rock Drums + Warm Bass + Soaring Symphonic Strings & Low Brass!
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

from engine.production_intelligence import (
    run_yue2_native_generation,
    scan_audio_integrity,
    validate_yue2_style_prompt,
)

OUT_ROOT = REPO_ROOT / "outputs/exports/DUST_SIGNAL_03_Theme03"
RAW_DIR = OUT_ROOT / "Stage1_Candidates/raw_takes"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_03_stage1"
)
DATA_DIR = REPO_ROOT / "docs/production-tests/dust_signal_03_data"
for d in (RAW_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

STYLE_A = (
    "Pure instrumental cinematic space-western sci-fi military strategy game soundtrack, 92 bpm, A minor Dorian, "
    "opening with a warm dusty reverb-drenched clean Telecaster electric guitar arpeggio and subtle expressive steel slide guitar "
    "floating over a vast warm atmospheric frontier synthesizer pad and deep cello sustain, "
    "building organically with steady punchy live acoustic rock drums, warm electric bass, and gritty southern-rock crunch rhythm guitar "
    "as noble heroic French horns and sweeping symphonic orchestral strings enter with a soaring frontier anthem theme, "
    "warm analog studio production, wide desert canyon acoustic depth, authentic human rock band and live orchestra"
)

STYLE_B = (
    "Pure instrumental epic cinematic space-western and military symphonic rock game soundtrack, 106 bpm, E minor Dorian, "
    "opening with a vast atmospheric cosmic frontier pad and deep resonant overdriven baritone western electric guitar chords ringing across empty space "
    "punctuated by heavy orchestral timpani and low cello swells, "
    "escalating quickly into a crisp driving military spiccato string ostinato, tight orchestral snare march, "
    "and powerful noble heroic French horn and trumpet fanfares backed by warm gritty frontier electric guitar and full symphonic orchestra, "
    "monumental wide cinema score production, authentic orchestral brass and live guitar tone"
)

STYLE_C = (
    "Pure instrumental gritty space-western outlaw progressive rock and symphonic sci-fi game soundtrack, 96 bpm, G minor Dorian, "
    "establishing a swaggering dusty frontier convoy groove driven by twangy lightly-overdriven electric rhythm guitar, "
    "expressive atmospheric slide guitar accents, heavy stomping live acoustic rock drums with crisp snare and deep toms, and punchy warm electric bass, "
    "layered with wide dusty analog synthesizer pads, commanding low orchestral brass chords, and soaring heroic symphonic strings "
    "building powerful frontier momentum and cinematic grandeur, warm punchy live studio mix"
)

LYRICS_STRICT_INST = "[instrumental]\n\n[instrumental]\n"


def audit_take(wav_path: Path, rid: str) -> dict:
    arr, sr = sf.read(str(wav_path), dtype="float64", always_2d=True)
    dur = len(arr) / float(sr)
    peak_raw = float(np.max(np.abs(arr)))
    arr_n = arr * (0.89 / max(peak_raw, 1e-9)) if peak_raw > 0.95 else arr
    ai = scan_audio_integrity(arr_n, sr)

    y22 = librosa.resample(arr_n.mean(axis=1), orig_sr=sr, target_sr=22050)
    tempo, _ = librosa.beat.beat_track(y=y22, sr=22050)
    bpm = round(float(np.atleast_1d(tempo)[0]), 2)

    arc = {}
    for k, (a, b) in enumerate([(0, 15), (15, 35), (35, dur - 0.5)]):
        seg = arr_n[int(a * sr) : min(len(arr_n), int(b * sr))]
        arc[f"seg{k+1}_{int(a)}_{int(min(b, dur))}s"] = round(
            20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2
        )

    sep_dir = RAW_DIR / "demucs_audit" / rid
    sroot = sep_dir / "htdemucs_6s" / wav_path.stem
    if not (sroot / "vocals.wav").is_file():
        subprocess.run(
            [sys.executable, "-m", "demucs", "-n", "htdemucs_6s", "-d", "cpu", "-o", str(sep_dir), str(wav_path)],
            check=True,
        )
    stems = {}
    for st in ("drums", "bass", "guitar", "piano", "other", "vocals"):
        sa, ssr = sf.read(str(sroot / f"{st}.wav"), dtype="float64", always_2d=True)
        seg = sa[int(1.0 * ssr) : int((dur - 1.0) * ssr)]
        stems[st] = round(20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2)

    tmp = RAW_DIR / f"_tmp_{rid}.wav"
    sf.write(str(tmp), arr_n.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    c_full = AUD_DIR / f"{rid}_00_60s.mp3"
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(tmp), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(c_full)],
        check=True,
    )
    tmp.unlink(missing_ok=True)

    return {
        "runId": rid,
        "wavPath": str(wav_path),
        "durationSec": round(dur, 3),
        "bpm": bpm,
        "audioIntegrity": ai["verdict"],
        "rmsArcDb": arc,
        "demucsStemsDb": stems,
        "zeroVocalClean": bool(stems["vocals"] < -45.0),
        "auditionClip": str(c_full),
    }


def main() -> None:
    for nm, s in [("A", STYLE_A), ("B", STYLE_B), ("C", STYLE_C)]:
        ph = validate_yue2_style_prompt(s)
        print(f"Prompt hygiene {nm}: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    results = []
    for rid, style, cfg, seed in [
        ("ost03_s1_A1_space_western_guitar_anthem_Am_cfg150_s8101", STYLE_A, 1.50, 8101),
        ("ost03_s1_B1_frontier_baritone_brass_march_Em_cfg150_s8102", STYLE_B, 1.50, 8102),
        ("ost03_s1_C1_outlaw_convoy_rock_strings_Gm_cfg150_s8103", STYLE_C, 1.50, 8103),
    ]:
        print(f"\n=== Generating OST 03 Stage 1 [{rid}] (dur=60s, cfg={cfg}, seed={seed}) ===", flush=True)
        art = run_yue2_native_generation(
            out_dir=RAW_DIR,
            run_id=rid,
            style=style,
            lyrics=LYRICS_STRICT_INST,
            abc="",
            cot="full",
            duration_sec=60.0,
            lm_seed=seed,
            seed=seed + 1000,
            steps=32,
            cfg_scale=cfg,
            timeout_sec=1200,
        )
        rep = audit_take(Path(art.wav_path), rid)
        rep["stopReason"] = str(art.stop_reason)
        rep["cfgScale"] = cfg
        rep["seed"] = seed
        results.append(rep)
        print(
            f"  RESULT [{rid}]: dur={rep['durationSec']}s | BPM={rep['bpm']} | AI={rep['audioIntegrity']} | "
            f"arc={rep['rmsArcDb']} | stems={rep['demucsStemsDb']} | zeroVoc={rep['zeroVocalClean']}",
            flush=True,
        )

    out_json = DATA_DIR / "stage1_round1_candidates.json"
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()

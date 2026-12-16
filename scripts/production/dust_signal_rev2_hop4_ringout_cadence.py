#!/usr/bin/env python3
"""DUST SIGNAL — 01 'Frontier Command' Rev2 — Hop 4 (v3): Low-Inertia Native High-Gain Guitar Ring-Out Finale ("쫭~~~").

Root-Cause Fix (Phase 08 Failure Diagnosis):
  - 14s high-speed 112 BPM full-band `ar_context` prevented YuE2 from emitting `<|music_end|>` within 12-18s.
  - Solution: compare TWO low-inertia native paths (3 short runs total, ~3 min):
      R1 (`yue-edit` on `fin2_B` @ `94.0s`, `ar_context_limit=100 [4.0s ONLY]`, `longest=650 [26s]`, `allow_end=True`):
          gives YuE2 26s runway + low 4s inertia to smash onto a sustained D-minor guitar gain chord and hit `<|music_end|>` natively!
      R2 & R3 (Standalone zero-inertia `yue-synth` 22s D-minor 112 BPM symphonic rock final cadence + 8s ringing Marshall
          high-gain electric guitar power chord + crash cymbal + soaring violin sustain decaying naturally to silence):
          zero fast-beat inertia so YuE2 delivers a pure, unmistakable, roaring "쫭~~~~~~" high-gain power-chord ring-out
          that can lock beat-exact onto `fin2_B`'s climax peak downbeat!
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import soundfile as sf

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.production_intelligence import (
    run_yue2_native_generation,
    scan_audio_integrity,
    validate_yue2_style_prompt,
)
from engine.yue2_studio.assets import sha256_file
from engine.yue2_studio.editing_engine import (
    DEFAULT_MODEL_GGUF,
    DEFAULT_VAE_GGUF,
    DEFAULT_YUE_EDIT,
)
from engine.yue2_studio.protection import (
    DEFAULT_FADE_SAMPLES,
    DEFAULT_VAE_HALO_FRAMES,
    splice_window_preserving_original,
)

OUT_ROOT = REPO_ROOT / "outputs/exports/DUST_SIGNAL_01_Frontier_Command"
FIN2_B_DIR = OUT_ROOT / "10_rev2_hop4_yueedit_gain_finale/fin2_B_contrastive_cfg205_s9502"
RING_DIR = OUT_ROOT / "11_rev2_hop4_ringout_cadence"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_rev2_ring"
)
RING_DIR.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

FIN2_B_WAV = FIN2_B_DIR / "fin2_B_contrastive_cfg205_s9502_full.wav"
FIN2_B_TOK = FIN2_B_DIR / "fin2_B_contrastive_cfg205_s9502_tokens.csv"
FIN2_B_LAT = FIN2_B_DIR / "fin2_B_contrastive_cfg205_s9502_latents.vae"
FIN2_B_REP = json.loads((FIN2_B_DIR / "fin2_B_contrastive_cfg205_s9502_yue_edit_report.json").read_text(encoding="utf-8"))

STYLE_RINGOUT = (
    "pure instrumental heavy symphonic rock and cinematic metal-rock grand finale ending chord, "
    "112 bpm, D minor, dramatic triumphant 2-bar orchestral rock cadence hitting heavy Bb and C power chords "
    "with crashing live cymbals and soaring symphonic violins, "
    "then slamming forcefully onto ONE colossal final sustained D minor high-gain Marshall overdriven electric guitar power chord "
    "ringing out loud and raw with rich warm tube amplifier distortion gain sustain, harmonic feedback overtones, crashing crash cymbals, "
    "and held final orchestral string chord slowly ringing and decaying naturally all the way into complete clean silence, "
    "short definitive rock ending hit, pure instrumental"
)

NEGATIVE_STYLE = (
    "vocals, singing, voice, choir, piano, acoustic guitar, new verse, second section, continuing beat, fade out loop"
)

ABC_SHORT_CADENCE = """X:1
T:DUST SIGNAL 01 - Final Gain Ring-Out
M:4/4
L:1/16
Q:1/4=112
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:Dm
% outro
V: Vocal
"Bb"z16|"C"z16|"Dm"z16|"Dm"z16|
V: Ins
_B,8C8|A,4^C4E4A4|d16-|d16-|
V: Vocal
"Dm"z16|"Dm"z16|
V: Ins
d16-|d4z12|
"""


def profile_decay(arr: np.ndarray, sr: int, start_sec: float) -> dict:
    dur = len(arr) / float(sr)
    out = {}
    for t in np.arange(start_sec, dur - 0.1, 1.5):
        seg = arr[int(t * sr) : min(len(arr), int((t + 1.5) * sr))]
        out[f"{t:.1f}_{min(dur, t+1.5):.1f}s"] = round(
            20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2
        )
    return out


def run_r1_low_inertia_yueedit() -> dict:
    cid = "ring_R1_yueedit_4sctx_s9601"
    cdir = RING_DIR / cid
    cdir.mkdir(parents=True, exist_ok=True)
    out_tok = cdir / f"{cid}_tokens.csv"
    out_lat = cdir / f"{cid}_latents.vae"
    win_wav = cdir / f"{cid}_window.wav"
    out_rep = cdir / f"{cid}_yue_edit_report.json"
    spec_p = cdir / f"{cid}_spec.json"
    out_wav = cdir / f"{cid}_full.wav"

    start_f = 2350  # 94.00s of fin2_B!
    stop_f = 2450   # 98.00s = END of fin2_B!
    spec = {
        "op": "retake",
        "style": STYLE_RINGOUT,
        "lyrics": "[outro]\n",
        "abc": ABC_SHORT_CADENCE,
        "cot": "full",
        "orig_style": STYLE_RINGOUT,
        "orig_lyrics": "[outro]\n",
        "orig_abc": "",
        "orig_cot": "off",
        "old_tokens_path": str(FIN2_B_TOK),
        "old_latents_path": str(FIN2_B_LAT),
        "noise_runs": FIN2_B_REP["new_noise_runs"],
        "start": start_f,
        "stop": stop_f,
        "target_length": 350,   # 14s
        "earliest": 125,        # 5s min before <|music_end|>
        "longest": 650,         # 26s generous runway so AR naturally hits <|music_end|>!
        "allow_end": True,
        "join_frames": 0,
        "lm_seed": 9601,
        "noise_seed": 10601,
        "steps": 32,
        "cfg_scale": 2.0,
        "cfg_mode": "score_contrastive",
        "negative_style": NEGATIVE_STYLE,
        "ar_context_limit": 100,  # ONLY 4.0s context -> breaks fast-beat inertia!
        "margin": 12,
        "window": 1000,
        "semantic_sampling": {
            "temperature": 1.0,
            "top_p": 0.95,
            "top_k": 50,
            "repetition_penalty": 1.05,
            "penalty_window": 128,
        },
        "score_natural": False,
        "decode_window_only": True,
        "out_tokens_path": str(out_tok),
        "out_latents_path": str(out_lat),
        "out_window_wav_path": str(win_wav),
        "out_report_path": str(out_rep),
    }
    spec_p.write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n=== [{cid}] Running low-inertia 4s-ctx Metal yue-edit finale ===", flush=True)
    t0 = time.perf_counter()
    res = subprocess.run(
        [str(DEFAULT_YUE_EDIT), "--model", str(DEFAULT_MODEL_GGUF), "--vae", str(DEFAULT_VAE_GGUF),
         "--spec", str(spec_p), "--max-seq", "16384"],
        capture_output=True, text=True, check=False,
    )
    wall = round(time.perf_counter() - t0, 2)
    if res.returncode != 0 or not out_rep.is_file():
        raise RuntimeError(f"[{cid}] failed: {res.stderr[-1500:]}")
    yue_rep = json.loads(out_rep.read_text(encoding="utf-8"))
    print(
        f"  Done in {wall}s | chosen={yue_rep['chosen_frames']} ({yue_rep['chosen_frames']*0.04:.2f}s) | "
        f"ended_naturally={yue_rep.get('ended_naturally')}",
        flush=True,
    )

    splice_window_preserving_original(
        str(FIN2_B_WAV), str(win_wav), str(out_wav),
        decode_low_frame=int(yue_rep["decode_low_frame"]),
        total_new_frames=int(yue_rep["total_new_frames"]),
        changed_start_frame=int(yue_rep["changed_start_frame"]),
        changed_stop_frame=int(yue_rep["changed_stop_frame"]),
        region_start_frame=start_f,
        region_stop_frame=stop_f,
        chosen_frames=int(yue_rep["chosen_frames"]),
        vae_halo_frames=int(yue_rep.get("vae_halo_frames", DEFAULT_VAE_HALO_FRAMES)),
        fade_samples=DEFAULT_FADE_SAMPLES,
        expected_original_sha256=sha256_file(FIN2_B_WAV),
        match_legacy_window_gain=False,
    )
    arr, sr = sf.read(str(out_wav), dtype="float64", always_2d=True)
    peak = float(np.max(np.abs(arr)))
    arr_n = arr * (0.89 / max(peak, 1e-9)) if peak > 0.95 else arr
    tmp = cdir / f"_tail_{cid}.wav"
    sf.write(str(tmp), arr_n[int(86.0 * sr) :].astype(np.float32), sr, format="WAV", subtype="PCM_24")
    mp3 = AUD_DIR / f"{cid}_86s_to_end.mp3"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(tmp), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(mp3)], check=True)
    tmp.unlink(missing_ok=True)
    return {
        "id": cid,
        "wavPath": str(out_wav),
        "auditionMp3": str(mp3),
        "durationSec": round(len(arr) / float(sr), 3),
        "endedNaturally": yue_rep.get("ended_naturally"),
        "decayDb": profile_decay(arr, sr, 93.5),
    }


def run_standalone_ringout(cid: str, cfg: float, seed: int, use_abc: bool) -> dict:
    print(f"\n=== [{cid}] Standalone zero-inertia D-minor gain ring-out (cfg={cfg}, seed={seed}, abc={use_abc}) ===", flush=True)
    art = run_yue2_native_generation(
        out_dir=RING_DIR,
        run_id=cid,
        style=STYLE_RINGOUT,
        lyrics="[outro]\n",
        abc=(ABC_SHORT_CADENCE if use_abc else ""),
        cot="full",
        duration_sec=24.0,
        lm_seed=seed,
        seed=seed + 1000,
        steps=32,
        cfg_scale=cfg,
        source_tokens_csv="",
        timeout_sec=600,
    )
    arr, sr = sf.read(str(art.wav_path), dtype="float64", always_2d=True)
    peak = float(np.max(np.abs(arr)))
    arr_n = arr * (0.89 / max(peak, 1e-9)) if peak > 0.95 else arr
    tmp = RING_DIR / f"_tmp_{cid}.wav"
    sf.write(str(tmp), arr_n.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    mp3 = AUD_DIR / f"{cid}_full.mp3"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(tmp), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(mp3)], check=True)
    tmp.unlink(missing_ok=True)
    return {
        "id": cid,
        "wavPath": str(art.wav_path),
        "auditionMp3": str(mp3),
        "durationSec": round(len(arr) / float(sr), 3),
        "stopReason": str(art.stop_reason),
        "decayDb": profile_decay(arr, sr, 0.0),
    }


def main() -> None:
    ph = validate_yue2_style_prompt(STYLE_RINGOUT)
    assert ph["safeForYue2"], ph

    results = [
        run_r1_low_inertia_yueedit(),
        run_standalone_ringout("ring_R2_standalone_abc_cfg175_s9602", 1.75, 9602, True),
        run_standalone_ringout("ring_R3_standalone_self_cfg175_s9603", 1.75, 9603, False),
    ]
    for r in results:
        print(f"  RESULT [{r['id']}]: dur={r['durationSec']}s | end={r.get('endedNaturally', r.get('stopReason'))} | decay={r['decayDb']}", flush=True)

    out_json = REPO_ROOT / "docs/production-tests/dust_signal_data/rev2_hop4_ringout_cadence_candidates.json"
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()

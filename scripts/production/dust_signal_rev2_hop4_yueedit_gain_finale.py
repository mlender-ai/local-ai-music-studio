#!/usr/bin/env python3
"""DUST SIGNAL — 01 'Frontier Command' Rev2 — Hop 4 (v2): Metal `yue-edit` Score-Guided Decisive Guitar Gain Finale ("쫭~~~").

Root-Cause Diagnosis from v1 (`fin_A/B/C` via `yue-synth` cot="full" empty ABC):
  - `yue-synth` with empty ABC writes a fresh 30-bar score and continues into new sections (piano/vocals at 27s)
    instead of stopping on a single sustained high-gain electric guitar power chord.
Targeted Engine Fix (Phase 08 Upgraded Metal `yue-edit`):
  - Operates directly on approved `z23_B_orchviolins_gainend_cfg180_s9302` (`start=2150 [86.0s]`, `stop=2300 [92.0s = END]`)
    keeping `0:00..86.0s` (the entire lush violin + symphonic orchestra `Last Stand`) 100% BIT-EXACT!
  - Sets `allow_end=True`, `earliest=175 (7s)`, `longest=475 (19s)`, `ar_context_limit=350 (14s)` and provides an EXPLICIT
    6-bar final cadence ABC ending on a 4-bar sustained D minor power chord (`"Dm" D,16- | D,16- | D,16- | D,8 z8 |`),
    guided by `score_contrastive` / `score_guided` CFG with `negative_style` suppressing piano/vocals/new sections!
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

from engine.production_intelligence import scan_audio_integrity, validate_yue2_style_prompt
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
Z23_DIR = OUT_ROOT / "08_rev2_zone23_orchestral_climax_finale"
FIN2_DIR = OUT_ROOT / "10_rev2_hop4_yueedit_gain_finale"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_rev2_fin2"
)
FIN2_DIR.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

PARENT_WAV = Z23_DIR / "z23_B_orchviolins_gainend_cfg180_s9302.wav"
PARENT_TOK = Z23_DIR / "z23_B_orchviolins_gainend_cfg180_s9302_tokens.csv"
PARENT_LAT = Z23_DIR / "z23_B_orchviolins_gainend_cfg180_s9302_latents.vae"
PARENT_REQ = json.loads((Z23_DIR / "z23_B_orchviolins_gainend_cfg180_s9302_request.json").read_text(encoding="utf-8"))

START_FRAME = 2150  # 86.00s — right as z23_B's final violin+guitar climax hits its penultimate 2-bar sweep!
STOP_FRAME = 2300   # 92.00s — end of z23_B (`at_end = True`!)

STYLE_FINALE = (
    "pure instrumental symphonic progressive rock definitive grand finale ending cadence, "
    "112 bpm, D minor, 4/4 powerful rock finish, "
    "two thunderous heavy rock staccato power-chord hits and a live acoustic drum fill slamming down onto "
    "ONE monumental triumphant final sustained D minor high-gain Marshall overdriven electric guitar power chord "
    "ringing out loud and rich with warm tube amplifier distortion sustain, subtle glowing guitar gain resonance, "
    "crashing orchestral cymbals, deep timpani impact, and soaring final orchestral violin and brass chord "
    "holding long and decaying naturally all the way into complete clean silence, definitive studio rock ending, pure instrumental"
)

NEGATIVE_STYLE = (
    "piano, solo piano, piano arpeggio, vocals, singing, human voice, choir, acoustic guitar, "
    "new verse, soft ballad, continuing beat after final chord"
)

LYRICS_FINALE = "[outro]\n"

# Explicit 6-bar final cadence ABC: 2-bar heroic orchestral rock slam -> 4-bar sustained D-minor guitar gain ring-out!
FINALE_ABC = """X:1
T:DUST SIGNAL 01 - Frontier Command Final Guitar Gain Cadence
M:4/4
L:1/16
Q:1/4=112
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:Dm
% outro
V: Vocal
"Bb"z16|"C"z16|"A7"z16|"Dm"z16|
V: Ins
_B,4_B,4C4C4|C4C4D4E4|A,4^C4E4A4|d16-|
V: Vocal
"Dm"z16|"Dm"z16|"Dm"z16|
V: Ins
d16-|d16-|d4z12|
"""


def run_finale_candidate(cid: str, *, cfg_mode: str, cfg_scale: float, lm_seed: int, longest: int) -> dict:
    cdir = FIN2_DIR / cid
    cdir.mkdir(parents=True, exist_ok=True)
    out_tok = cdir / f"{cid}_tokens.csv"
    out_lat = cdir / f"{cid}_latents.vae"
    win_wav = cdir / f"{cid}_window.wav"
    out_rep = cdir / f"{cid}_yue_edit_report.json"
    spec_p = cdir / f"{cid}_spec.json"
    out_wav = cdir / f"{cid}_full.wav"

    spec = {
        "op": "retake",
        "style": STYLE_FINALE,
        "lyrics": LYRICS_FINALE,
        "abc": FINALE_ABC,
        "cot": "full",
        "orig_style": PARENT_REQ["style"],
        "orig_lyrics": PARENT_REQ["lyrics"],
        "orig_abc": "",
        "orig_cot": "off",
        "old_tokens_path": str(PARENT_TOK),
        "old_latents_path": str(PARENT_LAT),
        "noise_runs": [[int(PARENT_REQ["seed"]), 0, 2300]],
        "start": START_FRAME,
        "stop": STOP_FRAME,
        "target_length": 300,   # ~12.0s ideal (2-bar slam + 8s guitar gain ring-out!)
        "earliest": 175,        # 7.0s min before <|music_end|>
        "longest": longest,     # 16-19s max
        "allow_end": True,
        "join_frames": 0,
        "lm_seed": lm_seed,
        "noise_seed": lm_seed + 1000,
        "steps": 32,
        "cfg_scale": cfg_scale,
        "cfg_mode": cfg_mode,
        "ar_context_limit": 350,  # last 14.0s of z23_B (72..86s soaring violin+guitar climax)
        "margin": 12,
        "window": 1000,
        "semantic_sampling": {
            "temperature": 1.0,
            "top_p": 0.95,
            "top_k": 50,
            "repetition_penalty": 1.05,
            "penalty_window": 128,
        },
        "score_natural": True,
        "decode_window_only": True,
        "out_tokens_path": str(out_tok),
        "out_latents_path": str(out_lat),
        "out_window_wav_path": str(win_wav),
        "out_report_path": str(out_rep),
    }
    if cfg_mode == "score_contrastive":
        spec["negative_style"] = NEGATIVE_STYLE

    spec_p.write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")

    cmd = [
        str(DEFAULT_YUE_EDIT),
        "--model", str(DEFAULT_MODEL_GGUF),
        "--vae", str(DEFAULT_VAE_GGUF),
        "--spec", str(spec_p),
        "--max-seq", "16384",
    ]
    print(f"\n=== [{cid}] Metal yue-edit finale ({cfg_mode}, cfg={cfg_scale}, seed={lm_seed}) ===", flush=True)
    t0 = time.perf_counter()
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    wall = round(time.perf_counter() - t0, 2)
    if res.returncode != 0 or not out_rep.is_file():
        raise RuntimeError(f"[{cid}] yue-edit failed ({res.returncode}):\n{res.stderr[-2000:]}")
    yue_rep = json.loads(out_rep.read_text(encoding="utf-8"))
    print(
        f"  Done in {wall}s | chosen_frames={yue_rep['chosen_frames']} ({yue_rep['chosen_frames']*0.04:.2f}s) | "
        f"total_new_frames={yue_rep['total_new_frames']} ({yue_rep['total_new_frames']*0.04:.2f}s) | "
        f"ended={yue_rep.get('ended')}",
        flush=True,
    )

    prot = splice_window_preserving_original(
        str(PARENT_WAV),
        str(win_wav),
        str(out_wav),
        decode_low_frame=int(yue_rep["decode_low_frame"]),
        total_new_frames=int(yue_rep["total_new_frames"]),
        changed_start_frame=int(yue_rep["changed_start_frame"]),
        changed_stop_frame=int(yue_rep["changed_stop_frame"]),
        region_start_frame=START_FRAME,
        region_stop_frame=STOP_FRAME,
        chosen_frames=int(yue_rep["chosen_frames"]),
        vae_halo_frames=int(yue_rep.get("vae_halo_frames", DEFAULT_VAE_HALO_FRAMES)),
        fade_samples=DEFAULT_FADE_SAMPLES,
        expected_original_sha256=sha256_file(PARENT_WAV),
        match_legacy_window_gain=False,
    )

    arr, sr = sf.read(str(out_wav), dtype="float64", always_2d=True)
    dur = len(arr) / float(sr)
    peak = float(np.max(np.abs(arr)))
    arr_norm = arr * (0.89 / max(peak, 1e-9)) if peak > 0.95 else arr
    ai = scan_audio_integrity(arr_norm, sr)

    # 1.5s RMS decay profile across the newly edited tail (`85.5s..end`)
    decay = {}
    for t in np.arange(85.5, dur - 0.1, 1.5):
        seg = arr[int(t * sr) : min(len(arr), int((t + 1.5) * sr))]
        decay[f"{t:.1f}_{min(dur, t+1.5):.1f}s"] = round(
            20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2
        )

    # Demucs audit of the last 22s (`78s..end`)
    tail_wav = cdir / f"_tail_{cid}.wav"
    sf.write(str(tail_wav), arr_norm[int(78.0 * sr) :].astype(np.float32), sr, format="WAV", subtype="PCM_24")
    sep_dir = FIN2_DIR / "demucs_audit" / cid
    sroot = sep_dir / "htdemucs_6s" / tail_wav.stem
    if not (sroot / "vocals.wav").is_file():
        subprocess.run(
            [sys.executable, "-m", "demucs", "-n", "htdemucs_6s", "-d", "cpu", "-o", str(sep_dir), str(tail_wav)],
            check=True,
        )
    stems = {}
    for st in ("drums", "bass", "guitar", "piano", "other", "vocals"):
        s_arr, s_sr = sf.read(str(sroot / f"{st}.wav"), dtype="float64", always_2d=True)
        seg = s_arr[int(8.0 * s_sr) :]  # 86s..end!
        stems[st] = round(20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2)

    aud_mp3 = AUD_DIR / f"{cid}_tail_78s_to_end.mp3"
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(tail_wav), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(aud_mp3)],
        check=True,
    )
    tail_wav.unlink(missing_ok=True)

    return {
        "candidateId": cid,
        "cfgMode": cfg_mode,
        "cfgScale": cfg_scale,
        "lmSeed": lm_seed,
        "wallSec": wall,
        "chosenFrames": int(yue_rep["chosen_frames"]),
        "totalNewSec": round(dur, 3),
        "endedNaturally": bool(yue_rep.get("ended", False)),
        "protectedPrefixExact": bool(prot.protected_prefix_exact),
        "audioIntegrity": ai["verdict"],
        "finaleStemsDb": stems,
        "zeroVocalClean": bool(stems["vocals"] < -45.0),
        "rmsDecay1p5sDb": decay,
        "wavPath": str(out_wav),
        "auditionMp3": str(aud_mp3),
        "yueEditReport": yue_rep,
    }


def main() -> None:
    ph = validate_yue2_style_prompt(STYLE_FINALE)
    print(f"Prompt hygiene: {ph}", flush=True)
    assert ph["safeForYue2"], f"Prompt hygiene failed: {ph}"

    results = []
    for cid, mode, cfg, seed, longest in [
        ("fin2_A_contrastive_cfg185_s9501", "score_contrastive", 1.85, 9501, 425),
        ("fin2_B_contrastive_cfg205_s9502", "score_contrastive", 2.05, 9502, 450),
        ("fin2_C_guided_cfg175_s9503", "score_guided", 1.75, 9503, 450),
    ]:
        r = run_finale_candidate(cid, cfg_mode=mode, cfg_scale=cfg, lm_seed=seed, longest=longest)
        results.append(r)
        print(
            f"  SUMMARY [{cid}]: dur={r['totalNewSec']}s | ended={r['endedNaturally']} | prefExact={r['protectedPrefixExact']} | "
            f"stems={r['finaleStemsDb']} | decay={r['rmsDecay1p5sDb']}",
            flush=True,
        )

    out_json = REPO_ROOT / "docs/production-tests/dust_signal_data/rev2_hop4_yueedit_gain_finale_candidates.json"
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()

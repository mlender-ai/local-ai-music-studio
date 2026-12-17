#!/usr/bin/env python3
"""DUST SIGNAL OST 02 — 'Orbital Vanguard' (Rev3 Candidate B Expansion) — Stage 5 / Hop 4.

Low-inertia Apple Metal `yue-edit` Dark Outer-Space Bookend Outro on Hop 3 v2 Winner:
  - Parent: `ov02_rev3B_h3v2_A_dark_ind_symph_rock_cfg150_s7601` (`86.00s`, `120.0 BPM`, `D# minor`, ZERO vocals!)
  - Replaces ONLY `83.96..86.00s` (`frames 2099..2150`), preserving `0.00..83.40s` BIT-EXACT with ZERO splice seam
    between the monumental `66..80s` dark war climax + `80..82s` war-horn blast + `82..84s` 90s keyboard theme and the outro!
  - Gracefully releases drums & heavy guitars into B2's pitch-black `D# minor` outer-space sub-bass void, distant echoing
    low synth-brass swells, and sparse fading cold metallic pings (`+16..22s` -> cumulative OST lands right at `~4:12..4:18`!),
    so BOTH the Full Master ends naturally AND the Gameplay Loop wraps 100% invisibly back into `B2 @ 0:00..0:15`!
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

OUT_ROOT = REPO_ROOT / "outputs/exports/DUST_SIGNAL_02_Orbital_Vanguard/Rev3B_Full_OST"
H3_DIR = OUT_ROOT / "04_hop3_advance_and_climax_v2"
H4_DIR = OUT_ROOT / "05_hop4_dark_space_outro"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_02_rev3B_h4"
)
DATA_DIR = REPO_ROOT / "docs/production-tests/dust_signal_02_data"
for d in (H4_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

PARENT_STEM = "ov02_rev3B_h3v2_A_dark_ind_symph_rock_cfg150_s7601"
PARENT_WAV = H3_DIR / f"{PARENT_STEM}.wav"
PARENT_TOK = H3_DIR / f"{PARENT_STEM}_tokens.csv"
PARENT_LAT = H3_DIR / f"{PARENT_STEM}_latents.vae"
PARENT_REQ = json.loads((H3_DIR / f"{PARENT_STEM}_request.json").read_text(encoding="utf-8"))

TOTAL_PARENT_FRAMES = len([x for x in PARENT_TOK.read_text(encoding="utf-8").strip().split(",") if x.strip()])
START_FRAME = 2099  # 83.96s (exact beat[161]=83.989s after 66..80s climax + 80..82s horn blast + 82..84s synth return)
STOP_FRAME = TOTAL_PARENT_FRAMES

STYLE_DARK_SPACE_OUTRO = (
    "Pure instrumental dark hollow outer-space 1990s sci-fi real-time strategy game soundtrack outro, 120 bpm, D# minor, "
    "resolving decisively on a deep brooding dark low synth-brass D# minor chord as rock drums and heavy guitars recede smoothly into cold empty space, "
    "leaving only a vast pitch-black analog sub-bass pad drone, distant echoing ominous low synthetic brass swells, "
    "and sparse fading cold metallic digital synth pings reverberating across hollow dark cosmic emptiness, "
    "slow natural atmospheric decay returning directly to the dark opening outer-space void, pure instrumental"
)

NEGATIVE_STYLE = (
    "vocals, singing, human voice, choir, spoken word, ethnic flute, duduk, violin solo, "
    "loud rock drums, snare beat, heavy distorted guitar, metal riff, upbeat house, EDM, bright piano"
)


def run_outro(cid: str, ar_ctx: int, cfg_scale: float, lm_seed: int) -> dict:
    cdir = H4_DIR / cid
    cdir.mkdir(parents=True, exist_ok=True)
    out_tok = cdir / f"{cid}_tokens.csv"
    out_lat = cdir / f"{cid}_latents.vae"
    win_wav = cdir / f"{cid}_window.wav"
    out_rep = cdir / f"{cid}_yue_edit_report.json"
    spec_p = cdir / f"{cid}_spec.json"
    out_wav = cdir / f"{cid}_full.wav"

    spec = {
        "op": "retake",
        "style": STYLE_DARK_SPACE_OUTRO,
        "lyrics": "[outro]\n",
        "abc": "",
        "cot": "full",
        "orig_style": PARENT_REQ["style"],
        "orig_lyrics": PARENT_REQ["lyrics"],
        "orig_abc": "",
        "orig_cot": "off",
        "old_tokens_path": str(PARENT_TOK),
        "old_latents_path": str(PARENT_LAT),
        "noise_runs": [[int(PARENT_REQ["seed"]), 0, TOTAL_PARENT_FRAMES]],
        "start": START_FRAME,
        "stop": STOP_FRAME,
        "target_length": 450,   # 18.0s ideal bookend outro
        "earliest": 300,        # 12.0s min before <|music_end|>
        "longest": 600,         # 24.0s max -> keeps full OST around ~4:12..4:18
        "allow_end": True,
        "join_frames": 0,
        "lm_seed": lm_seed,
        "noise_seed": lm_seed + 1000,
        "steps": 32,
        "cfg_scale": cfg_scale,
        "cfg_mode": "score_contrastive",
        "negative_style": NEGATIVE_STYLE,
        "negative_lyrics": "[chorus]\nBurn the sky tonight\n",
        "ar_context_limit": ar_ctx,
        "margin": 12,
        "window": 1000,
        "semantic_sampling": {
            "temperature": 0.95,
            "top_p": 0.92,
            "top_k": 40,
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

    cmd = [
        str(DEFAULT_YUE_EDIT),
        "--model", str(DEFAULT_MODEL_GGUF),
        "--vae", str(DEFAULT_VAE_GGUF),
        "--spec", str(spec_p),
        "--max-seq", "16384",
    ]
    print(f"\n=== [{cid}] Running Metal yue-edit Dark Space Outro (ar_ctx={ar_ctx}, cfg={cfg_scale}, seed={lm_seed}, start={START_FRAME}/{TOTAL_PARENT_FRAMES}) ===", flush=True)
    t0 = time.perf_counter()
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    wall = round(time.perf_counter() - t0, 2)
    if res.returncode != 0 or not out_rep.is_file():
        raise RuntimeError(f"[{cid}] failed ({res.returncode}):\n{res.stderr[-2000:]}")
    yue_rep = json.loads(out_rep.read_text(encoding="utf-8"))
    print(
        f"  Done in {wall}s | chosen={yue_rep['chosen_frames']} ({yue_rep['chosen_frames']*0.04:.2f}s) | "
        f"ended_naturally={yue_rep.get('ended_naturally')} | total={yue_rep['total_new_frames']*0.04:.2f}s",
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
    arr_n = arr * (0.89 / max(peak, 1e-9)) if peak > 0.95 else arr
    ai = scan_audio_integrity(arr_n, sr)

    outro_rms = {}
    for k, (a, b) in enumerate([(78.0, 83.8), (84.0, 89.0), (89.0, 95.0), (max(95.0, dur - 6.0), dur)]):
        if a < dur:
            seg = arr[int(a * sr) : min(len(arr), int(b * sr))]
            outro_rms[f"s{k+1}_{int(a)}_{int(min(b, dur))}s"] = round(
                20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2
            )

    outro_wav = cdir / f"{cid}_outro_only.wav"
    sf.write(str(outro_wav), arr_n[int(80.0 * sr) :].astype(np.float32), sr, format="WAV", subtype="PCM_24")
    sep_dir = H4_DIR / "demucs_audit" / cid
    sroot = sep_dir / "htdemucs_6s" / outro_wav.stem
    subprocess.run(
        [sys.executable, "-m", "demucs", "-n", "htdemucs_6s", "-d", "cpu", "-o", str(sep_dir), str(outro_wav)],
        check=True,
    )
    stems_outro = {}
    for st in ("drums", "bass", "guitar", "piano", "other", "vocals"):
        sa, ssr = sf.read(str(sroot / f"{st}.wav"), dtype="float64", always_2d=True)
        seg = sa[int(4.2 * ssr) :]
        stems_outro[st] = round(20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2)

    tmp = cdir / f"_tmp_{cid}.wav"
    sf.write(str(tmp), arr_n.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    aud = AUD_DIR / f"{cid}_72_end.mp3"
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-ss", "72.0", "-i", str(tmp), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(aud)],
        check=True,
    )
    tmp.unlink(missing_ok=True)
    outro_wav.unlink(missing_ok=True)

    return {
        "cid": cid,
        "outWav": str(out_wav),
        "outTokens": str(out_tok),
        "durationSec": round(dur, 3),
        "outroNewSec": round(dur - START_FRAME * 0.04, 3),
        "endedNaturally": bool(yue_rep.get("ended_naturally")),
        "protectionPassed": bool(prot.protected_pcm_exact),
        "audioIntegrity": ai["verdict"],
        "outroRmsTaperDb": outro_rms,
        "outroDemucsStemsDb": stems_outro,
        "zeroVocalClean": bool(stems_outro["vocals"] < -45.0),
        "auditionClip": str(aud),
    }


def main() -> None:
    ph = validate_yue2_style_prompt(STYLE_DARK_SPACE_OUTRO)
    print(f"Prompt hygiene: {ph} | TOTAL_PARENT_FRAMES={TOTAL_PARENT_FRAMES}", flush=True)
    assert ph["safeForYue2"], ph

    reps = []
    for cid, ar_ctx, cfg, seed in [
        ("ov02_rev3B_h4_A_dark_void_6sctx_cfg190_s7701", 150, 1.90, 7701),
        ("ov02_rev3B_h4_B_dark_void_4sctx_cfg200_s7702", 100, 2.00, 7702),
        ("ov02_rev3B_h4_C_dark_void_5sctx_cfg180_s7703", 125, 1.80, 7703),
    ]:
        r = run_outro(cid, ar_ctx, cfg, seed)
        reps.append(r)
        print(
            f"  RESULT [{cid}]: dur={r['durationSec']}s (+{r['outroNewSec']}s outro) | "
            f"endedNat={r['endedNaturally']} | prot={r['protectionPassed']} | AI={r['audioIntegrity']} | "
            f"taper={r['outroRmsTaperDb']} | stems={r['outroDemucsStemsDb']} | zeroVoc={r['zeroVocalClean']}",
            flush=True,
        )

    out_json = DATA_DIR / "rev3B_hop4_outro_candidates.json"
    out_json.write_text(json.dumps(reps, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()

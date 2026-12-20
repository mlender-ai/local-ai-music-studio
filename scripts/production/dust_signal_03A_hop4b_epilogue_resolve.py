#!/usr/bin/env python3
"""DUST SIGNAL OST 03A (Track A — Space-Western Frontier Anthem) — Stage 5B / Hop 4B.

Extends the breathtaking 100%-drum-free, 100%-vocal-free space-western clean Telecaster + weeping steel slide +
warm frontier cello epilogue of `ost03A_h4_2` (`91.0..117.8s`, `drums=-91.7 dB`, `vocals=-90.5 dB`) strictly BEFORE
the 119.0s drum/120.0s vocal entry (`START_FRAME = 2945` = `117.80s`):
  - Because the entire 6-second AR context (`111.8..117.8s`) is pure beatless weeping space-western guitar + cello,
    Metal `yue-edit` continues that exact haunting epilogue cleanly for ~24-28s and lands naturally into starry silence!
  - Brings full Track A duration squarely into `~5:18-5:24` (dead center of the user's `5:00-6:00` target) with
    a full ~52-second Terran Theme 4 Act IV clean space-western guitar epilogue and an invisible Gameplay Loop into A1!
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

from engine.production_intelligence import validate_yue2_style_prompt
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

OUT_ROOT = REPO_ROOT / "outputs/exports/DUST_SIGNAL_03_Theme03/TrackA_Full_OST"
H4_DIR = OUT_ROOT / "05_hop4_western_guitar_outro"
H4B_DIR = OUT_ROOT / "05b_hop4b_epilogue_resolve"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_03A_h4b"
)
DATA_DIR = REPO_ROOT / "docs/production-tests/dust_signal_03_data"
for d in (H4B_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

PARENT_CID = "ost03A_h4_2_western_guitar_epilogue_3sctx_cfg195_s8502"
PARENT_DIR = H4_DIR / PARENT_CID
PARENT_WAV = PARENT_DIR / f"{PARENT_CID}_full.wav"
PARENT_TOK = PARENT_DIR / f"{PARENT_CID}_tokens.csv"
PARENT_LAT = PARENT_DIR / f"{PARENT_CID}_latents.vae"
PARENT_SPEC = json.loads((PARENT_DIR / f"{PARENT_CID}_spec.json").read_text(encoding="utf-8"))

TOTAL_PARENT_FRAMES = len([x for x in PARENT_TOK.read_text(encoding="utf-8").strip().split(",") if x.strip()])
START_FRAME = 2945  # 117.80s — strictly 1.2s BEFORE 119s drum & 2.2s BEFORE 120s vocal!
STOP_FRAME = TOTAL_PARENT_FRAMES

STYLE_EPILOGUE_RESOLVE = (
    "Pure instrumental intimate cinematic space-western clean electric guitar and weeping steel slide epilogue ending, "
    "90 bpm, D# minor, continuing the lone warm reverb-drenched clean Fender Telecaster arpeggio and delicate weeping steel slide guitar phrases "
    "over soft warm low orchestral cello sustain and a deep starry analog frontier pad, "
    "gradually slowing down and resolving onto one final echoing clean D# minor chord fading gently into vast desert night silence, "
    "strictly beatless pure instrumental ambient resolution"
)

NEGATIVE_STYLE = (
    "drums, kick, snare, rimshot, tom, hi-hat, beat, rhythm, groove, percussion, bassline, "
    "vocals, singing, male voice, female voice, human voice, choir, spoken word, blues singer, country singer, "
    "loud distorted guitar, rock solo, fast tempo, EDM"
)


def run_resolve(cid: str, ar_ctx: int, cfg_scale: float, lm_seed: int) -> dict:
    cdir = H4B_DIR / cid
    cdir.mkdir(parents=True, exist_ok=True)
    out_tok = cdir / f"{cid}_tokens.csv"
    out_lat = cdir / f"{cid}_latents.vae"
    win_wav = cdir / f"{cid}_window.wav"
    out_rep = cdir / f"{cid}_yue_edit_report.json"
    spec_p = cdir / f"{cid}_spec.json"
    out_wav = cdir / f"{cid}_full.wav"

    spec = {
        "op": "retake",
        "style": STYLE_EPILOGUE_RESOLVE,
        "lyrics": "[outro]\n",
        "abc": "",
        "cot": "full",
        "orig_style": PARENT_SPEC["style"],
        "orig_lyrics": "[outro]\n",
        "orig_abc": "",
        "orig_cot": "off",
        "old_tokens_path": str(PARENT_TOK),
        "old_latents_path": str(PARENT_LAT),
        "noise_runs": [[int(PARENT_SPEC["noise_seed"]), 0, TOTAL_PARENT_FRAMES]],
        "start": START_FRAME,
        "stop": STOP_FRAME,
        "target_length": 675,   # 27.0s -> total epilogue ~54s -> full Track A ~5:22!
        "earliest": 525,        # 21.0s min before <|music_end|>
        "longest": 800,         # 32.0s max -> full Track A <= ~5:27!
        "allow_end": True,
        "join_frames": 0,
        "lm_seed": lm_seed,
        "noise_seed": lm_seed + 1000,
        "steps": 32,
        "cfg_scale": cfg_scale,
        "cfg_mode": "score_contrastive",
        "negative_style": NEGATIVE_STYLE,
        "negative_lyrics": "[verse]\nI walk in the room in golden light\n",
        "ar_context_limit": ar_ctx,
        "margin": 12,
        "window": 1000,
        "semantic_sampling": {
            "temperature": 0.92,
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
    print(
        f"\n=== [{cid}] Running Metal yue-edit Epilogue Resolution "
        f"(ar_ctx={ar_ctx}, cfg={cfg_scale}, seed={lm_seed}, start={START_FRAME}/{TOTAL_PARENT_FRAMES}) ===",
        flush=True,
    )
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

    tail_wav = cdir / f"{cid}_tail_only.wav"
    sf.write(str(tail_wav), arr_n[int(114.0 * sr) :].astype(np.float32), sr, format="WAV", subtype="PCM_24")
    sep_dir = H4B_DIR / "demucs_audit" / cid
    sroot = sep_dir / "htdemucs_6s" / tail_wav.stem
    subprocess.run(
        [sys.executable, "-m", "demucs", "-n", "htdemucs_6s", "-d", "cpu", "-o", str(sep_dir), str(tail_wav)],
        check=True,
    )
    stems_tail = {}
    for st in ("drums", "bass", "guitar", "piano", "other", "vocals"):
        sa, ssr = sf.read(str(sroot / f"{st}.wav"), dtype="float64", always_2d=True)
        seg = sa[int(4.0 * ssr) :]
        stems_tail[st] = round(20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2)

    taper = {}
    for k, (a, b) in enumerate([(110.0, 117.8), (118.0, 128.0), (128.0, 138.0), (138.0, dur)]):
        if a < dur:
            seg = arr_n[int(a * sr) : min(len(arr_n), int(b * sr))]
            taper[f"s{k+1}_{int(a)}_{int(min(b, dur))}s"] = round(
                20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2
            )

    tmp = cdir / f"_tmp_{cid}.wav"
    sf.write(str(tmp), arr_n.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    aud = AUD_DIR / f"{cid}_90_end.mp3"
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-ss", "90.0", "-i", str(tmp), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(aud)],
        check=True,
    )
    tmp.unlink(missing_ok=True)
    tail_wav.unlink(missing_ok=True)

    return {
        "cid": cid,
        "outWav": str(out_wav),
        "outTokens": str(out_tok),
        "durationSec": round(dur, 3),
        "tailNewSec": round(dur - START_FRAME * 0.04, 3),
        "endedNaturally": bool(yue_rep.get("ended_naturally")),
        "protectionPassed": bool(prot.protected_pcm_exact),
        "taperDb": taper,
        "tailDemucsStemsDb": stems_tail,
        "zeroVocalClean": bool(stems_tail["vocals"] < -45.0),
        "beatlessClean": bool(stems_tail["drums"] < -42.0),
        "auditionClip": str(aud),
    }


def main() -> None:
    ph = validate_yue2_style_prompt(STYLE_EPILOGUE_RESOLVE)
    print(f"Prompt hygiene: {ph} | TOTAL_PARENT_FRAMES={TOTAL_PARENT_FRAMES}", flush=True)
    assert ph["safeForYue2"], ph

    reps = []
    for cid, ar_ctx, cfg, seed in [
        ("ost03A_h4b_1_epilogue_resolve_6sctx_cfg220_s8601", 150, 2.20, 8601),
        ("ost03A_h4b_2_epilogue_resolve_8sctx_cfg205_s8602", 200, 2.05, 8602),
    ]:
        r = run_resolve(cid, ar_ctx, cfg, seed)
        reps.append(r)
        print(
            f"  RESULT [{cid}]: dur={r['durationSec']}s (+{r['tailNewSec']}s) | "
            f"endedNat={r['endedNaturally']} | prot={r['protectionPassed']} | "
            f"taper={r['taperDb']} | stems={r['tailDemucsStemsDb']} | "
            f"zeroVoc={r['zeroVocalClean']} | beatless={r['beatlessClean']}",
            flush=True,
        )

    out_json = DATA_DIR / "trackA_hop4b_epilogue_candidates.json"
    out_json.write_text(json.dumps(reps, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()

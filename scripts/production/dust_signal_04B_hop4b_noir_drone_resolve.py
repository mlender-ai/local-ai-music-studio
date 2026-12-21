#!/usr/bin/env python3
"""DUST SIGNAL OST 04B (Track B — 'Dust Bowl Gunslinger', Dark Space-Western Noir Blues-Rock — Zero Brass) — Stage 5B / Hop 4B.

Extends the pure zero-vocal (`vocals=-85.5 dB`!) haunting dark baritone guitar & weeping slide epilogue of `ost04B_h4_1`
(`86.0..120.0s`) strictly BEFORE the 123.0s spoken voice (`START_FRAME = 3000` = `120.00s`, 3.0s pre-vocal):
  - Uses `lyrics="[instrumental]\n\n[outro]\n"` + strong vocal/drum/brass contrastive suppression over 4-6s of
    pure zero-vocal (`-85.5 dB`) weeping slide & dark baritone guitar context to dissolve gently over ~18s into
    a beatless cavernous dark desert analog sub-drone and one final echoing D# minor guitar chord fading into
    desert night stillness — mirroring `D3 @ 0:00..0:27`!
  - Brings full Track 04B duration squarely to `~5:26-5:32` (matching Track 04A's `5:27`, dead center of `5:00-6:00`)
    with a 100% invisible Gameplay Loop right back into `D3 @ 0:00`!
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

OUT_ROOT = REPO_ROOT / "outputs/exports/DUST_SIGNAL_04_DarkSouthernBluesRock/Track04B_Full_OST"
H4_DIR = OUT_ROOT / "05_hop4_desert_drone_epilogue"
H4B_DIR = OUT_ROOT / "05b_hop4b_noir_drone_resolve"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_04B_h4b"
)
DATA_DIR = REPO_ROOT / "docs/production-tests/dust_signal_04_data"
for d in (H4B_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

PARENT_CID = "ost04B_h4_1_desert_drone_epilogue_3p0sctx_cfg215_s10501"
PARENT_DIR = H4_DIR / PARENT_CID
PARENT_WAV = PARENT_DIR / f"{PARENT_CID}_full.wav"
PARENT_TOK = PARENT_DIR / f"{PARENT_CID}_tokens.csv"
PARENT_LAT = PARENT_DIR / f"{PARENT_CID}_latents.vae"
PARENT_SPEC = json.loads((PARENT_DIR / f"{PARENT_CID}_spec.json").read_text(encoding="utf-8"))

TOTAL_PARENT_FRAMES = len([x for x in PARENT_TOK.read_text(encoding="utf-8").strip().split(",") if x.strip()])
START_FRAME = 3000  # 120.00s — 3.0s strictly BEFORE 123s voice (vocals=-85.5 dB throughout 110..122s!)
STOP_FRAME = TOTAL_PARENT_FRAMES

STYLE_RESOLVE = (
    "Pure instrumental dark space-western noir ambient desert drone and lone guitar epilogue resolution, "
    "84 bpm, D# minor, letting the echoing dark baritone electric guitar and mournful weeping slide slowly dissolve "
    "into a cavernous ominous desert analog sub-drone and solemn low cello sustain, "
    "fading out peacefully onto one distant reverberant D# minor chord and empty midnight desert stillness, "
    "strictly beatless atmospheric pure instrumental outro"
)

NEGATIVE_STYLE = (
    "vocals, singing, male voice, female voice, human voice, spoken word, whisper, narration, choir, country singer, blues singer, "
    "drums, kick, snare, rimshot, tom, hi-hat, beat, rhythm, groove, percussion, clap, stomp, "
    "brass, trumpet, horn, fanfare, loud distorted rock riff, fast tempo, EDM"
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
        "style": STYLE_RESOLVE,
        "lyrics": "[instrumental]\n\n[outro]\n",
        "abc": "",
        "cot": "full",
        "orig_style": PARENT_SPEC["style"],
        "orig_lyrics": "[instrumental]\n\n[outro]\n",
        "orig_abc": "",
        "orig_cot": "off",
        "old_tokens_path": str(PARENT_TOK),
        "old_latents_path": str(PARENT_LAT),
        "noise_runs": [[int(PARENT_SPEC["noise_seed"]), 0, TOTAL_PARENT_FRAMES]],
        "start": START_FRAME,
        "stop": STOP_FRAME,
        "target_length": 450,   # 18.0s -> total Track 04B ~5:30!
        "earliest": 325,        # 13.0s min before <|music_end|>
        "longest": 550,         # 22.0s max -> total Track 04B <= ~5:34!
        "allow_end": True,
        "join_frames": 0,
        "lm_seed": lm_seed,
        "noise_seed": lm_seed + 1000,
        "steps": 32,
        "cfg_scale": cfg_scale,
        "cfg_mode": "score_contrastive",
        "negative_style": NEGATIVE_STYLE,
        "negative_lyrics": "[verse]\nRiding through the dark dust bowl speaking low with heavy boots\n",
        "ar_context_limit": ar_ctx,
        "margin": 12,
        "window": 1000,
        "semantic_sampling": {
            "temperature": 0.90,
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
        f"\n=== [{cid}] Running Metal yue-edit Noir Drone Resolve "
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
    ai = scan_audio_integrity(arr_n, sr)

    tail_wav = cdir / f"{cid}_tail_only.wav"
    sf.write(str(tail_wav), arr_n[int(115.0 * sr) :].astype(np.float32), sr, format="WAV", subtype="PCM_24")
    sep_dir = H4B_DIR / "demucs_audit" / cid
    sroot = sep_dir / "htdemucs_6s" / tail_wav.stem
    subprocess.run(
        [sys.executable, "-m", "demucs", "-n", "htdemucs_6s", "-d", "cpu", "-o", str(sep_dir), str(tail_wav)],
        check=True,
    )
    stems_tail = {}
    vocal_first_sec = None
    for st in ("drums", "bass", "guitar", "piano", "other", "vocals"):
        sa, ssr = sf.read(str(sroot / f"{st}.wav"), dtype="float64", always_2d=True)
        seg = sa[int(4.5 * ssr) :]
        stems_tail[st] = round(20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2)
        if st == "vocals":
            vm = sa.mean(axis=1)
            for rel_s in range(4, int(len(vm) / ssr)):
                vdb = 20.0 * np.log10(float(np.sqrt(np.mean(vm[rel_s * ssr : (rel_s + 1) * ssr] ** 2) + 1e-12)))
                if vdb > -34.0:
                    vocal_first_sec = 115 + rel_s
                    break

    taper = {}
    for k, (a, b) in enumerate([(108.0, 120.0), (120.0, 128.0), (128.0, dur)]):
        if a < dur:
            seg = arr_n[int(a * sr) : min(len(arr_n), int(b * sr))]
            taper[f"s{k+1}_{int(a)}_{int(min(b, dur))}s"] = round(
                20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2
            )

    tmp = cdir / f"_tmp_{cid}.wav"
    sf.write(str(tmp), arr_n.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    aud = AUD_DIR / f"{cid}_104_end.mp3"
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-ss", "104.0", "-i", str(tmp), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(aud)],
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
        "audioIntegrity": ai["verdict"],
        "taperDb": taper,
        "tailDemucsStemsDb": stems_tail,
        "vocalFirstOverMinus34dBSec": vocal_first_sec,
        "zeroVocalClean": bool(stems_tail["vocals"] < -45.0 and vocal_first_sec is None),
        "beatlessClean": bool(stems_tail["drums"] < -42.0),
        "auditionClip": str(aud),
    }


def main() -> None:
    ph = validate_yue2_style_prompt(STYLE_RESOLVE)
    print(f"Prompt hygiene: {ph} | TOTAL_PARENT_FRAMES={TOTAL_PARENT_FRAMES}", flush=True)
    assert ph["safeForYue2"], ph

    reps = []
    for cid, ar_ctx, cfg, seed in [
        ("ost04B_h4b_1_noir_drone_resolve_4sctx_cfg220_s10601", 100, 2.20, 10601),
        ("ost04B_h4b_2_noir_drone_resolve_6sctx_cfg205_s10602", 150, 2.05, 10602),
    ]:
        r = run_resolve(cid, ar_ctx, cfg, seed)
        reps.append(r)
        print(
            f"  RESULT [{cid}]: dur={r['durationSec']}s (+{r['tailNewSec']}s) | "
            f"endedNat={r['endedNaturally']} | prot={r['protectionPassed']} | AI={r['audioIntegrity']} | "
            f"taper={r['taperDb']} | stems={r['tailDemucsStemsDb']} | "
            f"voc1st={r['vocalFirstOverMinus34dBSec']} | zeroVoc={r['zeroVocalClean']} | beatless={r['beatlessClean']}",
            flush=True,
        )

    out_json = DATA_DIR / "track04B_hop4b_resolve_candidates.json"
    out_json.write_text(json.dumps(reps, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()

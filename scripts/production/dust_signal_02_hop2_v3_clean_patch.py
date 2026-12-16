#!/usr/bin/env python3
"""DUST SIGNAL — OST 02 'Orbital Vanguard' — Stage 3 / Hop 2 v3 Surgical Vocal-Hit Removal.

Target:
  `ov02_h2v3_A_horizon_mobilization_cfg170_s3601` (`82.00s`, exact 129.20 BPM, D minor):
    - 0:00..57.44s: Breathtaking Vast Horizon (ethereal cosmic solo flute, sparkling 16th-note concert harp &
                    90s workstation arpeggios, sweeping interstellar strings) — vocals = -87.82 dB!
    - 58.5..60.1s : ONLY flaw — a brief 1.5s vocal gasp/shout ("Hey!") over the orchestral transition hit.
    - 61.44..82.0s: Relentless climbing 16th-note staccato string & digital synth Mobilization build — vocals = -86.21 dB!

Surgical Repair (Apple Metal `yue-edit` with sample-exact preservation):
  - Keeps 0:00..57.44s (frames 0..1436) AND 61.44..82.00s (frames 1536..2050) BIT-EXACT!
  - Re-performs ONLY 57.44..61.44s (4.00s = 100 frames exact) as a pure-instrumental orchestral brass & timpani
    crescendo + cymbal swell launching seamlessly into the 61.44s climbing 16th-note Mobilization ostinato!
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

OUT_ROOT = REPO_ROOT / "outputs/exports/DUST_SIGNAL_02_Orbital_Vanguard"
H2_DIR = OUT_ROOT / "03c_stage3_hop2_v3_horizon_mobilization"
PATCH_DIR = OUT_ROOT / "03d_stage3_hop2_v3_clean_patch"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_02_h2v3_patch"
)
DATA_DIR = REPO_ROOT / "docs/production-tests/dust_signal_02_data"
for d in (PATCH_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

PARENT_STEM = "ov02_h2v3_A_horizon_mobilization_cfg170_s3601"
PARENT_WAV = H2_DIR / f"{PARENT_STEM}.wav"
PARENT_TOK = H2_DIR / f"{PARENT_STEM}_tokens.csv"
PARENT_LAT = H2_DIR / f"{PARENT_STEM}_latents.vae"
PARENT_REQ = json.loads((H2_DIR / f"{PARENT_STEM}_request.json").read_text(encoding="utf-8"))

START_FRAME = 1436  # 57.44s (beat 57.446s) — BEFORE the 58.5s vocal gasp!
STOP_FRAME = 1536   # 61.44s (beat 61.417s) — right as climbing 16th-note Mobilization ostinato starts!
ALLOWED_COUNTS = [100]  # Exact 4.00s!

STYLE_CLEAN = (
    "pure instrumental monumental cinematic space opera symphonic orchestra and 1990s digital workstation soundtrack, "
    "129 bpm, D minor, dramatic purely instrumental orchestral transition where heroic French horns, soaring legato violins, "
    "orchestral timpani roll, and shimmering concert harp swell into a crisp symphonic crash, "
    "launching seamlessly into the urgent rapid 16th-note staccato string and digital keyboard Mobilization ostinato, "
    "wide dynamic concert hall mix, pure instrumental"
)

NEGATIVE_STYLE = (
    "vocals, human voice, shout, yell, scream, hey, chant, choir, singing, gasp, breath, spoken word, speech, whisper"
)


def main() -> None:
    ph = validate_yue2_style_prompt(STYLE_CLEAN)
    print(f"Prompt hygiene: {ph}", flush=True)
    assert ph["safeForYue2"], ph

    cid = "ov02_h2v3_P1_clean_cfg185_s5601"
    cdir = PATCH_DIR / cid
    cdir.mkdir(parents=True, exist_ok=True)
    out_tok = cdir / f"{cid}_tokens.csv"
    out_lat = cdir / f"{cid}_latents.vae"
    win_wav = cdir / f"{cid}_window.wav"
    out_rep = cdir / f"{cid}_yue_edit_report.json"
    spec_p = cdir / f"{cid}_spec.json"
    out_wav = cdir / f"{cid}_full.wav"

    spec = {
        "op": "retake",
        "style": STYLE_CLEAN,
        "lyrics": "[instrumental]\n",
        "abc": "",
        "cot": "full",
        "orig_style": PARENT_REQ["style"],
        "orig_lyrics": PARENT_REQ["lyrics"],
        "orig_abc": "",
        "orig_cot": "full",
        "old_tokens_path": str(PARENT_TOK),
        "old_latents_path": str(PARENT_LAT),
        "noise_runs": [[int(PARENT_REQ["seed"]), 0, 2050]],
        "start": START_FRAME,
        "stop": STOP_FRAME,
        "allowed_counts": ALLOWED_COUNTS,
        "join_frames": 75,
        "join_step": 1,
        "allow_end": False,
        "lm_seed": 5601,
        "noise_seed": 6601,
        "steps": 32,
        "cfg_scale": 1.85,
        "cfg_mode": "score_contrastive",
        "negative_style": NEGATIVE_STYLE,
        "negative_lyrics": "[chorus]\nHey!\n",
        "ar_context_limit": 350,
        "margin": 12,
        "window": 1000,
        "semantic_sampling": {
            "temperature": 0.95,
            "top_p": 0.92,
            "top_k": 40,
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
    spec_p.write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")

    cmd = [
        str(DEFAULT_YUE_EDIT),
        "--model", str(DEFAULT_MODEL_GGUF),
        "--vae", str(DEFAULT_VAE_GGUF),
        "--spec", str(spec_p),
        "--max-seq", "16384",
    ]
    print(f"=== [{cid}] Running Metal yue-edit vocal-hit patch ===", flush=True)
    t0 = time.perf_counter()
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    wall = round(time.perf_counter() - t0, 2)
    if res.returncode != 0 or not out_rep.is_file():
        raise RuntimeError(f"[{cid}] yue-edit failed ({res.returncode}):\n{res.stderr[-2000:]}")
    yue_rep = json.loads(out_rep.read_text(encoding="utf-8"))
    print(f"  Done in {wall}s | chosen_frames={yue_rep['chosen_frames']} | total_new_frames={yue_rep['total_new_frames']}", flush=True)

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
    ao, _ = sf.read(str(PARENT_WAV), dtype="float64", always_2d=True)
    pref_diff = float(np.max(np.abs(arr[: int(55.5 * sr)] - ao[: int(55.5 * sr)])))
    suff_diff = float(np.max(np.abs(arr[int(63.5 * sr) :] - ao[int(63.5 * sr) :])))
    peak = float(np.max(np.abs(arr)))
    arr_n = arr * (0.89 / max(peak, 1e-9)) if peak > 0.95 else arr
    ai = scan_audio_integrity(arr_n, sr)

    sep_dir = PATCH_DIR / "demucs_audit" / cid
    sroot = sep_dir / "htdemucs_6s" / out_wav.stem
    subprocess.run(
        [sys.executable, "-m", "demucs", "-n", "htdemucs_6s", "-d", "cpu", "-o", str(sep_dir), str(out_wav)],
        check=True,
    )
    v_arr, vsr = sf.read(str(sroot / "vocals.wav"), dtype="float64", always_2d=True)
    voc_win = round(20.0 * np.log10(float(np.sqrt(np.mean(v_arr[int(56.5 * vsr) : int(62.5 * vsr)] ** 2) + 1e-12))), 2)
    voc_all = round(20.0 * np.log10(float(np.sqrt(np.mean(v_arr[int(18.5 * vsr) : int(81.0 * vsr)] ** 2) + 1e-12))), 2)

    tmp = cdir / f"_tmp_{cid}.wav"
    sf.write(str(tmp), arr_n.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    aud = AUD_DIR / f"{cid}_48_74s.mp3"
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-ss", "48.0", "-t", "26.0", "-i", str(tmp), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(aud)],
        check=True,
    )
    tmp.unlink(missing_ok=True)

    rep = {
        "cid": cid,
        "outWav": str(out_wav),
        "outTokens": str(out_tok),
        "wallSec": wall,
        "protectionPassed": bool(prot.protected_pcm_exact),
        "prefixMaxDiff0to55p5s": pref_diff,
        "suffixMaxDiff63p5to82s": suff_diff,
        "audioIntegrity": ai["verdict"],
        "vocalsPatchWindowDb": voc_win,
        "vocalsFullNewDb": voc_all,
        "zeroVocalClean": bool(voc_win < -45.0 and voc_all < -45.0),
        "auditionClip": str(aud),
    }
    out_json = DATA_DIR / "stage3_hop2_v3_clean_patch.json"
    out_json.write_text(json.dumps(rep, indent=2), encoding="utf-8")
    print(f"RESULT [{cid}]: {json.dumps(rep, indent=2)}", flush=True)


if __name__ == "__main__":
    main()

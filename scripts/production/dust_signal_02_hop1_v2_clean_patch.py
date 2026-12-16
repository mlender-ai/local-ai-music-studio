#!/usr/bin/env python3
"""DUST SIGNAL — OST 02 'Orbital Vanguard' — Stage 2 / Hop 1 v2 Surgical Whisper Removal.

Target:
  `ov02_h1v2_D_scifi_workstation_orch_cfg180_s2502` (`82.00s`, exact 129.20 BPM, D minor):
    - 0:00..33.28s: Monumental French horn theme + galloping cello ostinato (100% pure instrumental!)
    - 34.0..36.8s : ONLY flaw — a brief 2.5s spoken whisper ("believe in her") triggered by `[bridge]`.
    - 38.08..82.0s: 44 seconds of pure non-EDM syncopated industrial/electronic breakbeat + staccato strings +
                    90s workstation digital keys + French horn stabs -> ethereal cosmic solo woodwind/flute!

Surgical Repair (Apple Metal `yue-edit` with sample-exact preservation):
  - Keeps 0:00..33.28s (frames 0..832) AND 38.08..82.00s (frames 952..2050) 100% BIT-EXACT!
  - Re-performs ONLY 33.28..38.08s (4.80s = 120 frames, exact length preserved) as a pure-instrumental
    orchestral brass/harp/digital-bell dramatic transition and timpani/breakbeat pickup into the 38.24s slam,
    using `cfg_mode="score_contrastive"` with strong anti-vocal/anti-whisper negative prompt!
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
H1V2_DIR = OUT_ROOT / "02b_stage2_hop1_v2_breakbeat_orch"
PATCH_DIR = OUT_ROOT / "02c_stage2_hop1_v2_clean_patch"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_02_h1v2_patch"
)
DATA_DIR = REPO_ROOT / "docs/production-tests/dust_signal_02_data"
for d in (PATCH_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

PARENT_STEM = "ov02_h1v2_D_scifi_workstation_orch_cfg180_s2502"
PARENT_WAV = H1V2_DIR / f"{PARENT_STEM}.wav"
PARENT_TOK = H1V2_DIR / f"{PARENT_STEM}_tokens.csv"
PARENT_LAT = H1V2_DIR / f"{PARENT_STEM}_latents.vae"
PARENT_REQ = json.loads((H1V2_DIR / f"{PARENT_STEM}_request.json").read_text(encoding="utf-8"))

START_FRAME = 832   # 33.28s — right BEFORE whisper starts at 34.0s (beat 33.274s)
STOP_FRAME = 952    # 38.08s — quiet breath right BEFORE massive 38.243s breakbeat slam!
ALLOWED_COUNTS = [120]  # Exact 4.80s preserving exact beat phase into 38.243s!

STYLE_CLEAN = (
    "pure instrumental monumental hybrid symphonic orchestra and 1990s sci-fi strategy soundtrack, "
    "129 bpm, D minor, dramatic purely instrumental transition where heroic French horns and low brass swell and resolve, "
    "sparkling concert harp arpeggios and crystalline metallic tubular bells shimmer across vast cosmic space, "
    "followed by a tight syncopated orchestral timpani and electronic breakbeat drum pickup launching directly into the driving percussion drop, "
    "wide dynamic concert hall and studio hybrid production, pure instrumental"
)

NEGATIVE_STYLE = (
    "vocals, spoken word, speech, whisper, human voice, singing, breathy voice, talking, narration, choir, chant, monologue, four-on-the-floor EDM"
)


def run_patch(cid: str, cfg_scale: float, lm_seed: int) -> dict:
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
        "lm_seed": lm_seed,
        "noise_seed": lm_seed + 1000,
        "steps": 32,
        "cfg_scale": cfg_scale,
        "cfg_mode": "score_contrastive",
        "negative_style": NEGATIVE_STYLE,
        "negative_lyrics": "[bridge]\nspoken whisper\n",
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
    print(f"\n=== [{cid}] Running Metal yue-edit whisper removal (cfg={cfg_scale}, seed={lm_seed}) ===", flush=True)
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
    peak = float(np.max(np.abs(arr)))
    arr_n = arr * (0.89 / max(peak, 1e-9)) if peak > 0.95 else arr
    ai = scan_audio_integrity(arr_n, sr)

    # Demucs check specifically on the edited 28..45s window AND whole new track (18..81s)
    sep_dir = PATCH_DIR / "demucs_audit" / cid
    sroot = sep_dir / "htdemucs_6s" / out_wav.stem
    if not (sroot / "vocals.wav").is_file():
        subprocess.run(
            [sys.executable, "-m", "demucs", "-n", "htdemucs_6s", "-d", "cpu", "-o", str(sep_dir), str(out_wav)],
            check=True,
        )
    v_arr, vsr = sf.read(str(sroot / "vocals.wav"), dtype="float64", always_2d=True)
    voc_win = round(20.0 * np.log10(float(np.sqrt(np.mean(v_arr[int(32.0*vsr):int(39.0*vsr)]**2) + 1e-12))), 2)
    voc_all = round(20.0 * np.log10(float(np.sqrt(np.mean(v_arr[int(18.5*vsr):int(81.0*vsr)]**2) + 1e-12))), 2)
    max_sec_voc = max(
        round(20.0 * np.log10(float(np.sqrt(np.mean(v_arr[s*vsr:(s+1)*vsr]**2) + 1e-12))), 2)
        for s in range(18, 81)
    )

    # Export focused ear-audit clip: 24..52s (hear before, across 33.28..38.08s patch, and into breakbeat drop!)
    tmp = cdir / f"_tmp_{cid}.wav"
    sf.write(str(tmp), arr_n.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    aud = AUD_DIR / f"{cid}_24_52s.mp3"
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-ss", "24.0", "-t", "28.0", "-i", str(tmp), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(aud)],
        check=True,
    )
    tmp.unlink(missing_ok=True)

    return {
        "cid": cid,
        "outWav": str(out_wav),
        "outTokens": str(out_tok),
        "wallSec": wall,
        "protectionPassed": bool(prot.protected_pcm_exact),
        "audioIntegrity": ai["verdict"],
        "vocalsPatchWindowDb": voc_win,
        "vocalsFullNewDb": voc_all,
        "maxPerSecVocalDb": max_sec_voc,
        "zeroVocalClean": bool(voc_win < -45.0 and voc_all < -45.0),
        "auditionClip": str(aud),
    }


def main() -> None:
    ph = validate_yue2_style_prompt(STYLE_CLEAN)
    print(f"Prompt hygiene: {ph}", flush=True)
    assert ph["safeForYue2"], ph

    reps = []
    for cid, cfg, seed in [
        ("ov02_h1v2_P1_clean_cfg185_s4501", 1.85, 4501),
        ("ov02_h1v2_P2_clean_cfg195_s4502", 1.95, 4502),
    ]:
        r = run_patch(cid, cfg, seed)
        reps.append(r)
        print(
            f"  RESULT [{cid}]: prot={r['protectionPassed']} | AI={r['audioIntegrity']} | "
            f"vocWin={r['vocalsPatchWindowDb']} dB | vocAll={r['vocalsFullNewDb']} dB | "
            f"maxSecVoc={r['maxPerSecVocalDb']} dB | clean={r['zeroVocalClean']}",
            flush=True,
        )

    out_json = DATA_DIR / "stage2_hop1_v2_clean_patch.json"
    out_json.write_text(json.dumps(reps, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()

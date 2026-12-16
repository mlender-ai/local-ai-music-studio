#!/usr/bin/env python3
"""DUST SIGNAL — OST 02 'Orbital Vanguard' — Stage 5 / Hop 4 (Next Frontier Bookend Outro via Low-Inertia Metal yue-edit).

Replaces ONLY `80.16..94.00s` (frames `2004..2350`, strictly BEFORE the 81.08s vocal enters!) of our extraordinary
Hop 3 climax winner `ov02_h3_A_vanguard_climax_inst_cfg175_s4701` (`18.2..80.0s` vocals = `-70.23 dB`, 129.20 BPM!),
preserving `0.00..79.50s` BIT-EXACT with ZERO splice seam between Climax and Outro!

Musical Role (`~4:06..4:24`, 16-24s new music -> total OST lands at ~4:22-4:28 inside 4:00-4:30!):
  - Lands on one final crowning heroic symphonic D-minor resolution chord at 80.16s,
  - Gracefully releases rock drums, electric guitar, and heavy brass into shimmering cascading concert harp arpeggios,
    crystalline 90s metallic digital keyboard bells, warm sustained legato D-minor strings, and vast cosmic analog synth pad,
  - Mirrors 0:00-0:16 ('Beyond the Atmosphere') so BOTH the Full Master resolves peacefully AND the Gameplay Loop wraps invisibly!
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
H3_DIR = OUT_ROOT / "04_stage4_hop3_climax_outro"
H4_DIR = OUT_ROOT / "05_stage5_hop4_next_frontier_outro"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_02_h4"
)
DATA_DIR = REPO_ROOT / "docs/production-tests/dust_signal_02_data"
for d in (H4_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

PARENT_STEM = "ov02_h3_A_vanguard_climax_inst_cfg175_s4701"
PARENT_WAV = H3_DIR / f"{PARENT_STEM}.wav"
PARENT_TOK = H3_DIR / f"{PARENT_STEM}_tokens.csv"
PARENT_LAT = H3_DIR / f"{PARENT_STEM}_latents.vae"
PARENT_REQ = json.loads((H3_DIR / f"{PARENT_STEM}_request.json").read_text(encoding="utf-8"))

START_FRAME = 2004  # 80.16s (exact beat 80.155s, right after ascending flourish, BEFORE 81.08s vocal!)
STOP_FRAME = 2350   # 94.00s (end of ov02_h3_A)

STYLE_NEXT_FRONTIER = (
    "pure instrumental peaceful cosmic space opera soundtrack outro, 129 bpm, D minor, "
    "resolving triumphantly on a grand warm symphonic D minor orchestral chord before brass, drums, and electric guitar gracefully fade away, "
    "leaving delicate shimmering cascading concert harp arpeggios, crystalline 1990s Yamaha FM metallic digital bells, "
    "lush warm sustained legato symphonic strings, and a vast deep interstellar analog synthesizer pad drone in D minor, "
    "gently winding down with spacious reverb tail and serene cosmic resolution back toward the opening frontier atmosphere, "
    "pure instrumental"
)

NEGATIVE_STYLE = (
    "vocals, singing, rock vocals, human voice, choir, chant, shout, spoken word, "
    "loud rock drums, snare beat, heavy distorted electric guitar, metal solo, fast intense climax, EDM"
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
        "style": STYLE_NEXT_FRONTIER,
        "lyrics": "[outro]\n",
        "abc": "",
        "cot": "full",
        "orig_style": PARENT_REQ["style"],
        "orig_lyrics": PARENT_REQ["lyrics"],
        "orig_abc": "",
        "orig_cot": "off",
        "old_tokens_path": str(PARENT_TOK),
        "old_latents_path": str(PARENT_LAT),
        "noise_runs": [[int(PARENT_REQ["seed"]), 0, 2350]],
        "start": START_FRAME,
        "stop": STOP_FRAME,
        "target_length": 450,   # 18.0s ideal bookend outro
        "earliest": 300,        # 12.0s minimum before <|music_end|>
        "longest": 600,         # 24.0s max (keeps full song strictly <= 4:30!)
        "allow_end": True,
        "join_frames": 0,
        "lm_seed": lm_seed,
        "noise_seed": lm_seed + 1000,
        "steps": 32,
        "cfg_scale": cfg_scale,
        "cfg_mode": "score_contrastive",
        "negative_style": NEGATIVE_STYLE,
        "negative_lyrics": "[chorus]\nIt's trumpets and fire\n",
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
    print(f"\n=== [{cid}] Running Metal yue-edit Next Frontier outro (ar_ctx={ar_ctx}, cfg={cfg_scale}, seed={lm_seed}) ===", flush=True)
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

    # RMS taper across the new outro (80.16s..end)
    outro_rms = {}
    for k, (a, b) in enumerate([(75.0, 80.0), (80.2, 85.0), (85.0, 91.0), (max(91.0, dur - 6.0), dur)]):
        if a < dur:
            seg = arr[int(a * sr) : min(len(arr), int(b * sr))]
            outro_rms[f"s{k+1}_{int(a)}_{int(min(b, dur))}s"] = round(
                20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2
            )

    # Demucs check on the new outro (78s..end)
    outro_wav = cdir / f"{cid}_outro_only.wav"
    sf.write(str(outro_wav), arr_n[int(76.0 * sr) :].astype(np.float32), sr, format="WAV", subtype="PCM_24")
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
    aud = AUD_DIR / f"{cid}_68_end.mp3"
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-ss", "68.0", "-i", str(tmp), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(aud)],
        check=True,
    )
    tmp.unlink(missing_ok=True)
    outro_wav.unlink(missing_ok=True)

    return {
        "cid": cid,
        "outWav": str(out_wav),
        "outTokens": str(out_tok),
        "durationSec": round(dur, 3),
        "outroNewSec": round(dur - 80.16, 3),
        "endedNaturally": bool(yue_rep.get("ended_naturally")),
        "protectionPassed": bool(prot.protected_pcm_exact),
        "audioIntegrity": ai["verdict"],
        "outroRmsTaperDb": outro_rms,
        "outroDemucsStemsDb": stems_outro,
        "zeroVocalClean": bool(stems_outro["vocals"] < -45.0),
        "auditionClip": str(aud),
    }


def main() -> None:
    ph = validate_yue2_style_prompt(STYLE_NEXT_FRONTIER)
    print(f"Prompt hygiene: {ph}", flush=True)
    assert ph["safeForYue2"], ph

    reps = []
    for cid, ar_ctx, cfg, seed in [
        ("ov02_h4_A_next_frontier_6sctx_cfg190_s5801", 150, 1.90, 5801),
        ("ov02_h4_B_next_frontier_4sctx_cfg200_s5802", 100, 2.00, 5802),
    ]:
        r = run_outro(cid, ar_ctx, cfg, seed)
        reps.append(r)
        print(
            f"  RESULT [{cid}]: dur={r['durationSec']}s (+{r['outroNewSec']}s outro) | "
            f"endedNat={r['endedNaturally']} | prot={r['protectionPassed']} | AI={r['audioIntegrity']} | "
            f"taper={r['outroRmsTaperDb']} | stems={r['outroDemucsStemsDb']} | zeroVoc={r['zeroVocalClean']}",
            flush=True,
        )

    out_json = DATA_DIR / "stage5_hop4_outro_candidates.json"
    out_json.write_text(json.dumps(reps, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()

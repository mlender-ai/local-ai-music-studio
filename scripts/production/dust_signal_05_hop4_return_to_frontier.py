#!/usr/bin/env python3
"""DUST SIGNAL — 01 'Frontier Command' — Stage 5 / Hop 4: 'Return to Frontier' Bookend Wind-Down Outro (~18s new).

Anchors on approved Hop 3 B (`ds01_h3_B_cfg165_s8502`, 72.0..88.0s = 16.0s of final Last Stand cadence)
to generate a genuine, natural ~18s musical wind-down (`4:15..4:32`) where heavy drums, distortion guitars,
and brass release cleanly into wide D-minor desert analog synthesizer drone, deep solo cello, and sparse clean
electric guitar — mirroring `0:00..0:13 Frontier Signal` for 100% seamless in-game looping!
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.continuity.continuation import trim_semantic_tokens_for_range
from engine.production_intelligence import (
    run_yue2_native_generation,
    validate_yue2_style_prompt,
)

OUT_ROOT = REPO_ROOT / "outputs/exports/DUST_SIGNAL_01_Frontier_Command"
H2_DIR = OUT_ROOT / "03_stage3_hop2_silence_solo"
H3_DIR = OUT_ROOT / "04_stage4_hop3_climax_outro"
H4_DIR = OUT_ROOT / "05_stage5_hop4_return_to_frontier"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_h4"
)
H4_DIR.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

H3_WAV = H3_DIR / "ds01_h3_B_cfg165_s8502.wav"
H3_TOKENS = H3_DIR / "ds01_h3_B_cfg165_s8502_tokens.csv"
H2_WAV = H2_DIR / "ds01_h2_A_cfg155_s8401.wav"

# First check Hop 2 A -> Hop 3 B phase-lock (ctx_start=66.24, ctx_end=84.24) + exact triumphant cadence peak in h3_B (84..90s)!
h2, sr = sf.read(str(H2_WAV), dtype="float64", always_2d=True)
h3, _ = sf.read(str(H3_WAV), dtype="float64", always_2d=True)
print("=== Hop 2 A -> Hop 3 B overlap correlation (ctx_start=66.24s) ===", flush=True)
for t_h2 in np.arange(79.0, 84.1, 0.5):
    t_h3 = t_h2 - 66.24
    i1, i2 = int(t_h2 * sr), int(t_h3 * sr)
    wm, ws = int(0.15 * sr), int(0.015 * sr)
    a = h2[i1 - wm : i1 + wm].mean(axis=1)
    b = h3[i2 - wm - ws : i2 + wm + ws].mean(axis=1)
    cc = signal.correlate(b, a, mode="valid")
    bi = int(np.argmax(cc))
    val = float(cc[bi] / (np.linalg.norm(a) * np.linalg.norm(b[bi : bi + len(a)]) + 1e-12))
    print(f"  h2={t_h2:5.2f}s <-> h3={t_h3:5.2f}s : cc={val:.4f} lag={bi-ws:+4d}", flush=True)

print("\n=== h3_B RMS around triumphant climax cadence (82..94s, 0.5s bins) ===", flush=True)
for t in np.arange(82.0, 94.0, 0.5):
    db = 20 * np.log10(np.sqrt(np.mean(h3[int(t * sr) : int((t + 0.5) * sr)] ** 2) + 1e-12))
    print(f"  h3 {t:5.1f}s: {db:5.1f} dB", flush=True)

# Anchor context on `72.0..88.0s` (16.0s ending right on the triumphant heroic D cadence!)
CTX_START = 72.00
CTX_END = 88.00

STYLE_OUTRO = (
    "pure instrumental cinematic sci-fi desert frontier outro, 112 bpm, D minor, "
    "releasing out of the final heroic rock and brass chord into a calm, spacious, atmospheric wind-down, "
    "with warm sustained orchestral strings, deep brooding solo cello drone on low D, wide desert analog synthesizer pad, "
    "and sparse reverberant clean electric guitar notes gently echoing and fading into vast desert wind ambience, "
    "peaceful resolved D minor tonic sustain returning to the opening frontier mood, pure instrumental"
)

LYRICS_OUTRO = """[outro]
"""


def main() -> None:
    ph = validate_yue2_style_prompt(STYLE_OUTRO)
    assert ph["safeForYue2"], f"Prompt hygiene failed: {ph}"

    h3_tok = H3_TOKENS.read_text(encoding="utf-8").strip()
    ctx_tok_csv, act_s, act_e, n_toks = trim_semantic_tokens_for_range(
        h3_tok, source_start_sec=CTX_START, source_end_sec=CTX_END
    )
    pref_dur = round(act_e - act_s, 3)
    print(f"\n[Hop 4 Context from Hop 3 B] raw [{act_s}s..{act_e}s] = {n_toks} frames ({pref_dur}s)", flush=True)

    rows = []
    for rid, cfg, sd in [
        ("ds01_h4_outro_A_cfg160_s8601", 1.60, 8601),
        ("ds01_h4_outro_B_cfg180_s8602", 1.80, 8602),
    ]:
        print(f"\n>>> Generating Hop 4 Outro {rid} (cfg={cfg}, seed={sd}, dur=34s -> ~18s wind-down)...", flush=True)
        art = run_yue2_native_generation(
            run_id=rid,
            out_dir=H4_DIR,
            style=STYLE_OUTRO,
            lyrics=LYRICS_OUTRO,
            abc="",
            cot="full",
            duration_sec=34.0,
            lm_seed=sd,
            seed=sd + 1000,
            steps=32,
            cfg_scale=cfg,
            source_tokens_csv=ctx_tok_csv,
            source_start_sec=0.0,
            source_end_sec=pref_dur,
            parent_run_id="ds01_h3_B_cfg165_s8502",
            parent_wav_for_exact_prefix=None,
            timeout_sec=900,
        )
        wav = Path(art.wav_path)
        arr, srr = sf.read(str(wav), dtype="float64", always_2d=True)
        pk = float(np.max(np.abs(arr))) + 1e-9
        arr_t = arr * (0.89 / pk) if pk > 0.95 else arr
        tmp = H4_DIR / f"_tmp_{rid}.wav"
        mp3 = AUD_DIR / f"{rid}_10s_to_end.mp3"
        sf.write(str(tmp), arr_t.astype(np.float32), srr, format="WAV", subtype="PCM_24")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "10.0", "-i", str(tmp), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(mp3)], check=True)
        tmp.unlink(missing_ok=True)
        # Check RMS taper in new outro (16..24s vs 24..end)
        r1 = round(20 * np.log10(float(np.sqrt(np.mean(arr[int(16*srr):min(len(arr), int(24*srr))]**2)+1e-12))), 2)
        r2 = round(20 * np.log10(float(np.sqrt(np.mean(arr[int(24*srr):]**2)+1e-12))), 2) if len(arr) > int(25*srr) else -99.0
        print(f"  [{rid}] dur={art.duration_sec}s | stop={art.stop_reason} | outroRMS 16-24s={r1} dB, 24-end={r2} dB", flush=True)
        rows.append({"runId": rid, "wavPath": str(wav), "mp3": str(mp3), "dur": art.duration_sec, "r1": r1, "r2": r2})

    out_json = REPO_ROOT / "docs/production-tests/dust_signal_data/stage5_hop4_outro_candidates.json"
    out_json.write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nDONE! Saved Hop 4 outro audit: {out_json}", flush=True)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""DUST SIGNAL OST 05A ('Ashen Outpost' — Dark Gothic Acoustic Frontier, 6-Minute Suite) — Stage 4 / Hop 3.

Uses upgraded Apple Metal `yue-edit` (`cfg_mode="score_contrastive"`) anchored BIT-EXACT on ear-approved Hop 2 winner:
  `ost05A_h2_1_woodwind_mandolin_tremolo_cfg155_s11201` strictly up to `START_FRAME = 1895` (`75.80s`),
  preserving 100% of Act III's crystalline mandolin tremolo (0:25-0:50) & mournful wooden flute lament (0:51-1:15.5)
  BEFORE the 77.0s staccato strings & 102s female vocal ever begin!

Contrastive negative guidance suppresses ALL human vocals/humming/choir AND modern rock/electronic drum kits while
unleashing Act IV (`+104s` new music, cumulative `~4:53` of our `~6:00` suite):
  - Act IV — Intimate Acoustic Reflection -> Monumental Gothic Acoustic & Dark Chamber Climax:
    1. Emerges smoothly from the dying wooden flute into intimate raw dark steel-string acoustic fingerpicking &
       weeping solo cello harmonic depth (echoing Tristram's 2:36-3:16 tragic solo guitar breath).
    2. Expands organically into a gripping dark gothic frontier climax: layered shimmering twelve-string acoustic guitar,
       restless dark plucked mandolin/acoustic tremolo runs, soaring tragic dark cello & low chamber strings,
       ghostly weeping acoustic resonator slide swells, distant metallic chimes, and cavernous desert wind resonance
       (ZERO vocals, ZERO modern rock/EDM drum kit).
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

import librosa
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

OUT_ROOT = REPO_ROOT / "outputs/exports/DUST_SIGNAL_05_Theme05/Track05A_AshenOutpost_6Min"
H2_DIR = OUT_ROOT / "03_hop2_woodwind_and_tremolo"
H3_DIR = OUT_ROOT / "04_hop3_gothic_climax"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_05A_h3"
)
DATA_DIR = REPO_ROOT / "docs/production-tests/dust_signal_05_data"
for d in (H3_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

PARENT_STEM = "ost05A_h2_1_woodwind_mandolin_tremolo_cfg155_s11201"
PARENT_WAV = H2_DIR / f"{PARENT_STEM}.wav"
PARENT_TOK = H2_DIR / f"{PARENT_STEM}_tokens.csv"
PARENT_LAT = H2_DIR / f"{PARENT_STEM}_latents.vae"
PARENT_REQ = json.loads((H2_DIR / f"{PARENT_STEM}_request.json").read_text(encoding="utf-8"))

TOTAL_PARENT_FRAMES = len([x for x in PARENT_TOK.read_text(encoding="utf-8").strip().split(",") if x.strip()])
START_FRAME = 1895  # 75.80s — exact moment mournful wooden flute resolves cleanly (v=-56.9 -> -80.4 dB), 1.2s BEFORE 77s strings!
STOP_FRAME = TOTAL_PARENT_FRAMES

STYLE_H3_1 = (
    "Pure instrumental dark gothic acoustic frontier game soundtrack, 76 bpm, D# minor, "
    "unfolding from the fading wooden flute into an intimate, heartbreaking solo steel-string acoustic guitar fingerpicked interlude "
    "with expressive fret-slide harmonics and brooding modal chord shifts, "
    "then swelling organically into a monumental haunted gothic acoustic climax driven by dual shimmering twelve-string steel acoustic guitars, "
    "hypnotic rapid dark plucked acoustic mandolin tremolo arpeggios, rich soaring tragic low cello and dark chamber viola ensembles, "
    "ghostly weeping acoustic resonator slide swells, distant rusted iron chimes, and cavernous desert wind resonance, "
    "deep organic tragic grandeur, strictly instrumental"
)

STYLE_H3_2 = (
    "Pure instrumental desolate dark gothic acoustic and chamber-strings game OST, 76 bpm, D# minor, "
    "transitioning from the mournful flute into raw stark fingerpicked twelve-string acoustic guitar reflection and deep bowed contrabass swells, "
    "gradually escalating through shifting chromatic minor and phrygian harmonies into an intense haunted plucked-string crescendo "
    "intertwining shimmering twelve-string acoustic strums, intricate dark bouzouki and mandolin tremolo counterpoint, "
    "weeping solo cello and shadowed symphonic low strings, and sparse echoing metallic chimes over vast desert silence, "
    "cinematic acoustic desolation and tragic weight, strictly instrumental"
)

NEGATIVE_STYLE = (
    "vocals, singing, humming, vocalizing, choir, choral, female voice, male voice, soprano, opera, chant, lyrics, spoken word, "
    "pop drum kit, rock drum kit, electronic drums, snare backbeat, hi-hat groove, kick beat, percussion loop, fast trailer drums, "
    "EDM, techno, synth pop, electric metal guitar, upbeat happy folk, bright brass, trumpet fanfare"
)

NEGATIVE_LYRICS = "[verse]\nAaaahhh oooohhh singing human voice lyrics choir humming over loud rock drums\n"


def run_hop3(cid: str, style: str, ar_ctx: int, cfg_scale: float, lm_seed: int) -> dict:
    cdir = H3_DIR / cid
    cdir.mkdir(parents=True, exist_ok=True)
    out_tok = cdir / f"{cid}_tokens.csv"
    out_lat = cdir / f"{cid}_latents.vae"
    win_wav = cdir / f"{cid}_window.wav"
    out_rep = cdir / f"{cid}_yue_edit_report.json"
    spec_p = cdir / f"{cid}_spec.json"
    out_wav = cdir / f"{cid}_full.wav"

    spec = {
        "op": "retake",
        "style": style,
        "lyrics": "[instrumental]\n\n[instrumental]\n\n[instrumental]\n",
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
        "target_length": 2600,  # 104.0s new music -> cumulative ~4:53!
        "earliest": 2400,       # 96.0s min
        "longest": 2750,        # 110.0s max
        "allow_end": False,
        "join_frames": 0,
        "lm_seed": lm_seed,
        "noise_seed": lm_seed + 1000,
        "steps": 32,
        "cfg_scale": cfg_scale,
        "cfg_mode": "score_contrastive",
        "negative_style": NEGATIVE_STYLE,
        "negative_lyrics": NEGATIVE_LYRICS,
        "ar_context_limit": ar_ctx,
        "margin": 12,
        "window": 1000,
        "semantic_sampling": {
            "temperature": 0.92,
            "top_p": 0.92,
            "top_k": 40,
            "repetition_penalty": 1.06,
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
        f"\n=== [{cid}] Running Metal yue-edit Hop 3 Act IV Climax "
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
        f"total={yue_rep['total_new_frames']*0.04:.2f}s",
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

    new_s = START_FRAME * 0.04
    y22 = librosa.resample(arr_n[int((new_s + 2) * sr) : int((dur - 2) * sr)].mean(axis=1), orig_sr=sr, target_sr=22050)
    tempo, _ = librosa.beat.beat_track(y=y22, sr=22050)
    bpm = round(float(np.atleast_1d(tempo)[0]), 2)

    arc = {}
    span = (dur - new_s - 0.5) / 3.0
    for k in range(3):
        a = new_s + k * span
        b = min(dur - 0.5, new_s + (k + 1) * span)
        seg = arr_n[int(a * sr) : min(len(arr_n), int(b * sr))]
        arc[f"seg{k+1}_{int(a)}_{int(b)}s"] = round(
            20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2
        )

    # Demucs strictly on the new Act IV segment (from 72s..end)
    act4_wav = cdir / f"{cid}_act4_only.wav"
    sf.write(str(act4_wav), arr_n[int(72.0 * sr) :].astype(np.float32), sr, format="WAV", subtype="PCM_24")
    sep_dir = H3_DIR / "demucs_audit" / cid
    sroot = sep_dir / "htdemucs_6s" / act4_wav.stem
    subprocess.run(
        [sys.executable, "-m", "demucs", "-n", "htdemucs_6s", "-d", "cpu", "-o", str(sep_dir), str(act4_wav)],
        check=True,
    )
    stems_new = {}
    vocal_first_sec = None
    for st in ("drums", "bass", "guitar", "piano", "other", "vocals"):
        sa, ssr = sf.read(str(sroot / f"{st}.wav"), dtype="float64", always_2d=True)
        seg = sa[int(4.5 * ssr) :]
        stems_new[st] = round(20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2)
        if st == "vocals":
            vm = sa.mean(axis=1)
            for rel_s in range(4, int(len(vm) / ssr)):
                vdb = 20.0 * np.log10(float(np.sqrt(np.mean(vm[rel_s * ssr : (rel_s + 1) * ssr] ** 2) + 1e-12)))
                if vdb > -34.0:
                    vocal_first_sec = 72 + rel_s
                    break
    act4_wav.unlink(missing_ok=True)

    # Export 2 overlapping audition clips covering transition + ALL of Act IV (68s..end)
    tmp = cdir / f"_tmp_{cid}.wav"
    sf.write(str(tmp), arr_n.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    c1 = AUD_DIR / f"{cid}_p1_068_128s.mp3"
    c2 = AUD_DIR / f"{cid}_p2_122_end.mp3"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "68.0", "-t", "60.0", "-i", str(tmp), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(c1)], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "122.0", "-i", str(tmp), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(c2)], check=True)
    tmp.unlink(missing_ok=True)

    # Save a request.json so Hop 4 can seamlessly continue from Hop 3!
    req_out = cdir / f"{cid}_request.json"
    req_out.write_text(
        json.dumps(
            {
                "style": style,
                "lyrics": "[instrumental]\n\n[instrumental]\n\n[instrumental]\n",
                "seed": lm_seed + 1000,
                "lm_seed": lm_seed,
                "noise_runs": [
                    [int(PARENT_REQ["seed"]), 0, START_FRAME],
                    [lm_seed + 1000, START_FRAME, int(yue_rep["total_new_frames"])],
                ],
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    return {
        "cid": cid,
        "outWav": str(out_wav),
        "outTokens": str(out_tok),
        "outLatents": str(out_lat),
        "durationSec": round(dur, 3),
        "act4NewSec": round(dur - new_s, 3),
        "bpm": bpm,
        "protectionPassed": bool(prot.protected_pcm_exact),
        "audioIntegrity": ai["verdict"],
        "rmsArcDb": arc,
        "act4DemucsStemsDb": stems_new,
        "vocalFirstOverMinus34dBSec": vocal_first_sec,
        "zeroVocalClean": bool(stems_new["vocals"] < -42.0 and vocal_first_sec is None),
        "lowDrumProfile": bool(stems_new["drums"] < -34.0),
        "auditionClips": [str(c1), str(c2)],
    }


def main() -> None:
    for nm, s in [("H3_1", STYLE_H3_1), ("H3_2", STYLE_H3_2)]:
        ph = validate_yue2_style_prompt(s)
        print(f"Prompt hygiene {nm}: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    reps = []
    for cid, style, ar_ctx, cfg, seed in [
        ("ost05A_h3_1_gothic_12string_chamber_climax_ctx320_cfg190_s11301", STYLE_H3_1, 320, 1.90, 11301),
        ("ost05A_h3_2_desolate_tremolo_strings_climax_ctx240_cfg200_s11302", STYLE_H3_2, 240, 2.00, 11302),
    ]:
        r = run_hop3(cid, style, ar_ctx, cfg, seed)
        reps.append(r)
        print(
            f"  RESULT [{cid}]: dur={r['durationSec']}s (+{r['act4NewSec']}s) | BPM={r['bpm']} | prot={r['protectionPassed']} | "
            f"AI={r['audioIntegrity']} | arc={r['rmsArcDb']} | stems={r['act4DemucsStemsDb']} | "
            f"voc1st={r['vocalFirstOverMinus34dBSec']} | zeroVoc={r['zeroVocalClean']} | lowDrum={r['lowDrumProfile']}",
            flush=True,
        )

    out_json = DATA_DIR / "track05A_hop3_candidates.json"
    out_json.write_text(json.dumps(reps, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()

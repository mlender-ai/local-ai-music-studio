#!/usr/bin/env python3
"""DUST SIGNAL OST 05C ('Cinder Elegy' — Dark Chamber-Gothic Cello & Acoustic Frontier Elegy, ~6-Min Suite) — Stage 2 / Hop 1.

Anchored BIT-EXACT on USER-APPROVED Stage 1 Candidate C:
  `ost05_s1_E1_ashen_outpost_12string_Am_cfg150_s11001` (`76.00 BPM`, `E minor`, `59.999s` —
  lone cavernous desert wind & weeping solo bowed cello 0:00-0:38 -> intimate warm fingerpicked
  E minor acoustic guitar joining the solo cello in a haunting chamber duet 0:38-1:00!).

Uses upgraded Apple Metal `yue-edit` (`cfg_mode="score_contrastive"`) right from Hop 1 at exact beat `57.76s`
(`START_FRAME = 1444`, exact beat `57.771s`, preserving `0:00..0:57.76` BIT-EXACT with ZERO overlap seam!)
with `ar_context_limit = 320` (`44.96..57.76s` — 100% active cello + acoustic guitar duet!) to generate `+90.0s`
(`target_length = 2250`, cumulative `~2:27.8`):
  - Act II — Ashes & Strings (Chamber-Gothic Cello & Acoustic Guitar Duet Expansion):
    1. Carries E1's weeping solo bowed cello and warm E minor fingerpicked acoustic guitar seamlessly forward.
    2. Layers mournful dark viola counter-melody, deep resonant bowed contrabass pedal tones, and intricate
       evolving fingerpicked acoustic & 12-string guitar arpeggios through brooding E minor / Phrygian harmony.
    3. Strictly pure organic acoustic-chamber ensemble: ZERO human vocals/choir, ZERO rock/trap drum kit,
       ZERO brass fanfare or toy bells — carving out Track 05C's unmistakable Gothic Chamber Elegy identity!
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

S1_DIR = REPO_ROOT / "outputs/exports/DUST_SIGNAL_05_Theme05/Stage1_Candidates/raw_takes"
OUT_ROOT = REPO_ROOT / "outputs/exports/DUST_SIGNAL_05_Theme05/Track05C_CinderElegy_6Min"
H1_DIR = OUT_ROOT / "02_hop1_chamber_duet"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_05C_h1"
)
DATA_DIR = REPO_ROOT / "docs/production-tests/dust_signal_05_data"
for d in (H1_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

PARENT_STEM = "ost05_s1_E1_ashen_outpost_12string_Am_cfg150_s11001"
PARENT_WAV = S1_DIR / f"{PARENT_STEM}.wav"
PARENT_TOK = S1_DIR / f"{PARENT_STEM}_tokens.csv"
PARENT_LAT = S1_DIR / f"{PARENT_STEM}_latents.vae"
PARENT_REQ = json.loads((S1_DIR / f"{PARENT_STEM}_request.json").read_text(encoding="utf-8"))

TOTAL_PARENT_FRAMES = len([x for x in PARENT_TOK.read_text(encoding="utf-8").strip().split(",") if x.strip()])
START_FRAME = 1444  # 57.76s — exact beat 57.771s inside E1's active cello + acoustic guitar duet!
STOP_FRAME = TOTAL_PARENT_FRAMES

STYLE_C_H1_1 = (
    "Pure instrumental dark gothic chamber acoustic game soundtrack, 76 bpm, E minor, "
    "unfolding from the weeping solo bowed cello and warm fingerpicked steel-string acoustic guitar duet into an elegiac nocturnal frontier lament, "
    "intertwining intimate close-mic acoustic guitar arpeggios, shimmering twelve-string dark counter-picking, expressive mournful solo cello phrasing, "
    "warm somber viola harmony, and deep bowed contrabass pedal resonance, "
    "evolving gradually across melancholic minor and modal chord shifts in spacious cavernous acoustic room ambience, "
    "organic intimate dark chamber music, strictly instrumental"
)

STYLE_C_H1_2 = (
    "Pure instrumental desolate dark chamber-gothic acoustic frontier OST, 76 bpm, E minor, "
    "carrying forward the sorrowful bowed solo cello theme over intricate fingerpicked steel-string and nylon-string acoustic guitars, "
    "blending gentle plucked acoustic bass resonance, expressive dark cello and viola counterpoint, subtle low string swells, "
    "and delicate resonant twelve-string harmonic overtones, "
    "brooding ruined sanctuary atmosphere with natural wooden bow rosin and fingerpicked string texture, strictly instrumental"
)

DEFAULT_NEGATIVE_STYLE_05C = (
    "vocals, singing, singer, humming, vocalizing, choir, choral, soprano, opera singer, male voice, female voice, lyrics, spoken word, rap, rapper, "
    "rock drum kit, pop drum kit, drum beat, snare backbeat, kick drum groove, hi-hat, trap beat, electronic drums, cymbal crash, breakbeat, "
    "electric guitar distortion, heavy metal, glockenspiel, music box, celesta, bell, chime, brass fanfare, trumpet, upbeat happy folk, EDM, synth pop"
)

DEFAULT_NEGATIVE_LYRICS_05C = (
    "[verse]\nSinging human voice choir opera vocals lyrics humming rap over rock drums and snare backbeat\n"
)


def run_hop_05c(
    cid: str,
    style: str,
    ar_ctx: int,
    cfg_scale: float,
    lm_seed: int,
    *,
    parent_wav: Path,
    parent_tok: Path,
    parent_lat: Path,
    orig_style: str,
    orig_lyrics: str,
    noise_runs: list,
    start_frame: int,
    stop_frame: int,
    target_length: int,
    earliest: int,
    longest: int,
    allow_end: bool,
    out_dir: Path,
    aud_dir: Path,
    lyrics: str = "[instrumental]\n\n[instrumental]\n\n[instrumental]\n",
    negative_style: str = DEFAULT_NEGATIVE_STYLE_05C,
    negative_lyrics: str = DEFAULT_NEGATIVE_LYRICS_05C,
    temperature: float = 0.88,
) -> dict:
    cdir = out_dir / cid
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
        "lyrics": lyrics,
        "abc": "",
        "cot": "full",
        "orig_style": orig_style,
        "orig_lyrics": orig_lyrics,
        "orig_abc": "",
        "orig_cot": "off",
        "old_tokens_path": str(parent_tok),
        "old_latents_path": str(parent_lat),
        "noise_runs": noise_runs,
        "start": start_frame,
        "stop": stop_frame,
        "target_length": target_length,
        "earliest": earliest,
        "longest": longest,
        "allow_end": allow_end,
        "join_frames": 0,
        "lm_seed": lm_seed,
        "noise_seed": lm_seed + 1000,
        "steps": 32,
        "cfg_scale": cfg_scale,
        "cfg_mode": "score_contrastive",
        "negative_style": negative_style,
        "negative_lyrics": negative_lyrics,
        "ar_context_limit": ar_ctx,
        "margin": 12,
        "window": 1000,
        "semantic_sampling": {
            "temperature": temperature,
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
        f"\n=== [{cid}] Metal yue-edit (ar_ctx={ar_ctx}, cfg={cfg_scale}, seed={lm_seed}, "
        f"start={start_frame}/{stop_frame}, target=+{target_length*0.04:.1f}s) ===",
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
        f"endedNat={yue_rep.get('ended_naturally')} | total={yue_rep['total_new_frames']*0.04:.2f}s",
        flush=True,
    )

    prot = splice_window_preserving_original(
        str(parent_wav),
        str(win_wav),
        str(out_wav),
        decode_low_frame=int(yue_rep["decode_low_frame"]),
        total_new_frames=int(yue_rep["total_new_frames"]),
        changed_start_frame=int(yue_rep["changed_start_frame"]),
        changed_stop_frame=int(yue_rep["changed_stop_frame"]),
        region_start_frame=start_frame,
        region_stop_frame=stop_frame,
        chosen_frames=int(yue_rep["chosen_frames"]),
        vae_halo_frames=int(yue_rep.get("vae_halo_frames", DEFAULT_VAE_HALO_FRAMES)),
        fade_samples=DEFAULT_FADE_SAMPLES,
        expected_original_sha256=sha256_file(parent_wav),
        match_legacy_window_gain=False,
    )

    arr, sr = sf.read(str(out_wav), dtype="float64", always_2d=True)
    dur = len(arr) / float(sr)
    peak = float(np.max(np.abs(arr)))
    arr_n = arr * (0.89 / max(peak, 1e-9)) if peak > 0.95 else arr
    ai = scan_audio_integrity(arr_n, sr)

    new_s = start_frame * 0.04
    y22 = librosa.resample(arr_n[int((new_s + 2) * sr) : int((dur - 2) * sr)].mean(axis=1), orig_sr=sr, target_sr=22050)
    tempo, _ = librosa.beat.beat_track(y=y22, sr=22050)
    bpm = round(float(np.atleast_1d(tempo)[0]), 2)

    arc = {}
    span = max(8.0, (dur - new_s - 0.5) / 3.0)
    for k in range(3):
        a = new_s + k * span
        b = min(dur - 0.5, new_s + (k + 1) * span)
        seg = arr_n[int(a * sr) : min(len(arr_n), int(b * sr))]
        arc[f"seg{k+1}_{int(a)}_{int(b)}s"] = round(
            20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2
        )

    # Demucs audit strictly on newly generated region (note: solo cello can leak into Demucs vocals bin;
    # direct ear-audit via read_file is ALWAYS mandatory for Track 05C!)
    cut_s = max(0.0, new_s - 4.0)
    new_wav = cdir / f"{cid}_new_only.wav"
    sf.write(str(new_wav), arr_n[int(cut_s * sr) :].astype(np.float32), sr, format="WAV", subtype="PCM_24")
    sep_dir = out_dir / "demucs_audit" / cid
    sroot = sep_dir / "htdemucs_6s" / new_wav.stem
    subprocess.run(
        [sys.executable, "-m", "demucs", "-n", "htdemucs_6s", "-d", "cpu", "-o", str(sep_dir), str(new_wav)],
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
                if vdb > -30.0:
                    vocal_first_sec = int(cut_s) + rel_s
                    break
    new_wav.unlink(missing_ok=True)

    # Export overlapping audition clip(s) covering pre-join + ALL new music
    tmp = cdir / f"_tmp_{cid}.wav"
    sf.write(str(tmp), arr_n.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    aud_start = max(0.0, new_s - 8.0)
    rem = dur - aud_start
    clips = []
    if rem <= 62.0:
        c1 = aud_dir / f"{cid}_{int(aud_start):03d}_end.mp3"
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{aud_start:.2f}", "-i", str(tmp), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(c1)],
            check=True,
        )
        clips.append(str(c1))
    else:
        mid = aud_start + rem * 0.52
        c1 = aud_dir / f"{cid}_p1_{int(aud_start):03d}_{int(mid+3):03d}s.mp3"
        c2 = aud_dir / f"{cid}_p2_{int(mid-4):03d}_end.mp3"
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{aud_start:.2f}", "-t", f"{mid + 3.0 - aud_start:.2f}", "-i", str(tmp), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(c1)],
            check=True,
        )
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{mid - 4.0:.2f}", "-i", str(tmp), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(c2)],
            check=True,
        )
        clips.extend([str(c1), str(c2)])
    tmp.unlink(missing_ok=True)

    # Save exact chained noise_runs & request metadata for next hop!
    new_noise_runs = []
    for nr_seed, nr_a, nr_b in noise_runs:
        if nr_a < start_frame:
            new_noise_runs.append([nr_seed, nr_a, min(nr_b, start_frame)])
    new_noise_runs.append([lm_seed + 1000, start_frame, int(yue_rep["total_new_frames"])])
    req_out = cdir / f"{cid}_request.json"
    req_out.write_text(
        json.dumps(
            {
                "style": style,
                "lyrics": lyrics,
                "seed": lm_seed + 1000,
                "lm_seed": lm_seed,
                "start_frame": start_frame,
                "total_frames": int(yue_rep["total_new_frames"]),
                "noise_runs": new_noise_runs,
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
        "outRequest": str(req_out),
        "durationSec": round(dur, 3),
        "newSec": round(dur - new_s, 3),
        "bpm": bpm,
        "endedNaturally": bool(yue_rep.get("ended_naturally")),
        "protectionPassed": bool(prot.protected_pcm_exact),
        "audioIntegrity": ai["verdict"],
        "rmsArcDb": arc,
        "newDemucsStemsDb": stems_new,
        "vocalFirstOverMinus30dBSec": vocal_first_sec,
        "lowDrumProfile": bool(stems_new["drums"] < -34.0),
        "auditionClips": clips,
    }


def main() -> None:
    for nm, s in [("C_H1_1", STYLE_C_H1_1), ("C_H1_2", STYLE_C_H1_2)]:
        ph = validate_yue2_style_prompt(s)
        print(f"Prompt hygiene {nm}: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    base_noise_runs = [[int(PARENT_REQ["seed"]), 0, TOTAL_PARENT_FRAMES]]
    reps = []
    for cid, style, ar_ctx, cfg, seed in [
        ("ost05C_h1_1_chamber_cello_duet_ctx320_cfg195_s13101", STYLE_C_H1_1, 320, 1.95, 13101),
        ("ost05C_h1_2_sanctuary_elegy_ctx280_cfg205_s13102", STYLE_C_H1_2, 280, 2.05, 13102),
    ]:
        r = run_hop_05c(
            cid, style, ar_ctx, cfg, seed,
            parent_wav=PARENT_WAV,
            parent_tok=PARENT_TOK,
            parent_lat=PARENT_LAT,
            orig_style=PARENT_REQ["style"],
            orig_lyrics=PARENT_REQ["lyrics"],
            noise_runs=base_noise_runs,
            start_frame=START_FRAME,
            stop_frame=STOP_FRAME,
            target_length=2250,  # +90.0s -> ~2:27.76
            earliest=2100,
            longest=2350,
            allow_end=False,
            out_dir=H1_DIR,
            aud_dir=AUD_DIR,
        )
        reps.append(r)
        print(
            f"  RESULT [{cid}]: dur={r['durationSec']}s (+{r['newSec']}s) | BPM={r['bpm']} | prot={r['protectionPassed']} | "
            f"AI={r['audioIntegrity']} | arc={r['rmsArcDb']} | stems={r['newDemucsStemsDb']} | "
            f"voc1st={r['vocalFirstOverMinus30dBSec']} | lowDrum={r['lowDrumProfile']}",
            flush=True,
        )

    out_json = DATA_DIR / "track05C_hop1_candidates.json"
    out_json.write_text(json.dumps(reps, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()

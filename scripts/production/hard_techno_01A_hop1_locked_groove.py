#!/usr/bin/env python3
"""HardTechno_01 Track A ('Night Patrol Danger 137' — Full Club Mix, ~3:45) — Stage 2 / Hop 1.

Anchored BIT-EXACT on USER-SELECTED Rev2 Candidate A's clean YuE2 foundation:
  `ht01_r2_street_alarm_danger_138_Am_s17102` (137.20 BPM, E minor, subVsMid=+7.00 dB, "Danger." @ 0:12)
  - Exact bar downbeat anchor: `START_FRAME = 1446` (`57.84s`, exact Bar Beat 1 one bar after the
    `56.088s` heavy kick re-entry following the `52.6-55.6s` micro-break!).
  - Notice: We continue on the CLEAN raw YuE2 foundation (WITHOUT baked-in siren), so our upgraded
    beat-grid-locked Police Car Siren Engine (`engine/dsp/police_siren.py`) can be aligned with
    100% sample-exact beat phase across the ENTIRE completed 4-Act track!

Strict Locked-Groove Hard Techno Discipline:
  - High AR context (`ar_ctx = 380 / 340`) locks YuE2 tightly onto `R2`'s exact filthy 137.20 BPM
    dark industrial acid-techno riff, heavy 909 kick & sub-bass — ZERO wandering melodies, ZERO pop
    vocals, ZERO brass/sax/acoustic guitars, ZERO premature long ambient pauses.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf
from scipy import signal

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

S1_DIR = REPO_ROOT / "outputs/exports/HardTechno_01_Siren/Stage1_Candidates/raw_takes"
OUT_ROOT = REPO_ROOT / "outputs/exports/HardTechno_01_Siren/TrackA_NightPatrolDanger_FullMix"
H1_DIR = OUT_ROOT / "02_hop1_locked_groove"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/hard_techno_01A_h1"
)
DATA_DIR = REPO_ROOT / "docs/production-tests/ref_hard_techno_01_data"
for d in (H1_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

PARENT_STEM = "ht01_r2_street_alarm_danger_138_Am_s17102"
PARENT_WAV = S1_DIR / f"{PARENT_STEM}.wav"
PARENT_TOK = S1_DIR / f"{PARENT_STEM}_tokens.csv"
PARENT_LAT = S1_DIR / f"{PARENT_STEM}_latents.vae"
PARENT_REQ = json.loads((S1_DIR / f"{PARENT_STEM}_request.json").read_text(encoding="utf-8"))

TOTAL_PARENT_FRAMES = len([x for x in PARENT_TOK.read_text(encoding="utf-8").strip().split(",") if x.strip()])
START_FRAME = 1446  # 57.84s — exact Bar Beat 1 (57.827s) right inside R2's full 137.20 BPM hard stomp!
STOP_FRAME = TOTAL_PARENT_FRAMES

NEGATIVE_STYLE_TECHNO_LOCK = (
    "pop singing, melodic vocals, female soprano, opera, choir, rap verse, continuous lyrics, "
    "saxophone, trumpet, brass fanfare, violin, orchestra, acoustic guitar, piano ballad, "
    "happy uplifting trance, major key pop melody, dubstep wobble, frequent genre switching, "
    "long silent ambient breakdown"
)
NEGATIVE_LYRICS_TECHNO_LOCK = (
    "[verse]\nContinuous pop singing vocals and bright uplifting melodies with brass and violins\n"
    "[chorus]\nHappy melodic chorus lyrics over orchestral strings and acoustic guitars\n"
)

STYLE_NP_H1_1 = (
    "Relentless cold dark French industrial electro hard techno warehouse weapon, 137 bpm, E minor, "
    "continuing the exact colossal pounding distorted four-on-the-floor 909 kick drum, thick rolling dark sub-bass "
    "and filthy locked robotic acid-techno bassline riff with unrelenting peak-hour momentum, "
    "evolving strictly through hypnotic Berlin club layers: crisp driving offbeat 909 open hi-hats, hard slamming "
    "warehouse claps, sharp metallic percussion ticks, tight filter-cutoff tension sweeps on the exact same bass riff "
    "and punchy micro-fills marking eight-bar turns, stripped cold dark midrange leaving space for warehouse echo, "
    "crushing heavy sub-bass club mix, strictly instrumental"
)

LYRICS_NP_H1_1 = "[instrumental]\n\n[instrumental]\n\n[instrumental]\n\n[instrumental]\n"

STYLE_NP_H1_2 = (
    "Dark relentless Berlin warehouse industrial hard techno club banger, 137 bpm, E minor, "
    "locking tightly onto the exact same chest-pounding distorted 909 kick, heavy sub-bass rumble and gritty "
    "syncopated electro-techno bassline motif across every bar, escalating peak-time intensity through crisp "
    "16th-note metallic hi-hats, slamming warehouse claps, snarling analog filter modulation and tight industrial "
    "percussion rolls, punctuated by only one brief cold dry deadpan single-word drop cue, "
    "cold stripped minimal midrange, massive underground club low-end"
)

LYRICS_NP_H1_2 = """[instrumental]

[instrumental]

[bridge]
Danger

[instrumental]

[instrumental]
"""


def band_rms_db(y: np.ndarray, sr: int, lo: float, hi: float) -> float:
    sos = signal.butter(4, [lo, hi], btype="bandpass", fs=sr, output="sos")
    f = signal.sosfiltfilt(sos, y, axis=0)
    return round(20.0 * np.log10(float(np.sqrt(np.mean(f ** 2) + 1e-12))), 2)


def run_techno_hop(
    cid: str,
    style: str,
    lyrics: str,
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
    negative_style: str = NEGATIVE_STYLE_TECHNO_LOCK,
    negative_lyrics: str = NEGATIVE_LYRICS_TECHNO_LOCK,
    temperature: float = 0.85,
    expected_bpm: float = 137.20,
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
            "top_p": 0.90,
            "top_k": 40,
            "repetition_penalty": 1.03,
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

    print(
        f"\n=== Generating NightPatrol Hop [{cid}] (start={start_frame*0.04:.2f}s, ar_ctx={ar_ctx}, cfg={cfg_scale}, seed={lm_seed}) ===",
        flush=True,
    )
    t0 = time.perf_counter()
    res = subprocess.run(
        [
            str(DEFAULT_YUE_EDIT),
            "--model",
            str(DEFAULT_MODEL_GGUF),
            "--vae",
            str(DEFAULT_VAE_GGUF),
            "--spec",
            str(spec_p),
            "--max-seq",
            "16384",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if res.returncode != 0 or not out_rep.is_file():
        raise RuntimeError(f"[{cid}] failed ({res.returncode}):\n{res.stderr[-2500:]}")
    yue_rep = json.loads(out_rep.read_text(encoding="utf-8"))
    elapsed = round(time.perf_counter() - t0, 1)
    total_new_frames = int(yue_rep["total_new_frames"])
    print(
        f"  Done in {elapsed}s | total={total_new_frames*0.04:.2f}s (+{int(yue_rep['chosen_frames'])*0.04:.2f}s) | reason={yue_rep.get('stop_reason', 'ok')}",
        flush=True,
    )

    prot = splice_window_preserving_original(
        str(parent_wav),
        str(win_wav),
        str(out_wav),
        decode_low_frame=int(yue_rep["decode_low_frame"]),
        total_new_frames=total_new_frames,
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
    start_sec = start_frame * 0.04
    new_seg = arr[int(start_sec * sr) :]
    new_dur = len(new_seg) / float(sr)

    si = int(round(start_sec * sr))
    pre = arr[max(0, si - 4800) : si]
    post = arr[si : min(len(arr), si + 4800)]
    jump = float(np.max(np.abs(arr[si] - arr[si - 1]))) if 0 < si < len(arr) else 0.0
    local_rms = float(np.sqrt(np.mean(np.concatenate([pre, post], axis=0) ** 2) + 1e-12))
    seam_delta_ratio = round(jump / max(local_rms, 1e-6), 3)

    peak_raw = float(np.max(np.abs(arr)))
    arr_n = arr * (0.89 / max(peak_raw, 1e-9)) if peak_raw > 0.95 else arr
    ai = scan_audio_integrity(arr_n, sr)

    nrms = float(np.sqrt(np.mean(new_seg ** 2) + 1e-12))
    yn = new_seg * (10.0 ** (-12.0 / 20.0) / nrms)
    sub_db = band_rms_db(yn, sr, 30, 80)
    mid_db = band_rms_db(yn, sr, 500, 2000)
    sub_vs_mid = round(sub_db - mid_db, 2)

    y22 = librosa.resample(yn.mean(axis=1), orig_sr=sr, target_sr=22050)
    tempo, _ = librosa.beat.beat_track(y=y22, sr=22050, start_bpm=expected_bpm)
    bpm = round(float(np.atleast_1d(tempo)[0]), 2)
    cent = round(float(np.mean(librosa.feature.spectral_centroid(y=y22, sr=22050))), 1)

    bar4_sec = 16.0 * 60.0 / expected_bpm
    chroma = librosa.feature.chroma_cqt(y=y22, sr=22050, hop_length=2048)
    cn = chroma / (np.linalg.norm(chroma, axis=0, keepdims=True) + 1e-9)
    lag4 = int(round(bar4_sec * (22050 / 2048.0)))
    sim4 = round(float(np.mean(np.sum(cn[:, :-lag4] * cn[:, lag4:], axis=0))), 3) if cn.shape[1] > lag4 + 2 else 0.0

    sub_sos = signal.butter(4, [35, 110], btype="bandpass", fs=sr, output="sos")
    ysub = signal.sosfiltfilt(sub_sos, yn, axis=0)
    sub_arc = {}
    t_cur = 0.0
    while t_cur < new_dur - 1.0:
        t_end = min(new_dur, t_cur + 15.0)
        seg = ysub[int(t_cur * sr) : int(t_end * sr)]
        sub_arc[f"{int(start_sec+t_cur):03d}_{int(start_sec+t_end):03d}s"] = round(
            20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 1
        )
        t_cur += 15.0

    tmp_new = cdir / "_tmp_new.wav"
    sf.write(str(tmp_new), new_seg.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    sep_dir = cdir / "_demucs_tmp"
    subprocess.run(
        [sys.executable, "-m", "demucs", "-n", "htdemucs_6s", "-d", "cpu", "-o", str(sep_dir), str(tmp_new)],
        check=True,
    )
    sroot = sep_dir / "htdemucs_6s" / tmp_new.stem
    stems = {}
    vocal_active_secs = []
    for st in ("drums", "bass", "guitar", "piano", "other", "vocals"):
        sa, ssr = sf.read(str(sroot / f"{st}.wav"), dtype="float64", always_2d=True)
        stems[st] = round(20.0 * np.log10(float(np.sqrt(np.mean(sa ** 2) + 1e-12))), 2)
        if st == "vocals":
            vm = sa.mean(axis=1)
            for sec in range(0, int(len(vm) // ssr)):
                vdb = 20.0 * np.log10(float(np.sqrt(np.mean(vm[sec * ssr : (sec + 1) * ssr] ** 2) + 1e-12)))
                if vdb > -24.0:
                    vocal_active_secs.append(round(start_sec + sec, 1))
    shutil.rmtree(sep_dir, ignore_errors=True)
    tmp_new.unlink(missing_ok=True)
    voc_pct = round(100.0 * len(vocal_active_secs) / max(int(new_dur), 1), 1)
    bass_minus_other = round(stems["bass"] - stems["other"], 2)

    aud_start = max(0.0, start_sec - 8.0)
    aud_seg = arr_n[int(aud_start * sr) :]
    tmp_aud = cdir / "_tmp_aud.wav"
    sf.write(str(tmp_aud), aud_seg.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    aud_mp3 = aud_dir / f"{cid}_seam_and_new.mp3"
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(tmp_aud), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(aud_mp3)],
        check=True,
    )
    tmp_aud.unlink(missing_ok=True)

    trimmed = []
    for s_val, a_f, b_f in noise_runs:
        if a_f >= start_frame:
            continue
        trimmed.append([int(s_val), int(a_f), int(min(b_f, start_frame))])
    trimmed.append([int(lm_seed + 1000), int(start_frame), int(total_new_frames)])

    req_meta = {
        "style": style,
        "lyrics": lyrics,
        "seed": lm_seed + 1000,
        "lm_seed": lm_seed,
        "start_frame": start_frame,
        "total_frames": total_new_frames,
        "noise_runs": trimmed,
    }
    (cdir / f"{cid}_request.json").write_text(json.dumps(req_meta, indent=2), encoding="utf-8")

    return {
        "cid": cid,
        "fullWavPath": str(out_wav),
        "tokensPath": str(out_tok),
        "latentsPath": str(out_lat),
        "requestPath": str(cdir / f"{cid}_request.json"),
        "auditionClip": str(aud_mp3),
        "startSec": round(start_sec, 3),
        "durationSec": round(dur, 3),
        "newSec": round(new_dur, 3),
        "totalFrames": total_new_frames,
        "bpm": bpm,
        "spectralCentroidHz": cent,
        "subVsMidDb": sub_vs_mid,
        "bassMinusOtherDb": bass_minus_other,
        "motif4BarSim": sim4,
        "seamDeltaRatio": seam_delta_ratio,
        "protectionPassed": bool(prot.protected_pcm_exact),
        "audioIntegrity": ai["verdict"],
        "subBass35_110HzArcDb": sub_arc,
        "newDemucsStemsDb": stems,
        "vocalActivePct": voc_pct,
        "vocalActiveTimesSec": vocal_active_secs,
        "elapsedSec": elapsed,
        "stopReason": str(yue_rep.get("stop_reason", "ok")),
        "noiseRuns": trimmed,
    }


def main() -> None:
    orig_noise_runs = [[int(PARENT_REQ["seed"]), 0, TOTAL_PARENT_FRAMES]]
    specs = [
        ("np_h1_1_locked_street_stomp_ctx380_s17201", STYLE_NP_H1_1, LYRICS_NP_H1_1, 380, 1.85, 17201),
        ("np_h1_2_locked_danger_groove_ctx340_s17202", STYLE_NP_H1_2, LYRICS_NP_H1_2, 340, 1.85, 17202),
    ]
    for cid, style, *_ in specs:
        ph = validate_yue2_style_prompt(style)
        assert ph["safeForYue2"], ph

    results = []
    for cid, style, lyrics, ar_ctx, cfg, seed in specs:
        r = run_techno_hop(
            cid,
            style,
            lyrics,
            ar_ctx,
            cfg,
            seed,
            parent_wav=PARENT_WAV,
            parent_tok=PARENT_TOK,
            parent_lat=PARENT_LAT,
            orig_style=PARENT_REQ["style"],
            orig_lyrics=PARENT_REQ["lyrics"],
            noise_runs=orig_noise_runs,
            start_frame=START_FRAME,
            stop_frame=STOP_FRAME,
            target_length=1560,  # ~62.4s new locked groove -> total ~2:00.2
            earliest=1450,
            longest=1640,
            allow_end=False,
            out_dir=H1_DIR,
            aud_dir=AUD_DIR,
        )
        results.append(r)
        print(
            f"  RESULT [{cid}]: dur={r['durationSec']}s | BPM={r['bpm']} | subVsMid={r['subVsMidDb']:+.2f}dB | "
            f"bass-other={r['bassMinusOtherDb']:+.2f}dB | sim4={r['motif4BarSim']} | vocAct={r['vocalActivePct']}% | "
            f"seam={r['seamDeltaRatio']} | prot={r['protectionPassed']} | AI={r['audioIntegrity']} | subArc={r['subBass35_110HzArcDb']}",
            flush=True,
        )

    out_json = DATA_DIR / "track01A_nightpatrol_hop1_candidates.json"
    out_json.write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()

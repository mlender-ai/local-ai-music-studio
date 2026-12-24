#!/usr/bin/env python3
"""Go_Loco_TechHouse_01 Track C ('Bazaar Reed 129' — Full Ibiza Club Mix, ~3:40) — Stage 2 / Hop 1.

Anchored BIT-EXACT on USER-SELECTED Rev3 Candidate C:
  `th01_rev3_V3_culo_minimal_Dm_s15203`
  - Exact locked tempo: `129.20 BPM` (`0:24.52` drop beat 1 -> Beat 108 @ `58.050s`, `START_FRAME = 1451`)
  - Key / Mode: `D# Phrygian / modal`
  - Act I (`0:00-0:58.04` preserved 100% BIT-EXACT with ZERO overlap seam):
      0:00-0:07 solo exotic Middle-Eastern/Balkan reed intro -> 0:07-0:16 tribal congas & brief hum ->
      0:16-0:24 staccato Latin brass buildup -> 0:24-0:58.04 slamming 129.2 BPM minimal tech-house drop #1!

Hop 1 (`+64.0s` -> cumulative `~2:02.0`, 2 candidates for direct ear selection):
  - Act II — Peak Groove Evolution, Tribal Percussion & Balkan Reed/Brass Hook:
    1. Locks seamlessly onto V3's 129.2 BPM four-on-the-floor kick & rolling sub-bass at exact Beat 1 (`58.04s`).
    2. Evolves the pocket with lively Afro-Latin congas, timbales, crisp offbeat hi-hats & shakers, weaving an
       explosive exotic Balkan/Middle-Eastern solo sax/reed & staccato Latin brass call-and-response.
    3. Strictly honors user feedback: 90%+ pure instrumental club groove, ZERO sentences/lyrics/word-chains —
       at most ONE ultra-rare, brief isolated dry DJ word cue ("Loco" or "Señorita") via score_contrastive CFG
       explicitly blocking pop singing, rap verses, continuous vocals, and festival EDM supersaw drift!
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

S1_DIR = REPO_ROOT / "outputs/exports/Go_Loco_TechHouse_01/Stage1_Rev3_SparseDJ/raw_takes"
OUT_ROOT = REPO_ROOT / "outputs/exports/Go_Loco_TechHouse_01/TrackC_BazaarReed129_FullMix"
H1_DIR = OUT_ROOT / "02_hop1_groove_evolution"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/go_loco_01C_h1"
)
DATA_DIR = REPO_ROOT / "docs/production-tests/ref_go_loco_data"
for d in (H1_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

PARENT_STEM = "th01_rev3_V3_culo_minimal_Dm_s15203"
PARENT_WAV = S1_DIR / f"{PARENT_STEM}.wav"
PARENT_TOK = S1_DIR / f"{PARENT_STEM}_tokens.csv"
PARENT_LAT = S1_DIR / f"{PARENT_STEM}_latents.vae"
PARENT_REQ = json.loads((S1_DIR / f"{PARENT_STEM}_request.json").read_text(encoding="utf-8"))

TOTAL_PARENT_FRAMES = len([x for x in PARENT_TOK.read_text(encoding="utf-8").strip().split(",") if x.strip()])
START_FRAME = 1451  # 58.04s — exact Beat 108 downbeat (58.050s) inside V3's slamming 129.2 BPM drop!
STOP_FRAME = TOTAL_PARENT_FRAMES

NEGATIVE_STYLE_CLUB = (
    "pop song, pop singing, verse vocals, chorus singing, rap verse, continuous lyrics, vocal melody, "
    "storytelling lyrics, ballad, choir, choral, opera, acoustic guitar folk, heavy metal guitar, "
    "cheesy festival EDM supersaw drop, euphoric trance lead, upbeat major key pop, slow tempo"
)
NEGATIVE_LYRICS_CLUB = (
    "[verse]\nSinging full pop song lyrics and continuous rap verses with melodic chorus vocals\n"
    "[chorus]\nContinuous singing words every second over cheesy euphoric festival EDM supersaw chords\n"
)

STYLE_C_H1_1 = (
    "Instrumental Ibiza underground minimal tech house DJ club track, Balkan-Latin groove house, 129 bpm, D# phrygian minor, "
    "continuing seamlessly from the pounding dry four-on-the-floor tech-house kick and deep rubbery rolling sub-bassline, "
    "escalating the dancefloor pocket with lively syncopated Afro-Latin congas, timbale accents, crisp offbeat open hi-hats, "
    "shuffled shakers and tight club claps, driving forward with an expressive virtuosic Middle-Eastern and Balkan solo "
    "clarinet and tenor saxophone riff answering punchy staccato Latin brass stabs over the stripped dark-club bassline, "
    "predominantly instrumental DJ club groove with only one ultra-brief isolated dry Spanish vocal cue marking a transition "
    "before tapering tension into a filtered tribal percussion breakdown, crisp punchy club mix"
)

LYRICS_C_H1_1 = """[instrumental]

[instrumental]

[bridge]
Loco

[instrumental]

[instrumental]

[instrumental]
"""

STYLE_C_H1_2 = (
    "Instrumental peak-hour Ibiza Balkan-Latin tech house DJ weapon, hypnotic minimal bassline groove, 129 bpm, D# phrygian minor, "
    "locking tightly onto the slamming 129 bpm club kick and fat bouncy rolling sub-bass groove, evolving with intricate "
    "rolling Latin congas, woodblock hits, crisp metallic 909 hi-hats and snappy drum fills, unleashing a fiery exotic "
    "Balkan saxophone, reed and staccato Latin trumpet hook slicing cleanly over the minimal club beat, "
    "overwhelmingly instrumental dancefloor mix punctuated by just one sparse isolated dry DJ drop cue before stripping "
    "back into a tense tribal percussion bridge, clean loud Ibiza club production"
)

LYRICS_C_H1_2 = """[instrumental]

[instrumental]

[bridge]
Señorita

[instrumental]

[instrumental]

[instrumental]
"""


def run_club_hop(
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
    negative_style: str = NEGATIVE_STYLE_CLUB,
    negative_lyrics: str = NEGATIVE_LYRICS_CLUB,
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

    print(f"\n=== Generating Track C Hop [{cid}] (start={start_frame*0.04:.2f}s, ar_ctx={ar_ctx}, cfg={cfg_scale}, seed={lm_seed}) ===", flush=True)
    t0 = time.perf_counter()
    res = subprocess.run(
        [str(DEFAULT_YUE_EDIT), "--model", str(DEFAULT_MODEL_GGUF), "--vae", str(DEFAULT_VAE_GGUF), "--spec", str(spec_p), "--max-seq", "16384"],
        capture_output=True, text=True, check=False,
    )
    if res.returncode != 0 or not out_rep.is_file():
        raise RuntimeError(f"[{cid}] failed ({res.returncode}):\n{res.stderr[-2500:]}")
    yue_rep = json.loads(out_rep.read_text(encoding="utf-8"))
    elapsed = round(time.perf_counter() - t0, 1)
    total_new_frames = int(yue_rep["total_new_frames"])
    print(f"  Done in {elapsed}s | total={total_new_frames*0.04:.2f}s (+{int(yue_rep['chosen_frames'])*0.04:.2f}s) | reason={yue_rep.get('stop_reason', 'ok')}", flush=True)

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

    # Seam jump check around start_sec
    si = int(round(start_sec * sr))
    pre = arr[max(0, si - 4800) : si]
    post = arr[si : min(len(arr), si + 4800)]
    jump = float(np.max(np.abs(arr[si] - arr[si - 1]))) if 0 < si < len(arr) else 0.0
    local_rms = float(np.sqrt(np.mean(np.concatenate([pre, post], axis=0) ** 2) + 1e-12))
    seam_delta_ratio = round(jump / max(local_rms, 1e-6), 3)

    peak_raw = float(np.max(np.abs(arr)))
    arr_n = arr * (0.89 / max(peak_raw, 1e-9)) if peak_raw > 0.95 else arr
    ai = scan_audio_integrity(arr_n, sr)

    y22 = librosa.resample(new_seg.mean(axis=1), orig_sr=sr, target_sr=22050)
    tempo, _ = librosa.beat.beat_track(y=y22, sr=22050, start_bpm=129.0)
    bpm = round(float(np.atleast_1d(tempo)[0]), 2)
    cent = round(float(np.mean(librosa.feature.spectral_centroid(y=y22, sr=22050))), 1)

    # 15s RMS arc across new segment
    arc = {}
    t_cur = 0.0
    while t_cur < new_dur - 1.0:
        t_end = min(new_dur, t_cur + 15.0)
        seg = new_seg[int(t_cur * sr) : int(t_end * sr)]
        arc[f"{int(start_sec+t_cur):03d}_{int(start_sec+t_end):03d}s"] = round(
            20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2
        )
        t_cur += 15.0

    # CPU Demucs audit of NEW region only (auto-cleaned immediately!)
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
                if vdb > -26.0:
                    vocal_active_secs.append(round(start_sec + sec, 1))
    shutil.rmtree(sep_dir, ignore_errors=True)
    tmp_new.unlink(missing_ok=True)
    voc_pct = round(100.0 * len(vocal_active_secs) / max(int(new_dur), 1), 1)

    # Export full audition MP3 covering seam-8s through end!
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

    # Save chained noise_runs for downstream hops!
    chained_noise = list(noise_runs)
    # Trim any trailing run past start_frame
    trimmed = []
    for s_val, a_f, b_f in chained_noise:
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
        "seamDeltaRatio": seam_delta_ratio,
        "protectionPassed": bool(prot.protected_pcm_exact),
        "audioIntegrity": ai["verdict"],
        "rmsArcDb": arc,
        "newDemucsStemsDb": stems,
        "vocalActivePct": voc_pct,
        "vocalActiveTimesSec": vocal_active_secs,
        "elapsedSec": elapsed,
        "stopReason": str(yue_rep.get("stop_reason", "ok")),
        "noiseRuns": trimmed,
    }


def main() -> None:
    for nm, s in [("C_H1_1", STYLE_C_H1_1), ("C_H1_2", STYLE_C_H1_2)]:
        ph = validate_yue2_style_prompt(s)
        print(f"Prompt hygiene {nm}: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    base_noise_runs = [[int(PARENT_REQ["seed"]), 0, TOTAL_PARENT_FRAMES]]
    reps = []
    for cid, style, lyrics, ar_ctx, cfg, seed in [
        ("th01C_h1_1_tribal_reed_evolution_ctx240_s15301", STYLE_C_H1_1, LYRICS_C_H1_1, 240, 2.15, 15301),
        ("th01C_h1_2_balkan_brass_drive_ctx200_s15302", STYLE_C_H1_2, LYRICS_C_H1_2, 200, 2.20, 15302),
    ]:
        r = run_club_hop(
            cid, style, lyrics, ar_ctx, cfg, seed,
            parent_wav=PARENT_WAV,
            parent_tok=PARENT_TOK,
            parent_lat=PARENT_LAT,
            orig_style=PARENT_REQ["style"],
            orig_lyrics=PARENT_REQ["lyrics"],
            noise_runs=base_noise_runs,
            start_frame=START_FRAME,
            stop_frame=STOP_FRAME,
            target_length=1600,  # +64.0s -> ~2:02.04!
            earliest=1480,
            longest=1700,
            allow_end=False,
            out_dir=H1_DIR,
            aud_dir=AUD_DIR,
        )
        reps.append(r)
        print(
            f"  RESULT [{cid}]: dur={r['durationSec']}s (+{r['newSec']}s) | BPM={r['bpm']} | "
            f"seam={r['seamDeltaRatio']} | prot={r['protectionPassed']} | AI={r['audioIntegrity']} | "
            f"vocAct={r['vocalActivePct']}% | stems={r['newDemucsStemsDb']} | arc={r['rmsArcDb']}",
            flush=True,
        )

    out_json = DATA_DIR / "trackC_hop1_candidates.json"
    out_json.write_text(json.dumps(reps, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()

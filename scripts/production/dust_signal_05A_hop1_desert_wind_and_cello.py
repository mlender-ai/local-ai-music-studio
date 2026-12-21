#!/usr/bin/env python3
"""DUST SIGNAL OST 05A ('Ashen Outpost' — Dark Gothic Acoustic Frontier, 6-Minute Suite) — Stage 2 / Hop 1.

Anchored on USER-SELECTED Stage 1 Candidate A:
  `ost05_s1_E4_tristram_soul_12string_Am_cfg150_s11004` (`76.0 BPM`, actual key `D# minor` with chromatic/dissonant
  open-string voicings, `guitar=-20.57 dB`, `drums=-67.49 dB`, `vocals=-75.94 dB` — 100% pure solo dark 12-string/steel
  acoustic fingerpicking!).

Exact 6-bar context slice: `37.12..56.04s` (`18.92s`, `473` frames = exact 24 beats at 76.0 BPM).

Musical Role of Track 05A Hop 1 (`dur=108.0s` -> `+89.08s` new music, cumulative `~2:22` of a `~6:00` suite):
  - Act II — Ashen Wind & Brooding Bowed Lament:
    1. Locks seamlessly onto E4's dark D# minor shimmering 12-string steel acoustic guitar fingerpicking motif.
    2. Gradually layers cavernous dark desert wind sub-drone, distant rusted metallic frontier chimes, and warm
       brooding low bowed solo cello undertones beneath the acoustic guitar arpeggios.
    3. Expands the guitar voicing with a second delicate melancholic acoustic guitar counter-melody and eerie
       open-string harmonic swells while preserving Tristram's spacious drumless gothic stillness (100% pure instrumental).
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.continuity.continuation import trim_semantic_tokens_for_range
from engine.production_intelligence import (
    run_yue2_native_generation,
    scan_audio_integrity,
    validate_yue2_style_prompt,
)

S1_DIR = REPO_ROOT / "outputs/exports/DUST_SIGNAL_05_Theme05/Stage1_Candidates/raw_takes"
OUT_ROOT = REPO_ROOT / "outputs/exports/DUST_SIGNAL_05_Theme05/Track05A_AshenOutpost_6Min"
H1_DIR = OUT_ROOT / "02_hop1_desert_wind_and_cello"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_05A_h1"
)
DATA_DIR = REPO_ROOT / "docs/production-tests/dust_signal_05_data"
for d in (H1_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

E4_TOKENS = S1_DIR / "ost05_s1_E4_tristram_soul_12string_Am_cfg150_s11004_tokens.csv"
CTX_START = 37.12  # frame 928 (beat @ 37.129s)
CTX_END = 56.04    # frame 1401 (beat @ 56.030s -> 473 frames = 18.92s = exact 6 bars at 76 BPM!)

# 100% positive-only prompts (zero negative words, zero drum/rock/vocal triggers)
STYLE_H1_1 = (
    "Pure instrumental dark gothic acoustic frontier game soundtrack, 76 bpm, D# minor, "
    "continuing the shimmering dark twelve-string steel acoustic guitar fingerpicked arpeggio motif "
    "and gradually deepening the desolate abandoned outpost atmosphere with a cavernous low desert wind ambient sub-drone, "
    "distant rusted metallic chime resonance, brooding low bowed solo cello sustained counter-notes, "
    "and a second intimate melancholic steel-string acoustic guitar weaving slow tragic harmonic variations and fret-slide chimes, "
    "spacious breathing cathedral reverb, haunting chromatic minor tension, strictly instrumental"
)

STYLE_H1_2 = (
    "Pure instrumental desolate dark gothic acoustic dark-ambient soundtrack, 76 bpm, D# minor, "
    "evolving smoothly from the lone raw steel-string acoustic guitar fingerpicking into a haunting layered acoustic tapestry "
    "with shimmering twelve-string open-string dissonant chords, mournful expressive low bowed cello swells, "
    "ghostly soft weeping acoustic harmonic overtones, deep shadowed desert void drone, and subtle wooden acoustic body resonance, "
    "unhurried meditative sorrow and eerie frontier suspense, pure acoustic chamber atmosphere, strictly instrumental"
)

LYRICS_STRICT_INST = "[instrumental]\n\n[instrumental]\n\n[instrumental]\n"


def estimate_key(y22: np.ndarray, sr22: int) -> str:
    chroma = librosa.feature.chroma_cqt(y=y22, sr=sr22).mean(axis=1)
    names = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
    maj_p = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
    min_p = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
    best_name, best_corr = "unknown", -2.0
    for i, n in enumerate(names):
        for mode, prof in (("major", maj_p), ("minor", min_p)):
            c = float(np.corrcoef(chroma, np.roll(prof, i))[0, 1])
            if c > best_corr:
                best_corr = c
                best_name = f"{n} {mode} ({c:.3f})"
    return best_name


def audit_hop(wav_path: Path, rid: str, pref_dur: float, out_dir: Path, aud_dir: Path) -> dict:
    arr, sr = sf.read(str(wav_path), dtype="float64", always_2d=True)
    dur = len(arr) / float(sr)
    peak_raw = float(np.max(np.abs(arr)))
    arr_n = arr * (0.89 / max(peak_raw, 1e-9)) if peak_raw > 0.95 else arr
    ai = scan_audio_integrity(arr_n, sr)

    y22 = librosa.resample(arr_n[int((pref_dur + 2) * sr) : int((dur - 2) * sr)].mean(axis=1), orig_sr=sr, target_sr=22050)
    tempo, _ = librosa.beat.beat_track(y=y22, sr=22050)
    bpm = round(float(np.atleast_1d(tempo)[0]), 2)
    key_est = estimate_key(y22, 22050)

    arc = {}
    span = max(10.0, (dur - pref_dur - 0.5) / 3.0)
    for k in range(3):
        a = pref_dur + k * span
        b = min(dur - 0.5, pref_dur + (k + 1) * span)
        seg = arr_n[int(a * sr) : min(len(arr_n), int(b * sr))]
        arc[f"seg{k+1}_{int(a)}_{int(b)}s"] = round(
            20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2
        )

    sep_dir = out_dir / "demucs_audit" / rid
    sroot = sep_dir / "htdemucs_6s" / wav_path.stem
    if not (sroot / "vocals.wav").is_file():
        subprocess.run(
            [sys.executable, "-m", "demucs", "-n", "htdemucs_6s", "-d", "cpu", "-o", str(sep_dir), str(wav_path)],
            check=True,
        )
    stems = {}
    vocal_first_sec = None
    for st in ("drums", "bass", "guitar", "piano", "other", "vocals"):
        sa, ssr = sf.read(str(sroot / f"{st}.wav"), dtype="float64", always_2d=True)
        seg = sa[int((pref_dur + 1) * ssr) : int((dur - 1) * ssr)]
        stems[st] = round(20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2)
        if st == "vocals":
            vm = sa.mean(axis=1)
            for sec in range(int(pref_dur), int(dur)):
                vseg = vm[sec * ssr : (sec + 1) * ssr]
                vdb = 20.0 * np.log10(float(np.sqrt(np.mean(vseg ** 2) + 1e-12)))
                if vdb > -34.0:
                    vocal_first_sec = sec
                    break

    tmp = out_dir / f"_tmp_{rid}.wav"
    sf.write(str(tmp), arr_n.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    c1 = aud_dir / f"{rid}_p1_14_62s.mp3"
    c2 = aud_dir / f"{rid}_p2_56_end.mp3"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "14.0", "-t", "48.0", "-i", str(tmp), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(c1)], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "56.0", "-i", str(tmp), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(c2)], check=True)
    tmp.unlink(missing_ok=True)

    return {
        "runId": rid,
        "wavPath": str(wav_path),
        "durationSec": round(dur, 3),
        "newMusicSec": round(dur - pref_dur, 3),
        "bpm": bpm,
        "keyEstimate": key_est,
        "audioIntegrity": ai["verdict"],
        "rmsArcDb": arc,
        "demucsStemsDb": stems,
        "vocalFirstOverMinus34dBSec": vocal_first_sec,
        "zeroVocalClean": bool(stems["vocals"] < -42.0 and vocal_first_sec is None),
        "lowDrumProfile": bool(stems["drums"] < -34.0),
        "auditionClips": [str(c1), str(c2)],
    }


def main() -> None:
    for nm, s in [("H1_1", STYLE_H1_1), ("H1_2", STYLE_H1_2)]:
        ph = validate_yue2_style_prompt(s)
        print(f"Prompt hygiene {nm}: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    e4_tok = E4_TOKENS.read_text(encoding="utf-8").strip()
    ctx_tok_csv, act_s, act_e, n_toks = trim_semantic_tokens_for_range(
        e4_tok, source_start_sec=CTX_START, source_end_sec=CTX_END
    )
    pref_dur = round(act_e - act_s, 3)
    print(f"Track 05A Stage1 E4 context: [{act_s}..{act_e}s] -> {n_toks} frames ({pref_dur}s)", flush=True)

    results = []
    for rid, style, cfg, seed in [
        ("ost05A_h1_1_ashen_wind_cello_lament_cfg148_s11101", STYLE_H1_1, 1.48, 11101),
        ("ost05A_h1_2_layered_12string_void_cfg152_s11102", STYLE_H1_2, 1.52, 11102),
    ]:
        print(f"\n=== Generating Track 05A Hop 1 [{rid}] (dur=108s, cfg={cfg}, seed={seed}) ===", flush=True)
        art = run_yue2_native_generation(
            out_dir=H1_DIR,
            run_id=rid,
            style=style,
            lyrics=LYRICS_STRICT_INST,
            abc="",
            cot="full",
            duration_sec=108.0,
            lm_seed=seed,
            seed=seed + 1000,
            steps=32,
            cfg_scale=cfg,
            source_tokens_csv=ctx_tok_csv,
            source_start_sec=0.0,
            source_end_sec=pref_dur,
            parent_run_id="ost05_s1_E4_tristram_soul_12string_Am_cfg150_s11004",
            parent_wav_for_exact_prefix=None,
            timeout_sec=1500,
        )
        rep = audit_hop(Path(art.wav_path), rid, pref_dur, H1_DIR, AUD_DIR)
        rep["stopReason"] = str(art.stop_reason)
        rep["cfgScale"] = cfg
        rep["seed"] = seed
        rep["contextStartSec"] = act_s
        rep["contextEndSec"] = act_e
        results.append(rep)
        print(
            f"  RESULT [{rid}]: dur={rep['durationSec']}s (+{rep['newMusicSec']}s) | BPM={rep['bpm']} | key={rep['keyEstimate']} | "
            f"AI={rep['audioIntegrity']} | arc={rep['rmsArcDb']} | stems={rep['demucsStemsDb']} | "
            f"voc1st={rep['vocalFirstOverMinus34dBSec']} | zeroVoc={rep['zeroVocalClean']} | lowDrum={rep['lowDrumProfile']}",
            flush=True,
        )

    out_json = DATA_DIR / "track05A_hop1_candidates.json"
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()

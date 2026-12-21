#!/usr/bin/env python3
"""DUST SIGNAL OST 04A (Track A — 'Iron Canyon Outlaw', Dark Southern Blues-Rock — Zero Brass) — Stage 2 / Hop 1.

Anchored on USER-APPROVED Stage 1 Candidate A:
  `ost04_s1_D2_iron_canyon_outlaw_Em_cfg150_s9702` (`83.35 BPM`, actual tonal center `D# minor`,
  `vocals=-63.68 dB`, `other=-59.09 dB` — 100% zero brass, 100% pure gritty Southern blues-rock!).
  Exact 6-bar context slice: `40.92..58.08s` (`17.16s`, `429` frames) covering the menacing raw tube-overdriven
  Southern blues-rock riff slamming into the heavy stomping live acoustic rock drums & deep bass at 0:45!

STRICT IDENTITY RULES FOR OST 04A:
  - 100% ZERO BRASS / ZERO HORNS / ZERO TRUMPETS / ZERO BRIGHT FANFARES (positive-only guitar-band prompts!).
  - Pure dark, gritty, brooding, raw red-desert Southern blues-rock band: dual tube-overdriven electric guitars,
    weeping bottleneck steel slide leads, growling distorted electric bass, heavy dry live acoustic rock drums,
    and subtle dark desert analog sub-drone / brooding low cello shadow.

Musical Role of Track 04A Hop 1 (`dur=96.0s` -> `+78.84s` new music, cumulative `~2:15` of a `5:15-5:35` suite):
  - Act II — Iron Canyon Heavy Outlaw Groove & Raw Blues-Rock Lead:
    1. Locks straight onto D2's heavy stomping live rock drums & snarling tube-overdriven Southern blues-rock riff.
    2. Expands into a thick, gritty dual-guitar outlaw desert convoy jam with prowling overdriven electric bass,
       heavy dry snare backbeats, tom fills, and swaggering riff turnarounds.
    3. Unleashes an expressive, raw, dark blues-rock & weeping bottleneck slide lead electric guitar solo over
       the brooding heavy band pocket.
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

S1_DIR = REPO_ROOT / "outputs/exports/DUST_SIGNAL_04_DarkSouthernBluesRock/Stage1_Candidates/raw_takes"
OUT_ROOT = REPO_ROOT / "outputs/exports/DUST_SIGNAL_04_DarkSouthernBluesRock/Track04A_Full_OST"
H1_DIR = OUT_ROOT / "02_hop1_heavy_outlaw_groove"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_04A_h1"
)
DATA_DIR = REPO_ROOT / "docs/production-tests/dust_signal_04_data"
for d in (H1_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

D2_TOKENS = S1_DIR / "ost04_s1_D2_iron_canyon_outlaw_Em_cfg150_s9702_tokens.csv"
CTX_START = 40.92  # beat[57] = 40.928s (frame 1023)
CTX_END = 58.08    # beat[81] = 58.080s (frame 1452 -> 429 frames = 17.16s = exact 6 bars!)

STYLE_H1_1 = (
    "Pure instrumental dark gritty space-western southern blues-rock band game soundtrack, 84 bpm, D# minor, "
    "driving forward from the snarling tube-overdriven outlaw guitar riff and heavy stomping live drums into a brooding red-desert convoy rock groove, "
    "featuring thick dual crunchy Marshall-amp rhythm electric guitars, growling overdriven electric bass, "
    "heavy dry live acoustic rock drums with fat snare backbeats, dark ride cymbal swing, and punchy floor-tom fills, "
    "spotlighting a raw soulful weeping bottleneck steel slide and bent blues-rock lead electric guitar solo over the dark minor progression, "
    "shadowed by a deep cavernous desert analog sub-drone, raw dusty studio rock band chemistry, strictly instrumental"
)

STYLE_H1_2 = (
    "Pure instrumental moody brooding desert outlaw southern blues-rock instrumental game OST, 84 bpm, D# minor, "
    "expanding the heavy stomping guitar-and-drum groove into a filthy swaggering badlands rock jam "
    "led by dirty fuzz-overdriven southern blues-rock twin guitars, prowling resonant electric bass, and massive live acoustic rock drums, "
    "evolving through dark minor blues riff variations, gritty palm-muted chugs, and blistering expressive bent blues-rock electric guitar and slide guitar solos, "
    "anchored by a dark ominous desert cello undertone and warm vintage analog tube saturation, pure instrumental rock band"
)

LYRICS_STRICT_INST = "[instrumental]\n\n[instrumental]\n\n[instrumental]\n"


def audit_hop(wav_path: Path, rid: str, pref_dur: float) -> dict:
    arr, sr = sf.read(str(wav_path), dtype="float64", always_2d=True)
    dur = len(arr) / float(sr)
    peak_raw = float(np.max(np.abs(arr)))
    arr_n = arr * (0.89 / max(peak_raw, 1e-9)) if peak_raw > 0.95 else arr
    ai = scan_audio_integrity(arr_n, sr)

    y22 = librosa.resample(arr_n[int((pref_dur + 2) * sr) : int((dur - 2) * sr)].mean(axis=1), orig_sr=sr, target_sr=22050)
    tempo, _ = librosa.beat.beat_track(y=y22, sr=22050)
    bpm = round(float(np.atleast_1d(tempo)[0]), 2)

    arc = {}
    for k, (a, b) in enumerate([
        (pref_dur, pref_dur + 26),
        (pref_dur + 26, pref_dur + 52),
        (pref_dur + 52, dur - 0.5),
    ]):
        seg = arr_n[int(a * sr) : min(len(arr_n), int(b * sr))]
        arc[f"seg{k+1}_{int(a)}_{int(min(b, dur))}s"] = round(
            20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2
        )

    sep_dir = H1_DIR / "demucs_audit" / rid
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

    tmp = H1_DIR / f"_tmp_{rid}.wav"
    sf.write(str(tmp), arr_n.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    c1 = AUD_DIR / f"{rid}_p1_12_58s.mp3"
    c2 = AUD_DIR / f"{rid}_p2_50_end.mp3"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "12.0", "-t", "46.0", "-i", str(tmp), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(c1)], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "50.0", "-i", str(tmp), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(c2)], check=True)
    tmp.unlink(missing_ok=True)

    return {
        "runId": rid,
        "wavPath": str(wav_path),
        "durationSec": round(dur, 3),
        "newMusicSec": round(dur - pref_dur, 3),
        "bpm": bpm,
        "audioIntegrity": ai["verdict"],
        "rmsArcDb": arc,
        "demucsStemsDb": stems,
        "vocalFirstOverMinus34dBSec": vocal_first_sec,
        "zeroVocalClean": bool(stems["vocals"] < -45.0 and vocal_first_sec is None),
        "auditionClips": [str(c1), str(c2)],
    }


def main() -> None:
    for nm, s in [("H1_1", STYLE_H1_1), ("H1_2", STYLE_H1_2)]:
        ph = validate_yue2_style_prompt(s)
        print(f"Prompt hygiene {nm}: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    d2_tok = D2_TOKENS.read_text(encoding="utf-8").strip()
    ctx_tok_csv, act_s, act_e, n_toks = trim_semantic_tokens_for_range(
        d2_tok, source_start_sec=CTX_START, source_end_sec=CTX_END
    )
    pref_dur = round(act_e - act_s, 3)
    print(f"Track 04A Stage1 D2 context: [{act_s}..{act_e}s] -> {n_toks} frames ({pref_dur}s)", flush=True)

    results = []
    for rid, style, cfg, seed in [
        ("ost04A_h1_1_iron_canyon_blues_groove_cfg148_s9801", STYLE_H1_1, 1.48, 9801),
        ("ost04A_h1_2_badlands_twin_guitar_jam_cfg152_s9802", STYLE_H1_2, 1.52, 9802),
    ]:
        print(f"\n=== Generating Track 04A Hop 1 [{rid}] (dur=96s, cfg={cfg}, seed={seed}) ===", flush=True)
        art = run_yue2_native_generation(
            out_dir=H1_DIR,
            run_id=rid,
            style=style,
            lyrics=LYRICS_STRICT_INST,
            abc="",
            cot="full",
            duration_sec=96.0,
            lm_seed=seed,
            seed=seed + 1000,
            steps=32,
            cfg_scale=cfg,
            source_tokens_csv=ctx_tok_csv,
            source_start_sec=0.0,
            source_end_sec=pref_dur,
            parent_run_id="ost04_s1_D2_iron_canyon_outlaw_Em_cfg150_s9702",
            parent_wav_for_exact_prefix=None,
            timeout_sec=1200,
        )
        rep = audit_hop(Path(art.wav_path), rid, pref_dur)
        rep["stopReason"] = str(art.stop_reason)
        rep["cfgScale"] = cfg
        rep["seed"] = seed
        rep["contextStartSec"] = act_s
        rep["contextEndSec"] = act_e
        results.append(rep)
        print(
            f"  RESULT [{rid}]: dur={rep['durationSec']}s (+{rep['newMusicSec']}s) | BPM={rep['bpm']} | "
            f"AI={rep['audioIntegrity']} | arc={rep['rmsArcDb']} | stems={rep['demucsStemsDb']} | "
            f"voc1st={rep['vocalFirstOverMinus34dBSec']} | zeroVoc={rep['zeroVocalClean']}",
            flush=True,
        )

    out_json = DATA_DIR / "track04A_hop1_candidates.json"
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""〈消えゆく夢を抱いて〉 v3 Stage 3A & 3B:
  - Stage 3A: LONG (~50s) EXPLOSIVE WEEPING PSYCHEDELIC FUZZ GUITAR SOLO (ZERO vocals!)
              Anchored directly on `s9201`'s final Chorus 2 peak (`[141.20s..161.20s]` = full-song
              `225.20s..245.20s` right at the `-46.0 dB` vocal exit beat after "消えてゆけますように"!),
              erupting directly into a 50-second David Gilmour / So!YoON! Big Muff fuzz solo
              over pounding 74 BPM live rock drums & shoegaze wall of sound!
  - Stage 3B: VOCAL-FREE, GUITAR-FREE WARM "몽글몽글" CLOUDY ANALOG PAD BOOKEND OUTRO (`수미상관`, ~32s)
              Echoes `C3`'s EXACT measured `0:00-0:16` Intro progression (`Em9 -> Em(maj7) -> Em7/D -> Cmaj7 -> Em9`)
              at 74 BPM using warm hazy vintage Mellotron tape synth pad + pillowy warm Rhodes electric piano
              + soft ambient organ wash (EXACTLY like Hwal Hwal's warm hazy cloud atmosphere — ZERO celesta,
              ZERO guitar, ZERO vocals, ZERO drums!) fading naturally to silence!

Runs 2 seeds for Stage 3A (`s9301`, `s9302`) and 2 seeds for Stage 3B (`s9401`, `s9402`),
audits isolated stems (`htdemucs_6s -d cpu`), and slices MP3s for mandatory direct ear audit!
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.continuity.continuation import trim_semantic_tokens_for_range
from engine.production_intelligence import (
    run_yue2_native_generation,
    validate_yue2_style_prompt,
)

V3_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v3"
S2_DIR = V3_DIR / "02_stage2_ch1_to_bridge"
OUT_SOLO = V3_DIR / "03_stage3a_explosive_guitar_solo"
OUT_OUTRO = V3_DIR / "04_stage3b_hazy_bookend_outro"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/kieru_yume_v3_s3")
OUT_SOLO.mkdir(parents=True, exist_ok=True)
OUT_OUTRO.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

S2_RAW_TOKENS = S2_DIR / "kieru_v3_s2_A_cfg120_s9201_tokens.csv"
# s9201 raw starts at full-song 84.00s -> full-song 245.20s = raw 161.20s!
SOLO_CTX_START_RAW = 141.20
SOLO_CTX_END_RAW = 161.20
SOLO_PREFIX_DUR = SOLO_CTX_END_RAW - SOLO_CTX_START_RAW  # 20.00s

# 100% POSITIVE-ONLY prompts!
STYLE_SOLO = (
    "pure instrumental explosive psychedelic rock electric guitar solo climax, "
    "Hwang Soyoon So!YoON! Hwal Hwal, Pink Floyd David Gilmour, Jimi Hendrix and Kinoko Teikoku inspired, "
    "slow heavy 74 bpm half-time live acoustic rock drums with thunderous wash cymbals and deep fuzzy bass, "
    "massive crushing wall of thick warm Big Muff shoegaze fuzz distortion rhythm guitars, "
    "fronted by a long continuous weeping screaming expressive distorted lead electric guitar solo "
    "with dramatic crying sustained high pitch bends, rich emotional vibrato, soaring upper-octave feedback climax, "
    "and surging raw psychedelic intensity building powerfully across the entire solo, "
    "pure instrumental live analog studio rock band"
)

# 100% POSITIVE-ONLY warm hazy "몽글몽글" analog pad/Rhodes bookend outro (ZERO guitar, ZERO vocal, ZERO celesta!)
STYLE_HAZY_BOOKEND_OUTRO = (
    "pure instrumental dreamy warm cloudy atmospheric ambient outro, "
    "Hwang Soyoon Hwal Hwal intro and outro pad aesthetic, Pink Floyd and Brian Eno inspired, "
    "slow floating 74 bpm E minor nine to C major seven bittersweet nostalgic harmony, "
    "warm misty hazy vintage Mellotron analog tape synth pad clouds, soft pillowy warm Fender Rhodes electric piano chords, "
    "gentle warm analog organ wash, deep lush cathedral reverb mist, "
    "soft hazy comforting dreamy cloud-like texture floating peacefully and slowly fading out into warm silence, "
    "pure solo ambient keyboard and analog synthesizer pad session"
)

LYRICS_INST_SOLO = """[chorus]
悲しくも儚い このせいの果てで
めらめらと、灰になるまで
どうか眩しく 消えてゆけますように

[instrumental]
"""

LYRICS_INST_OUTRO = """[outro]
"""

# Stage 3A Solo ABC (74 BPM, K:Em):
# Prefix: 6 bars (~19.5s matching 20.0s Chorus 2 tail)
# New Audio: 16 bars (~51.9s) continuous rising weeping -> screaming psychedelic electric guitar solo!
ABC_SOLO = """X:1
T:Kieru Yume v3 Explosive Psychedelic Guitar Solo
M:4/4
L:1/8
Q:1/4=74
K:Em
V:1 name="Voc"
% prefix_ch2_tail_6bars
"Em"g4 a2 b2 | "Cmaj7"g4 e2 d2 | "Am7"c4 B2 A2 | "Cm"_e4 "B7"B4 |
"Em"e4 g2 f2 | "Cmaj7"e6 z2 |
% solo_wave1_weeping_build_8bars
"Em"z8 | "Cmaj7"z8 | "G"z8 | "D"z8 |
"Em"z8 | "Cmaj7"z8 | "Am7"z8 | "Cm"z8 |
% solo_wave2_roaring_climax_8bars
"Em"z8 | "Cmaj7"z8 | "G"z8 | "D"z8 |
"Em"z8 | "Cmaj7"z8 | "Cm"z8 | "Em"z8 |
V:2 name="Ins"
% prefix_6bars
"Em"E4 B4 | "Cmaj7"C4 G4 | "Am7"A,4 E4 | "Cm"C4 "B7"B,4 |
"Em"E4 B4 | "Cmaj7"C4 G4 |
% solo_wave1_weeping_sustained_bends_8bars
"Em"e6 g2 | "Cmaj7"b4 a2 g2 | "G"d6 e2 | "D"f4 e2 d2 |
"Em"g6 a2 | "Cmaj7"b4 g2 e2 | "Am7"c'6 b2 | "Cm"_e'4 d'2 b2 |
% solo_wave2_screaming_high_climax_8bars
"Em"e'6 d'2 | "Cmaj7"e'4 g'2 e'2 | "G"d'6 b2 | "D"a4 b2 d'2 |
"Em"e'6 g'2 | "Cmaj7"g'4 e'2 d'2 | "Cm"_e'6 d'2 | "Em"e'8 |
"""

# Stage 3B Bookend Outro ABC (74 BPM, K:Em):
# Mirrors `C3`'s EXACT measured `0:00-0:16` Intro progression:
# `Em9 -> Em(maj7) -> Em7/D -> Cmaj7 -> Cmaj9 -> Em9` (10 slow floating bars ~ 32.4s)
ABC_HAZY_BOOKEND_OUTRO = """X:1
T:Kieru Yume v3 Warm Hazy Cloudy Bookend Outro (Em9 -> Cmaj7 Intro Echo)
M:4/4
L:1/8
Q:1/4=74
K:Em
V:1 name="Pad"
"Em9"E2 B2 f2 g2 | "Em(maj7)"^d4 B4 | "Em7/D"d2 B2 G2 F2 | "Cmaj7"E4 G4 |
"Cmaj9"C2 G2 d2 e2 | "Em9"B4 F4 | "Em(maj7)"^d2 B2 G2 F2 | "Cmaj7"E4 G4 |
"Cm6"_E4 G4 | "Em9"E8 |
V:2 name="Keys"
"Em9"E8 | "Em(maj7)"E8 | "Em7/D"D8 | "Cmaj7"C8 |
"Cmaj9"C8 | "Em9"E8 | "Em(maj7)"E8 | "Cmaj7"C8 |
"Cm6"C8 | "Em9"E8 |
"""


def audit_stems(wav_path: Path, out_dir: Path, tag: str, t0: float, t1: float | None = None) -> dict:
    sep_dir = out_dir / "demucs_audit" / tag
    sroot = sep_dir / "htdemucs_6s" / wav_path.stem
    if not (sroot / "vocals.wav").is_file():
        subprocess.run(
            [sys.executable, "-m", "demucs", "-n", "htdemucs_6s", "-d", "cpu",
             "-o", str(sep_dir), str(wav_path)],
            check=True,
        )
    out = {}
    for st in ("drums", "bass", "guitar", "piano", "other", "vocals"):
        arr, sr = sf.read(str(sroot / f"{st}.wav"), dtype="float64", always_2d=True)
        a = int(t0 * sr)
        b = len(arr) if t1 is None else min(len(arr), int(t1 * sr))
        seg = arr[a:b]
        out[st] = round(20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2)
    return out


def make_mp3(wav_path: Path, mp3_path: Path, ss: float = 0.0, dur: float | None = None) -> str:
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{ss:.2f}"]
    if dur is not None:
        cmd += ["-t", f"{dur:.2f}"]
    cmd += ["-i", str(wav_path), "-ar", "22050", "-ac", "2", "-b:a", "64k", str(mp3_path)]
    subprocess.run(cmd, check=True)
    return str(mp3_path)


def main() -> None:
    for nm, st in [("SOLO", STYLE_SOLO), ("OUTRO", STYLE_HAZY_BOOKEND_OUTRO)]:
        ph = validate_yue2_style_prompt(st)
        assert ph["safeForYue2"], f"Prompt {nm} blocked: {ph}"

    s2_tok = S2_RAW_TOKENS.read_text(encoding="utf-8").strip()
    ctx_tok_csv, act_s, act_e, n_toks = trim_semantic_tokens_for_range(
        s2_tok, source_start_sec=SOLO_CTX_START_RAW, source_end_sec=SOLO_CTX_END_RAW
    )
    pref_dur = round(act_e - act_s, 3)
    print(f"[Solo Context Slice] raw [{act_s}s..{act_e}s] = {n_toks} frames ({pref_dur}s)", flush=True)

    solo_rows = []
    for rid, cfg, sd in [
        ("kieru_v3_s3a_solo_A_cfg15_s9301", 1.50, 9301),
        ("kieru_v3_s3a_solo_B_cfg17_s9302", 1.70, 9302),
    ]:
        print(f"\n>>> Generating Stage 3A Explosive Solo {rid} (cfg={cfg}, seed={sd}, dur=70s -> 50s solo)...", flush=True)
        art = run_yue2_native_generation(
            run_id=rid,
            out_dir=OUT_SOLO,
            style=STYLE_SOLO,
            lyrics=LYRICS_INST_SOLO,
            abc=ABC_SOLO,
            cot="off",
            duration_sec=70.0,
            lm_seed=sd,
            seed=sd + 1000,
            steps=32,
            cfg_scale=cfg,
            source_tokens_csv=ctx_tok_csv,
            source_start_sec=0.0,
            source_end_sec=pref_dur,
            parent_run_id="kieru_v3_s2_A_ch2_exit_slice",
            parent_wav_for_exact_prefix=None,
            timeout_sec=1200,
        )
        wav = Path(art.wav_path)
        stems = audit_stems(wav, OUT_SOLO, rid, t0=pref_dur + 1.0, t1=art.duration_sec - 0.5)
        mp3_1 = make_mp3(wav, AUD_DIR / f"{rid}_p1_15_50s.mp3", ss=15.0, dur=35.0)
        mp3_2 = make_mp3(wav, AUD_DIR / f"{rid}_p2_45_end.mp3", ss=45.0, dur=30.0)
        print(f"  SOLO {rid}: dur={art.duration_sec}s stop={art.stop_reason} stems(solo)={stems}", flush=True)
        solo_rows.append({
            "runId": rid, "wavPath": str(wav), "durationSec": art.duration_sec,
            "stopReason": art.stop_reason, "elapsedSec": art.elapsed_sec,
            "soloStemsDb": stems, "slices": [mp3_1, mp3_2],
        })

    outro_rows = []
    for rid, cfg, sd in [
        ("kieru_v3_s3b_hazy_outro_A_s9401", 1.25, 9401),
        ("kieru_v3_s3b_hazy_outro_B_s9402", 1.35, 9402),
    ]:
        print(f"\n>>> Generating Stage 3B Warm Hazy Bookend Outro {rid} (cfg={cfg}, seed={sd}, dur=36s)...", flush=True)
        art = run_yue2_native_generation(
            run_id=rid,
            out_dir=OUT_OUTRO,
            style=STYLE_HAZY_BOOKEND_OUTRO,
            lyrics=LYRICS_INST_OUTRO,
            abc=ABC_HAZY_BOOKEND_OUTRO,
            cot="off",
            duration_sec=36.0,
            lm_seed=sd,
            seed=sd + 1000,
            steps=32,
            cfg_scale=cfg,
            timeout_sec=900,
        )
        wav = Path(art.wav_path)
        stems = audit_stems(wav, OUT_OUTRO, rid, t0=1.0, t1=max(2.0, art.duration_sec - 1.0))
        mp3 = make_mp3(wav, AUD_DIR / f"{rid}.mp3", ss=0.0)
        print(f"  OUTRO {rid}: dur={art.duration_sec}s stop={art.stop_reason} stems={stems}", flush=True)
        outro_rows.append({
            "runId": rid, "wavPath": str(wav), "durationSec": art.duration_sec,
            "stopReason": art.stop_reason, "elapsedSec": art.elapsed_sec,
            "outroStemsDb": stems, "slices": [mp3],
        })

    summary = {"soloPrefixDurSec": pref_dur, "stage3aSolos": solo_rows, "stage3bOutros": outro_rows}
    out_json = V3_DIR / "kieru_v3_stage3_summary.json"
    out_json.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nDONE! Saved {out_json}", flush=True)


if __name__ == "__main__":
    main()

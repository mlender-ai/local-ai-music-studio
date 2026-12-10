#!/usr/bin/env python3
"""v3 Stage 1b: Live-Band Organic Hwal-Hwal Psychedelic Upgrades (C2 & C3) + Vocal Crackle Audit of C1.

Why:
  - C1 (`s9103`, `Q:1/4=62`, `C -> D7 -> F -> Fm -> C` borrowed minor-IV ABC) nailed the EXACT
    Hwal Hwal tempo, dark psychedelic chord magic, weeping fuzz guitar interlude, AND 130s pacing
    (`Intro 0:00-0:15`, `V1 0:15-1:04`, `Pre1 1:04-1:24`, `Ch1 1:24-1:55`, `Guitar Interlude 1:55-2:10`)!
  - However, C1's Verse 1 drums had a slightly dry trip-hop/electronic feel before Chorus 1's live rock wall,
    and `この生の果てで` softened slightly on `生`.
  - Here we:
      1. Run CPU `htdemucs_6s` vocal crackle audit on C1 (`s9103`) for objective baseline.
      2. Generate C2 (`s9104`, `cfg=1.20`) and C3 (`s9105`, `cfg=1.30`) using the SAME winning 62 BPM
         `C -> D7 -> F -> Fm -> C` psychedelic minor-IV ABC + 100% live organic acoustic rock drums,
         warm hazy analog Mellotron pad clouds, deep reverb guitar arpeggio, massive warm fuzz wall Chorus,
         weeping Gilmour/So!YoON! fuzz lead guitar Interlude, and crystal-clear `このせいの果てで` reading!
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

from engine.production_intelligence import (
    run_yue2_native_generation,
    validate_yue2_style_prompt,
)

V3_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v3"
OUT_DIR = V3_DIR / "01_stage1_hwalhwal_vibe"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/kieru_yume_v3_s1")
OUT_DIR.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

# 100% live organic analog band prompt strictly locked to Hwang Soyoon 'Hwal Hwal' + Pink Floyd + Se So Neon
STYLE_LIVE_HWALHWAL = (
    "live organic analog psychedelic rock ballad, Korean-indie shoegaze dream-rock, "
    "Hwang Soyoon So!YoON!, Se So Neon, Pink Floyd, Radiohead and Kinoko Teikoku inspired, "
    "slow hypnotic 62 bpm half-time live band sway, bittersweet melancholic C major with heartbreaking borrowed Fm to C cadence, "
    "opens softly with warm misty cloudy vintage Mellotron analog synth pad haze, shimmering deep-reverb clean electric guitar arpeggio, and low warm humming analog electric bass, "
    "warm silky-clean smoky breathy expressive female Japanese indie-rock alto vocal singing with deeply emotional unhurried natural Japanese phrasing, "
    "warm live acoustic indie-rock drum kit with deep roomy wooden snare, gentle ride cymbal, and pulsing electric bass entering naturally mid-verse and swelling through pre-chorus, "
    "erupting in the chorus into a huge crushing wall of thick warm vintage Big Muff fuzz distortion electric guitars, wide live crashing wash cymbals, and raw soaring sustained emotional vocal cry, "
    "flowing into a slow weeping crying distorted fuzz lead electric guitar main riff interlude with long sustained bends and deep spring reverb, "
    "authentic warm live studio band recording with crystal-clear clean vocal clarity"
)

STYLE_LIVE_HWALHWAL_B = (
    "atmospheric live-band psychedelic shoegaze dream-rock ballad, "
    "So!YoON! Hwal Hwal, Pink Floyd, Mazzy Star and Kinoko Teikoku inspired, "
    "slow swaying 62 bpm half-time acoustic rock groove, nostalgic C major and borrowed minor-four Fm resolution, "
    "warm hazy vintage analog tape pad clouds and wet hall-reverb clean electric guitar arpeggio in intro, "
    "intimate hushed silky-clean warm smoky female Japanese alt-rock vocal whispering emotionally in verse 1 over live acoustic drums and round warm bass, "
    "massive quiet-to-loud explosion in chorus 1 with saturated fuzzy overdrive electric guitar power chords, wide live acoustic crash cymbals, and aching soaring long-held vocal cry, "
    "followed by a singing mournful weeping fuzz electric guitar lead interlude with expressive slow pitch bends, "
    "rich warm vintage analog studio rock production"
)

# Exact user Japanese lyrics (only `生`->`せい` for unambiguous vocal pronunciation, preserving exact meaning/words)
LYRICS_STAGE1_CLEAN = """[intro]

[verse]
深いモニターばかり見つめていた ひび割れているとも気づかずに
冷たい光に閉じ込められ 心まで鈍くなってゆくよ
とんぼが消えてゆく いつの間にかそんなときが来たんだ
どうして消えゆく夢ばかり 追いかけてしまうのだろう

[pre-chorus]
裂け目から漏れ出す 微かな息遣い
この夜はなぜ こんなにも深く沈むのか
壊れてしまってもいいよ、このままで

[chorus]
ああ、すべてが煙のように散るだけなのか
いちばん熱く砕けながら 燃え上がるよ
哀しくも儚い このせいの果てで
めらめらと、灰になるまで
どうか眩しく 消えてゆけますように

[instrumental]
"""

# Winning 62 BPM psychedelic borrowed-iv (`C -> D7 -> F -> Fm -> C`) ABC skeleton
ABC_PSYCHEDELIC = """X:1
T:Kieru Yume wo Daite v3
M:4/4
L:1/8
Q:1/4=62
K:C
V:1 name="Voc"
"C"z8 | "C"z8 | "D7"z8 | "F"z4 "Fm"z4 |
"C"z2 G2 A2 B2 | "C"c4 z4 | "D7"z2 A2 B2 c2 | "F"A4 "Fm"_A4 |
"C"z2 G2 E2 G2 | "C"c4 z4 | "D7"z2 A2 ^F2 A2 | "F"c4 "Fm"_A4 |
"Am"z2 c2 B2 A2 | "D7"A4 z4 | "F"z2 A2 c2 d2 | "Fm"_A4 "G7"G4 |
"C"e6 d2 | "D7"d4 c4 | "F"c6 A2 | "Fm"_A4 G4 |
"C"e6 d2 | "E7"e4 d4 | "F"c6 A2 | "Fm"_A6 G2 |
"C"z8 | "D7"z8 | "F"z8 | "Fm"z8 |
"C"z8 | "D7"z8 | "F"z8 | "Fm"z8 |
V:2 name="Ins"
"C"C4 E4 | "C"G4 B4 | "D7"D4 ^F4 | "F"F4 "Fm"_A4 |
"C"C4 G4 | "C"C4 B4 | "D7"D4 A4 | "F"F4 "Fm"_A4 |
"C"C4 G4 | "C"C4 B4 | "D7"D4 A4 | "F"F4 "Fm"_A4 |
"Am"A,4 E4 | "D7"D4 A4 | "F"F4 C4 | "Fm"F4 "G7"G4 |
"C"C4 G4 | "D7"D4 A4 | "F"F4 c4 | "Fm"F4 _A4 |
"C"C4 G4 | "E7"E4 B4 | "F"F4 c4 | "Fm"F4 _A4 |
"C"C4 G4 | "D7"D4 A4 | "F"F4 c4 | "Fm"F4 _A4 |
"C"C4 G4 | "D7"D4 A4 | "F"F4 c4 | "Fm"F4 _A4 |
"""


def make_slices(wav_path: Path, prefix: str) -> list[str]:
    dur = sf.info(str(wav_path)).duration
    out = []
    t = 0.0
    idx = 1
    while t < dur - 0.5:
        ln = min(46.0, dur - t)
        mp3 = AUD_DIR / f"{prefix}_s{idx}_{int(t):03d}_{int(t+ln):03d}s.mp3"
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.2f}", "-t", f"{ln:.2f}",
             "-i", str(wav_path), "-ar", "22050", "-ac", "2", "-b:a", "64k", str(mp3)],
            check=True,
        )
        out.append(str(mp3))
        t += 42.0
        idx += 1
    return out


def audit_vocal_cleanliness(wav_path: Path, tag: str) -> dict:
    sep_dir = OUT_DIR / "demucs_audit" / tag
    sroot = sep_dir / "htdemucs_6s" / wav_path.stem
    if not (sroot / "vocals.wav").is_file():
        subprocess.run(
            [sys.executable, "-m", "demucs", "-n", "htdemucs_6s", "-d", "cpu",
             "-o", str(sep_dir), str(wav_path)],
            check=True,
        )
    voc, sr = sf.read(str(sroot / "vocals.wav"), dtype="float64", always_2d=True)
    gtr, _ = sf.read(str(sroot / "guitar.wav"), dtype="float64", always_2d=True)
    mix, msr = sf.read(str(wav_path), dtype="float64", always_2d=True)
    vm = np.mean(voc, axis=1)
    gm = np.mean(gtr, axis=1)
    mm = np.mean(mix, axis=1)
    sos_hf = signal.butter(4, 6000, btype="highpass", fs=sr, output="sos")
    vhf = signal.sosfiltfilt(sos_hf, vm)

    def rms_db(x: np.ndarray, t0: float, t1: float, s: int) -> float:
        a, b = int(t0 * s), min(len(x), int(t1 * s))
        if b <= a + 100:
            return -99.0
        return round(20.0 * np.log10(float(np.sqrt(np.mean(x[a:b] ** 2) + 1e-12))), 2)

    s0, s1 = int(20.0 * sr), min(len(vm), int(115.0 * sr))
    ra = float(np.sqrt(np.mean(vm[s0:s1] ** 2) + 1e-12))
    rh = float(np.sqrt(np.mean(vhf[s0:s1] ** 2) + 1e-12))
    d2 = float(np.percentile(np.abs(np.diff(vm[s0:s1], n=2)), 99.9))
    return {
        "vocRmsDb": round(20.0 * np.log10(ra), 2),
        "vocHfToTotDb": round(20.0 * np.log10(rh / ra), 2),
        "vocD2CrackleP999": round(d2, 5),
        "introMixDb": rms_db(mm, 0.5, 14.0, msr),
        "verseMixDb": rms_db(mm, 18.0, 62.0, msr),
        "chorusMixDb": rms_db(mm, 84.0, 114.0, msr),
        "interludeGuitarDb": rms_db(gm, 114.0, 129.0, sr),
    }


def main() -> None:
    for nm, st in [("C2", STYLE_LIVE_HWALHWAL), ("C3", STYLE_LIVE_HWALHWAL_B)]:
        ph = validate_yue2_style_prompt(st)
        assert ph["safeForYue2"], f"Prompt {nm} blocked: {ph}"

    summary = []
    # First audit existing C1 (`s9103`) vocal cleanliness
    c1_wav = OUT_DIR / "kieru_v3_s1_C_minor4abc_cfg120_s9103.wav"
    print(">>> Auditing C1 (s9103) isolated vocal cleanliness...", flush=True)
    c1_aud = audit_vocal_cleanliness(c1_wav, "c1_s9103")
    print(f"  C1 (s9103): {c1_aud}", flush=True)
    summary.append({"runId": "kieru_v3_s1_C_minor4abc_cfg120_s9103", "wavPath": str(c1_wav), "vocalAudit": c1_aud})

    for rid, st, cfg, sd in [
        ("kieru_v3_s1_C2_liveband_cfg120_s9104", STYLE_LIVE_HWALHWAL, 1.20, 9104),
        ("kieru_v3_s1_C3_liveband_cfg130_s9105", STYLE_LIVE_HWALHWAL_B, 1.30, 9105),
    ]:
        print(f"\n>>> Generating {rid} (cot=off, cfg={cfg}, seed={sd})...", flush=True)
        art = run_yue2_native_generation(
            run_id=rid,
            out_dir=OUT_DIR,
            style=st,
            lyrics=LYRICS_STAGE1_CLEAN,
            abc=ABC_PSYCHEDELIC,
            cot="off",
            duration_sec=130.0,
            lm_seed=sd,
            seed=sd + 1000,
            steps=32,
            cfg_scale=cfg,
            timeout_sec=1200,
        )
        wav = Path(art.wav_path)
        aud = audit_vocal_cleanliness(wav, rid)
        slices = make_slices(wav, rid)
        print(f"  {rid}: dur={art.duration_sec}s elapsed={art.elapsed_sec:.1f}s audit={aud}", flush=True)
        summary.append({
            "runId": rid,
            "wavPath": str(wav),
            "tokensPath": str(art.tokens_path),
            "cfg": cfg,
            "seed": sd,
            "elapsedSec": art.elapsed_sec,
            "stopReason": art.stop_reason,
            "vocalAudit": aud,
            "slices": slices,
        })

    out_json = OUT_DIR / "kieru_v3_stage1b_liveband_summary.json"
    out_json.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nDONE! Saved {out_json}", flush=True)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""〈消えゆく夢を抱いて〉 v3 — TRUE Hwang Soyoon 'Hwal Hwal (활활)' Psychedelic Dream-Rock Vibe!

Why v2 was rejected ("아니 이느낌으로 하라고했잖아... 다시해.."):
  - v2 accidentally drifted to 92 BPM J-Pop/anime Royal Road (`Dmaj7-E-C#m7-F#m7`) with tinkly celesta bells!
  - Hwal Hwal (`SIIuhCARkE4`) is the EXACT OPPOSITE:
      * Slow, hypnotic, hazy ~60 BPM felt sway (`120 BPM` half-time: `boom ... CRACK`)
      * Opens with a warm, misty, cloudy analog Mellotron / tape-warped synth pad ("몽글몽글" haze!)
      * Heartbreaking psychedelic borrowed minor-IV cadence (`I -> II7 -> IV -> iv -> I`, e.g., `C -> D7 -> F -> Fm -> C`)
      * Smoky, warm, silky-clean expressive female indie-rock alto vocal (whispering in space -> raw soaring long sustain in Chorus)
      * Massive slow crushing Big Muff shoegaze fuzz distortion guitar wall + wash cymbals in Chorus
      * Slow, weeping, crying David Gilmour / So!YoON! sustained-bend fuzz lead guitar in Interlude & Solo
      * Bookend (`수미상관`) warm cloudy analog pad Outro with ZERO vocals and ZERO guitar!

v3 Stage 1 (Intro -> Verse 1 -> Pre-Chorus 1 -> Chorus 1 -> Interlude, ~125-135s):
  - Keeps 100% authentic Hwal Hwal slow psychedelic dream-rock / shoegaze genre DNA (ZERO J-Pop / anime / celesta!)
  - Keeps exact 4 paired Japanese Verse 1 lines (natural unhurried Japanese prosody, ~5:10 total song pacing!)
  - Uses clean low-CFG (`1.20–1.30`, ZERO `tanh` clipping) so vocal crackle ("지지직") never returns!
  - Generates 3 candidates to ear-audit SIDE-BY-SIDE against Hwal Hwal BEFORE proceeding to Stage 2:
      A (`s9101`, `cot="full"`, `abc=""`, `cfg=1.20`): Pure autonomous slow 60 BPM psychedelic shoegaze + warm analog pad intro
      B (`s9102`, `cot="full"`, `abc=""`, `cfg=1.30`): Slightly firmer prompt guidance for massive quiet->loud fuzz chorus & weeping riff
      C (`s9103`, `cot="off"`, spacious `C-D7-F-Fm-C` psychedelic minor-IV ABC skeleton, `cfg=1.20`): Explicit borrowed-iv chord color!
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

# 100% POSITIVE-ONLY prompts strictly locked to Hwang Soyoon 'Hwal Hwal' / Pink Floyd / Mazzy Star / Kinoko Teikoku
# Slow 60 BPM half-time psychedelic dream-rock / shoegaze — ZERO J-Pop, ZERO anime, ZERO celesta, ZERO negative words!
STYLE_V3_A = (
    "slow hypnotic psychedelic dream-rock, atmospheric shoegaze ballad, dark hazy indie alternative rock, "
    "Hwang Soyoon So!YoON!, Pink Floyd, Mazzy Star, Cigarettes After Sex and Kinoko Teikoku inspired, "
    "slow swaying 60 bpm half-time groove (120 bpm 6/8 hypnotic feel), bittersweet melancholic C major with heartbreaking borrowed F minor four-chord turns, "
    "opens softly with a warm cloudy hazy vintage Mellotron analog tape synth pad floating in deep cathedral reverb and low humming warm bass guitar, "
    "intimate hushed smoky silky-clean warm female Japanese indie-rock alto vocal singing gently with unhurried natural Japanese phrasing and deep emotional ache, "
    "slow heavy roomy acoustic drums with deep snare on beat three and round bass pulsing gently from mid-verse through swelling pre-chorus, "
    "erupting in the chorus into a massive slow crushing wall of thick warm Big Muff fuzz distortion electric guitars, wide crashing wash cymbals, and raw soaring sustained emotional vocal cry, "
    "followed by a slow weeping singing distorted fuzz lead electric guitar main riff interlude with long crying sustained pitch bends and analog spring reverb, "
    "warm analog tape studio rock mix with clean crystal-clear vocal clarity"
)

STYLE_V3_B = (
    "dreamy hypnotic slow-burn psychedelic rock ballad, cinematic Korean-indie and Japanese shoegaze wall-of-sound, "
    "So!YoON!, Se So Neon, Pink Floyd and Radiohead inspired, slow heavy 62 bpm half-time sway, C major and A minor with nostalgic minor-four Fm to C resolution, "
    "extreme quiet-to-loud emotional arc: begins with lush misty warm floating analog tape pad, dreamy subtle clean reverb electric guitar arpeggio, and deep warm humming bass, "
    "warm silky-clean breathy smoky female Japanese alt-rock vocal delivering deeply emotional natural Japanese phrasing in verse 1, "
    "heavy hypnotic slow rock drums and deep pulsing bass swelling intensely through the pre-chorus, "
    "exploding in the chorus with thunderous gritty fuzz distortion guitar power chords, massive reverb wash cymbals, and desperate soaring high sustained vocal melody, "
    "flowing straight into an iconic mournful weeping psychedelic fuzz lead guitar riff interlude with long singing bends and warm feedback, "
    "spacious warm high-headroom analog rock master"
)

# Exact user Japanese lyrics — 4 paired lines in Verse 1 (natural Japanese prosody, no awkward splitting!)
LYRICS_STAGE1 = """[intro]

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
哀しくも儚い この生の果てで
めらめらと、灰になるまで
どうか眩しく 消えてゆけますように

[instrumental]
"""

# Candidate C ONLY: spacious slow 60 BPM psychedelic borrowed-iv chord skeleton (`C -> D7 -> F -> Fm -> C`)
# Keeping melody ultra-sparse (long sustained tones + rests) so YuE2 stays dark, hypnotic, and unhurried!
ABC_PSYCHEDELIC_C = """X:1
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


def quick_crackle_and_dynamics(wav_path: Path) -> dict:
    arr, sr = sf.read(str(wav_path), dtype="float64", always_2d=True)
    dur = len(arr) / float(sr)
    mono = np.mean(arr, axis=1)
    sos_hf = signal.butter(4, 6000, btype="highpass", fs=sr, output="sos")
    hf = signal.sosfiltfilt(sos_hf, mono)

    def win_rms(t0: float, t1: float) -> float:
        s0, s1 = int(t0 * sr), min(len(mono), int(t1 * sr))
        if s1 <= s0 + 100:
            return -99.0
        return round(20.0 * np.log10(float(np.sqrt(np.mean(mono[s0:s1] ** 2) + 1e-12))), 2)

    s_mid0, s_mid1 = int(20.0 * sr), min(len(mono), int((dur - 10.0) * sr))
    d2_p999 = float(np.percentile(np.abs(np.diff(mono[s_mid0:s_mid1], n=2)), 99.9)) if s_mid1 > s_mid0 + 100 else 0.0
    ra = float(np.sqrt(np.mean(mono[s_mid0:s_mid1] ** 2) + 1e-12))
    rh = float(np.sqrt(np.mean(hf[s_mid0:s_mid1] ** 2) + 1e-12))
    return {
        "durationSec": round(dur, 2),
        "peakDbfs": round(20.0 * np.log10(float(np.max(np.abs(arr)) + 1e-12)), 2),
        "introRmsDb": win_rms(0.5, 20.0),
        "verseRmsDb": win_rms(20.0, 62.0),
        "chorusRmsDb": win_rms(75.0, min(115.0, dur)),
        "tailRmsDb": win_rms(max(0.0, dur - 22.0), dur - 1.0),
        "mixHfToTotDb": round(20.0 * np.log10(rh / ra), 2),
        "mixD2CrackleP999": round(d2_p999, 5),
    }


def main() -> None:
    for nm, st in [("A", STYLE_V3_A), ("B", STYLE_V3_B)]:
        ph = validate_yue2_style_prompt(st)
        assert ph["safeForYue2"], f"Prompt {nm} blocked: {ph}"
    print("[Pre-Flight] Both Hwal-Hwal psychedelic dream-rock prompts passed YuE2 prompt hygiene!", flush=True)

    results = []
    candidates = [
        ("kieru_v3_s1_A_cotfull_cfg120_s9101", STYLE_V3_A, "full", "", 1.20, 9101),
        ("kieru_v3_s1_B_cotfull_cfg130_s9102", STYLE_V3_B, "full", "", 1.30, 9102),
        ("kieru_v3_s1_C_minor4abc_cfg120_s9103", STYLE_V3_A, "off", ABC_PSYCHEDELIC_C, 1.20, 9103),
    ]
    for rid, st, cot_mode, abc_txt, cfg, sd in candidates:
        print(f"\n>>> Generating v3 Stage 1 {rid} (cot={cot_mode}, cfg={cfg}, seed={sd})...", flush=True)
        art = run_yue2_native_generation(
            run_id=rid,
            out_dir=OUT_DIR,
            style=st,
            lyrics=LYRICS_STAGE1,
            abc=abc_txt,
            cot=cot_mode,
            duration_sec=130.0,
            lm_seed=sd,
            seed=sd + 1000,
            steps=32,
            cfg_scale=cfg,
            timeout_sec=1200,
        )
        wav = Path(art.wav_path)
        diag = quick_crackle_and_dynamics(wav)
        slices = make_slices(wav, rid)
        row = {
            "runId": rid,
            "wavPath": str(wav),
            "tokensPath": str(art.tokens_path),
            "cot": cot_mode,
            "cfg": cfg,
            "seed": sd,
            "elapsedSec": art.elapsed_sec,
            "stopReason": art.stop_reason,
            "artifact": art.to_dict(),
            "diagnostics": diag,
            "slices": slices,
        }
        results.append(row)
        print(
            f"  -> dur={diag['durationSec']}s stop={art.stop_reason} elapsed={art.elapsed_sec:.1f}s "
            f"intro={diag['introRmsDb']}dB verse={diag['verseRmsDb']}dB "
            f"ch={diag['chorusRmsDb']}dB hf/tot={diag['mixHfToTotDb']}dB d2={diag['mixD2CrackleP999']}",
            flush=True,
        )

    out_json = OUT_DIR / "kieru_v3_stage1_summary.json"
    out_json.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nDONE! Saved {out_json}", flush=True)


if __name__ == "__main__":
    main()

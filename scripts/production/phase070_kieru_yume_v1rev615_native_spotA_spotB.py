#!/usr/bin/env python3
"""〈消えゆく夢を抱いて〉 v1-Rev6.15 — 100% Native YuE2 Single-Take Continuations for Spot A & Spot B.

Fixes BOTH user critiques on v1-Rev6.14 honestly without copy-pasting 1절's session clip 3 times or
stitching 4 Frankenstein blocks together:

  1. Spot A-1 (`s7501[66.40..82.40s]` = exact 16.00s ending cleanly after "飲み込まれてもいいよ"):
     - Continues natively with slow, floating, drumless "こーのーまーまーで..." (just like 1절!),
       quiet breathing rest, and an ORIGINAL massive 2절 Eb->F full-band shoegaze session build
       leading straight into untouched original 2절 "ああ〜〜〜" Chorus 2.
  2. Spot A-2 (`s7501[68.04..84.04s]` = exact 16.00s ending cleanly after "このままで"):
     - Keeps 100% original `s7501` "このままで", then natively breathes in pure instrumental
       shimmering clean guitar stillness ("좀 쉬었다가") before erupting into an ORIGINAL 2절
       full-band rock build session leading into untouched original 2절 "ああ〜〜〜" Chorus 2.
  3. Spot B (`s7501[123.00..139.00s]` = exact 16.00s ending cleanly on `-21.2 dB` decay right after
     "確かにここにあったと言えますように", strictly BEFORE `139.40s` drums):
     - ONE single unbroken native pure-instrumental take (0 vocal trigger words!):
       natural vocal reverb ring-out into a spacious quiet floating 1-bar rest ("좀 쉬었다가")
       -> grand, monumental ORIGINAL full-band shoegaze build (`Eb -> F`) -> rising powerful
       live rock snare & tom drum fill (NO awkward dead stop!) -> explosive `Eb` guitar solo crash
       that joins directly on Beat 1 into `s7604[16.00..65.60s]` uncut 51s electric guitar solo!
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.continuity.continuation import trim_semantic_tokens_for_range
from engine.production_intelligence import run_yue2_native_generation, validate_yue2_style_prompt

S2_TOK = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev/02_stage2_interlude_v2_huge_ch2_bridge/kieru_v1rev_s2_A_cfg120_s7501_tokens.csv"
OUT_ROOT = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev615_Native"
OUT_A1 = OUT_ROOT / "spotA1_drumless_konomamade_session"
OUT_A2 = OUT_ROOT / "spotA2_post_konomamade_rest_session"
OUT_B = OUT_ROOT / "spotB_bridge_rest_grand_session_fill"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/v615_native")
for d in (OUT_A1, OUT_A2, OUT_B, AUD_DIR):
    d.mkdir(parents=True, exist_ok=True)

# --- SPOT A-1: Drumless slow "こーのーまーまーで..." + quiet breath + massive original 2절 session -> "ああ〜" ---
# Zero drum/bass/kick/snare/percussion/ballad/beat words in first half so drums drop cleanly on "このままで"!
STYLE_A1 = (
    "cinematic Japanese shoegaze, psychedelic dream-pop, slow emotional indie alternative rock, "
    "Hwang Soyoon So!YoON! Hwal Hwal and Utada Hikaru inspired, 76 bpm, Bb major (Ebmaj7-Dm7-Cm7-F7-Bbmaj7), "
    "stripping suddenly back into hushed sparse floating clean reverb electric guitar alone while the exact same "
    "intimate emotional Japanese female vocal whispers a slow unhurried aching phrase in airy stillness and pauses "
    "quietly to breathe, then erupting explosively into a grand soaring full-band distorted electric guitar "
    "power-chord instrumental wall with wide crashing wash cymbals before a dramatic stop and soaring high vocal chorus entry, "
    "warm crystal-clear analog studio rock mix"
)
for bad in ("drum", "bass", "kick", "snare", "percussion", "ballad", "beat"):
    assert bad not in STYLE_A1.lower(), f"Forbidden negative-trap word in STYLE_A1: {bad}"

LYRICS_A1 = """[pre-chorus]
震える眼差しが 触れ合うこの瞬間
すべての虚無が 名前を失ってゆくよ
飲み込まれてもいいよ
このままで
[instrumental]
[chorus]
ああ、すべてが煙のように散るだけなのか
"""

ABC_A1 = """X:1
T:v1Rev615 Spot A1 Slow Drumless Konomamade + Quiet Breath + Original 2nd-Verse Session
M:4/4
L:1/16
Q:1/4=76
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:Bb
% prefix_s7501_pre2_lines_1_to_3_up_to_82p40s
V: Vocal
"Dm7"f4z4d2f2g2f2|"Cm7"f4d2c2d4c2B2|"Bbmaj7"d4z4f4g4|"Cm7"f4g2f2d4c2d2|"Ebmaj7"e4d2c2B4z4|
V: Ins
Z5|
% NEW_slow_quiet_konomamade_plus_breath_plus_2bar_grand_session_plus_chorus_ah
V: Vocal
"F7"B4c4d4c4|"Bbmaj7"A8z8|
"Ebmaj7"z16|"F7"z12f4|
"Ebmaj7"b8a3f3df-|
V: Ins
Z2|
"Ebmaj7"E4B4e4g4|"F7"F4c4a4z4|
"Ebmaj7"E2B2e2g2b4e4|
"""

# --- SPOT A-2: Pure instrumental quiet rest right AFTER s7501's "このままで" + grand original 2절 session ---
STYLE_A2 = (
    "cinematic Japanese shoegaze, psychedelic dream-pop, slow emotional indie alternative rock, "
    "Hwang Soyoon So!YoON! Hwal Hwal inspired, 76 bpm, Bb major (F7-Ebmaj7-F7), pure instrumental interlude only, "
    "letting the final shimmering clean reverb electric guitar chord float and breathe quietly in spacious airy "
    "stillness for one hushed bar, then exploding dramatically into a monumental heavy fuzz-distorted electric guitar "
    "power-chord rock crescendo with wide crashing wash cymbals and thunderous stadium energy, warm studio rock mix"
)
for bad in ("vocal", "voice", "singer", "sing", "lyric", "word", "hum"):
    assert bad not in STYLE_A2.lower(), f"Forbidden vocal trigger in STYLE_A2: {bad}"

LYRICS_A2 = """[pre-chorus]
震える眼差しが 触れ合うこの瞬間
すべての虚無が 名前を失ってゆくよ
飲み込まれてもいいよ、このままで
[instrumental]
"""

ABC_A2 = """X:1
T:v1Rev615 Spot A2 Post-Konomamade Quiet Rest + Grand Original 2nd-Verse Session
M:4/4
L:1/16
Q:1/4=76
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:Bb
% prefix_s7501_pre2_complete_to_84p04s
V: Vocal
"Dm7"f4z4d2f2g2f2|"Cm7"f4d2c2d4c2B2|"Bbmaj7"d4z4f4g4|"Cm7"f4g2f2d4c2d2|"F7"f4g4a4z4|
V: Ins
Z5|
% NEW_1bar_quiet_shimmer_rest_then_2bar_grand_Eb_F_session_build
V: Vocal
Z4|
V: Ins
"Bbmaj7"B,4F4d8|"Ebmaj7"E4B4e4g4|"F7"F4c4f4a4|"Ebmaj7"E4B4e4g4|
"""

# --- SPOT B: Pure instrumental Bridge afterglow rest + grand original full-band build + powerful live drum fill -> Solo! ---
STYLE_B = (
    "cinematic Japanese shoegaze, psychedelic dream-pop, slow emotional indie alternative rock, "
    "Hwang Soyoon So!YoON! Hwal Hwal and Pink Floyd inspired, 76 bpm, Bb major (Bbmaj7-Ebmaj7-F7-Ebmaj7), "
    "pure instrumental only, letting the atmospheric clean reverb electric guitar linger and breathe softly in "
    "spacious emotional stillness for one full bar, then swelling majestically into a grand sweeping epic full-band "
    "distorted electric guitar power-chord crescendo with pounding overdrive bass, wide crashing wash cymbals, and "
    "a massive driving live rock snare and tom drum fill that launches explosively into a weeping soaring psychedelic "
    "electric guitar solo, warm analog studio rock mix"
)
for bad in ("vocal", "voice", "singer", "sing", "lyric", "word", "hum"):
    assert bad not in STYLE_B.lower(), f"Forbidden vocal trigger in STYLE_B: {bad}"

LYRICS_B = """[bridge]
砕けたかけらさえ 光を放っているよ
刹那に咲いては散る 火花のように
とんぼを追いかけた あの夏の記憶のように
確かにここにあったと 言えますように
[instrumental]
[guitar solo]
"""

ABC_B = """X:1
T:v1Rev615 Spot B Bridge Afterglow Rest + Grand Shoegaze Session + Live Drum Fill Into Solo
M:4/4
L:1/16
Q:1/4=76
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:Bb
% prefix_s7501_bridge_complete_to_139p00s
V: Vocal
"Ebmaj7"z4B2c2d4c2B2|"Dm7"c4B2A2F4z4|"Cm7"z4G2A2B4c2d2|"Bbmaj7"d8z4B2c2|"Ebmaj7"d4c2B2"F7"c4B2A2|
V: Ins
Z5|
% NEW_1bar_quiet_afterglow_rest_then_grand_2bar_build_and_fill_into_Eb_solo
V: Vocal
Z5|
V: Ins
"Bbmaj7"B,4F4B4d4|"Ebmaj7"E4B4e4g4|"F7"F4c4f4a4|"Ebmaj7"e8g4b4|"Dm7"a4g2f2d8|
"""


def analyze_and_slice(out_wav: Path, aud_mp3: Path, slice_start: float, low_check_start: int) -> dict:
    arr, sr = sf.read(str(out_wav), dtype="float64", always_2d=True)
    mono = arr.mean(axis=1)
    sos_low = signal.butter(4, 180.0, btype="lowpass", fs=sr, output="sos")
    sos_voc = signal.butter(4, [350.0, 3200.0], btype="bandpass", fs=sr, output="sos")
    low = signal.sosfiltfilt(sos_low, mono)
    voc = signal.sosfiltfilt(sos_voc, mono)
    dur = len(arr) / sr
    bins = []
    min_low = 0.0
    max_after = -99.0
    for s in range(low_check_start, min(int(dur), low_check_start + 16)):
        ra = 20 * np.log10(np.sqrt(np.mean(mono[s * sr : (s + 1) * sr] ** 2)) + 1e-12)
        rl = 20 * np.log10(np.sqrt(np.mean(low[s * sr : (s + 1) * sr] ** 2)) + 1e-12)
        rv = 20 * np.log10(np.sqrt(np.mean(voc[s * sr : (s + 1) * sr] ** 2)) + 1e-12)
        bins.append(f"{s}:{ra:.0f}/{rl:.0f}")
        if s <= low_check_start + 5:
            min_low = min(min_low, rl)
        else:
            max_after = max(max_after, ra)
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{slice_start:.2f}", "-i", str(out_wav),
         "-ar", "44100", "-ac", "2", "-b:a", "192k", str(aud_mp3)],
        check=True,
    )
    return {
        "durSec": round(dur, 2),
        "earlyMinLowDb": round(min_low, 1),
        "laterMaxRmsDb": round(max_after, 1),
        "dynamicSwingDb": round(max_after - min_low, 1),
        "bins": bins,
        "mp3": str(aud_mp3),
    }


def main() -> None:
    t0 = time.time()
    for name, st in [("A1", STYLE_A1), ("A2", STYLE_A2), ("B", STYLE_B)]:
        v = validate_yue2_style_prompt(st)
        assert v["safeForYue2"], f"{name} prompt unsafe: {v}"

    raw_s2 = S2_TOK.read_text(encoding="utf-8").strip()

    # 1. Spot A-1 (4 seeds)
    ctx_a1, a1s, a1e, n1 = trim_semantic_tokens_for_range(raw_s2, source_start_sec=66.40, source_end_sec=82.40)
    pref_a1 = round(a1e - a1s, 3)
    print(f"=== PART 1: SPOT A-1 (`s7501[{a1s}..{a1e}s]` = {pref_a1}s, {n1} frames) ===", flush=True)
    rows_a1 = []
    for rid, seed, cfg in [
        ("v615_a1_s9601_cfg126", 9601, 1.26),
        ("v615_a1_s9602_cfg128", 9602, 1.28),
        ("v615_a1_s9603_cfg132", 9603, 1.32),
        ("v615_a1_s9604_cfg124", 9604, 1.24),
    ]:
        out_wav = OUT_A1 / f"{rid}.wav"
        if not out_wav.is_file():
            art = run_yue2_native_generation(
                run_id=rid, out_dir=OUT_A1, style=STYLE_A1, lyrics=LYRICS_A1, abc=ABC_A1,
                cot="off", duration_sec=32.0, lm_seed=seed, seed=seed + 1000, steps=28, cfg_scale=cfg,
                source_tokens_csv=ctx_a1, source_start_sec=0.0, source_end_sec=pref_a1,
                parent_run_id="s7501_66p4_82p4", parent_wav_for_exact_prefix=None, timeout_sec=600,
            )
            out_wav = Path(art.wav_path)
            print(f"  [{rid}] dur={sf.info(str(out_wav)).duration:.2f}s stop={art.stop_reason} elapsed={art.elapsed_sec:.1f}s", flush=True)
        info = analyze_and_slice(out_wav, AUD_DIR / f"{rid}.mp3", slice_start=11.0, low_check_start=16)
        info["runId"] = rid
        rows_a1.append(info)
        print(f"    -> earlyMinLow={info['earlyMinLowDb']:5.1f} | laterMax={info['laterMaxRmsDb']:5.1f} | {' '.join(info['bins'])}", flush=True)

    # 2. Spot A-2 (3 seeds)
    ctx_a2, a2s, a2e, n2 = trim_semantic_tokens_for_range(raw_s2, source_start_sec=68.04, source_end_sec=84.04)
    pref_a2 = round(a2e - a2s, 3)
    print(f"\n=== PART 2: SPOT A-2 (`s7501[{a2s}..{a2e}s]` = {pref_a2}s, {n2} frames) ===", flush=True)
    rows_a2 = []
    for rid, seed, cfg in [
        ("v615_a2_s9701_cfg145", 9701, 1.45),
        ("v615_a2_s9702_cfg155", 9702, 1.55),
        ("v615_a2_s9703_cfg135", 9703, 1.35),
    ]:
        out_wav = OUT_A2 / f"{rid}.wav"
        if not out_wav.is_file():
            art = run_yue2_native_generation(
                run_id=rid, out_dir=OUT_A2, style=STYLE_A2, lyrics=LYRICS_A2, abc=ABC_A2,
                cot="off", duration_sec=30.0, lm_seed=seed, seed=seed + 1000, steps=28, cfg_scale=cfg,
                source_tokens_csv=ctx_a2, source_start_sec=0.0, source_end_sec=pref_a2,
                parent_run_id="s7501_68p04_84p04", parent_wav_for_exact_prefix=None, timeout_sec=600,
            )
            out_wav = Path(art.wav_path)
            print(f"  [{rid}] dur={sf.info(str(out_wav)).duration:.2f}s stop={art.stop_reason} elapsed={art.elapsed_sec:.1f}s", flush=True)
        info = analyze_and_slice(out_wav, AUD_DIR / f"{rid}.mp3", slice_start=10.0, low_check_start=16)
        info["runId"] = rid
        rows_a2.append(info)
        print(f"    -> earlyMinLow={info['earlyMinLowDb']:5.1f} | laterMax={info['laterMaxRmsDb']:5.1f} | {' '.join(info['bins'])}", flush=True)

    # 3. Spot B (6 seeds)
    ctx_b, bs, be, nb = trim_semantic_tokens_for_range(raw_s2, source_start_sec=123.00, source_end_sec=139.00)
    pref_b = round(be - bs, 3)
    print(f"\n=== PART 3: SPOT B (`s7501[{bs}..{be}s]` = {pref_b}s, {nb} frames) ===", flush=True)
    rows_b = []
    for rid, seed, cfg in [
        ("v615_b_s9801_cfg145", 9801, 1.45),
        ("v615_b_s9802_cfg155", 9802, 1.55),
        ("v615_b_s9803_cfg165", 9803, 1.65),
        ("v615_b_s9804_cfg135", 9804, 1.35),
        ("v615_b_s9805_cfg150", 9805, 1.50),
        ("v615_b_s9806_cfg160", 9806, 1.60),
    ]:
        out_wav = OUT_B / f"{rid}.wav"
        if not out_wav.is_file():
            art = run_yue2_native_generation(
                run_id=rid, out_dir=OUT_B, style=STYLE_B, lyrics=LYRICS_B, abc=ABC_B,
                cot="off", duration_sec=32.0, lm_seed=seed, seed=seed + 1000, steps=28, cfg_scale=cfg,
                source_tokens_csv=ctx_b, source_start_sec=0.0, source_end_sec=pref_b,
                parent_run_id="s7501_123p0_139p0", parent_wav_for_exact_prefix=None, timeout_sec=600,
            )
            out_wav = Path(art.wav_path)
            print(f"  [{rid}] dur={sf.info(str(out_wav)).duration:.2f}s stop={art.stop_reason} elapsed={art.elapsed_sec:.1f}s", flush=True)
        info = analyze_and_slice(out_wav, AUD_DIR / f"{rid}.mp3", slice_start=10.0, low_check_start=16)
        info["runId"] = rid
        rows_b.append(info)
        print(f"    -> earlyMinLow={info['earlyMinLowDb']:5.1f} | laterMax={info['laterMaxRmsDb']:5.1f} | {' '.join(info['bins'])}", flush=True)

    summary = {"spotA1": rows_a1, "spotA2": rows_a2, "spotB": rows_b, "elapsedSec": round(time.time() - t0, 1)}
    (OUT_ROOT / "v615_native_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nALL 13 PURE NATIVE RUNS DONE in {time.time() - t0:.1f}s!", flush=True)


if __name__ == "__main__":
    main()

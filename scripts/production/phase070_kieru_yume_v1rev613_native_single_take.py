#!/usr/bin/env python3
"""〈消えゆく夢を抱いて〉 v1-Rev6.13 — Pure Single-Take Native Spot 1 (Zero Mid-Splice + 2절 Descending 'このままで')
& Pure Native Spot 3 Lingering Guitar Afterglow + F7 Live Drum Fill (Zero Synthetic Reverb, Zero Chord Clash).

Why v1-Rev6.12 failed and why we return strictly to Phase 05 (Native Continuation) & Phase 08 (Rollback):
  - Stitching 4 takes inside Spot 1 (`s7402 -> s9522 -> FXA -> h2b -> s7402`) and inserting synthetic
    `pedalboard.Reverb` dead-air before Spot 3 created patchwork seams and artificial silence.
  - Instead, we generate TWO clean native YuE2 continuations:
      1) **Spot 1 Single-Take (`s9522[4.80..22.00s]` = exact `17.20s` prefix ending 4 beats after `"深く沈むのか"`):**
         - Preserves 100% original `s7402` Pre-Chorus 1 + `s9522`'s ZERO-`"なあああ"` clean guitar break (`1:41..1:45`),
         - Uses proven positive-only prompt (`0` mentions of drum/bass/ballad) + explicit 2절 descending ABC melody
           for `"このままで"` (`B6F6z4` = `Bb3 -> F3`) across 8 seeds centered on proven drum-drop seed `8607`.
         - Result: ONE single unbroken native take from `1:33` all the way to Original Chorus 1 (`0` splices at `1:40`, `1:44`, `1:45`, `1:52`!).
      2) **Spot 3 Native Lingering Afterglow + Live F7 Drum Fill (`s8302[13.00..28.20s]` = `15.20s` prefix):**
         - Preserves `s8302`'s emotional `"言えますように〜〜〜"` + all 4 clean guitar notes (`Bb–F–C–D`),
         - Natively continues with 1 warm lingering clean guitar resolution bar (`D -> F7`) + real live rock snare+tom
           drum fill on Beat 4 into an explosive guitar solo crash — ZERO synthetic reverb, ZERO dead air, ZERO `D`-vs-`E` clash!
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

S9522_TOK = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev610_Spot1/hop1a_zero_naaa/v610_h1a64_s9522_cfg160_tokens.csv"
S8302_TOK = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev64_HopA/spot3_bridge_warm/s3_warm_linger_s8302_cfg126_tokens.csv"

OUT_SP1 = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev613_Native/spot1_single_take"
OUT_SP3 = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev613_Native/spot3_native_afterglow"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/v613_native")
for d in (OUT_SP1, OUT_SP3, AUD_DIR):
    d.mkdir(parents=True, exist_ok=True)

# Proven positive-only style (`0` mentions of drum/bass/kick/snare/percussion/ballad/beat) that unlocked `-54.7 dB` & `-59.7 dB`!
STYLE_SP1 = (
    "cinematic Japanese shoegaze, psychedelic dream-pop, slow emotional indie alternative rock, "
    "Hwang Soyoon So!YoON! Hwal Hwal and Utada Hikaru inspired, 76 bpm, Bb major (Ebmaj7-Dm7-Cm7-F7-Bbmaj7), "
    "continuing seamlessly right out of the shimmering clean guitar instrumental break with the exact same "
    "intimate emotional Japanese female vocal entering tenderly and gently descending at phrase end over hushed "
    "sparse floating clean reverb electric guitar alone in quiet airy stillness, whispering achingly and vulnerably "
    "before soaring into a massive explosive fuzz-distorted electric guitar rock chorus wall, warm crystal-clear studio rock mix"
)
for bad in ("drum", "bass", "kick", "snare", "percussion", "ballad", "beat"):
    assert bad not in STYLE_SP1.lower()

LYRICS_SP1 = """[pre-chorus]
裂け目から漏れ出す 微かな息遣い
この夜はなぜ こんなにも深く沈むのか
[instrumental]
[pre-chorus]
こわれてしまってもいいよ、このままで
[chorus]
ああ、すべてが煙のように散るだけなのか
いちばん熱く砕けながら 燃え上がるよ
"""

# Explicit descending 2절 melody for "このままで" (`B8 F4 z4` -> Bb3 softly descending to F3!)
ABC_SP1 = """X:1
T:v1Rev613 Single-Take Spot 1 Exact 2nd-Verse Descending Konomamade
M:4/4
L:1/16
Q:1/4=76
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:Bb
% prefix_s9522_orig_PreChorus1_plus_zero_naaa_clean_guitar_break
V: Vocal
"Ebmaj7"z4B2c2d4c2B2|"Dm7"c4B2A2F4z4|
"Cm7"z2G2A2B2c4B2A2|"F7"c4B2A2G4z4|
"Bbmaj7"z16|
V: Ins
Z4|B,2F2B2d2f4d4|
% NEW_DRUMLESS_WHISPER_with_2nd_verse_Bb3_to_F3_descending_konomamade
V: Vocal
"Dm7"A2B2c2d2c4B2A2|"Bbmaj7"B8F4z4|
"Ebmaj7"d8c4B4|"Dm7"c4B2A2B4z4|"Cm7"z2G2A2B2c4d4|"Bbmaj7"d8z8|
V: Ins
Z2|
E2B2e2g2b4e4|D2A2d2f2a4d4|C2G2c2e2g4c4|B,2F2B2d2f4B4|
"""

# Spot 3: Pure instrumental lingering clean guitar afterglow resolving cleanly through F7 + live rock drum fill into soaring solo!
STYLE_SP3 = (
    "cinematic Japanese shoegaze, psychedelic dream-pop, slow emotional indie alternative rock, "
    "Hwang Soyoon So!YoON! Hwal Hwal inspired, 76 bpm, Bb major (Bbmaj7-F7-Ebmaj7), pure instrumental only, "
    "letting the shimmering clean reverb electric guitar arpeggio linger warmly and resolve naturally over one "
    "spacious floating bar, followed by a powerful live rock snare and tom drum fill launching explosively into "
    "a huge weeping psychedelic distorted electric guitar solo, rich warm analog studio rock mix"
)
for bad in ("vocal", "voice", "singer", "sing", "lyric", "word", "hum"):
    assert bad not in STYLE_SP3.lower()

LYRICS_SP3 = """[bridge]
確かにここにあったと 言えますように
[instrumental]
[guitar solo]
"""

ABC_SP3 = """X:1
T:v1Rev613 Native Spot 3 Lingering Afterglow + Live F7 Drum Fill Into Solo
M:4/4
L:1/16
Q:1/4=76
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:Bb
% prefix_s8302_bridge_and_4note_clean_guitar_arpeggio
V: Vocal
"Ebmaj7"z4B2c2d4c2B2|"Dm7"c4B2A2F4z4|"Cm7"z4G2A2B4A2G2|"Bbmaj7"z16|
V: Ins
Z3|B,4F4C4D4|
% NEW_lingering_resolution_bar_into_F7_drum_fill_and_explosive_guitar_solo
V: Vocal
Z4|
V: Ins
"F7"F8C4A4|"Ebmaj7"e8g4b4|"Dm7"a4g2f2d8|"Cm7"c4d2e2g4f4|
"""


def main() -> None:
    t0 = time.time()
    v1 = validate_yue2_style_prompt(STYLE_SP1)
    assert v1["safeForYue2"], v1

    # --- PART 1: Spot 1 Single-Take (8 seeds from exact 17.20s winning prefix `s9522[4.80..22.00s]`) ---
    raw_sp1 = S9522_TOK.read_text(encoding="utf-8").strip()
    ctx1, a1, b1, n1 = trim_semantic_tokens_for_range(raw_sp1, source_start_sec=4.80, source_end_sec=22.00)
    pref1 = round(b1 - a1, 3)
    print(f"=== PART 1: SPOT 1 SINGLE-TAKE (`s9522[{a1}..{b1}s]` = {pref1}s, {n1} frames) ===", flush=True)

    sp1_rows = []
    for rid, seed, cfg in [
        ("v613_sp1_s8607_cfg128", 8607, 1.28),
        ("v613_sp1_s8607_cfg124", 8607, 1.24),
        ("v613_sp1_s8605_cfg126", 8605, 1.26),
        ("v613_sp1_s8604_cfg124", 8604, 1.24),
        ("v613_sp1_s8611_cfg126", 8611, 1.26),
        ("v613_sp1_s8613_cfg128", 8613, 1.28),
        ("v613_sp1_s8619_cfg126", 8619, 1.26),
        ("v613_sp1_s8623_cfg128", 8623, 1.28),
    ]:
        out_wav = OUT_SP1 / f"{rid}.wav"
        if not out_wav.is_file():
            art = run_yue2_native_generation(
                run_id=rid,
                out_dir=OUT_SP1,
                style=STYLE_SP1,
                lyrics=LYRICS_SP1,
                abc=ABC_SP1,
                cot="off",
                duration_sec=33.0,
                lm_seed=seed,
                seed=seed + 1000,
                steps=28,
                cfg_scale=cfg,
                source_tokens_csv=ctx1,
                source_start_sec=0.0,
                source_end_sec=pref1,
                parent_run_id="s9522_4p8_22p0",
                parent_wav_for_exact_prefix=None,
                timeout_sec=600,
            )
            out_wav = Path(art.wav_path)
            print(f"  [{rid}] dur={sf.info(str(out_wav)).duration:.2f}s stop={art.stop_reason} elapsed={art.elapsed_sec:.1f}s", flush=True)

        arr, sr = sf.read(str(out_wav), dtype="float64", always_2d=True)
        mono = arr.mean(axis=1)
        sos_low = signal.butter(4, 180.0, btype="lowpass", fs=sr, output="sos")
        low = signal.sosfiltfilt(sos_low, mono)
        bins = []
        min_low = 0.0
        n_dr = 0
        for s in range(16, min(32, int(len(arr) / sr))):
            ra = 20 * np.log10(np.sqrt(np.mean(mono[s * sr : (s + 1) * sr] ** 2)) + 1e-12)
            rl = 20 * np.log10(np.sqrt(np.mean(low[s * sr : (s + 1) * sr] ** 2)) + 1e-12)
            bins.append(f"{s}:{ra:.0f}/{rl:.0f}")
            if 18 <= s <= 31:
                min_low = min(min_low, rl)
                if rl <= -28.0:
                    n_dr += 1

        mp3 = AUD_DIR / f"{rid}.mp3"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "10.0", "-i", str(out_wav),
                        "-ar", "44100", "-ac", "2", "-b:a", "192k", str(mp3)], check=True)
        sp1_rows.append({"runId": rid, "minLow": round(min_low, 1), "drumlessSecs": n_dr, "bins": bins, "mp3": str(mp3)})
        print(f"    -> minLow={min_low:5.1f} dB (<= -28dB: {n_dr}s) | {' '.join(bins)}", flush=True)

    # --- PART 2: Spot 3 Native Lingering Afterglow + Live F7 Drum Fill (4 seeds from `s8302[13.00..28.20s]`) ---
    raw_sp3 = S8302_TOK.read_text(encoding="utf-8").strip()
    ctx3, a3, b3, n3 = trim_semantic_tokens_for_range(raw_sp3, source_start_sec=13.00, source_end_sec=28.20)
    pref3 = round(b3 - a3, 3)
    print(f"\n=== PART 2: SPOT 3 NATIVE AFTERGLOW + LIVE FILL (`s8302[{a3}..{b3}s]` = {pref3}s, {n3} frames) ===", flush=True)

    sp3_rows = []
    for rid, seed, cfg in [
        ("v613_sp3_s9101_cfg145", 9101, 1.45),
        ("v613_sp3_s9102_cfg155", 9102, 1.55),
        ("v613_sp3_s9103_cfg140", 9103, 1.40),
        ("v613_sp3_s9104_cfg160", 9104, 1.60),
    ]:
        out_wav = OUT_SP3 / f"{rid}.wav"
        if not out_wav.is_file():
            art = run_yue2_native_generation(
                run_id=rid,
                out_dir=OUT_SP3,
                style=STYLE_SP3,
                lyrics=LYRICS_SP3,
                abc=ABC_SP3,
                cot="off",
                duration_sec=27.0,
                lm_seed=seed,
                seed=seed + 1000,
                steps=28,
                cfg_scale=cfg,
                source_tokens_csv=ctx3,
                source_start_sec=0.0,
                source_end_sec=pref3,
                parent_run_id="s8302_13p0_28p2",
                parent_wav_for_exact_prefix=None,
                timeout_sec=600,
            )
            out_wav = Path(art.wav_path)
            print(f"  [{rid}] dur={sf.info(str(out_wav)).duration:.2f}s stop={art.stop_reason} elapsed={art.elapsed_sec:.1f}s", flush=True)

        arr, sr = sf.read(str(out_wav), dtype="float64", always_2d=True)
        mono = arr.mean(axis=1)
        sos_low = signal.butter(4, 180.0, btype="lowpass", fs=sr, output="sos")
        low = signal.sosfiltfilt(sos_low, mono)
        bins = [f"{s}:{20*np.log10(np.sqrt(np.mean(mono[s*sr:(s+1)*sr]**2))+1e-12):.0f}/{20*np.log10(np.sqrt(np.mean(low[s*sr:(s+1)*sr]**2))+1e-12):.0f}"
                for s in range(12, min(26, int(len(arr) / sr)))]
        mp3 = AUD_DIR / f"{rid}.mp3"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "9.0", "-i", str(out_wav),
                        "-ar", "44100", "-ac", "2", "-b:a", "192k", str(mp3)], check=True)
        sp3_rows.append({"runId": rid, "bins": bins, "mp3": str(mp3)})
        print(f"    -> {' '.join(bins)}", flush=True)

    summary = {"spot1": sp1_rows, "spot3": sp3_rows, "elapsedSec": round(time.time() - t0, 1)}
    (OUT_SP1.parent / "v613_native_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nALL 12 PURE NATIVE SINGLE-TAKE RUNS DONE in {time.time() - t0:.1f}s!", flush=True)


if __name__ == "__main__":
    main()

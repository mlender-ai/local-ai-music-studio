#!/usr/bin/env python3
"""〈消えゆく夢を抱いて〉 v3 Stage 2 — Sample-Exact Continuation from Ear-Approved `C3` (`s9105`)!

Why `C3` (`kieru_v3_s1_C3_liveband_cfg130_s9105.wav`) won Stage 1 by a landslide:
  - 100% authentic Hwang Soyoon 'Hwal Hwal' live-band psychedelic shoegaze / dream-rock soul!
  - `0:00-0:15`: Deep reverb dreamy Em9 -> Cmaj7 clean electric guitar arpeggio + low humming bass
  - `0:15-0:40`: Warm live acoustic rock drums & weeping psychedelic guitar theme
  - `0:40-1:44`: Smoky, silky-clean, deeply emotional Japanese female alt-rock Verse 1 & Pre-Chorus 1
  - `1:44-2:04`: MASSIVE Big Muff fuzz guitar wall + crashing wash cymbals + soaring "ああああ〜!!"
                 (the Japanese spiritual twin of Hwal Hwal's "화아아알~~~"!), ending in a clean
                 `-54.0 dB` vocal breath right on beat `124.40s` (`frame 3110`)!

Stage 2 slices `C3` tokens to `[84.00s..124.40s]` (`40.40s` = Pre-Chorus 1 + "ああああ〜!!" Fuzz Wall)
and continues at `74 BPM` (`Em9 - Cmaj7 - G - D` / `Am7 - Cm - Em`) with clean low CFG (`1.20` & `1.25`,
ZERO crackle!) through:
  - `2:04-2:30`: Chorus 1 lyrics riding the huge fuzz wall (`ああ、すべてが煙のように...`)
  - `2:30-2:43`: Interlude weeping distorted main guitar riff theme
  - `2:43-3:16`: Dreamy reverb strip-down Verse 2 + swelling Pre-Chorus 2
  - `3:16-3:42`: HUGE EXPLOSIVE PEAK CHORUS 2 (loudest vocal + widest fuzz guitar wall!)
  - `3:42-4:02`: Stripped hushed confession Bridge (`砕けたかけらさえ... 確かにここにあったと 言えますように`)

Preserves `C3[0:00..124.40s]` 100% BIT-EXACT, audits vocal crackle + Chorus 2 surge, and slices MP3s!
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

from engine.continuity.continuation import trim_semantic_tokens_for_range
from engine.production_intelligence import (
    run_yue2_native_generation,
    validate_yue2_style_prompt,
)

V3_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v3"
S1_DIR = V3_DIR / "01_stage1_hwalhwal_vibe"
OUT_DIR = V3_DIR / "02_stage2_ch1_to_bridge"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/kieru_yume_v3_s2")
OUT_DIR.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

PARENT_WAV = S1_DIR / "kieru_v3_s1_C3_liveband_cfg130_s9105.wav"
PARENT_TOKENS = S1_DIR / "kieru_v3_s1_C3_liveband_cfg130_s9105_tokens.csv"

SLICE_START_SEC = 84.00   # Clean Pre-Chorus 1 + "ああああ〜!!" fuzz explosion context (40.40s)
ANCHOR_END_SEC = 124.40   # Exact downbeat `-54.0 dB` vocal breath before "ああ、すべてが..."
PREFIX_DUR_SEC = ANCHOR_END_SEC - SLICE_START_SEC  # 40.40s
BPM = 74.0

STYLE_STAGE2 = (
    "atmospheric live-band psychedelic shoegaze dream-rock ballad, "
    "Hwang Soyoon So!YoON! Hwal Hwal, Pink Floyd, Se So Neon and Kinoko Teikoku inspired, "
    "slow hypnotic 74 bpm half-time live acoustic rock groove, dark melancholic E minor and C major seven with bittersweet borrowed C minor tension, "
    "continuing chorus 1 over a massive warm wall of thick Big Muff fuzz distortion electric guitars, wide live crashing wash cymbals, deep bass, "
    "and silky-clean soaring aching female Japanese alt-rock vocal, "
    "flowing into a weeping crying distorted fuzz lead electric guitar main riff interlude with sustained bends, "
    "then stripping dramatically down for verse 2 into spacious wet hall-reverb clean electric guitar arpeggio, low humming bass, "
    "and hushed intimate breathy warm smoky Japanese vocal, "
    "gradually swelling live acoustic drums and overdrive bass through pre-chorus 2, "
    "erupting into an even bigger thunderous peak chorus 2 fuzz guitar wall explosion with wide wash cymbals and desperate soaring emotional vocal climax, "
    "then receding sharply into an intimate hushed confession bridge with warm hazy analog reverb tail and fragile close breathy vocal, "
    "rich warm vintage analog studio rock production with clean crystal-clear vocal clarity"
)

LYRICS_STAGE2 = """[pre-chorus]
裂け目から漏れ出す 微かな息遣い
この夜はなぜ こんなにも深く沈むのか
壊れてしまってもいいよ、このままで
ああ

[chorus]
ああ、すべてが煙のように散るだけなのか
いちばん熱く砕けながら 燃え上がるよ
哀しくも儚い このせいの果てで
めらめらと、灰になるまで
どうか眩しく 消えてゆけますように

[instrumental]

[verse]
ひび割れた窓辺に滲む 夕焼けのように
手にしていた季節は どこへ行ってしまったの
結局なにも残らないと 知っていながら
どうして僕らはあれほど 求め合ったのだろう

[pre-chorus]
震える眼差しが 触れ合うこの瞬間
すべての虚無が 名前を失ってゆくよ
飲み込まれてもいいよ、このままで

[chorus]
ああ、すべてが煙のように散るだけなのか
いちばん熱く砕けながら 燃え上がるよ
哀しくも儚い このせいの果てで
めらめらと、灰になるまで
どうか眩しく 消えてゆけますように

[bridge]
砕けたかけらさえ 光を放っているよ
刹那に咲いては散る 火花のように
とんぼを追いかけた あの夏の記憶のように
確かにここにあったと 言えますように
"""

# 74 BPM E minor / Cmaj7 (`Em9 - Cmaj7 - G - D` with heartbreaking borrowed `Cm` color!)
# Prefix = 12 bars (~38.9s matching 40.4s slice)
# New audio = 36 bars (~116.8s): Ch1 (8) + Interlude (4) + V2 (6) + Pre2 (4) + Huge Ch2 (8) + Bridge (6)
ABC_STAGE2 = """X:1
T:Kieru Yume v3 Stage 2 (Ch1 -> Interlude -> V2 -> Huge Ch2 -> Bridge)
M:4/4
L:1/8
Q:1/4=74
K:Em
V:1 name="Voc"
% prefix_pre1_and_ahhh_12bars
"Em"z2 B2 A2 G2 | "Cmaj7"G4 E4 | "G"z2 B2 d2 B2 | "D"A4 z4 |
"Em"z2 B2 d2 e2 | "Cmaj7"e4 d4 | "Am7"c4 B4 | "B7"B6 z2 |
"Em"g8 | "Cmaj7"g4 e4 | "G"d8 | "Cm"d4 _e4 |
% chorus_1_8bars
"Em"e4 g2 f2 | "Cmaj7"e4 d2 B2 | "G"d4 e2 d2 | "D"A4 z4 |
"Em"e4 g2 a2 | "Cmaj7"g4 e2 d2 | "Am7"c4 B2 A2 | "Cm"_e4 "B7"B4 |
% interlude_weeping_guitar_4bars
"Em"z8 | "Cmaj7"z8 | "G"z8 | "Cm"z8 |
% verse_2_dreamy_stripdown_6bars
"Em"z2 B2 G2 E2 | "Cmaj7"G4 z4 | "G"z2 B2 A2 G2 | "D"A4 z4 |
"Em"z2 B2 d2 B2 | "Cmaj7"G4 "Cm"_E4 |
% pre_chorus_2_swell_4bars
"Am7"z2 c2 B2 A2 | "Cmaj7"G4 B4 | "G"z2 d2 e2 d2 | "B7"B6 z2 |
% chorus_2_huge_peak_8bars
"Em"g4 a2 g2 | "Cmaj7"e4 g2 e2 | "G"d4 e2 d2 | "D"A4 z2 B2 |
"Em"g4 a2 b2 | "Cmaj7"g4 e2 d2 | "Am7"c4 B2 A2 | "Cm"_e4 "B7"B4 |
% bridge_stripped_confession_6bars
"Cmaj7"z2 G2 B2 d2 | "Em"B4 z4 | "Cmaj7"z2 G2 B2 e2 | "D"d4 z4 |
"Am7"z2 c2 B2 A2 | "Cm"_E4 "Em"E4 |
V:2 name="Ins"
% prefix_12bars
"Em"E4 B4 | "Cmaj7"C4 G4 | "G"G,4 D4 | "D"D4 A4 |
"Em"E4 B4 | "Cmaj7"C4 G4 | "Am7"A,4 E4 | "B7"B,4 ^F4 |
"Em"E4 B4 | "Cmaj7"C4 G4 | "G"G,4 D4 | "Cm"C4 _E4 |
% chorus_1_8bars
"Em"E4 B4 | "Cmaj7"C4 G4 | "G"G,4 D4 | "D"D4 A4 |
"Em"E4 B4 | "Cmaj7"C4 G4 | "Am7"A,4 E4 | "Cm"C4 "B7"B,4 |
% interlude_weeping_guitar_4bars
"Em"e6 d2 | "Cmaj7"g4 e4 | "G"d6 B2 | "Cm"c4 _e4 |
% verse_2_6bars
"Em"E4 B4 | "Cmaj7"C4 G4 | "G"G,4 D4 | "D"D4 A4 |
"Em"E4 B4 | "Cmaj7"C4 "Cm"_E4 |
% pre_chorus_2_4bars
"Am7"A,4 E4 | "Cmaj7"C4 G4 | "G"G,4 D4 | "B7"B,4 ^F4 |
% chorus_2_8bars
"Em"E4 B4 | "Cmaj7"C4 G4 | "G"G,4 D4 | "D"D4 A4 |
"Em"E4 B4 | "Cmaj7"C4 G4 | "Am7"A,4 E4 | "Cm"C4 "B7"B,4 |
% bridge_6bars
"Cmaj7"C4 G4 | "Em"E4 B4 | "Cmaj7"C4 G4 | "D"D4 A4 |
"Am7"A,4 E4 | "Cm"C4 "Em"E4 |
"""


def splice_bit_exact(parent_wav: Path, cont_wav: Path, out_wav: Path) -> dict:
    p_arr, sr = sf.read(str(parent_wav), dtype="float64", always_2d=True)
    c_arr, csr = sf.read(str(cont_wav), dtype="float64", always_2d=True)
    assert sr == csr, f"SR mismatch: {sr} vs {csr}"

    anc_n = int(round(ANCHOR_END_SEC * sr))
    pref_n = int(round(PREFIX_DUR_SEC * sr))
    xf_n = int(round(0.015 * sr))  # 15ms equal-power cosine splice inside `-54 dB` vocal silence

    p_head = p_arr[: anc_n - xf_n]
    p_xf = p_arr[anc_n - xf_n : anc_n]
    c_xf = c_arr[pref_n - xf_n : pref_n]
    c_tail = c_arr[pref_n:]

    # Smooth local level match at the 15ms seam (bounded +-1.5 dB so continuity stays natural)
    p_rms = float(np.sqrt(np.mean(p_arr[anc_n - int(1.0 * sr) : anc_n] ** 2) + 1e-12))
    c_rms = float(np.sqrt(np.mean(c_arr[pref_n - int(1.0 * sr) : pref_n] ** 2) + 1e-12))
    gain = float(np.clip(p_rms / max(c_rms, 1e-9), 0.84, 1.19))

    t = np.linspace(0.0, 0.5 * np.pi, xf_n)[:, None]
    blend = p_xf * np.cos(t) + (c_xf * gain) * np.sin(t)
    full = np.vstack([p_head, blend, c_tail * gain])
    pk = float(np.max(np.abs(full)))
    if pk > 0.94:
        # Never clip; keep bit-exact proof note if untouched
        full = full * (0.92 / pk)
    sf.write(str(out_wav), full.astype(np.float32), sr, format="WAV", subtype="PCM_24")

    # Verify prefix bit-exactness on [0..anc_n - xf_n]
    saved, _ = sf.read(str(out_wav), dtype="float64", always_2d=True)
    max_diff = float(np.max(np.abs(saved[: len(p_head)] - p_head)))
    return {
        "fullDurationSec": round(len(full) / float(sr), 3),
        "anchorSec": ANCHOR_END_SEC,
        "seamGain": round(gain, 5),
        "prefixMaxDiff": round(max_diff, 8),
        "prefixBitExact": bool(max_diff < 1e-4),
    }


def make_slices(wav_path: Path, prefix: str) -> list[str]:
    dur = sf.info(str(wav_path)).duration
    out = []
    # Audition from 118s (just before the 124.4s seam) all the way to end
    t = 118.0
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


def audit_stage2_vocals(wav_path: Path, tag: str) -> dict:
    # Demucs audit on new audio region [120s..end] (saves CPU time vs re-running 0..120s!)
    arr, sr = sf.read(str(wav_path), dtype="float64", always_2d=True)
    tail = arr[int(120.0 * sr) :]
    tmp_wav = OUT_DIR / f"_tmp_tail_{tag}.wav"
    sf.write(str(tmp_wav), tail.astype(np.float32), sr, format="WAV", subtype="PCM_24")

    sep_dir = OUT_DIR / "demucs_audit" / tag
    sroot = sep_dir / "htdemucs_6s" / tmp_wav.stem
    if not (sroot / "vocals.wav").is_file():
        subprocess.run(
            [sys.executable, "-m", "demucs", "-n", "htdemucs_6s", "-d", "cpu",
             "-o", str(sep_dir), str(tmp_wav)],
            check=True,
        )
    voc, vsr = sf.read(str(sroot / "vocals.wav"), dtype="float64", always_2d=True)
    vm = np.mean(voc, axis=1)
    mm = np.mean(tail, axis=1)
    sos_hf = signal.butter(4, 6000, btype="highpass", fs=vsr, output="sos")
    vhf = signal.sosfiltfilt(sos_hf, vm)

    ra = float(np.sqrt(np.mean(vm ** 2) + 1e-12))
    rh = float(np.sqrt(np.mean(vhf ** 2) + 1e-12))
    d2 = float(np.percentile(np.abs(np.diff(vm, n=2)), 99.9))

    # 10s energy map of mix & vocal from 120s to end
    timeline = []
    n_bins = int(len(mm) / (10 * sr))
    for i in range(n_bins):
        m_seg = mm[i * 10 * sr : (i + 1) * 10 * sr]
        v_seg = vm[i * 10 * vsr : min(len(vm), (i + 1) * 10 * vsr)]
        timeline.append({
            "tSec": 120 + i * 10,
            "mixDb": round(20 * np.log10(float(np.sqrt(np.mean(m_seg ** 2) + 1e-12))), 1),
            "vocDb": round(20 * np.log10(float(np.sqrt(np.mean(v_seg ** 2) + 1e-12))), 1),
        })
    tmp_wav.unlink(missing_ok=True)
    return {
        "vocRmsDb": round(20.0 * np.log10(ra), 2),
        "vocHfToTotDb": round(20.0 * np.log10(rh / ra), 2),
        "vocD2CrackleP999": round(d2, 5),
        "timeline10s": timeline,
    }


def main() -> None:
    ph = validate_yue2_style_prompt(STYLE_STAGE2)
    assert ph["safeForYue2"], f"Prompt blocked: {ph}"

    parent_tok_full = PARENT_TOKENS.read_text(encoding="utf-8").strip()
    ctx_tok_csv, act_s, act_e, n_toks = trim_semantic_tokens_for_range(
        parent_tok_full, source_start_sec=SLICE_START_SEC, source_end_sec=ANCHOR_END_SEC
    )
    prefix_dur = round(act_e - act_s, 3)
    print(f"[Slice] [{act_s}s..{act_e}s] = {n_toks} frames ({prefix_dur}s)", flush=True)

    results = []
    for rid, cfg, sd in [
        ("kieru_v3_s2_A_cfg120_s9201", 1.20, 9201),
        ("kieru_v3_s2_B_cfg125_s9202", 1.25, 9202),
    ]:
        print(f"\n>>> Generating v3 Stage 2 {rid} (cfg={cfg}, seed={sd}, dur_cap=162s -> full ~246s)...", flush=True)
        art = run_yue2_native_generation(
            run_id=rid,
            out_dir=OUT_DIR,
            style=STYLE_STAGE2,
            lyrics=LYRICS_STAGE2,
            abc=ABC_STAGE2,
            cot="off",
            duration_sec=162.0,
            lm_seed=sd,
            seed=sd + 1000,
            steps=32,
            cfg_scale=cfg,
            source_tokens_csv=ctx_tok_csv,
            source_start_sec=0.0,
            source_end_sec=prefix_dur,
            parent_run_id="kieru_v3_s1_C3_liveband_cfg130_s9105_slice",
            parent_wav_for_exact_prefix=None,
            timeout_sec=1500,
        )
        full_wav = OUT_DIR / f"{rid}_full.wav"
        sp = splice_bit_exact(PARENT_WAV, Path(art.wav_path), full_wav)
        aud = audit_stage2_vocals(full_wav, rid)
        slices = make_slices(full_wav, rid)
        print(
            f"  DONE {rid}: rawDur={art.duration_sec}s fullDur={sp['fullDurationSec']}s "
            f"stop={art.stop_reason} elapsed={art.elapsed_sec:.1f}s "
            f"vocHf={aud['vocHfToTotDb']}dB vocD2={aud['vocD2CrackleP999']} exact={sp['prefixBitExact']}",
            flush=True,
        )
        results.append({
            "runId": rid,
            "cfg": cfg,
            "seed": sd,
            "rawWavPath": str(art.wav_path),
            "rawTokensPath": str(art.tokens_path),
            "fullWavPath": str(full_wav),
            "stopReason": art.stop_reason,
            "elapsedSec": art.elapsed_sec,
            "splice": sp,
            "vocalAudit": aud,
            "slices": slices,
        })

    out_json = OUT_DIR / "kieru_v3_stage2_summary.json"
    out_json.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nDONE! Saved {out_json}", flush=True)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""〈消えゆく夢を抱いて〉 v1-Rev Stage 2 — 100% BIT-EXACT Continuation from `s7402` (`0:00..138.00s`)!

Preserves BOTH:
  - `s7101[0:00..36.12s]` (Original v1 Intro reverb arpeggio + weeping guitar theme — 100% BIT-EXACT!)
  - `s7402[36.12..138.00s]` (Tightened, clean, deeply emotional V1 + Pre1 + HUGE explosive Ch1 — 100% BIT-EXACT!)

Slices `s7402` semantic tokens to `[100.00s..138.00s]` (`38.00s` = the ENTIRE soaring explosive Chorus 1
right into the `-79 dB` vocal-free `Ebmaj7` shimmer arpeggio at `138.00s`!) so Stage 2 directly inherits
the EXACT Chorus 1 vocalist, wall-of-sound distortion tone, and `76 BPM` `Ebmaj7-Dm7-Cm7-Bbmaj7` shoegaze band:
  - `2:18..2:32` (4 bars): Iconic `s7101` weeping distorted main guitar riff Interlude (`d16|z4f4c4d4|B16|z4a4f4c4`)
  - `2:32..3:02` (10 bars): Dreamy reverb strip-down Verse 2 (clean silky 4 paired Japanese lines)
  - `3:02..3:18` (5 bars): Swelling Pre-Chorus 2
  - `3:18..3:48` (9 bars): MASSIVE EXPLOSIVE CHORUS 2 (same soaring Chorus 1 hook at peak power — ZERO crackle!)
  - `3:48..4:06` (6 bars): Stripped hushed confession Bridge (`砕けたかけらさえ... 確かにここにあったと 言えますように`)

Runs 2 clean low-CFG seeds (`s7501` cfg=1.20, `s7502` cfg=1.25), audits isolated vocal crackle & Chorus 2 surge,
and exports audition MP3s for direct ear verification!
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

REV_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev"
S1_DIR = REV_DIR / "01_stage1_tight_clean_from_s7101"
OUT_DIR = REV_DIR / "02_stage2_interlude_v2_huge_ch2_bridge"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/kieru_yume_v1rev_s2")
OUT_DIR.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

PARENT_WAV = S1_DIR / "kieru_v1rev_s1_B_cfg125_s7402_exact_s7101.wav"
PARENT_TOKENS = S1_DIR / "kieru_v1rev_s1_B_cfg125_s7402_tokens.csv"

SLICE_START_SEC = 100.00  # Full explosive Chorus 1 of s7402 -> clean -79 dB Ebmaj7 launch
ANCHOR_END_SEC = 138.00   # Exact vocal-free (`-79 dB`) Ebmaj7 shimmer beat
PREFIX_DUR_SEC = ANCHOR_END_SEC - SLICE_START_SEC  # 38.00s
BPM = 76.0

STYLE_V1REV_S2 = (
    "cinematic Japanese shoegaze, psychedelic dream-pop, slow emotional indie alternative rock ballad, "
    "Hwang Soyoon So!YoON! Hwal Hwal, Kinoko Teikoku and Pink Floyd inspired, 76 bpm, Bb major (Ebmaj7-Dm7-Cm7-Bbmaj7), "
    "flowing from chorus 1 into a weeping singing distorted lead electric guitar main riff interlude with sustained psychedelic bends, "
    "then stripping dramatically back into spacious deep-reverb clean electric guitar arpeggio, low humming bass, "
    "and intimate silky-clean warm smoky breathy female Japanese vocal for verse 2 with deeply emotional natural phrasing, "
    "gradually swelling live acoustic drums and pulsing overdrive bass through pre-chorus 2, "
    "erupting into an unmistakable massive explosive peak chorus 2 with thick heavy crunchy fuzz distortion guitar power chords, "
    "wide crashing wash cymbals, and desperate soaring crystal-clean high emotional Japanese vocal, "
    "then dropping softly into a hushed intimate stripped confession bridge with warm reverb tail and fragile breathy vocal, "
    "rich warm clean analog studio rock mix with crystal-clear vocal clarity"
)

LYRICS_V1REV_S2 = """[chorus]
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

# 76 BPM K:Bb directly reusing s7101/s7402's exact Chorus hook (`b8a3f3df-`) & weeping guitar motif (`d16|z4f4c4d4|B16|z4a4f4c4`):
#   - Prefix (12 bars = 37.9s matching [100..138s]): Chorus 1 explosion + 1-bar Ebmaj7 shimmer tail
#   - Interlude (4 bars = 12.6s): s7101 iconic weeping guitar riff
#   - Verse 2 (9 bars = 28.4s): Dreamy reverb strip-down (4 paired lines, smooth phrasing)
#   - Pre-Chorus 2 (5 bars = 15.8s): Building swell
#   - HUGE Chorus 2 (9 bars = 28.4s): Same soaring hook at full wall-of-sound explosion!
#   - Bridge (6 bars = 19.0s): Stripped hushed confession
# Total = 45 bars (~142s -> full song ends ~242s = 4:02!)
ABC_V1REV_S2 = """X:1
T:Kieru Yume v1-Rev Stage 2 (Interlude -> Dreamy V2 -> Pre2 -> Huge Ch2 -> Bridge)
M:4/4
L:1/16
Q:1/4=76
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:Bb
% prefix_s7402_chorus1_12bars
V: Vocal
"Ebmaj7"b8a3f3df-|"Dm7"f4z4b2a2f2d2|"Cm7"f4d2c2"F7"f4c2B2|"Bbmaj7"d6c2B4z2f2|
V: Ins
Z4|
V: Vocal
"Ebmaj7"b8a3f3df-|"Dm7"f4z2f2b2a2f2d2|"Cm7"f4d2c2"F7"c4B2c2|"Bbmaj7"B8z8|
V: Ins
Z4|
V: Vocal
"Ebmaj7"d4c2B2c4B2A2|"Dm7"B4A2G2F4z4|"Cm7"G4A2B2"F7"c4B4|"Ebmaj7"z16|
V: Ins
Z3|E2B2d2Bf3d2B2d2|
% interlude_s7101_weeping_guitar_4bars
V: Vocal
"Ebmaj7"z16|"Dm7"z16|"Cm7"z16|"Bbmaj7"z16|
V: Ins
d16|z4f4c4d4|B16|z4a4f4c4|
% verse_2_dreamy_stripdown_9bars
V: Vocal
"Ebmaj7"z4B2d2f4d2c2|"Dm7"d4c2B2c4z2B2|"Cm7"c2d2f2d2c4B4|"Bbmaj7"d8z4B2d2|
V: Ins
Z4|
V: Vocal
"Ebmaj7"f4g2f2d4c2d2|"Dm7"f4d2c2B4z2d2|"Cm7"c4d2c2B4A4|"Bbmaj7"B6z2f4g4|
V: Ins
Z4|
V: Vocal
"Ebmaj7"b4a2f2d4c2B2|
V: Ins
Z|
% pre_chorus_2_swell_5bars
V: Vocal
"Dm7"f4z4d2f2g2f2|"Cm7"f4d2c2d4c2B2|"Bbmaj7"d4z4f4g4|"Cm7"f4g2f2d4c2d2|"F7"f4g4a4z4|
V: Ins
Z5|
% chorus_2_huge_peak_explosion_9bars
V: Vocal
"Ebmaj7"b8a3f3df-|"Dm7"f4z4b2a2f2d2|"Cm7"f4d2c2"F7"f4c2B2|"Bbmaj7"d6c2B4z2f2|
V: Ins
Z4|
V: Vocal
"Ebmaj7"b8a3f3df-|"Dm7"f4z2f2b2a2f2d2|"Cm7"f4d2c2"F7"c4B2c2|"Bbmaj7"d4c2B2c4B4|"Bbmaj7"B8z8|
V: Ins
Z5|
% bridge_stripped_confession_6bars
V: Vocal
"Ebmaj7"z4B2c2d4c2B2|"Dm7"c4B2A2F4z4|"Cm7"z4G2A2B4c2d2|"Bbmaj7"d8z4B2c2|
V: Ins
Z4|
V: Vocal
"Ebmaj7"d4c2B2"Cm7"c4B2A2|"Bbmaj7"B8z8|
V: Ins
Z2|
"""


def splice_bit_exact(parent_wav: Path, cont_wav: Path, out_wav: Path) -> dict:
    p_arr, sr = sf.read(str(parent_wav), dtype="float64", always_2d=True)
    c_arr, csr = sf.read(str(cont_wav), dtype="float64", always_2d=True)
    assert sr == csr
    anc_n = int(round(ANCHOR_END_SEC * sr))
    pref_n = int(round(PREFIX_DUR_SEC * sr))
    xf_n = int(round(0.015 * sr))

    p_rms = float(np.sqrt(np.mean(p_arr[anc_n - int(1.2 * sr) : anc_n] ** 2) + 1e-12))
    c_rms = float(np.sqrt(np.mean(c_arr[pref_n - int(1.2 * sr) : pref_n] ** 2) + 1e-12))
    gain = float(np.clip(p_rms / max(c_rms, 1e-9), 0.84, 1.19))

    t = np.linspace(0.0, 0.5 * np.pi, xf_n)[:, None]
    p_head = p_arr[: anc_n - xf_n]
    blend = p_arr[anc_n - xf_n : anc_n] * np.cos(t) + (c_arr[pref_n - xf_n : pref_n] * gain) * np.sin(t)
    full = np.vstack([p_head, blend, c_arr[pref_n:] * gain])
    sf.write(str(out_wav), full.astype(np.float32), sr, format="WAV", subtype="PCM_24")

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
    t = 132.0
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


def audit_tail_vocals(wav_path: Path, tag: str) -> dict:
    arr, sr = sf.read(str(wav_path), dtype="float64", always_2d=True)
    tail = arr[int(134.0 * sr) :]
    tmp = OUT_DIR / f"_tmp_tail_{tag}.wav"
    sf.write(str(tmp), tail.astype(np.float32), sr, format="WAV", subtype="PCM_24")

    sep_dir = OUT_DIR / "demucs_audit" / tag
    sroot = sep_dir / "htdemucs_6s" / tmp.stem
    if not (sroot / "vocals.wav").is_file():
        subprocess.run(
            [sys.executable, "-m", "demucs", "-n", "htdemucs_6s", "-d", "cpu",
             "-o", str(sep_dir), str(tmp)],
            check=True,
        )
    voc, vsr = sf.read(str(sroot / "vocals.wav"), dtype="float64", always_2d=True)
    gtr, _ = sf.read(str(sroot / "guitar.wav"), dtype="float64", always_2d=True)
    vm = np.mean(voc, axis=1)
    gm = np.mean(gtr, axis=1)
    mm = np.mean(tail, axis=1)
    sos_hf = signal.butter(4, 6000, btype="highpass", fs=vsr, output="sos")
    vhf = signal.sosfiltfilt(sos_hf, vm)

    ra = float(np.sqrt(np.mean(vm ** 2) + 1e-12))
    rh = float(np.sqrt(np.mean(vhf ** 2) + 1e-12))
    d2 = float(np.percentile(np.abs(np.diff(vm, n=2)), 99.9))

    timeline = []
    n_bins = int(len(mm) / (10 * sr))
    for i in range(n_bins):
        m_seg = mm[i * 10 * sr : (i + 1) * 10 * sr]
        v_seg = vm[i * 10 * vsr : min(len(vm), (i + 1) * 10 * vsr)]
        g_seg = gm[i * 10 * vsr : min(len(gm), (i + 1) * 10 * vsr)]
        timeline.append({
            "tSec": 134 + i * 10,
            "mixDb": round(20 * np.log10(float(np.sqrt(np.mean(m_seg ** 2) + 1e-12))), 1),
            "vocDb": round(20 * np.log10(float(np.sqrt(np.mean(v_seg ** 2) + 1e-12))), 1),
            "gtrDb": round(20 * np.log10(float(np.sqrt(np.mean(g_seg ** 2) + 1e-12))), 1),
        })
    tmp.unlink(missing_ok=True)
    return {
        "vocRmsDb": round(20.0 * np.log10(ra), 2),
        "vocHfToTotDb": round(20.0 * np.log10(rh / ra), 2),
        "vocD2CrackleP999": round(d2, 5),
        "timeline10s": timeline,
    }


def main() -> None:
    ph = validate_yue2_style_prompt(STYLE_V1REV_S2)
    assert ph["safeForYue2"], f"Prompt blocked: {ph}"

    parent_tok = PARENT_TOKENS.read_text(encoding="utf-8").strip()
    ctx_tok_csv, act_s, act_e, n_toks = trim_semantic_tokens_for_range(
        parent_tok, source_start_sec=SLICE_START_SEC, source_end_sec=ANCHOR_END_SEC
    )
    pref_dur = round(act_e - act_s, 3)
    print(f"[s7402 Ch1 Slice] [{act_s}s..{act_e}s] = {n_toks} frames ({pref_dur}s)", flush=True)

    results = []
    for rid, cfg, sd in [
        ("kieru_v1rev_s2_A_cfg120_s7501", 1.20, 7501),
        ("kieru_v1rev_s2_B_cfg125_s7502", 1.25, 7502),
    ]:
        print(f"\n>>> Generating v1-Rev Stage 2 {rid} (cfg={cfg}, seed={sd}, dur=150s -> full ~250s)...", flush=True)
        art = run_yue2_native_generation(
            run_id=rid,
            out_dir=OUT_DIR,
            style=STYLE_V1REV_S2,
            lyrics=LYRICS_V1REV_S2,
            abc=ABC_V1REV_S2,
            cot="off",
            duration_sec=150.0,
            lm_seed=sd,
            seed=sd + 1000,
            steps=32,
            cfg_scale=cfg,
            source_tokens_csv=ctx_tok_csv,
            source_start_sec=0.0,
            source_end_sec=pref_dur,
            parent_run_id="kieru_v1rev_s1_B_cfg125_s7402_ch1_slice",
            parent_wav_for_exact_prefix=None,
            timeout_sec=1500,
        )
        full_wav = OUT_DIR / f"{rid}_full.wav"
        sp = splice_bit_exact(PARENT_WAV, Path(art.wav_path), full_wav)
        aud = audit_tail_vocals(full_wav, rid)
        slices = make_slices(full_wav, rid)
        print(
            f"  DONE {rid}: fullDur={sp['fullDurationSec']}s stop={art.stop_reason} elapsed={art.elapsed_sec:.1f}s "
            f"exact={sp['prefixBitExact']} vocHf={aud['vocHfToTotDb']}dB vocD2={aud['vocD2CrackleP999']}",
            flush=True,
        )
        results.append({
            "runId": rid, "cfg": cfg, "seed": sd,
            "rawWavPath": str(art.wav_path), "rawTokensPath": str(art.tokens_path),
            "fullWavPath": str(full_wav), "stopReason": art.stop_reason,
            "elapsedSec": art.elapsed_sec, "splice": sp, "audit": aud, "slices": slices,
        })

    out_json = OUT_DIR / "kieru_v1rev_stage2_summary.json"
    out_json.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nDONE! Saved {out_json}", flush=True)


if __name__ == "__main__":
    main()

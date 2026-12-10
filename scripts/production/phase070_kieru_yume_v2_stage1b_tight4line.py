#!/usr/bin/env python3
"""〈消えゆく夢を抱いて〉 v2 Stage 1b — Tight 4-Line Natural Japanese Prosody & Bookend '몽글몽글' Cloud Intro
(~1:50 total: Bookend Cloud Intro -> 4-line V1 -> Pre1 -> Explosive Ch1 -> Iconic Main Guitar Riff Interlude).

Key fix over Stage 1a:
  - Keeps user's EXACT 4 paired Verse 1 lines (NOT split into 8 lines!), cutting Verse 1 from 72s -> ~28s
    and restoring natural flowing Japanese clause prosody ('운율') inspired by Utada Hikaru ('First Love')!
  - Opens with a dreamy warm hazy '몽글몽글' vintage Mellotron / soft Rhodes / hazy analog cloud Intro
    + shimmering reverb guitar arpeggio + low humming bass so the final vocal-free, guitar-free Outro
    creates true '수미상관' bookend symmetry!
  - Clean low CFG (`1.15` / `1.30`) prevents `>6 kHz` vocal crackle/buzz ("지지직") while reaching
    Chorus 1 Explosion around ~1:05-1:12 and finishing the pure-instrumental Interlude cleanly inside 120s!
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
    audit_audio_dynamic_arc,
    evaluate_production_quality_gate_v2,
    run_yue2_native_generation,
    validate_yue2_style_prompt,
)

OUT_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v2/02_stage1b_tight4line_bookend"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/kieru_yume_v2_s1b")
OUT_DIR.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

STYLE_S1B_A = (
    "cinematic Japanese shoegaze, psychedelic dream-rock, emotional indie alternative rock ballad, "
    "Kinoko Teikoku, So!YoON! Hwal Hwal, Yuragi and Pink Floyd rock band feel, 96 bpm, B minor and D major with bittersweet minor-four turns, "
    "tight focused arrangement: concise 14-second dreamy intro of warm hazy pillowy vintage mellotron flute pad, soft glowing Rhodes chords, "
    "warm low humming bass, and deep hall-reverb clean electric guitar arpeggio, "
    "crystal-clear silky warm studio condenser Japanese female lead vocal sitting cleanly in front of the mix, "
    "Utada Hikaru inspired deeply emotional heartfelt breathy legato delivery, natural continuous Japanese clause phrasing, and delicate vibrato in verse 1, "
    "acoustic drums and warm bass gradually swelling in pre-chorus 1, "
    "exploding powerfully in chorus 1 with thick warm tube-amp overdrive distortion electric guitar wall, crashing wash cymbals, "
    "and unmistakable clear unclipped soaring emotional high chest-voice vocal hook, "
    "flowing into a singing weeping distorted lead electric guitar main riff interlude, "
    "pristine clean mastered Tokyo analog studio sound with smooth warm high frequencies"
)

STYLE_S1B_B = (
    "dreamy Japanese shoegaze, psychedelic alt-rock ballad, So!YoON! Hwal Hwal and Kinoko Teikoku instrumental rock vibe, "
    "94 bpm, D major and B minor, "
    "concise atmospheric intro featuring soft hazy warm analog synth pad, dreamy pillowy vintage mellotron and warm Rhodes clouds, "
    "low humming bass, and subtle deep-reverb clean guitar arpeggio, "
    "pristine crystal-clear intimate Japanese female vocal with Utada Hikaru inspired soulful emotional warmth, smooth unclipped studio vocal clarity, "
    "flowing unbroken Japanese lyric prosody whispering tenderly in verse 1 and swelling passionately through pre-chorus 1, "
    "erupting unmistakably in chorus 1 with massive rich warm distortion rhythm guitars, deep bass, live crashing drums, and soaring clear emotional vocal, "
    "followed by a crying expressive distorted main guitar riff interlude, clean balanced analog studio rock master"
)

# EXACT USER 4-LINE VERSE 1 FORMAT (unsplit paired clauses -> natural Japanese prosody & tight ~28s Verse 1!)
# Furigana resolved cleanly: とんぼ, とき
LYRICS_S1B = """[intro]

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


def audit_vocal_crackle(wav_path: Path, rid: str) -> dict:
    sep_dir = OUT_DIR / f"voc_audit_{rid}"
    subprocess.run(
        [sys.executable, "-m", "demucs", "-n", "htdemucs", "--two-stems", "vocals", "-d", "cpu",
         "-o", str(sep_dir), str(wav_path)],
        check=True,
    )
    voc, sr = sf.read(str(sep_dir / "htdemucs" / wav_path.stem / "vocals.wav"), dtype="float64", always_2d=True)
    vm = np.mean(voc, axis=1)
    sos_hf = signal.butter(4, 6000, btype="highpass", fs=sr, output="sos")
    vhf = signal.sosfiltfilt(sos_hf, vm)
    rms_all = float(np.sqrt(np.mean(vm ** 2) + 1e-12))
    rms_hf = float(np.sqrt(np.mean(vhf ** 2) + 1e-12))
    hf_ratio = round(20.0 * float(np.log10(rms_hf / max(rms_all, 1e-12))), 2)
    d2_p999 = round(float(np.percentile(np.abs(np.diff(vm, n=2)), 99.9)), 5)
    return {
        "vocRmsDb": round(20.0 * float(np.log10(rms_all)), 2),
        "hfToTotDb": hf_ratio,
        "d2CrackleP999": d2_p999,
        "cleanVocalPass": bool(hf_ratio <= -15.5 and d2_p999 <= 0.18),
    }


def make_slices(wav_path: Path, prefix: str) -> list[str]:
    dur = sf.info(str(wav_path)).duration
    out = []
    t = 0.0
    idx = 1
    while t < dur - 0.5:
        ln = min(44.0, dur - t)
        mp3 = AUD_DIR / f"{prefix}_s{idx}_{int(t):03d}_{int(t+ln):03d}s.mp3"
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.2f}", "-t", f"{ln:.2f}",
             "-i", str(wav_path), "-ar", "22050", "-ac", "2", "-b:a", "64k", str(mp3)],
            check=True,
        )
        out.append(str(mp3))
        t += 40.0
        idx += 1
    return out


def main() -> None:
    for nm, st in [("A", STYLE_S1B_A), ("B", STYLE_S1B_B)]:
        ph = validate_yue2_style_prompt(st)
        assert ph["safeForYue2"], f"Prompt {nm} blocked: {ph}"
    print("[Pre-Flight] Both v2 Stage 1b prompts passed hygiene!", flush=True)

    results = []
    for rid, st, cfg, sd in [
        ("kieru_v2_s1b_A_cfg115_s8301", STYLE_S1B_A, 1.15, 8301),
        ("kieru_v2_s1b_B_cfg130_s8302", STYLE_S1B_B, 1.30, 8302),
    ]:
        print(f"\n>>> Running {rid} (4-line tight V1, cot=full, abc='', cfg={cfg}, dur_cap=122.0s)...", flush=True)
        art = run_yue2_native_generation(
            run_id=rid,
            out_dir=OUT_DIR,
            style=st,
            lyrics=LYRICS_S1B,
            abc="",
            cot="full",
            duration_sec=122.0,
            lm_seed=sd,
            seed=sd + 1000,
            steps=32,
            cfg_scale=cfg,
            timeout_sec=780,
        )
        wav_p = Path(art.wav_path)
        mp3s = make_slices(wav_p, rid)
        crackle = audit_vocal_crackle(wav_p, rid)
        a_out, sr = sf.read(str(wav_p), dtype="float64", always_2d=True)
        dur = len(a_out) / float(sr)
        dyn = audit_audio_dynamic_arc(
            a_out, sr,
            {
                "intro": (0.2, min(16.0, dur * 0.16)),
                "verse1": (min(16.0, dur * 0.16), min(46.0, dur * 0.42)),
                "pre1": (min(46.0, dur * 0.42), min(64.0, dur * 0.58)),
                "chorus1": (min(64.0, dur * 0.58), min(96.0, dur * 0.84)),
                "interlude": (min(96.0, dur * 0.84), max(1.0, dur - 0.5)),
            },
        )
        qg = evaluate_production_quality_gate_v2(
            wav_p, expected_bpm=95.0, bar_chords=["D", "Bm", "G", "Gm"] * 12, start_offset_sec=0.10, is_full_mix=True
        )
        results.append({
            "runId": rid,
            "cfgScale": cfg,
            "artifact": art.to_dict(),
            "auditionMp3s": mp3s,
            "vocalCrackleAudit": crackle,
            "dynamicArc": dyn,
            "qualityGateV2": qg,
        })
        print(
            f"  DONE {rid}: dur={art.duration_sec}s elapsed={art.elapsed_sec}s stop={art.stop_reason} "
            f"audioInt={qg['pillars']['audioIntegrity']['status']} "
            f"VOC_CLEAN[hf/tot={crackle['hfToTotDb']}dB d2={crackle['d2CrackleP999']} pass={crackle['cleanVocalPass']}] "
            f"dynRange={dyn['sectionRmsRangeDb']}dB",
            flush=True,
        )

    (OUT_DIR / "kieru_v2_s1b_report.json").write_text(
        json.dumps(results, indent=2, ensure_ascii=False, default=lambda o: bool(o) if isinstance(o, np.bool_) else float(o))
    )
    print("\n=== KIERU YUME V2 STAGE 1B COMPLETE ===", flush=True)


if __name__ == "__main__":
    main()

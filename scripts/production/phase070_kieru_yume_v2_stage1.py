#!/usr/bin/env python3
"""〈消えゆく夢を抱いて〉 v2 Stage 1 — Tight-Paced Clean Vocal Body Part 1 (~1:50, 92 BPM):
  - 0:00..0:15  Bookend ('수미상관') Intro: warm dreamy hazy '몽글몽글' vintage Mellotron & soft Rhodes clouds
                layered with deep-reverb clean electric guitar arpeggio & low humming bass
  - 0:15..0:46  Verse 1: Utada Hikaru inspired silky, crystal-clear, heartfelt Japanese female vocal
                with natural unbroken Japanese clause prosody ('운율') — ZERO crackle/buzz!
  - 0:46..1:02  Pre-Chorus 1: Drums & warm bass gradually swelling, aching emotional breath-to-chest lift
  - 1:02..1:30  Chorus 1: Massive warm tube-amp distortion guitar wall + crashing cymbals + clear soaring belt
  - 1:30..1:52  Interlude: Iconic weeping distorted main electric guitar riff theme (clean zero-vocal Stage 2 anchor!)

Runs 2 clean low-CFG seeds (`s8201` cfg=1.0 single-pass ultra-clean & `s8202` cfg=1.35) with automatic
CPU Demucs vocal crackle check (`hf>6k/tot` & `d2_p999`) + MP3 slices for mandatory direct ear audit!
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

OUT_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v2/01_stage1_intro_to_interlude"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/kieru_yume_v2_s1")
OUT_DIR.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

STYLE_S1_A = (
    "cinematic Japanese shoegaze, psychedelic dream-rock, emotional indie alternative rock ballad, "
    "Kinoko Teikoku, Yuragi, So!YoON! Hwal Hwal and Pink Floyd instrumental rock style, 92 bpm, D major and B minor, "
    "opens with a concise 12-second dreamy intro of warm hazy pillowy vintage mellotron flute pad, soft warm Rhodes chords, "
    "reverb clean electric guitar arpeggio, and low warm humming bass, "
    "crystal-clear silky warm studio condenser Japanese female lead vocal sitting cleanly in front of the mix, "
    "Utada Hikaru inspired deeply emotional heartfelt breathy legato delivery, natural flowing Japanese phrasing, and tender vibrato in intimate verse 1, "
    "steady live acoustic drums and pulsing bass building through pre-chorus 1, "
    "exploding dramatically in chorus 1 with thick warm tube-amp distortion electric guitar power chords, crashing wash cymbals, "
    "and powerful clear unclipped soaring chest-voice Japanese vocal hook, "
    "followed immediately by an iconic singing weeping distorted lead electric guitar riff interlude with expressive bends, "
    "pristine clean high-fidelity studio master with smooth warm top end"
)

STYLE_S1_B = (
    "atmospheric Japanese shoegaze, dreamy psychedelic alt-rock ballad, So!YoON! Hwal Hwal and Kinoko Teikoku rock band feel, "
    "90 bpm, B minor and D major with bittersweet minor-four chord turns, "
    "concise dreamy intro featuring warm soft hazy analog synth and mellotron clouds, gentle warm electric piano, shimmering reverb guitar arpeggio, and warm low bass, "
    "pristine crystal-clear intimate Japanese female vocal with Utada Hikaru inspired soulful warmth, silky unclipped studio vocal clarity, "
    "natural unbroken Japanese lyric prosody, hushed vulnerable whisper in verse 1 swelling passionately through pre-chorus 1, "
    "erupting into an unmistakable anthemic chorus 1 with rich warm overdrive distortion rhythm guitars, deep bass, live rock drums, and soaring clear emotional vocal, "
    "leading directly into a crying sustained melodic electric guitar riff interlude, clean polished Tokyo studio rock mix"
)

# Exact user Japanese lyrics (Intro -> V1 -> Pre1 -> Ch1 -> Interlude, clean natural clause breaks!)
LYRICS_S1 = """[intro]

[verse]
深いモニターばかり見つめていた
ひび割れているとも気づかずに
冷たい光に閉じ込められ
心まで鈍くなってゆくよ
とんぼが消えてゆく
いつの間にかそんなときが来たんだ
どうして消えゆく夢ばかり
追いかけてしまうのだろう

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
    for nm, st in [("A", STYLE_S1_A), ("B", STYLE_S1_B)]:
        ph = validate_yue2_style_prompt(st)
        assert ph["safeForYue2"], f"Prompt {nm} blocked: {ph}"
    print("[Pre-Flight] Both v2 Stage 1 prompts passed hygiene!", flush=True)

    results = []
    for rid, st, cfg, sd in [
        ("kieru_v2_s1_A_cfg10_s8201", STYLE_S1_A, 1.0, 8201),
        ("kieru_v2_s1_B_cfg135_s8202", STYLE_S1_B, 1.35, 8202),
    ]:
        print(f"\n>>> Running {rid} (cot=full, abc='', cfg={cfg}, dur_cap=122.0s)...", flush=True)
        art = run_yue2_native_generation(
            run_id=rid,
            out_dir=OUT_DIR,
            style=st,
            lyrics=LYRICS_S1,
            abc="",  # Autonomous YuE2 CoT songwriting -> natural Japanese clause prosody!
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
                "verse1": (min(16.0, dur * 0.16), min(48.0, dur * 0.44)),
                "pre1": (min(48.0, dur * 0.44), min(66.0, dur * 0.60)),
                "chorus1": (min(66.0, dur * 0.60), min(96.0, dur * 0.85)),
                "interlude": (min(96.0, dur * 0.85), max(1.0, dur - 0.5)),
            },
        )
        qg = evaluate_production_quality_gate_v2(
            wav_p, expected_bpm=92.0, bar_chords=["D", "Bm", "G", "Gm"] * 12, start_offset_sec=0.10, is_full_mix=True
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

    (OUT_DIR / "kieru_v2_s1_report.json").write_text(
        json.dumps(results, indent=2, ensure_ascii=False, default=lambda o: bool(o) if isinstance(o, np.bool_) else float(o))
    )
    print("\n=== KIERU YUME V2 STAGE 1 COMPLETE ===", flush=True)


if __name__ == "__main__":
    main()

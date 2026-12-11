#!/usr/bin/env python3
"""〈消えゆく夢を抱いて〉 v1-Rev Stage 3A & 3B — Built 100% Inside Original `v1` (`s7101`, 76 BPM, Bb major)!

  - Stage 3A (Explosive Psychedelic Guitar Solo, ~50s, ZERO vocals):
      Anchored directly on `s7501`'s Bridge climax (`raw [121.20s..141.20s]` = full-song `221.20s..241.20s`,
      right on the exact `-82.6 dB` beat after "確かにここにあったと 言えますように"!).
      Escalates `s7101`'s exact `76 BPM` `Ebmaj7-Dm7-Cm7-Bbmaj7` weeping psychedelic guitar theme
      (`d16|z4f4c4d4|B16|z4a4f4c4`) into a continuous 50-second screaming, crying, soaring Big Muff
      fuzz & distortion guitar solo climax over pounding live rock drums & wash cymbals!
  - Stage 3B (Vocal-Free, Guitar-Free Warm "몽글몽글" Bookend Outro `수미상관`, ~32s):
      Plays `s7101_score.abc`'s EXACT `0:00-0:12` Intro arpeggio notes:
        `"Ebmaj7" E2B2d2Bf3d2B2d2 | "Dm7" D2A2c2Af3c2A2c2 | "Cm7" C2G2B2Ge3B2G2B2 | "Bbmaj7" B,2F2A2Fd3A2F4`
      using ONLY warm, pillowy, hazy Fender Rhodes electric piano + vintage analog Mellotron pad clouds
      (ZERO guitar, ZERO vocals, ZERO drums!) — checked via CPU `htdemucs_6s` + chroma key verification!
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
    validate_yue2_style_prompt,
)

REV_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev"
S2_DIR = REV_DIR / "02_stage2_interlude_v2_huge_ch2_bridge"
OUT_SOLO = REV_DIR / "03_stage3a_explosive_guitar_solo"
OUT_OUTRO = REV_DIR / "04_stage3b_hazy_bookend_outro"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/kieru_yume_v1rev_s3")
OUT_SOLO.mkdir(parents=True, exist_ok=True)
OUT_OUTRO.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

S2_RAW_TOKENS = S2_DIR / "kieru_v1rev_s2_A_cfg120_s7501_tokens.csv"
# s7501 raw starts at full-song 100.00s -> full-song 241.20s = raw 141.20s!
SOLO_CTX_START_RAW = 121.20
SOLO_CTX_END_RAW = 141.20
SOLO_PREFIX_DUR = SOLO_CTX_END_RAW - SOLO_CTX_START_RAW  # 20.00s

STYLE_SOLO = (
    "pure instrumental explosive psychedelic rock electric guitar solo climax, "
    "Hwang Soyoon So!YoON! Hwal Hwal, Pink Floyd David Gilmour and Kinoko Teikoku inspired, "
    "76 bpm, Bb major (Ebmaj7-Dm7-Cm7-Bbmaj7), "
    "erupting straight out of the emotional bridge with a thunderous live drum fill, massive crushing wall of thick warm "
    "Big Muff shoegaze fuzz distortion rhythm guitars, deep bass, and crashing wash cymbals, "
    "fronted by a long continuous weeping screaming expressive distorted lead electric guitar solo "
    "with dramatic crying sustained high pitch bends, rich emotional vibrato, soaring upper-octave feedback climax, "
    "and surging raw psychedelic intensity building powerfully from weeping theme to full roaring explosion, "
    "pure instrumental live analog studio rock band"
)

STYLE_WARM_BOOKEND_OUTRO = (
    "pure solo instrumental soft warm Fender Rhodes electric piano and gentle warm analog Mellotron pad clouds, "
    "dreamy hazy pillowy reverb lullaby bookend outro, Hwang Soyoon Hwal Hwal and Ryuichi Sakamoto dreamy warm keyboard aesthetic, "
    "slow floating 76 bpm Bb major (Ebmaj7-Dm7-Cm7-Bbmaj7) bittersweet nostalgic broken arpeggio and soft sustained warm chords, "
    "intimate soft felt-like warm electric piano tone bathed in lush misty hall reverb, "
    "peaceful melancholic afterglow gradually slowing and fading into quiet silence"
)

LYRICS_SOLO = """[bridge]
とんぼを追いかけた あの夏の記憶のように
確かにここにあったと 言えますように

[instrumental]
"""

LYRICS_OUTRO = """[outro]
"""

# 76 BPM K:Bb directly continuing s7501 Bridge climax (6 bars ~19s) -> 16 bars (~50.5s) EXPLOSIVE GUITAR SOLO
# Escalating s7101's exact weeping guitar theme (`d16|z4f4c4d4|B16|z4a4f4c4`) up an octave into screaming climax!
ABC_SOLO = """X:1
T:Kieru Yume v1-Rev 50s Explosive Psychedelic Guitar Solo (76 BPM, Bb major)
M:4/4
L:1/16
Q:1/4=76
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:Bb
% prefix_bridge_tail_6bars
V: Vocal
"Ebmaj7"z4B2c2d4c2B2|"Dm7"c4B2A2F4z4|"Cm7"z4G2A2B4c2d2|"Bbmaj7"d8z4B2c2|
V: Ins
Z4|
V: Vocal
"Ebmaj7"d4c2B2"Cm7"c4B2A2|"Bbmaj7"B8z8|
V: Ins
Z2|
% solo_wave1_weeping_s7101_motif_8bars
V: Vocal
"Ebmaj7"z16|"Dm7"z16|"Cm7"z16|"Bbmaj7"z16|
V: Ins
d16|z4f4c4d4|B16|z4a4f4c4|
V: Vocal
"Ebmaj7"z16|"Dm7"z16|"Cm7"z16|"Bbmaj7"z16|
V: Ins
d12f2g2|a8f4d4|g8f4d4|f12a4|
% solo_wave2_screaming_high_explosion_8bars
V: Vocal
"Ebmaj7"z16|"Dm7"z16|"Cm7"z16|"Bbmaj7"z16|
V: Ins
b12a2b2|c'8a4f4|g12b2g2|f8d4f4|
V: Vocal
"Ebmaj7"z16|"Dm7"z16|"Cm7"z8"F7"z8|"Bbmaj7"z16|
V: Ins
d'12c'2b2|c'8a4f4|g8a4c'4|b16|
"""

# Exact `s7101_score.abc` 0:00-0:12 Intro arpeggio notes played on warm pillowy Rhodes + Mellotron Pad clouds!
ABC_BOOKEND_OUTRO = """X:1
T:Kieru Yume v1-Rev Warm Hazy Bookend Outro (Exact s7101 0:00 Ebmaj7-Dm7-Cm7-Bbmaj7 Intro)
M:4/4
L:1/16
Q:1/4=76
K:Bb
V:1 name="Rhodes"
"Ebmaj7"E2B2d2Bf3d2B2d2 | "Dm7"D2A2c2Af3c2A2c2 | "Cm7"C2G2B2Ge3B2G2B2 | "Bbmaj7"B,2F2A2Fd3A2F4 |
"Ebmaj7"E2B2d2Bf3d2B2d2 | "Dm7"D2A2c2Af3c2A2c2 | "Cm7"C2G2B2Ge3B2G2B2 | "Bbmaj7"B,2F2A2Fd3A2F4 |
"Ebmaj7"E4B4d4f4 | "Bbmaj7"B,16 |
V:2 name="WarmPad"
"Ebmaj7"E,16 | "Dm7"D,16 | "Cm7"C,16 | "Bbmaj7"B,,16 |
"Ebmaj7"E,16 | "Dm7"D,16 | "Cm7"C,16 | "Bbmaj7"B,,16 |
"Ebmaj7"E,16 | "Bbmaj7"B,,16 |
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


def top_chroma(wav_path: Path, t0: float = 2.0, t1: float = 20.0) -> list[tuple[str, float]]:
    arr, sr = sf.read(str(wav_path), dtype="float32", always_2d=True)
    m = np.mean(arr[int(t0 * sr) : min(len(arr), int(t1 * sr))], axis=1)
    ch = np.mean(librosa.feature.chroma_cqt(y=m, sr=sr), axis=1)
    names = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
    return sorted([(names[i], round(float(ch[i]), 2)) for i in range(12)], key=lambda x: -x[1])[:5]


def make_mp3(wav_path: Path, mp3_path: Path, ss: float = 0.0, dur: float | None = None) -> str:
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{ss:.2f}"]
    if dur is not None:
        cmd += ["-t", f"{dur:.2f}"]
    cmd += ["-i", str(wav_path), "-ar", "22050", "-ac", "2", "-b:a", "64k", str(mp3_path)]
    subprocess.run(cmd, check=True)
    return str(mp3_path)


def main() -> None:
    for nm, st in [("SOLO", STYLE_SOLO), ("OUTRO", STYLE_WARM_BOOKEND_OUTRO)]:
        ph = validate_yue2_style_prompt(st)
        assert ph["safeForYue2"], f"Prompt {nm} blocked: {ph}"

    s2_tok = S2_RAW_TOKENS.read_text(encoding="utf-8").strip()
    ctx_tok_csv, act_s, act_e, n_toks = trim_semantic_tokens_for_range(
        s2_tok, source_start_sec=SOLO_CTX_START_RAW, source_end_sec=SOLO_CTX_END_RAW
    )
    pref_dur = round(act_e - act_s, 3)
    print(f"[Bridge Context Slice] raw [{act_s}s..{act_e}s] = {n_toks} frames ({pref_dur}s)", flush=True)

    solo_rows = []
    for rid, cfg, sd in [
        ("kieru_v1rev_s3a_solo_A_cfg16_s7601", 1.60, 7601),
        ("kieru_v1rev_s3a_solo_B_cfg18_s7602", 1.80, 7602),
    ]:
        print(f"\n>>> Generating v1-Rev Stage 3A Solo {rid} (cfg={cfg}, seed={sd}, dur=70s -> 50s solo)...", flush=True)
        art = run_yue2_native_generation(
            run_id=rid,
            out_dir=OUT_SOLO,
            style=STYLE_SOLO,
            lyrics=LYRICS_SOLO,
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
            parent_run_id="kieru_v1rev_s2_A_bridge_slice",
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
        ("kieru_v1rev_s3b_outro_A_s7701", 1.35, 7701),
        ("kieru_v1rev_s3b_outro_B_s7702", 1.40, 7702),
        ("kieru_v1rev_s3b_outro_C_s7703", 1.30, 7703),
    ]:
        print(f"\n>>> Generating v1-Rev Stage 3B Bookend Outro {rid} (cfg={cfg}, seed={sd})...", flush=True)
        art = run_yue2_native_generation(
            run_id=rid,
            out_dir=OUT_OUTRO,
            style=STYLE_WARM_BOOKEND_OUTRO,
            lyrics=LYRICS_OUTRO,
            abc=ABC_BOOKEND_OUTRO,
            cot="off",
            duration_sec=34.0,
            lm_seed=sd,
            seed=sd + 1000,
            steps=32,
            cfg_scale=cfg,
            timeout_sec=600,
        )
        wav = Path(art.wav_path)
        stems = audit_stems(wav, OUT_OUTRO, rid, t0=1.0, t1=max(2.0, art.duration_sec - 1.0))
        ch = top_chroma(wav)
        mp3 = make_mp3(wav, AUD_DIR / f"{rid}.mp3", ss=0.0)
        clean_pass = bool(stems["vocals"] < -55.0 and stems["guitar"] < -38.0 and stems["drums"] < -50.0)
        print(f"  OUTRO {rid}: dur={art.duration_sec}s stop={art.stop_reason} clean={clean_pass} chroma={ch} stems={stems}", flush=True)
        outro_rows.append({
            "runId": rid, "wavPath": str(wav), "durationSec": art.duration_sec,
            "stopReason": art.stop_reason, "cleanPass": clean_pass,
            "topChroma": ch, "outroStemsDb": stems, "slices": [mp3],
        })

    summary = {"soloPrefixDurSec": pref_dur, "stage3aSolos": solo_rows, "stage3bOutros": outro_rows}
    out_json = REV_DIR / "kieru_v1rev_stage3_summary.json"
    out_json.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nDONE! Saved {out_json}", flush=True)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""〈消えゆく夢を抱いて〉 v2 Stage 3 — Dedicated Two-Part Pure-Instrumental Finale:
  - Stage 3A (`s8501` cfg=1.6, `s8502` cfg=1.8):
    Anchored SAMPLE-EXACT at `s8401` `231.40s` (3:51.4, right after Bridge climax "光を放って—")
    -> ~50 SECONDS (19-20 bars @ 92 BPM, K:A) OF MASSIVE, EXPLOSIVE, WEEPING -> ROARING PSYCHEDELIC
       ELECTRIC GUITAR SOLO (ZERO vocals!), ending on a monumental crashing Amaj7 chord ring-out!
  - Stage 3B (`s8601` cfg=1.4, `s8602` cfg=1.6):
    Dedicated ~34-SECOND VOCAL-FREE, GUITAR-FREE WARM DREAMY "몽글몽글" CLOUDY BOOKEND OUTRO ('수미상관'):
    Plays the EXACT `0:00` Intro `Dmaj7 -> Amaj7` melody (`s8301_score.abc` lines 13 & 112!) re-imagined on
    soft felt piano, warm glowing Rhodes/Wurlitzer, hazy vintage Mellotron flute clouds & warm analog pads
    (ZERO guitar, ZERO vocals, ZERO rock drums!) fading peacefully into warm silence (`natural_eos_stop_token`)!

Audits BOTH Stage 3A (guitar prominence & zero vocals) and Stage 3B (zero vocals & zero guitar, warm keys/clouds!)
via CPU `htdemucs_6s`, and slices MP3s for mandatory direct ear audition before final bloom assembly!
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
    audit_instrumental_session_pocket,
    run_yue2_native_generation,
    validate_yue2_style_prompt,
)

S2_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v2/03_stage2_ch1_to_bridge"
OUT_3A = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v2/04_stage3a_explosive_guitar_solo"
OUT_3B = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v2/05_stage3b_cloudy_bookend_outro"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/kieru_yume_v2_s3")
for d in (OUT_3A, OUT_3B, AUD_DIR):
    d.mkdir(parents=True, exist_ok=True)

S2_OFFSET = 70.360
SEG_SLICE_START = 140.16  # full_t = 210.52s (~20.9s = exact 8 bars before 231.40s!)
SEG_ANCHOR_END  = 161.04  # full_t = 231.40s (right after Bridge peak "光を放って—", 1.32s before EOS!)
FULL_ANCHOR_END = round(S2_OFFSET + SEG_ANCHOR_END, 3)  # 231.40s
BPM = 92.0

# Stage 3A: Pure Instrumental Long Explosive Psychedelic Electric Guitar Solo (~50s, ZERO vocals!)
STYLE_3A_SOLO = (
    "pure instrumental Japanese shoegaze and psychedelic alternative rock climax, So!YoON! Hwal Hwal, Kinoko Teikoku and David Gilmour Pink Floyd style, "
    "92 bpm, A major (Dmaj7-E-C#m7-F#m7-Bm7-E-Amaj7), "
    "monumental long explosive emotional psychedelic electric guitar solo front and center in the mix, "
    "starting with weeping long sustained overdrive lead guitar bends and glowing feedback, "
    "climbing passionately into soaring high-octave crying guitar wails, expressive bluesy vibrato, and cascading double-tracked psychedelic rock lead phrases "
    "exploding at peak cathartic intensity over thunderous crashing live rock drums, roaring warm distortion rhythm guitars, and massive deep bass, "
    "resolving on a huge soaring final crash cymbal and warm sustaining Amaj7 feedback chord ring-out, "
    "pristine clean mastered analog rock studio mix"
)

# Exact 28-bar ABC (8 prefix bars matching [210.52..231.40s] + 20 FULL BARS = 52.2s EXPLOSIVE GUITAR SOLO!)
ABC_3A_SOLO_28 = """X:1
T:Kieru Yume v2 Stage 3A — Long Explosive 50s Psychedelic Guitar Solo (K:A, 92 BPM)
M:4/4
L:1/16
Q:1/4=92
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:A
% bridge_prefix_8bars
V: Vocal
"Dmaj7"z2A2c2e2c4B2A2|"C#m7"B4z4G2A2B4|"Bm7"z2F2A2c2B4A2F2|"Amaj7"A8z8|
V: Ins
Z4|
V: Vocal
"Dmaj7"z2c2e2f2e4c2B2|"C#m7"c4z4G2A2B4|"Bm7"z2F2A2c2B4A2G2|"E"B8z8|
V: Ins
Z4|
% solo_wave1_weeping_sustain
V: Vocal
"Dmaj7"z16|"E"z16|"C#m7"z16|"F#m7"z16|
V: Ins
f12a2b2|c'8b4a4|g12e2g2|a12z4|
V: Vocal
"Bm7"z16|"E"z16|"Amaj7"z16|"A"z16|
V: Ins
d'12c'2b2|b8a4g4|e12f2a2|c'12z4|
% solo_wave2_soaring_cry
V: Vocal
"Dmaj7"z16|"E"z16|"C#m7"z16|"F#m7"z16|
V: Ins
f'12e'2c'2|e'8d'4b4|c'10b2a2g2|a8f4a2c'2|
V: Vocal
"Bm7"z16|"E"z16|"Amaj7"z16|"E"z16|
V: Ins
d'8f'4e'4|e'10d'2c'2b2|c'8a4e4|b8e'8|
% solo_wave3_explosive_catharsis_and_crash
V: Vocal
"Dmaj7"z16|"E"z16|"C#m7"z16|"Amaj7"z16|
V: Ins
f'8e'4f'4|g'8f'4e'4|e'8c'4b4|a16|
"""

LYRICS_3A = """[bridge]
砕けたかけらさえ 光を放っているよ

[solo]
"""

# Stage 3B: Dedicated Vocal-Free, Guitar-Free Warm Dreamy "몽글몽글" Bookend Outro ('수미상관' with 0:00 Intro!)
STYLE_3B_CLOUDY_OUTRO = (
    "warm dreamy pillowy nostalgic ambient keyboard instrumental outro, gentle lo-fi cinematic lullaby afterglow, "
    "92 bpm, A major (Dmaj7 to Amaj7), "
    "soft intimate muted felt piano and warm glowing vintage Fender Rhodes and Wurlitzer electric piano playing dreamy warm chords, "
    "hazy floating vintage mellotron flute and soft celesta music-box shimmer clouds, "
    "velvety warm analog synth pad swells and gentle deep warm sub-tone pillowy resonance, "
    "slow tender tranquil instrumental resolution slowing gently and fading peacefully into warm ethereal hall reverb silence, "
    "pristine ultra-clean warm analog studio mix"
)

# Exact 12-bar (~32-36s) ABC playing `s8301`'s EXACT 0:00 Intro `Dmaj7 -> Amaj7` melody (lines 13 & 112!)
# so Intro (0:00) and Outro (4:40-5:12) form true musical '수미상관' (bookend symmetry) on warm cloudy keys!
ABC_3B_OUTRO_12 = """X:1
T:Kieru Yume v2 Stage 3B — Dreamy Cloudy Bookend Outro (Exact Intro Dmaj7-Amaj7 Motif, K:A, 92 BPM)
M:4/4
L:1/16
Q:1/4=92
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:A
% outro_bookend_clouds
V: Vocal
"Dmaj7"z16|"Dmaj7"z16|"Amaj7"z16|"Amaj7"z16|
V: Ins
z2F2A2e4c4B2-|B2c4G4A4E2|z2C2E2B4G4E2-|E2C2E2G4A2B2A2|
V: Vocal
"Dmaj7"z16|"Dmaj7"z16|"Amaj7"z16|"Amaj7"z16|
V: Ins
z2F2A2e4c4B2-|B2c4G4A4E2|z2C2E2B4G4E2-|E2C2E2G4A4|
V: Vocal
"Dmaj7"z16|"Dmaj7"z16|"Amaj7"z16|"Amaj7"z16|
V: Ins
F4A4e8|c4B4A8|C4E4A8|A16|
"""

LYRICS_3B = """[instrumental]
"""


def db_rms(x: np.ndarray) -> float:
    return round(float(20.0 * np.log10(np.sqrt(np.mean(x ** 2) + 1e-12) + 1e-12)), 2)


def audit_6stem_window(wav_path: Path, out_dir: Path, rid: str, start_sec: float, end_sec: float) -> dict:
    a, sr = sf.read(str(wav_path), dtype="float64", always_2d=True)
    dur = len(a) / float(sr)
    s0 = max(0, int(min(start_sec, max(0.0, dur - 5.0)) * sr))
    s1 = int(min(end_sec, dur) * sr)
    clip_p = out_dir / f"{rid}_clip.wav"
    sf.write(str(clip_p), a[s0:s1].astype(np.float32), sr, subtype="PCM_24")
    sep_dir = out_dir / f"stems6_{rid}"
    subprocess.run(
        [sys.executable, "-m", "demucs", "-n", "htdemucs_6s", "-d", "cpu", "-o", str(sep_dir), str(clip_p)],
        check=True,
    )
    sroot = sep_dir / "htdemucs_6s" / clip_p.stem
    st_db = {}
    gtr_arr = None
    gsr = 44100
    for nm in ("drums", "bass", "guitar", "piano", "other", "vocals"):
        arr, gsr = sf.read(str(sroot / f"{nm}.wav"), dtype="float64", always_2d=True)
        st_db[nm] = db_rms(arr)
        if nm == "guitar":
            gtr_arr = arr
    return {
        "windowSec": [round(s0 / sr, 2), round(s1 / sr, 2)],
        "stemsRmsDbfs": st_db,
        "guitarPocket": audit_instrumental_session_pocket(gtr_arr, gsr),
    }


def to_mp3(wav_path: Path, ss: float, ln: float, dst_mp3: Path) -> str:
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{ss:.2f}", "-t", f"{ln:.2f}",
         "-i", str(wav_path), "-ar", "22050", "-ac", "2", "-b:a", "64k", str(dst_mp3)],
        check=True,
    )
    return str(dst_mp3)


def main() -> None:
    for nm, st in [("3A_SOLO", STYLE_3A_SOLO), ("3B_OUTRO", STYLE_3B_CLOUDY_OUTRO)]:
        ph = validate_yue2_style_prompt(st)
        assert ph["safeForYue2"], f"Prompt {nm} blocked: {ph}"
    print("[Pre-Flight] Both Stage 3A (Solo) and Stage 3B (Cloudy Bookend Outro) prompts passed hygiene!", flush=True)

    s2_seg_tok = (S2_DIR / "kieru_v2_s2_A_cfg120_s8401_seg_tokens.csv").read_text().strip()
    ctx_tok_csv, act_s, act_e, n_toks = trim_semantic_tokens_for_range(
        s2_seg_tok, source_start_sec=SEG_SLICE_START, source_end_sec=SEG_ANCHOR_END
    )
    ctx_span = round(act_e - act_s, 3)
    print(f"[3A Context Slice] Bridge tokens: seg[{act_s}s..{act_e}s] = {n_toks} frames ({ctx_span}s)", flush=True)

    res_3a = []
    for rid, cfg, sd in [
        ("kieru_v2_s3a_solo_A_cfg16_s8501", 1.6, 8501),
        ("kieru_v2_s3a_solo_B_cfg18_s8502", 1.8, 8502),
    ]:
        print(f"\n>>> Running {rid} (20.9s Bridge ctx + ~52s Explosive Guitar Solo, cfg={cfg})...", flush=True)
        art = run_yue2_native_generation(
            run_id=rid,
            out_dir=OUT_3A,
            style=STYLE_3A_SOLO,
            lyrics=LYRICS_3A,
            abc=ABC_3A_SOLO_28,
            cot="full",
            duration_sec=95.0,
            lm_seed=sd,
            seed=sd + 1000,
            steps=32,
            cfg_scale=cfg,
            source_tokens_csv=ctx_tok_csv,
            source_start_sec=0.0,
            source_end_sec=ctx_span,
            parent_run_id="kieru_v2_s2_A_cfg120_s8401_bridge_slice",
            parent_wav_for_exact_prefix=None,
            timeout_sec=720,
        )
        wav_p = Path(art.wav_path)
        dur = sf.info(str(wav_p)).duration
        solo_len = round(dur - ctx_span, 2)
        st6 = audit_6stem_window(wav_p, OUT_3A, rid, start_sec=ctx_span, end_sec=dur)
        mp3s = [
            to_mp3(wav_p, max(0.0, ctx_span - 5.0), min(46.0, dur - max(0.0, ctx_span - 5.0)), AUD_DIR / f"{rid}_p1.mp3"),
        ]
        if dur > ctx_span + 38.0:
            mp3s.append(to_mp3(wav_p, ctx_span + 35.0, dur - (ctx_span + 35.0), AUD_DIR / f"{rid}_p2.mp3"))
        res_3a.append({"runId": rid, "soloLenSec": solo_len, "artifact": art.to_dict(), "stems6": st6, "mp3s": mp3s})
        st = st6["stemsRmsDbfs"]
        print(
            f"  DONE {rid}: segDur={dur:.2f}s (SOLO={solo_len}s!) elapsed={art.elapsed_sec}s stop={art.stop_reason} "
            f"6STEM[gtr={st['guitar']}dB drm={st['drums']}dB bas={st['bass']}dB voc={st['vocals']}dB]",
            flush=True,
        )

    res_3b = []
    for rid, cfg, sd in [
        ("kieru_v2_s3b_cloudy_outro_A_s8601", 1.4, 8601),
        ("kieru_v2_s3b_cloudy_outro_B_s8602", 1.6, 8602),
    ]:
        print(f"\n>>> Running {rid} (Pure Guitar-Free Vocal-Free 몽글몽글 Bookend Outro, exact Intro Dmaj7-Amaj7 motif, cfg={cfg})...", flush=True)
        art = run_yue2_native_generation(
            run_id=rid,
            out_dir=OUT_3B,
            style=STYLE_3B_CLOUDY_OUTRO,
            lyrics=LYRICS_3B,
            abc=ABC_3B_OUTRO_12,
            cot="full",
            duration_sec=50.0,
            lm_seed=sd,
            seed=sd + 1000,
            steps=32,
            cfg_scale=cfg,
            timeout_sec=480,
        )
        wav_p = Path(art.wav_path)
        dur = sf.info(str(wav_p)).duration
        st6 = audit_6stem_window(wav_p, OUT_3B, rid, start_sec=0.5, end_sec=dur - 0.5)
        mp3 = to_mp3(wav_p, 0.0, dur, AUD_DIR / f"{rid}.mp3")
        res_3b.append({"runId": rid, "artifact": art.to_dict(), "stems6": st6, "mp3": mp3})
        st = st6["stemsRmsDbfs"]
        print(
            f"  DONE {rid}: dur={dur:.2f}s elapsed={art.elapsed_sec}s stop={art.stop_reason} "
            f"6STEM[pno={st['piano']}dB oth={st['other']}dB bas={st['bass']}dB gtr={st['guitar']}dB voc={st['vocals']}dB drm={st['drums']}dB]",
            flush=True,
        )

    (OUT_3A / "kieru_v2_s3_report.json").write_text(
        json.dumps({"stage3aSolo": res_3a, "stage3bCloudyOutro": res_3b}, indent=2, ensure_ascii=False,
                   default=lambda o: bool(o) if isinstance(o, np.bool_) else float(o))
    )
    print("\n=== KIERU YUME V2 STAGE 3A (SOLO) & 3B (CLOUDY BOOKEND OUTRO) COMPLETE ===", flush=True)


if __name__ == "__main__":
    main()

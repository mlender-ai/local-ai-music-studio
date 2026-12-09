#!/usr/bin/env python3
"""Phase 07 v4 — Proof 1: Real Singing Melody ('음율') Benchmark for User's Exact Lyrics.

Addresses user rejection of v3 ("음율이 없어" + "1:56 솔로도 아니야, 2:24 세션 확인해"):
Tests 3 candidates (~75s: Intro -> Verse 1 -> Chorus 1 -> Verse 2):
  - Cand A (`cot="full"`, `abc=""`, 114 BPM, seed 9101): YuE2's 3B CoT songwriter composes
    its own idiomatic 2-voice ABC melody directly for the user's exact lyrics!
  - Cand B (`cot="full"`, `abc=""`, 112 BPM, seed 9102): Independent YuE2 CoT melody with
    laid-back 112 BPM French boogie pocket & rich tenor/falsetto chorus harmonies!
  - Cand C (`cot="full"`, hand-crafted lyrical sustained-hook ABC, 114 BPM, Dm9-Gm9-C13-Fmaj9,
    seed 9103): Expressive sustained-hook melody ('You~~~ and I~~~') contrasted with bouncy
    syncopated answers & generous breathing rests (zero robotic square notes!).

Saves all assets, runs prompt hygiene + Quality Gate V2 + isolated vocal melodic contour
audit, and creates lightweight 22050Hz/64kbps MP3s for mandatory direct ear audition.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import soundfile as sf

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.production_intelligence import (
    audit_audio_dynamic_arc,
    audit_vocal_melodic_contour,
    evaluate_production_quality_gate_v2,
    run_yue2_native_generation,
    validate_yue2_style_prompt,
)

OUT_DIR = REPO_ROOT / "outputs/exports/Phase070_Quality_Recovery/08_v4_you_and_i_proof1"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/phase070_v4_proof1")
OUT_DIR.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

# Strictly positive-only clean prompt (ZERO negative words, ZERO wah/squelchy triggers!)
STYLE_V4_A = (
    "1980s french boogie funk, soulful modern R&B disco, dabeull and parcels style, 114 bpm, "
    "expressive lyrical singing smooth soulful male R&B tenor vocal with silky falsetto chorus lift, "
    "memorable emotional soaring sustained vocal melody in the chorus with lush wide stacked backing harmonies "
    "and subtle vintage talkbox color, intimate relaxed legato verse phrasing with generous breathing space, "
    "crisp dry 1980s linn drum machine groove with snappy claps and light shaker, "
    "rubbery bouncy analog minimoog synth bass, warm rhodes and sparkling FM electric piano chords, "
    "clean crisp muted funk electric rhythm guitar strums, warm polished analog studio mix"
)

STYLE_V4_B = (
    "1980s french boogie funk, lush electro-soul R&B, dabeull and chromeo style, 112 bpm, "
    "catchy deeply melodic soulful male R&B lead vocal with effortless emotional phrasing and warm vibrato, "
    "soaring held hook notes on the chorus wrapped in dreamy stacked vocal harmonies and vintage vocoder shimmer, "
    "groovier rhythmic bounce in verse 2, generous breathing space between vocal phrases, "
    "punchy dry 80s linn drums with tight clap backbeat, deep slapping analog synth bass pocket, "
    "glossy rhodes electric piano, clean tight muted funk rhythm guitar, warm analog studio acoustics"
)

STYLE_V4_C = (
    "1980s french boogie funk, modern R&B soul disco, dabeull style, 114 bpm, D minor, "
    "expressive melodic singing smooth soulful male R&B tenor vocal with delicate vibrato and silky falsetto lift, "
    "soaring long sustained chorus melody with lush stacked harmonies and subtle talkbox harmony shimmer, "
    "relaxed conversational legato verse 1 and tighter syncopated groovy verse 2, "
    "crisp dry 80s linn drum groove with tight claps, rubbery bouncy analog minimoog synth bass, "
    "warm rhodes and sparkling FM bell electric piano chords, clean crisp muted funk electric guitar strums, "
    "warm polished Parisian analog studio mix"
)

# Exact user lyrics (first half for ~75s Proof 1: Intro -> Verse 1 -> Chorus 1 -> Verse 2)
LYRICS_PROOF1 = """[intro]

[verse]
Every night I cannot help wondering
Where you at, who you with, should I have stayed?
There was a time we were like such a chain
Good to tell that infatuation fade

[chorus]
You and I
Yeah, we were such a mess
No love or tenderness
You and I
Yeah, we made it such a mess
That the reason it didn't work out

[verse]
Driving fast in the middle of the night
I take the thrill we used to share in the past
Would you care if something turned bad?
You know me, it was still like a trap
"""

# Candidate C: Original hand-crafted expressive 2-voice ABC (Dm9 -> Gm9 -> C13 -> Fmaj9 / Bbmaj7 -> Gm7 -> A7sus4 -> A7)
# Features genuine singing contours: pickup flows in Verse 1, SOARING 6-beat sustained hook ('You~~~ and I~~~')
# contrasted with syncopated bouncy answers, generous rests (z4/z6), and groovier rhythmic bounce in Verse 2!
ABC_CRAFTED_C_36 = """X:1
T:You and I - Boogie Funk Original Arrangement (Proof 1)
M:4/4
L:1/16
Q:1/4=114
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:Dm
% intro
V: Vocal
"Dm7"z16|"Gm7"z16|"C7"z16|"Fmaj7"z16|
V: Ins
D2z2 d1z1 D2 z2A2 c2d2|G2z2 g1z1 G2 z2d2 f2g2|C2z2 c1z1 C2 z2G2 B2c2|F2z2 f1z1 F2 z2c2 e2a2|
V: Vocal
"Bbmaj7"z16|"Gm7"z16|"A7"z16|"A7"z16|
V: Ins
B,2z2 B1z1 B,2 z2F2 A2d2|G2z2 g1z1 G2 z2d2 f2g2|A2z2 a1z1 A2 z2e2 g2a2|A2z4 e2 g2e2 ^c2A2|
% verse_1_flowing_legato
V: Vocal
"Dm7"z4 A2c2 d3c A2G2|"Gm7"F2G2 A4 z8|"C7"z2 G2 A2c2 d2c2 A2G2|"Fmaj7"A6 G2 F4 z4|
V: Ins
D2z4 A2 c2z2 d2z2|G2z4 d2 f2z2 z4|C2z4 G2 B2z2 c2z2|F2z4 c2 e2z2 a2z2|
V: Vocal
"Bbmaj7"z4 F2A2 c3d c2A2|"Gm7"G2A2 B4 z6 A2|"A7"G2F2 E2G2 A3G E4|"A7"z6 A2 c2d2 e4|
V: Ins
B,2z4 F2 A2z2 d2z2|G2z4 d2 f2z2 z4|A2z4 e2 g2z2 z4|A2z2 e2g2 a2z2 ^c'2z2|
% chorus_1_soaring_sustained_hook
V: Vocal
"Dm7"a6 g2 f4 z4|"Gm7"z2 d2 f2g2 a2g2 f2d2|"C7"z2 c2 e2g2 f2e2 d4|"Fmaj7"c8 z8|
V: Ins
D2z2 d2z2 f2a2 z2d2|G2z2 g2z2 b2d'2 z2g2|C2z2 c2z2 e2g2 z2c2|F2z2 f2z2 a2c'2 e2z2|
V: Vocal
"Bbmaj7"f6 e2 d4 z4|"Gm7"z2 d2 f2g2 a2g2 f2d2|"A7"z2 e2 g2a2 g2f2 e2d2|"Dm7"d8 z8|
V: Ins
B,2z2 B2z2 d2f2 a2z2|G2z2 g2z2 b2d'2 z2g2|A2z2 a2z2 ^c'2e'2 g2z2|D2z2 d2z2 f2a2 z4|
% post_chorus_short_pocket
V: Vocal
"Dm7"z8 f2e2 d4|"Gm7"z16|"C7"z8 e2d2 c4|"A7"z16|
V: Ins
D2z2 d1z1 D2 z2f2 a2g2|G2z2 g1z1 G2 z2b2 a2g2|C2z2 c1z1 C2 z2e2 g2e2|A2z2 ^c'2a2 g2e2 ^c2z2|
% verse_2_groovy_syncopated
V: Vocal
"Dm7"z2 A1c1 d2d1c1 A2G1A1 F2z2|"Gm7"z2 G1A1 B2B1A1 G2F2 D2z2|"C7"z2 G1A1 c2c1B1 A2G1A1 G2z2|"Fmaj7"z2 A1c1 d2c1A1 G2F2 z4|
V: Ins
D2z2 d1z1 D2 z2A2 c2z2|G2z2 g1z1 G2 z2d2 f2z2|C2z2 c1z1 C2 z2G2 B2z2|F2z2 f1z1 F2 z2c2 a2z2|
V: Vocal
"Bbmaj7"z2 F1A1 c2c1d1 c2A1G1 F2z2|"Gm7"z2 G1A1 B2d1c1 B2A2 G2z2|"A7"z2 A1G1 E2G1A1 ^c2B1A1 G2z2|"A7"z4 A2c2 d2e2 a4|
V: Ins
B,2z2 B1z1 B,2 z2F2 A2z2|G2z2 g1z1 G2 z2d2 f2z2|A2z2 a1z1 A2 z2e2 g2z2|A2z2 e2g2 a2^c'2 e'2z2|
"""


def make_audition_mp3s(wav_path: Path, prefix: str) -> list[str]:
    info = sf.info(str(wav_path))
    dur = info.duration
    out_files = []
    # Split into 2 overlapping ~40s MP3 slices for crisp full audition
    slices = [("00_40s", 0.0, min(40.0, dur))]
    if dur > 36.0:
        slices.append(("36_end", 36.0, max(1.0, dur - 36.0)))
    for tag, ss, ln in slices:
        mp3 = AUD_DIR / f"{prefix}_{tag}.mp3"
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{ss:.2f}", "-t", f"{ln:.2f}",
             "-i", str(wav_path), "-ar", "22050", "-ac", "2", "-b:a", "64k", str(mp3)],
            check=True,
        )
        out_files.append(str(mp3))
    return out_files


def main() -> None:
    candidates = [
        {
            "run_id": "v4_proof1_A_yue2_cot_114_s9101",
            "style": STYLE_V4_A,
            "abc": "",
            "cot": "full",
            "bpm": 114.0,
            "chords": ["Dm9", "Gm9", "C13", "Fmaj9"],
            "lm_seed": 9101,
            "seed": 10101,
            "duration": 78.0,
        },
        {
            "run_id": "v4_proof1_B_yue2_cot_112_s9102",
            "style": STYLE_V4_B,
            "abc": "",
            "cot": "full",
            "bpm": 112.0,
            "chords": ["Dm9", "Gm9", "C13", "Fmaj9"],
            "lm_seed": 9102,
            "seed": 10102,
            "duration": 78.0,
        },
        {
            "run_id": "v4_proof1_C_crafted_hook_114_s9103",
            "style": STYLE_V4_C,
            "abc": ABC_CRAFTED_C_36,
            "cot": "full",
            "bpm": 114.0,
            "chords": (
                ["Dm9", "Gm9", "C13", "Fmaj9", "Bbmaj7", "Gm9", "A7", "A7"] * 3
                + ["Dm9", "Gm9", "C13", "A7"]
                + ["Dm9", "Gm9", "C13", "Fmaj9", "Bbmaj7", "Gm9", "A7", "A7"]
            ),
            "lm_seed": 9103,
            "seed": 10103,
            "duration": 78.0,
        },
    ]

    # Pre-flight prompt hygiene on ALL candidates!
    for c in candidates:
        ph = validate_yue2_style_prompt(c["style"])
        assert ph["safeForYue2"], f"Prompt failed hygiene for {c['run_id']}: {ph}"
    print("[Pre-Flight] All 3 Proof 1 prompts passed validate_yue2_style_prompt()!", flush=True)

    results = []
    for c in candidates:
        rid = c["run_id"]
        print(f"\n>>> Generating {rid} (cot={c['cot']}, abc={'AUTO_YUE2' if not c['abc'] else 'CRAFTED'}, dur={c['duration']}s)...", flush=True)
        art = run_yue2_native_generation(
            run_id=rid,
            out_dir=OUT_DIR,
            style=c["style"],
            lyrics=LYRICS_PROOF1,
            abc=c["abc"],
            cot=c["cot"],
            duration_sec=c["duration"],
            lm_seed=c["lm_seed"],
            seed=c["seed"],
            steps=32,
            timeout_sec=720,
        )
        wav_p = Path(art.wav_path)
        mp3s = make_audition_mp3s(wav_p, rid)

        # Quick CPU Demucs separation (vocals + other) to measure objective melodic contour!
        sep_dir = OUT_DIR / f"stems_{rid}"
        subprocess.run(
            [sys.executable, "-m", "demucs", "-n", "htdemucs", "--two-stems", "vocals", "-d", "cpu",
             "-o", str(sep_dir), str(wav_p)],
            check=True,
        )
        voc_p = sep_dir / "htdemucs" / wav_p.stem / "vocals.wav"
        voc_arr, sr = sf.read(str(voc_p), always_2d=True)
        mix_arr, _ = sf.read(str(wav_p), always_2d=True)
        dur_actual = len(mix_arr) / float(sr)

        # Evaluate melodic contour over active singing body (12s .. min(65s, dur-2s))
        v_s0 = int(min(12.0, dur_actual * 0.15) * sr)
        v_s1 = int(min(dur_actual - 1.0, 66.0) * sr)
        mel_audit = audit_vocal_melodic_contour(voc_arr[v_s0:v_s1], sr)

        qg = evaluate_production_quality_gate_v2(
            wav_p,
            expected_bpm=c["bpm"],
            bar_chords=c["chords"],
            start_offset_sec=0.10,
            is_full_mix=True,
        )
        dyn = audit_audio_dynamic_arc(
            mix_arr, sr,
            {
                "part1_intro": (0.1, min(14.0, dur_actual * 0.2)),
                "part2_verse1": (min(14.0, dur_actual * 0.2), min(32.0, dur_actual * 0.45)),
                "part3_chorus1": (min(32.0, dur_actual * 0.45), min(52.0, dur_actual * 0.72)),
                "part4_verse2": (min(52.0, dur_actual * 0.72), dur_actual - 0.5),
            },
        )
        score_preview = ""
        if art.score_path and Path(art.score_path).is_file():
            score_preview = "\n".join(Path(art.score_path).read_text().splitlines()[:25])

        rec = {
            "runId": rid,
            "artifact": art.to_dict(),
            "auditionMp3s": mp3s,
            "vocalMelodicContour": mel_audit,
            "qualityGateV2": qg,
            "dynamicArc": dyn,
            "scoreHead": score_preview,
        }
        results.append(rec)
        print(
            f"  DONE {rid}: dur={art.duration_sec}s elapsed={art.elapsed_sec}s stop={art.stop_reason}\n"
            f"    AudioInt={qg['pillars']['audioIntegrity']['status']} "
            f"MelodicContour={mel_audit['verdict']} "
            f"(span={mel_audit.get('pitchSpanP90P10Semitones')}st, maxSust={mel_audit.get('maxSustainedNoteSec')}s, "
            f"rest={mel_audit.get('restSpaceRatio')}, turns/10s={mel_audit.get('melodicTurnsPer10Sec')}, width={mel_audit.get('stereoWidth')})\n"
            f"    DynRange={dyn['sectionRmsRangeDb']}dB",
            flush=True,
        )

    rep_p = OUT_DIR / "v4_proof1_report.json"
    rep_p.write_text(json.dumps(results, indent=2, ensure_ascii=False))
    print(f"\n=== V4 PROOF 1 COMPLETE: {rep_p} ===", flush=True)


if __name__ == "__main__":
    main()

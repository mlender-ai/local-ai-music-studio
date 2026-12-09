#!/usr/bin/env python3
"""Phase 07 v7c Hop 2 — Short-Context (20s Bridge) + Guided CFG (1.8 / 2.2 / 2.0) Polyphonic Band Solo,
Explosive Full-Band Final Chorus Climax, and 100% Unclipped Natural Studio Outro!

Why v7c breaks through v7b's `-67 dB` solo-guitar barrier:
  1. Slices `v7b_hop1_s9971_tokens.csv` to ONLY the final 9 bars (88.89..108.84s = 19.95s:
     Modulated Bridge + 1-bar groove launchpad) using `trim_semantic_tokens_for_range()` —
     eliminating 109 seconds of minimal-arrangement acoustic inertia while preserving exact
     108 BPM groove, E minor tuning, drum kit tone, and male lead vocal identity!
  2. Raises `cfg_scale` (1.8 / 2.2 / 2.0 vs default unguided -1.0) so YuE2 forcefully obeys the
     polyphonic full-band prompt: loud bright Nile Rodgers funky clean electric rhythm guitar chords,
     thick polyphonic Fender Rhodes & Juno/Oberheim analog synth brass chord stabs, and a soaring
     front-and-center pitch-bent Minimoog lead solo!
  3. Exact 8-bar Final Chorus (matching the exact 6 lines of `[chorus]` verbatim) followed by
     4 calm bars for `[outro]` ("You know there's nothing I could do") + 4 resolving Em9 instrumental
     bars so the final vocal line is NEVER skipped and NEVER clipped!
  4. Splices `v7b_hop1_s9971[0.0..108.84s]` SAMPLE-EXACT (preserving F2 0..8.89s bit-exact +
     Clean V1 + Clean Ch1 + Calm Deadpan Rap V2 + Vocoder Ch2 + Clean Bridge!) onto RMS-matched
     Hop 2 continuation with a 15ms equal-power cosine crossfade right at bar 49.00 (`108.84s`).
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
    audit_audio_dynamic_arc,
    audit_instrumental_session_pocket,
    evaluate_production_quality_gate_v2,
    run_yue2_native_generation,
    validate_yue2_style_prompt,
)

HOP1_DIR = REPO_ROOT / "outputs/exports/Phase070_Quality_Recovery/18_v7b_hop1_rapv2_ch2_bridge"
OUT_DIR = REPO_ROOT / "outputs/exports/Phase070_Quality_Recovery/20_v7c_hop2_guided_polyphonic_solo"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/phase070_v7c_hop2")
OUT_DIR.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

BRIDGE_START_SEC = 88.88   # Exact bar 40.00 (start of clean Modulated Bridge in v7b_hop1_s9971)
ANCHOR_END_SEC = 108.84    # Exact bar 49.00 (end of 1-bar F2 groove launchpad, 2.3s before EOS)
CONTEXT_SPAN_SEC = round(ANCHOR_END_SEC - BRIDGE_START_SEC, 3)  # 19.96s = 9 bars!
BPM = 108.0

STYLE_C_A = (
    "1980s french boogie funk, chic Nile Rodgers, dabeull, parcels and chromeo style, 108 bpm, E minor, "
    "explosive rich polyphonic full-band funk solo session featuring loud bright funky clean stratocaster electric rhythm guitar chords "
    "and choppy muted sixteenth-note funk guitar strums front and center in the mix, "
    "thick warm polyphonic Fender Rhodes electric piano chords and lush Juno-106 analog synth brass chord stabs comping full Em9 A13 Cmaj9 B9 voicings, "
    "trading call-and-response with a bold soaring expressive pitch-bent analog minimoog synth lead solo over slapping synth bass and punchy live funk drums, "
    "launching directly into a massive driving full-band final chorus climax with loud funky clean rhythm guitar chords, soaring warm analog brass chords, "
    "crisp vintage vocoder harmony layered strictly on the chorus hook, and energetic drum fills and crash cymbals, "
    "resolving cleanly to an intimate poised dry male vocal outro line followed by warm resolving Fender Rhodes and clean electric guitar Em9 final chords, "
    "wide punchy Parisian analog studio mix"
)

STYLE_C_B = (
    "1980s french boogie funk, chic, daft punk random access memories, parcels and dabeull style, 108 bpm, E minor, "
    "high-energy live funk band instrumental solo jam exploding out of the bridge with prominent loud bright clean funky electric rhythm guitar chord chops "
    "and crisp double-stop licks, thick polyphonic Oberheim analog brass chords and warm Rhodes electric piano chord stabs stabbing rhythmically on every beat, "
    "driving a soaring bold pitch-bent analog synth lead solo with bluesy bends over rubbery slapping bass and punchy snare and hi-hats, "
    "building huge anthemic energy into an explosive full-band final chorus climax with driving funky guitar chords, rich brass pads, crisp chorus vocoder harmony, "
    "and dynamic drum fills, finishing peacefully with a clean unclipped dry male vocal final line over warm resolving Rhodes and clean guitar Em9 outro chords, "
    "polished Parisian analog studio mix"
)

# EXACT 37-BAR ABC (82.22s @ 108 BPM):
# - Bars  1..8  (17.78s): Exact Bridge matching v7b_hop1_s9971[88.88..106.66s]
# - Bar   9     ( 2.22s): Exact 1-bar F2 groove launchpad matching v7b_hop1_s9971[106.66..108.84s]
#   --> PREFIX TOTAL = 9 BARS = 20.00s == CONTEXT_SPAN_SEC (19.96s)!
# - Bars 10..21 (26.67s, 12 bars): POLYPHONIC FUNK GUITAR + BRASS CHORDS + SOARING MINIMOOG SOLO!
# - Bars 22..29 (17.78s,  8 bars): EXPLOSIVE FULL-BAND FINAL CHORUS CLIMAX (exact 6 lines -> NEVER skips Outro!)
# - Bars 30..33 ( 8.89s,  4 bars): CLEAN UNCLIPPED OUTRO VOCAL ("You know there's nothing I could do")
# - Bars 34..37 ( 8.89s,  4 bars): WARM RESOLVING PURE INSTRUMENTAL Em9 BAND OUTRO!
ABC_V7C_37 = """X:1
T:AFTER HOURS v7c Guided Polyphonic Band Solo + Explosive Climax + Unclipped Natural Outro
M:4/4
L:1/16
Q:1/4=108
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:Em
% bridge_clean_modulated
V: Vocal
"Am7"z2c2e2g2 e4d2c2|"D7"d4z2A2 c2d2 f2d2|"Gmaj7"z2B2d2g2 d4B2G2|"Cmaj7"e4z4 G2B2 d2e2|
V: Ins
Z4|
V: Vocal
"Am7"z2c2e2g2 a4g2e2|"F#m7"f4z2^c2 e2f2 a4|"B7"b6a2 f4^d4|"B7"f4^d4 B4z4|
V: Ins
Z4|
% bridge_groove_launch
V: Vocal
"Em9"z16|
V: Ins
E2z2 G2B2 d2e2 z4|
% solo_funk_guitar_brass_chords_and_minimoog
V: Vocal
"Em9"z16|"A13"z16|"Cmaj9"z16|"B9"z16|
V: Ins
z2e2 g2z2 b6 a2|g2e2 z4 e2g2 a3g|e6 d2 B4 z4|z4 B2^d2 f2a2 b4|
V: Vocal
"Em9"z16|"A13"z16|"Cmaj9"z16|"B9"z16|
V: Ins
e'6 d'2 b4 z4|z2a2 ^c'4 a2g2 e2z2|g2b2 d'4 b2g2 e4|z2f2 ^d2f2 b6 a2|
V: Vocal
"Em9"z16|"A13"z16|"Cmaj9"z16|"B9"z16|
V: Ins
z2g2 b4 e'4 d'3b-|b2z4 g2 e2g2 a2^c'2|b4 g4 e2g2 b3a-|a2z2 f2^d2 f2a2 b4|
% final_chorus_climax
V: Vocal
"Em9"B4e'8d'3b-|"A13"bz2za2g2 e2g2a2^c'2|"Cmaj9"b8g3e-|"B9"ez2z^d2f2 b2a2f4|
V: Ins
Z4|
V: Vocal
"Em9"B4e'8d'3b-|"A13"bz2za2g2 e2g2^c'4|"Cmaj9"g4e2d2 B2d2e2g2|"B9"f4^d2f2 b4z4|
V: Ins
Z4|
% outro_vocal
V: Vocal
"Em9"z4B2d2 e4d2B2|"A13"A4z4 E2G2A4|"Cmaj9"z4G2B2 e4d4|"B9"B8z8|
V: Ins
Z4|
% outro_instrumental_resolve
V: Vocal
"Em9"z16|"A13"z16|"Cmaj9"z16|"Em9"z16|
V: Ins
e4 d2B2 G4 E4|A4 G2E2 ^c4 z4|g4 e2d2 B4 G4|E16|
"""

LYRICS_V7C = """[bridge]
There was a time we were like such a chain
No love or tenderness
Good to tell that infatuation fade

[solo]

[chorus]
You and I
Yeah we were such a mess
No love or tenderness
You and I
Yeah we made it such a mess
That the reason it didn't work out

[outro]
You know there's nothing I could do

[instrumental]
"""


def db_rms(x: np.ndarray) -> float:
    r = float(np.sqrt(np.mean(x ** 2) + 1e-12))
    return round(20.0 * np.log10(r + 1e-12), 2)


def splice_full_song_sample_exact(
    hop1_wav: Path,
    hop2_raw_wav: Path,
    out_full_wav: Path,
    *,
    bridge_start_sec: float,
    anchor_end_sec: float,
    xfade_ms: float = 15.0,
) -> dict:
    """Keep `hop1_wav[0..anchor_end_sec]` 100% BIT-EXACT (including F2 0..8.89s!),
    RMS-match `hop2_raw_wav` against the shared Bridge region, and join smoothly at `anchor_end_sec`.
    """
    h1, sr1 = sf.read(str(hop1_wav), dtype="float64", always_2d=True)
    h2, sr2 = sf.read(str(hop2_raw_wav), dtype="float64", always_2d=True)
    assert sr1 == sr2, f"SR mismatch: {sr1} vs {sr2}"

    ctx_span = anchor_end_sec - bridge_start_sec
    n_join_h1 = int(round(anchor_end_sec * sr1))
    n_join_h2 = int(round(ctx_span * sr2))
    n_b0 = int(round(bridge_start_sec * sr1))
    n_xf = max(16, int(round(xfade_ms * 0.001 * sr1)))

    # Match scalar gain over the shared Bridge+Launch overlap [bridge_start..anchor_end]
    ref_seg = h1[n_b0:n_join_h1]
    gen_seg = h2[: min(n_join_h2, len(h2))]
    m_len = min(len(ref_seg), len(gen_seg))
    rms_ref = float(np.sqrt(np.mean(ref_seg[:m_len] ** 2) + 1e-12))
    rms_gen = float(np.sqrt(np.mean(gen_seg[:m_len] ** 2) + 1e-12))
    gain = float(np.clip(rms_ref / max(rms_gen, 1e-6), 0.72, 1.38))
    h2_m = h2 * gain

    # Keep [0 .. n_join_h1] 100% untouched from hop1, crossfade [n_join_h1 .. n_join_h1 + n_xf]
    # using hop1's actual continuation audio (since hop1 extends to 111.16s, well past 108.84s + 15ms!)
    # against hop2_m[n_join_h2 .. n_join_h2 + n_xf] -> ZERO click, ZERO sample-exact drift!
    prefix = h1[:n_join_h1]
    h1_xf = h1[n_join_h1 : n_join_h1 + n_xf]
    h2_xf = h2_m[n_join_h2 : n_join_h2 + n_xf]
    t = np.linspace(0.0, 1.0, n_xf, dtype=np.float64)[:, None]
    w_out = np.cos(0.5 * np.pi * t)
    w_in = np.sin(0.5 * np.pi * t)
    xf_seg = h1_xf * w_out + h2_xf * w_in
    tail = h2_m[n_join_h2 + n_xf :]

    full = np.vstack([prefix, xf_seg, tail])
    # Protect headroom cleanly with pure scalar trim ONLY if peak > 0.92
    pk = float(np.max(np.abs(full)))
    if pk > 0.92:
        # Check if clipping is only in tail; if so, apply gentle tanh soft-ceiling ONLY to tail > 0.88
        # so prefix [0..n_join_h1] stays 100% BIT-EXACT!
        t_pk = float(np.max(np.abs(tail)))
        if t_pk > 0.92:
            tail = np.where(np.abs(tail) > 0.85, np.sign(tail) * (0.85 + 0.06 * np.tanh((np.abs(tail) - 0.85) / 0.06)), tail)
            full = np.vstack([prefix, xf_seg, tail])

    sf.write(str(out_full_wav), full.astype(np.float32), sr1, format="WAV", subtype="PCM_24")
    # Verify bit-exact prefix against hop1 (and F2)
    check, _ = sf.read(str(out_full_wav), dtype="float64", always_2d=True)
    max_diff = float(np.max(np.abs(check[:n_join_h1] - h1[:n_join_h1])))
    return {
        "durationSec": round(len(full) / float(sr1), 3),
        "joinSec": round(n_join_h1 / float(sr1), 4),
        "gainMatchApplied": round(gain, 5),
        "maxPrefixDiff": round(max_diff, 8),
        "prefixPcmExact": bool(max_diff <= 2e-5),
        "peakLinear": round(float(np.max(np.abs(full))), 5),
    }


def make_slices(wav_path: Path, prefix: str) -> list[str]:
    dur = sf.info(str(wav_path)).duration
    out = []
    t = 104.0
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


def audit_solo_band_polyphony(wav_path: Path, rid: str, solo_start: float = 109.0, solo_end: float = 136.0) -> dict:
    a, sr = sf.read(str(wav_path), always_2d=True)
    dur = len(a) / float(sr)
    s0 = max(0, int(min(solo_start, dur - 5.0) * sr))
    s1 = int(min(solo_end, dur) * sr)
    clip_path = OUT_DIR / f"{rid}_solo_clip.wav"
    sf.write(str(clip_path), a[s0:s1], sr, subtype="PCM_24")

    sep_dir = OUT_DIR / f"stems6_{rid}_solo"
    subprocess.run(
        [sys.executable, "-m", "demucs", "-n", "htdemucs_6s", "-d", "cpu",
         "-o", str(sep_dir), str(clip_path)],
        check=True,
    )
    stem_root = sep_dir / "htdemucs_6s" / clip_path.stem
    stems_db = {}
    other_arr = None
    for name in ("drums", "bass", "guitar", "piano", "other", "vocals"):
        arr, _ = sf.read(str(stem_root / f"{name}.wav"), always_2d=True)
        stems_db[name] = db_rms(arr)
        if name == "other":
            other_arr = arr
    pocket = audit_instrumental_session_pocket(other_arr, sr)
    chord_support_db = float(max(stems_db["guitar"], stems_db["piano"]))
    return {
        "windowSec": [round(s0 / sr, 2), round(s1 / sr, 2)],
        "stemsRmsDb": stems_db,
        "maxChordSupportDb": chord_support_db,
        "hasAudibleGuitarOrPianoChords": bool(chord_support_db > -36.0),
        "soloOtherPocket": pocket,
    }


def main() -> None:
    for nm, st in [("A", STYLE_C_A), ("B", STYLE_C_B)]:
        ph = validate_yue2_style_prompt(st)
        assert ph["safeForYue2"], f"Prompt {nm} blocked: {ph}"
    print("[Pre-Flight] Both v7c Hop 2 prompts passed hygiene!", flush=True)

    hop1_wav = HOP1_DIR / "v7b_hop1_s9971.wav"
    hop1_tok_full = (HOP1_DIR / "v7b_hop1_s9971_tokens.csv").read_text().strip()
    bridge_tok_csv, act_s, act_e, n_toks = trim_semantic_tokens_for_range(
        hop1_tok_full, source_start_sec=BRIDGE_START_SEC, source_end_sec=ANCHOR_END_SEC
    )
    print(f"[Context Slice] Bridge+Launch tokens: [{act_s}s..{act_e}s] = {n_toks} frames ({round(act_e-act_s,3)}s)", flush=True)

    ch = ["Em9", "A13", "Cmaj9", "B9"]
    br = ["Am9", "D13", "Gmaj9", "Cmaj9", "Am9", "F#m7", "B7", "B7"]
    chords_77 = ch * 10 + br + ["Em9"] + ch * 6 + ["Em9", "A13", "Cmaj9", "Em9"]

    results = []
    for rid, st, cfg, sd in [
        ("v7c_hop2_cfg18_s9991", STYLE_C_A, 1.8, 9991),
        ("v7c_hop2_cfg22_s9992", STYLE_C_A, 2.2, 9992),
        ("v7c_hop2_cfg20_s9993", STYLE_C_B, 2.0, 9993),
    ]:
        print(f"\n>>> Running {rid} (20s Bridge context, cfg_scale={cfg}, dur_cap=115.0s, cot=full)...", flush=True)
        art = run_yue2_native_generation(
            run_id=f"{rid}_seg",
            out_dir=OUT_DIR,
            style=st,
            lyrics=LYRICS_V7C,
            abc=ABC_V7C_37,
            cot="full",
            duration_sec=115.0,  # Generous ceiling for 82s segment (20s Bridge + 62s Solo/Climax/Outro)
            lm_seed=sd,
            seed=sd + 1000,
            steps=32,
            cfg_scale=cfg,
            source_tokens_csv=bridge_tok_csv,
            source_start_sec=0.0,
            source_end_sec=round(act_e - act_s, 3),
            parent_run_id="v7b_hop1_s9971_bridge_slice",
            parent_wav_for_exact_prefix=None,
            timeout_sec=720,
        )
        full_wav = OUT_DIR / f"{rid}_full.wav"
        splice_info = splice_full_song_sample_exact(
            hop1_wav,
            Path(art.wav_path),
            full_wav,
            bridge_start_sec=act_s,
            anchor_end_sec=act_e,
        )
        mp3s = make_slices(full_wav, rid)
        poly = audit_solo_band_polyphony(full_wav, rid, solo_start=109.0, solo_end=136.0)

        a_out, sr = sf.read(str(full_wav), dtype="float64", always_2d=True)
        dur = len(a_out) / float(sr)
        qg = evaluate_production_quality_gate_v2(
            full_wav, expected_bpm=BPM, bar_chords=chords_77, start_offset_sec=0.10, is_full_mix=True
        )
        dyn = audit_audio_dynamic_arc(
            a_out, sr,
            {
                "f2_intro": (0.1, 8.9),
                "verse1": (8.9, 35.5),
                "chorus1": (35.5, 53.2),
                "verse2_rap": (53.2, 71.1),
                "chorus2_vocoder": (71.1, 88.9),
                "bridge": (88.9, 108.8),
                "polyphonic_solo": (108.9, min(135.6, dur - 2.0)),
                "final_climax": (min(135.6, dur - 5.0), min(153.4, dur - 1.0)),
                "outro": (min(153.4, dur - 6.0), dur - 0.3),
            },
        )
        results.append({
            "runId": rid,
            "cfgScale": cfg,
            "segmentArtifact": art.to_dict(),
            "fullSplice": splice_info,
            "fullWavPath": str(full_wav),
            "auditionMp3s": mp3s,
            "soloPolyphony6Stem": poly,
            "qualityGateV2": qg,
            "dynamicArc": dyn,
        })
        st_db = poly["stemsRmsDb"]
        print(
            f"  DONE {rid}: fullDur={splice_info['durationSec']}s segElapsed={art.elapsed_sec}s "
            f"prefixExact={splice_info['prefixPcmExact']} stop={art.stop_reason} "
            f"audioInt={qg['pillars']['audioIntegrity']['status']} "
            f"harmAvoid={qg['pillars']['harmonicIntegrity']['detail']['meanAvoidClashPct']}% "
            f"SOLO_6STEM[gtr={st_db['guitar']}dB pno={st_db['piano']}dB oth={st_db['other']}dB "
            f"pocket={poly['soloOtherPocket']['verdict']}] dynRange={dyn['sectionRmsRangeDb']}dB",
            flush=True,
        )

    (OUT_DIR / "v7c_hop2_report.json").write_text(
        json.dumps(results, indent=2, ensure_ascii=False, default=lambda o: bool(o) if isinstance(o, np.bool_) else float(o))
    )
    print("\n=== V7C GUIDED POLYPHONIC SOLO + CLIMAX + OUTRO COMPLETE ===", flush=True)


if __name__ == "__main__":
    main()

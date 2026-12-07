"""Phase 05.2 Long-Form Native Benchmark (A vs B vs C) & Phase 10 Gate 6 (60-90s Sequential Arrangement).

Directly compares three long-form production strategies on the exact same YuE2-3B-Q8_0 Metal runtime:
  A. Single unbroken 90s native generation (`longform_A_single_native_90s`, 40 bars)
  B. Sequential Musical Continuation (Phase 05.3 — chaining approved parent tokens -> next section,
     NEVER re-branching from F2!):
       Hop 0 (Approved): F2 Core Groove [0..8.89s, 4 bars]
       Hop 1 (Approved): Gate 4A v2 [0..26.67s, 12 bars: Intro + Build + Verse 1 opening]
       Hop 2 (NEW):      gate6_B_hop2_v1_ch1_postch [0..62.22s, 28 bars: completes Verse 1 + Chorus 1 + Post-Chorus]
       Hop 3 (NEW):      gate6_B_hop3_v2_88s [0..88.89s, 40 bars: chains Hop 2's tokens -> Evolved Verse 2 + Chorus 2 lift!]
  C. Negative Control: audited Phase 06.2 v8 spliced multi-take master (first 90s of `08d`),
     proving why unrelated splicing degrades splice boundaries, tempo/pitch consistency, and singer/room cohesion.

Measures exact runtime limits (tokens, duration, elapsed sec, peak RSS MB, stop reason),
prefix sample-exact preservation, Production Quality Gate V2, and exports lightweight MP3 slices for full ear review!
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

from engine.continuity.quality_gate import analyze_audio_continuity
from engine.production_intelligence import (
    audit_score_compliance,
    audit_splice_boundaries,
    evaluate_production_quality_gate_v2,
    probe_yue2_runtime_limits,
    run_yue2_native_generation,
)

BASE_OUT = REPO_ROOT / "outputs/exports/Phase070_Quality_Recovery"
G4_DIR = BASE_OUT / "03_gate4_vocal_cohesion"
G6_DIR = BASE_OUT / "05_gate6_sequential_continuation_and_longform_bench"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/phase070_exp3_gate6")
G6_DIR.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

BPM = 108.0
BAR_SEC = 4.0 * 60.0 / BPM
SR = 48000
BAR_N = int(round(BAR_SEC * SR))
PICKUP_N = int(round(2.0 * 60.0 / BPM * SR))

# Purely positive style prompt (ZERO negative timbre words like "violin"!)
STYLE_COHESIVE = (
    "1980s french boogie funk, modern disco soul, 108 bpm, E minor, "
    "smooth relaxed silky male soul vocal, laid-back breathy phrasing, lush stacked chorus harmonies, "
    "warm rhodes electric piano, sticky muted wah funk guitar, punchy analog synth bass, "
    "tight linn drum machine groove with natural native drum fills, light shaker and conga percussion, "
    "warm analog studio room mix"
)

# 28-bar (62.2s) 2-voice native ABC: Intro(4) + Build(4) + Verse1(8) + Chorus1(8) + PostChorus(4)
ABC_28 = """X:1
T:AFTER HOURS Gate 6 Hop 2 (28 Bars)
M:4/4
L:1/16
Q:1/4=108
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:Em
% intro
V: Vocal
"Em7"z16|"A7"z16|"Cmaj7"z16|"B7"z16|
V: Ins
E2z1e1 z2d2 B2A2 G1A1B2|A2z1^c1 z2e2 ^c2B2 A1B1^c2|c2z1e1 z2g2 e2d2 c1B1A2|B2z1^d1 z2f2 a2f2 ^d1^c1B2|
% groove_build
V: Vocal
"Em7"z16|"A7"z16|"Cmaj7"z16|"B7"z16|
V: Ins
E2z1e1 z2g2 e2d2 B1G1E2|A2z1^c1 z2e2 g2e2 ^c1B1A2|c2z1e1 z2g2 b2g2 e1d1c2|B2z1^d1 z2f2 a2f2 ^d1^c1B2|
% verse_1
V: Vocal
"Em7"z4 B4 d4 B4|"A7"A8 z8|"Cmaj7"z4 G4 B4 G4|"B7"F8 z8|
V: Ins
E2z1e1 z2d2 B2A2 G1A1B2|A2z1^c1 z2e2 ^c2B2 A1B1^c2|c2z1e1 z2g2 e2d2 c1B1A2|B2z1^d1 z2f2 a2f2 ^d1^c1B2|
V: Vocal
"Em7"z4 B4 e4 d4|"A7"^c8 z8|"Cmaj7"z4 B4 G4 E4|"B7"F8 z8|
V: Ins
E2z1e1 z2d2 B2A2 G1A1B2|A2z1^c1 z2e2 ^c2B2 A1B1^c2|c2z1e1 z2g2 e2d2 c1B1A2|B2z1^d1 z2f2 a2f2 ^d1^c1B2|
% chorus_1
V: Vocal
"Em7"e4 d2B2 G2B2 d4|"A7"e4 ^c2A2 E4 z4|"Cmaj7"d4 B2G2 E2G2 B4|"B7"F4 ^D2F2 B4 z4|
V: Ins
E2z1e1 z2g2 e2d2 B1G1E2|A2z1^c1 z2e2 g2e2 ^c1B1A2|c2z1e1 z2g2 b2g2 e1d1c2|B2z1^d1 z2f2 a2f2 ^d1^c1B2|
V: Vocal
"Em7"g4 e2d2 B2d2 e4|"A7"f4 e2^c2 A4 z4|"Cmaj7"d4 B2G2 E4 z4|"B7"F4 B4 z8|
V: Ins
E2z1e1 z2g2 e2d2 B1G1E2|A2z1^c1 z2e2 g2e2 ^c1B1A2|c2z1e1 z2g2 b2g2 e1d1c2|B2z1^d1 z2f2 a2f2 ^d1^c1B2|
% post_chorus
V: Vocal
"Em7"z8 e2d2 B4|"A7"z16|"Cmaj7"z8 d2B2 G4|"B7"z16|
V: Ins
z2g2 e2z1d1 B2e2 g2a2|z2^c'2 a2z1g1 e2a2 ^c'2a2|z2b2 g2z1e1 c2g2 b2g2|z2a2 f2z1^d1 B2f2 a1g1f2|
"""

LYRICS_28 = """[intro]

[verse]
Late at night
Just you and me
Feel the groove
So endlessly

[chorus]
After hours, show me the way
Stay with me, night and day
Hold me close in the velvet light
After hours, all through the night

[post_chorus]
Ooh baby, feel that groove
"""

# 40-bar (88.9s) extends ABC_28 with Evolved Verse 2 (12 bars: call-and-response + richer rhythm!)
ABC_40 = ABC_28 + """% verse_2_evolved
V: Vocal
"Em7"z2 B2 d2e2 g2e2 d4|"A7"^c4 A2G2 E4 z4|"Cmaj7"z2 G2 B2d2 e2d2 B4|"B7"A4 F2^D2 B,4 z4|
V: Ins
E2z1e1 z2g2 b2g2 e1d1B2|A2z1^c1 z2e2 a2g2 e1^c1A2|c2z1e1 z2g2 b2a2 g1e1c2|B2z1^d1 z2f2 b2a2 f1^d1B2|
V: Vocal
"Em7"z4 e4 d2B2 G4|"A7"z4 ^c4 A2E2 z4|"Cmaj7"z4 d4 B2G2 E4|"B7"F4 ^D2F2 B4 z4|
V: Ins
E2z1e1 z2g2 b2g2 e1d1B2|A2z1^c1 z2e2 a2g2 e1^c1A2|c2z1e1 z2g2 b2a2 g1e1c2|B2z1^d1 z2f2 b2a2 f1^d1B2|
V: Vocal
"Em7"g4 e2d2 B4 z4|"A7"e4 ^c2A2 G4 z4|"Cmaj7"d4 B2G2 E4 z4|"B7"F4 B4 z8|
V: Ins
z2g2 e2d2 B2e2 g2b2|z2a2 g2e2 ^c2e2 a2g2|z2g2 e2d2 c2e2 g2b2|z2f2 ^d2B2 ^d2f2 b2a2|
"""

LYRICS_40 = LYRICS_28 + """
[verse]
City lights shining slow
Take my hand, don't let me go
Midnight breeze calling soft
You and me, never lost
"""


def _slice_mp3(wav: Path, prefix: str, segs: list[tuple[str, int, int]]) -> None:
    for tag, ss, dur in segs:
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(wav), "-ss", str(ss), "-t", str(dur),
             "-ar", "22050", "-b:a", "64k", str(AUD_DIR / f"{prefix}_{tag}.mp3"), "-loglevel", "error"],
            check=True,
        )


def main() -> None:
    limits = probe_yue2_runtime_limits()
    print("=== YUE2 COMPILED RUNTIME LIMITS ===", flush=True)
    print(json.dumps(limits["compiledLimits"], indent=2), flush=True)

    # -------------------------------------------------------------------------
    # A. SINGLE UNBROKEN 90s NATIVE GENERATION (40 bars from scratch)
    # -------------------------------------------------------------------------
    print("\n>>> [Phase 05.2 — Method A] Running single unbroken 90s native YuE2 generation...", flush=True)
    art_a = run_yue2_native_generation(
        run_id="longform_A_single_native_90s",
        out_dir=G6_DIR,
        style=STYLE_COHESIVE,
        lyrics=LYRICS_40,
        abc=ABC_40,
        cot="full",
        duration_sec=90.0,
        lm_seed=7601,
        seed=8601,
        steps=32,
    )
    wav_a = Path(art_a.wav_path)
    _slice_mp3(wav_a, "A_single90s", [("part1_00_45", 0, 45), ("part2_45_90", 45, 45)])
    qg_a = evaluate_production_quality_gate_v2(
        wav_a, expected_bpm=BPM, bar_chords=["Em9", "A13", "Cmaj9", "B9"] * 10, start_offset_sec=0.10, is_full_mix=True
    )
    print(
        f"  DONE Method A: dur={art_a.duration_sec}s tokens={art_a.token_count} "
        f"elapsed={art_a.elapsed_sec}s rss={art_a.peak_rss_mb}MB stop={art_a.stop_reason} "
        f"harmAvoid={qg_a['pillars']['harmonicIntegrity']['detail']['meanAvoidClashPct']}% "
        f"audioInt={qg_a['pillars']['audioIntegrity']['status']}",
        flush=True,
    )

    # -------------------------------------------------------------------------
    # B. SEQUENTIAL MUSICAL CONTINUATION (Phase 05.3 & Gate 6!)
    #    Hop 1 (Gate 4A v2, 27s) -> Hop 2 (62s, 28 bars) -> Hop 3 (89s, 40 bars)
    # -------------------------------------------------------------------------
    hop1_wav = G4_DIR / "gate4_A_v2_clean_cogenerated.wav"
    hop1_tok = (G4_DIR / "gate4_A_v2_clean_cogenerated_tokens.csv").read_text().strip()
    hop1_keep_sec = round(12 * BAR_SEC, 3)  # 26.667s (12 bars)

    print("\n>>> [Phase 05.2 / Gate 6 — Method B Hop 2] Chaining Gate 4A v2 (26.7s) -> 62.5s (Verse1+Chorus1+PostCh)...", flush=True)
    art_b2 = run_yue2_native_generation(
        run_id="gate6_B_hop2_62s",
        out_dir=G6_DIR,
        style=STYLE_COHESIVE,
        lyrics=LYRICS_28,
        abc=ABC_28,
        cot="full",
        duration_sec=63.0,
        lm_seed=7612,
        seed=8612,
        steps=32,
        source_tokens_csv=hop1_tok,
        source_start_sec=0.0,
        source_end_sec=hop1_keep_sec,
        parent_run_id="gate4_A_v2_clean_cogenerated",
        parent_wav_for_exact_prefix=hop1_wav,
    )
    wav_b2 = Path(art_b2.wav_path)
    print(
        f"  DONE Hop 2: dur={art_b2.duration_sec}s tokens={art_b2.token_count} "
        f"elapsed={art_b2.elapsed_sec}s rss={art_b2.peak_rss_mb}MB "
        f"prefixExact={art_b2.prefix_pcm_exact} stop={art_b2.stop_reason}",
        flush=True,
    )

    # Chain Hop 3 STRICTLY from Hop 2's tokens (NOT re-branching from F2!)
    hop2_tok = Path(art_b2.tokens_path).read_text().strip()
    hop2_keep_sec = min(art_b2.duration_sec - 0.3, round(28 * BAR_SEC, 3))
    print(f"\n>>> [Phase 05.2 / Gate 6 — Method B Hop 3] Chaining Hop 2 ({hop2_keep_sec:.2f}s) -> 90s (Evolved Verse 2)...", flush=True)
    art_b3 = run_yue2_native_generation(
        run_id="gate6_B_hop3_sequential_90s",
        out_dir=G6_DIR,
        style=STYLE_COHESIVE,
        lyrics=LYRICS_40,
        abc=ABC_40,
        cot="full",
        duration_sec=90.0,
        lm_seed=7623,
        seed=8623,
        steps=32,
        source_tokens_csv=hop2_tok,
        source_start_sec=0.0,
        source_end_sec=hop2_keep_sec,
        parent_run_id="gate6_B_hop2_62s",
        parent_wav_for_exact_prefix=wav_b2,
    )
    wav_b3 = Path(art_b3.wav_path)
    _slice_mp3(wav_b3, "B_seq90s", [("part1_00_45", 0, 45), ("part2_45_90", 45, 45)])
    qg_b3 = evaluate_production_quality_gate_v2(
        wav_b3, expected_bpm=BPM, bar_chords=["Em9", "A13", "Cmaj9", "B9"] * 10, start_offset_sec=0.10, is_full_mix=True
    )
    cont_b3 = analyze_audio_continuity(
        wav_b2, wav_b3, edit_method="native_continuation", protected_prefix_sec=hop2_keep_sec - 0.15, run_panns=True
    )
    print(
        f"  DONE Method B Hop 3: dur={art_b3.duration_sec}s tokens={art_b3.token_count} "
        f"elapsed={art_b3.elapsed_sec}s rss={art_b3.peak_rss_mb}MB "
        f"prefixExact={art_b3.prefix_pcm_exact} stop={art_b3.stop_reason} "
        f"harmAvoid={qg_b3['pillars']['harmonicIntegrity']['detail']['meanAvoidClashPct']}% "
        f"audioInt={qg_b3['pillars']['audioIntegrity']['status']} pannsCos={cont_b3.get('pannsTagCosine')}",
        flush=True,
    )

    # -------------------------------------------------------------------------
    # C. NEGATIVE CONTROL: Spliced Multi-Take Master (v8 first 90s)
    # -------------------------------------------------------------------------
    v8_bed_p = REPO_ROOT / "outputs/exports/Phase062_After_Hours/08e_Instrumental_VocalReady_Bed.wav"
    ctrl_c = {"available": v8_bed_p.is_file()}
    if v8_bed_p.is_file():
        v8_arr, v8_sr = sf.read(str(v8_bed_p), dtype="float64", always_2d=True)
        # First 90s contains Bar 32 splice boundary (72.22s)!
        spl_c = audit_splice_boundaries(
            v8_arr[: 90 * v8_sr], v8_sr,
            [PICKUP_N + 32 * BAR_N],
            reference_downbeat_samples=[PICKUP_N + b * BAR_N for b in (12, 16, 20, 24, 28)],
        )
        ctrl_c.update({
            "role": "NEGATIVE_CONTROL_DO_NOT_USE_AS_MAIN_PATH",
            "spliceBoundaryAudit90s": spl_c,
            "knownDefects": [
                "Empty-timeline crossfade cuts -15.1 dB off Bar 32 downbeat attack",
                "Uses np.interp non-pitch-preserving resampling across 4-bar blocks",
                "Stitches unrelated YuE2 takes (s2 + v8_evolved_v2ch2_s1) with external Logic snare fill",
            ],
        })

    report = {
        "experiment": "Phase 05.2 Long-Form Native Benchmark (A vs B vs C) & Gate 6 (90s Sequential Arrangement)",
        "runtimeLimits": limits,
        "methodA_singleNative90s": {"artifact": art_a.to_dict(), "qualityGateV2": qg_a},
        "methodB_sequentialContinuation90s": {
            "chain": ["F2 (8.9s)", "Gate4A_v2 (26.7s)", "Hop2 (62.5s)", "Hop3 (90s)"],
            "hop2Artifact": art_b2.to_dict(),
            "hop3Artifact": art_b3.to_dict(),
            "qualityGateV2": qg_b3,
            "continuityHop2ToHop3": cont_b3,
        },
        "methodC_splicedNegativeControl": ctrl_c,
    }
    (G6_DIR / "phase052_and_gate6_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False))
    print("\n=== PHASE 05.2 & GATE 6 COMPLETE ===", flush=True)


if __name__ == "__main__":
    main()

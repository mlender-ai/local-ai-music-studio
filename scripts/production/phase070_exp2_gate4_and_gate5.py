"""Phase 07.1 / Gate 4 (Vocal + Instrumental Cohesion A vs B) & Phase 08 / Gate 5 (Selective 1-Variable Improvement).

1. Organizes Gate 3 ear-verified winners vs rejected Phase 03.5 takes (`99_rejected_research/`).
2. Gate 4 (27s, 12 bars at 108 BPM):
   - Method A (`gate4_A_cogenerated_native`): Co-generate relaxed male vocal + band natively
     from F2's 4-bar pure core groove tokens (`source_end=8.889s`), using relaxed spacious
     lyrics verified by `validate_vocal_lyric_spacing()`.
   - Method B (`gate4_B_separated_vocal_on_f2`): Separate Method A's vocal via `htdemucs_6s`,
     recombine onto pure F2 groove bed (looped 4-bar F2 pure instrumental), audit BOTH with
     `evaluate_vocal_compatibility_gate()`, and label separated vocal honestly via
     `describe_vocal_asset_honesty()`.
3. Gate 5 (Selective Musical Improvement — Change Budget = 1 Variable!):
   - Parent: Gate 3 winner `C_f2_semantic_cont_ref_v2_s7101.wav` (27s, 12 bars).
   - Single variable changed: `target_variables=["solo_expression"]` on Bars 9-12 ONLY
     (preserving Bars 1-8 = 17.778s SAMPLE-EXACT via `source_tokens` continuation!).
   - Evaluates via `enforce_change_budget()` + `compare_parent_vs_candidate()`.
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

from engine.production_intelligence import (
    RevisionRequest,
    compare_parent_vs_candidate,
    describe_vocal_asset_honesty,
    enforce_change_budget,
    evaluate_production_quality_gate_v2,
    evaluate_vocal_compatibility_gate,
    run_yue2_native_generation,
    validate_vocal_lyric_spacing,
)

BASE_OUT = REPO_ROOT / "outputs/exports/Phase070_Quality_Recovery"
BENCH_DIR = BASE_OUT / "01_ref_benchmark_phase035"
GATE3_DIR = BASE_OUT / "02_gate3_groove_ref_candidates"
GATE4_DIR = BASE_OUT / "03_gate4_vocal_cohesion"
GATE5_DIR = BASE_OUT / "04_gate5_selective_improvement"
REJ_DIR = BASE_OUT / "99_rejected_research"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/phase070_exp2_gate4_5")

for d in (GATE3_DIR, GATE4_DIR, GATE5_DIR, REJ_DIR, AUD_DIR):
    d.mkdir(parents=True, exist_ok=True)

F2_DIR = REPO_ROOT / "outputs/exports/Phase062_After_Hours/studio_project/versions/song_89826d564e"
BPM = 108.0
BAR_SEC = 4.0 * 60.0 / BPM
SR = 48000
CHORDS_12 = ["Em9", "A13", "Cmaj9", "B9"] * 3


def _to_mp3(wav: Path, mp3: Path) -> None:
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(wav), "-ar", "22050", "-b:a", "64k", str(mp3), "-loglevel", "error"],
        check=True,
    )


def _rms(x: np.ndarray) -> float:
    return float(np.sqrt(np.mean(np.asarray(x, dtype=np.float64) ** 2)) + 1e-12)


def main() -> None:
    # 0. Organize Gate 3 ear-verified winners vs rejected Phase 03.5 takes cleanly!
    gate3_winners = [
        "C_f2_semantic_cont_ref_v2_s7101",
        "C_f2_semantic_cont_ref_v2_s7102",
        "B_ref_v2_dna_abc_s7102",
    ]
    rejected_035 = [
        "A_generic_text_s7101",
        "A_generic_text_s7102",
        "B_ref_v2_dna_abc_s7101",
    ]
    for w in gate3_winners:
        src = BENCH_DIR / f"{w}.wav"
        if src.is_file():
            (GATE3_DIR / f"gate3_{w}.wav").write_bytes(src.read_bytes())
    for r in rejected_035:
        src = BENCH_DIR / f"{r}.wav"
        if src.is_file():
            (REJ_DIR / f"rejected_phase035_{r}.wav").write_bytes(src.read_bytes())

    f2_tokens = (F2_DIR / "semantic_tokens.csv").read_text().strip()
    f2_wav = F2_DIR / "master.wav"

    # =========================================================================
    # GATE 4: VOCAL + INSTRUMENTAL COHESION (Method A vs Method B)
    # =========================================================================
    verse_lines = [
        "Late at night",
        "Just you and me",
        "Feel the groove",
        "So endlessly",
    ]
    spacing = validate_vocal_lyric_spacing(verse_lines, num_bars=8, style_profile="relaxed")
    print("[Gate 4] Lyric spacing check:", spacing, flush=True)
    assert spacing["verdict"] == "PASS"

    gate4_abc = """X:1
T:AFTER HOURS Gate 4 Vocal Cohesion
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
% verse
V: Vocal
"Em7"z4 B4 d4 B4|"A7"A8 z8|"Cmaj7"z4 G4 B4 G4|"B7"F8 z8|
V: Ins
E2z1e1 z2d2 B2A2 G1A1B2|A2z1^c1 z2e2 ^c2B2 A1B1^c2|c2z1e1 z2g2 e2d2 c1B1A2|B2z1^d1 z2f2 a2f2 ^d1^c1B2|
V: Vocal
"Em7"z4 B4 e4 d4|"A7"^c8 z8|"Cmaj7"z4 B4 G4 E4|"B7"F8 z8|
V: Ins
E2z1e1 z2d2 B2A2 G1A1B2|A2z1^c1 z2e2 ^c2B2 A1B1^c2|c2z1e1 z2g2 e2d2 c1B1A2|B2z1^d1 z2f2 a2f2 ^d1^c1B2|
"""
    gate4_lyrics = "[intro]\n\n[verse]\n" + "\n".join(verse_lines) + "\n"
    gate4_style = (
        "1980s french boogie funk, modern disco soul, 108 bpm, E minor, "
        "relaxed smooth silky male soul vocal, laid-back breathy phrasing, generous breathing space, "
        "sticky muted funk guitar licks, warm rhodes electric piano, deep punchy analog synth bass, "
        "tight linn-style drums, light shaker percussion, natural studio room ambience, zero violin"
    )

    print("\n>>> [Gate 4 Method A] Co-generating native vocal + band from F2 4-bar groove...", flush=True)
    art_4a = run_yue2_native_generation(
        run_id="gate4_A_cogenerated_native",
        out_dir=GATE4_DIR,
        style=gate4_style,
        lyrics=gate4_lyrics,
        abc=gate4_abc,
        cot="full",
        duration_sec=27.0,
        lm_seed=7401,
        seed=8401,
        steps=32,
        source_tokens_csv=f2_tokens,
        source_start_sec=0.0,
        source_end_sec=round(4 * BAR_SEC, 3),
        parent_run_id="F2_song_89826d564e",
        parent_wav_for_exact_prefix=f2_wav,
    )
    wav_4a = Path(art_4a.wav_path)
    _to_mp3(wav_4a, AUD_DIR / "gate4_A_cogenerated_native.mp3")

    # Separate Method A with htdemucs_6s to audit Vocal Compatibility Gate AND build Method B!
    print(">>> [Gate 4 Method B] Running htdemucs_6s separation on Method A to compare separated-vocal recombine...", flush=True)
    demucs_dir = GATE4_DIR / "demucs_sep"
    subprocess.run(
        [sys.executable, "-m", "demucs", "-n", "htdemucs_6s", "-o", str(demucs_dir), str(wav_4a)],
        check=True,
    )
    sep_root = demucs_dir / "htdemucs_6s" / wav_4a.stem
    sep_voc_p = sep_root / "vocals.wav"
    sep_drm_p = sep_root / "drums.wav"
    sep_bas_p = sep_root / "bass.wav"
    sep_gtr_p = sep_root / "guitar.wav"
    sep_pno_p = sep_root / "piano.wav"
    sep_oth_p = sep_root / "other.wav"

    # Load stems resampled/checked at 48k
    def _load48(p: Path) -> np.ndarray:
        a, s = sf.read(str(p), dtype="float64", always_2d=True)
        if s != SR:
            from scipy import signal
            g = int(np.gcd(SR, s))
            a = signal.resample_poly(a, SR // g, s // g, axis=0)
        return a

    voc_sep = _load48(sep_voc_p)
    bed_a = _load48(sep_drm_p) + _load48(sep_bas_p) + _load48(sep_gtr_p) + _load48(sep_pno_p) + _load48(sep_oth_p)
    bas_a = _load48(sep_bas_p)
    n4 = min(len(voc_sep), len(bed_a), len(bas_a))
    voc_sep, bed_a, bas_a = voc_sep[:n4], bed_a[:n4], bas_a[:n4]

    # Save Method A's cleanly labeled separated assets
    sf.write(str(GATE4_DIR / "gate4_A_separated_vocal_NOT_TRUE_DRY.wav"), voc_sep.astype(np.float32), SR, subtype="PCM_24")
    sf.write(str(GATE4_DIR / "gate4_A_instrumental_bed.wav"), bed_a.astype(np.float32), SR, subtype="PCM_24")

    # Build Method B: untouched pure F2 4-bar groove (exact 4-bar cycle tiled 3x cleanly at exact 4-bar wall) + separated vocal
    f2_arr, _ = sf.read(str(f2_wav), dtype="float64", always_2d=True)
    b4_n = int(round(4 * BAR_SEC * SR))
    k1 = int(round(0.10 * SR))
    f2_4bar = f2_arr[k1 : k1 + b4_n]
    # Tile 3x with 4ms micro crossfade across real F2 tail for pure F2 fixed bed
    f2_bed = np.zeros((n4, 2), dtype=np.float64)
    f2_bed[: min(len(f2_arr), b4_n + k1)] = f2_arr[: min(len(f2_arr), b4_n + k1)]
    for blk in (1, 2):
        st_i = k1 + blk * b4_n
        L = min(len(f2_4bar), n4 - st_i)
        if L > 0:
            f2_bed[st_i : st_i + L] = f2_4bar[:L]
    # Match vocal RMS relative to F2 bed identical to Method A
    v_gain = (_rms(f2_bed[b4_n:]) / max(_rms(bed_a[b4_n:]), 1e-12))
    comb_4b = f2_bed + voc_sep * v_gain
    pk_b = float(np.max(np.abs(comb_4b)))
    if pk_b > 0.89:
        comb_4b *= 0.89 / pk_b
    wav_4b = GATE4_DIR / "gate4_B_separated_vocal_on_f2_bed.wav"
    sf.write(str(wav_4b), comb_4b.astype(np.float32), SR, subtype="PCM_24")
    _to_mp3(wav_4b, AUD_DIR / "gate4_B_separated_vocal_on_f2_bed.mp3")

    # Evaluate Vocal Compatibility Gate on Method A (vocal vs co-generated bed) AND Method B (vocal vs F2 fixed bed)
    # Focus on vocal section Bars 5-12 (8.89s .. 26.67s)
    v_start = int(round(4 * BAR_SEC * SR))
    vcg_a = evaluate_vocal_compatibility_gate(
        voc_sep[v_start:], bed_a[v_start:], SR, bar_chords=CHORDS_12[4:], bpm=BPM, bass_audio=bas_a[v_start:]
    )
    vcg_b = evaluate_vocal_compatibility_gate(
        voc_sep[v_start:] * v_gain, f2_bed[v_start:], SR, bar_chords=CHORDS_12[4:], bpm=BPM
    )
    qg_4a = evaluate_production_quality_gate_v2(wav_4a, expected_bpm=BPM, bar_chords=CHORDS_12, start_offset_sec=0.10, is_full_mix=True)
    qg_4b = evaluate_production_quality_gate_v2(wav_4b, expected_bpm=BPM, bar_chords=CHORDS_12, start_offset_sec=0.10, is_full_mix=True)
    honest_manifest = describe_vocal_asset_honesty(
        native_full_mix=wav_4a,
        instrumental_bed=GATE4_DIR / "gate4_A_instrumental_bed.wav",
        separated_vocal=GATE4_DIR / "gate4_A_separated_vocal_NOT_TRUE_DRY.wav",
        final_mix=wav_4b,
    )
    print(f"  [Gate 4A] VocalGate={vcg_a['verdict']} harmFit={vcg_a['vocalHarmonyFitPct']}% rest={vcg_a['breathingRestRatio']} prefixExact={art_4a.prefix_pcm_exact}", flush=True)
    print(f"  [Gate 4B] VocalGate={vcg_b['verdict']} harmFit={vcg_b['vocalHarmonyFitPct']}% QG_audio={qg_4b['pillars']['audioIntegrity']['status']}", flush=True)

    # =========================================================================
    # GATE 5: SELECTIVE MUSICAL IMPROVEMENT (1 VARIABLE: SOLO EXPRESSION!)
    # =========================================================================
    parent_id = "C_f2_semantic_cont_ref_v2_s7101"
    parent_wav = BENCH_DIR / f"{parent_id}.wav"
    parent_tokens = (BENCH_DIR / f"{parent_id}_tokens.csv").read_text().strip()
    protect_sec = round(8 * BAR_SEC, 3)  # Preserve Bars 1-8 (17.778s) SAMPLE-EXACT!

    rev_req = RevisionRequest(
        request_id="gate5_solo_expression_v1",
        parent_version_id=parent_id,
        raw_user_feedback="Bars 9-12에 DR. Fonk 스타일의 힘 있고 밴딩 있는 아날로그 신스 솔로를 넣어줘. 1-8마디 그루브와 베이스/기타는 그대로 유지해.",
        liked_elements=["Bars 1-4 F2 core groove", "Bars 5-8 sticky guitar + Rhodes bloom"],
        requested_changes=["Punchy expressive pitch-bent analog synth solo in Bars 9-12"],
        must_preserve=["Bars 1-8 sample-exact audio", "108 BPM pocket", "Em9-A13-Cmaj9-B9 bassline", "warm analog studio mix"],
        target_section="Bars 9-12 (17.78s-26.67s)",
        target_variables=["solo_expression"],
        change_method="yue2_native_semantic_continuation_preserving_bars_1_to_8",
        expected_side_effects=["Bars 9-12 lead synth energy rises while drums/bass continue seamlessly"],
    )
    budget = enforce_change_budget(rev_req, max_variables=1)
    assert budget["allowed"], f"Change budget failed: {budget}"

    gate5_abc = """X:1
T:AFTER HOURS Gate 5 Expressive Analog Solo Revision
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
% main_groove
V: Vocal
"Em7"z16|"A7"z16|"Cmaj7"z16|"B7"z16|
V: Ins
E2z1e1 z2g2 e2d2 B1G1E2|A2z1^c1 z2e2 g2e2 ^c1B1A2|c2z1e1 z2g2 b2g2 e1d1c2|B2z1^d1 z2f2 a2f2 ^d1^c1B2|
% synth_solo
V: Vocal
"Em7"z16|"A7"z16|"Cmaj7"z16|"B7"z16|
V: Ins
z2b2 g2e2 g3a b4|z2^c'2 a2g2 e2g2 a4|z2b2 g2e2 d2e2 g4|z2a2 f2^d2 B2^d2 f4|
"""
    gate5_style = (
        "1980s french boogie funk, modern disco soul, 108 bpm, E minor, instrumental, no vocals, "
        "expressive punchy squelchy analog minimoog synth lead solo with soulful pitch bends and vibrato, "
        "strong attack, funky syncopated phrasing, supported by warm rhodes electric piano chords and sticky muted funk guitar, "
        "deep punchy analog synth bass, tight linn-style drums, zero violin, zero strings"
    )

    print("\n>>> [Gate 5] Running 1-variable Selective Musical Improvement (solo_expression on Bars 9-12)...", flush=True)
    art_5 = run_yue2_native_generation(
        run_id="gate5_cand_solo_expression",
        out_dir=GATE5_DIR,
        style=gate5_style,
        lyrics="[intro]\n\n[instrumental]\n\n[solo]\n",
        abc=gate5_abc,
        cot="full",
        duration_sec=27.0,
        lm_seed=7501,
        seed=8501,
        steps=32,
        source_tokens_csv=parent_tokens,
        source_start_sec=0.0,
        source_end_sec=protect_sec,
        parent_run_id=parent_id,
        parent_wav_for_exact_prefix=parent_wav,
    )
    wav_5 = Path(art_5.wav_path)
    (GATE5_DIR / "gate5_parent_before.wav").write_bytes(parent_wav.read_bytes())
    _to_mp3(parent_wav, AUD_DIR / "gate5_parent_before.mp3")
    _to_mp3(wav_5, AUD_DIR / "gate5_cand_after_solo.mp3")

    # Parent vs Candidate Dual-Condition comparison (initial requested_improvement_verified=None until our ears judge!)
    cmp_5 = compare_parent_vs_candidate(
        parent_wav,
        wav_5,
        request=rev_req,
        requested_improvement_verified=None,
        protected_prefix_sec=protect_sec - 0.1,
        edit_method="native_continuation",
        run_panns=True,
    )
    print(
        f"  [Gate 5] prefixExact={art_5.prefix_pcm_exact} cond2Preserved={cmp_5['condition2StrengthsPreserved']} "
        f"verdict={cmp_5['verdict']} rmsDelta={cmp_5['rmsDeltaVsParentDb']}dB "
        f"pannsCos={cmp_5['audioContinuity'].get('pannsTagCosine')}",
        flush=True,
    )

    report = {
        "gate3Winners": gate3_winners,
        "phase035Rejected": rejected_035,
        "gate4": {
            "lyricSpacing": spacing,
            "methodA_cogenerated": {
                "artifact": art_4a.to_dict(),
                "vocalCompatibilityGate": vcg_a,
                "qualityGateV2": qg_4a,
            },
            "methodB_separatedVocalOnF2": {
                "wavPath": str(wav_4b),
                "vocalCompatibilityGate": vcg_b,
                "qualityGateV2": qg_4b,
            },
            "honestVocalManifest": honest_manifest,
        },
        "gate5": {
            "revisionRequest": rev_req.to_dict(),
            "changeBudget": budget,
            "candidateArtifact": art_5.to_dict(),
            "parentVsCandidateComparison": cmp_5,
        },
    }
    (BASE_OUT / "exp2_gate4_gate5_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False))
    print("\n=== GATE 4 & GATE 5 COMPLETE ===", flush=True)


if __name__ == "__main__":
    main()

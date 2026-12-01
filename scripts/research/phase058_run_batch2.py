"""Phase 05.8 Batch 2 — Neural Layering Step 3 (Guitar over Drums+NeuralBass),
Complete Task Verification, and Gate 4 Selective Guitar Recomposition + Rollback (`10_Selective_Guitar_Edit.wav`).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from engine.generation.adapters.acestep_base_adapter import AceStepBaseAdapter, AceStepBaseJob
from engine.neural_performance.hybrid_pipeline import (
    SelectiveRecompositionLedger,
    linear_level_matched_mix,
    splice_bar_range_stem,
)
from engine.neural_performance.validator import validate_generated_stem

OUT_DIR = REPO_ROOT / "outputs" / "exports" / "Neural_Instrument_Generation_RD"
# Exact Bar 5 downbeat inside the 8-bar 00_YuE2_Golden_Reference window:
# Beat 8 = 5.163s, Beat 24 (Bar 5 beat 1) = 15.861s -> offset = 10.698s; End = 21.333s
BAR5_START_SEC = 10.698
BAR8_END_SEC = 21.333


def main() -> None:
    backing_wav = OUT_DIR / "02_Fixed_Backing_Track.wav"
    yue2_drums = OUT_DIR / "yue2_aligned_48k" / "drums.wav"
    yue2_bass = OUT_DIR / "yue2_aligned_48k" / "bass.wav"
    guitar_a_wav = OUT_DIR / "03_ACE_Base_Guitar_A.wav"
    layer_bass_wav = OUT_DIR / "experiment_layering" / "step2_ace_lego_bass_on_yue2_drums.wav"
    edit1_aggressive_wav = OUT_DIR / "experiment_selective_edit" / "edit1_guitar_more_aggressive.wav"

    for p in (backing_wav, yue2_drums, yue2_bass, guitar_a_wav, layer_bass_wav, edit1_aggressive_wav):
        assert p.exists(), f"Missing Batch 1 artifact: {p}"

    # 1. Build Step 2 mix (`yue2_drums + step2_ace_lego_bass`) as conditioning audio for Layering Step 3
    layer_dir = OUT_DIR / "experiment_layering"
    step2_mix_wav = layer_dir / "step2_mix_drums_plus_neural_bass.wav"
    step2_mix_info = linear_level_matched_mix(
        [
            ("yue2_drums", yue2_drums, -21.5),
            ("ace_lego_bass", layer_bass_wav, -21.5),
        ],
        step2_mix_wav,
    )

    step3_guitar_wav = layer_dir / "step3_ace_lego_guitar1_on_drums_neural_bass.wav"
    complete_out_wav = OUT_DIR / "experiment_complete" / "ace_base_complete_bass_guitar_from_drums.wav"
    edit_dir = OUT_DIR / "experiment_selective_edit"
    edit2_sparse_wav = edit_dir / "edit2_guitar_sparser_syncopated.wav"
    edit3_bends_full_wav = edit_dir / "edit3_guitar_bars5to8_bends_harmonics_full.wav"

    jobs = [
        # Experiment 02 Step 3: Guitar layered over YuE2 Drums + ACE-Step Lego Neural Bass
        AceStepBaseJob(
            job_id="layer_step3_neural_guitar1",
            task_type="lego",
            track_name="guitar",
            src_audio=str(step2_mix_wav),
            output_wav=str(step3_guitar_wav),
            caption=(
                "isolated solo electric guitar track only, raw British alternative rock crunchy tube amp, "
                "tight rhythmic rock riff and melodic chords harmonically locked to the bassline and drum pocket, "
                "clear pick articulation, no drums, no bass, no vocals"
            ),
            lyrics="[Instrumental]",
            instrumental=True,
            bpm=90,
            keyscale="G major",
            timesignature="4",
            inference_steps=50,
            guidance_scale=7.0,
            shift=3.0,
            infer_method="ode",
            sampler_mode="euler",
            seed=58021,
            repainting_start=0.0,
            repainting_end=-1.0,
            chunk_mask_mode="explicit",
            enable_normalization=False,
        ),
        # Base Task Coverage: `complete` (bass + guitar accompaniment from drums alone)
        AceStepBaseJob(
            job_id="complete_bass_guitar_from_drums",
            task_type="complete",
            complete_track_classes=["bass", "guitar"],
            src_audio=str(yue2_drums),
            output_wav=str(complete_out_wav),
            caption=(
                "1990s British alternative rock band arrangement completing the drum groove with "
                "punchy rock electric bass and raw crunchy overdriven electric guitar riffs in G major, instrumental"
            ),
            lyrics="[Instrumental]",
            instrumental=True,
            bpm=90,
            keyscale="G major",
            timesignature="4",
            inference_steps=50,
            guidance_scale=7.0,
            shift=3.0,
            infer_method="ode",
            sampler_mode="euler",
            seed=58025,
            repainting_start=0.0,
            repainting_end=-1.0,
            chunk_mask_mode="explicit",
            enable_normalization=False,
        ),
        # Experiment 05 Edit 2: Sparser syncopated guitar on Fixed Backing Track
        AceStepBaseJob(
            job_id="edit2_guitar_sparser_syncopated",
            task_type="lego",
            track_name="guitar",
            src_audio=str(backing_wav),
            output_wav=str(edit2_sparse_wav),
            caption=(
                "isolated solo electric guitar track only, crisp edge-of-breakup indie rock tube amp, "
                "very sparse syncopated guitar stabs, stop-time rhythmic pauses, generous rests and open air "
                "between phrases, tightly locked to snare and bassline, no dense strumming, no drums, no bass, no vocals"
            ),
            lyrics="[Instrumental]",
            instrumental=True,
            bpm=90,
            keyscale="G major",
            timesignature="4",
            inference_steps=50,
            guidance_scale=7.0,
            shift=3.0,
            infer_method="ode",
            sampler_mode="euler",
            seed=58032,
            repainting_start=0.0,
            repainting_end=-1.0,
            chunk_mask_mode="explicit",
            enable_normalization=False,
        ),
        # Experiment 05 Edit 3: Full-context expressive bends + pinch harmonics for Bars 5-8 splice
        AceStepBaseJob(
            job_id="edit3_guitar_bars5to8_bends_harmonics",
            task_type="lego",
            track_name="guitar",
            src_audio=str(backing_wav),
            output_wav=str(edit3_bends_full_wav),
            caption=(
                "isolated solo lead electric guitar track only, searing expressive overdriven rock tube amp, "
                "soaring emotional full-step string bends, wide singing vibrato, biting pinch harmonics, "
                "expressive double-stop climactic rock phrasing with dramatic pauses, locked to the drums and bass, "
                "no drums, no bass, no vocals"
            ),
            lyrics="[Instrumental]",
            instrumental=True,
            bpm=90,
            keyscale="G major",
            timesignature="4",
            inference_steps=50,
            guidance_scale=7.0,
            shift=3.0,
            infer_method="ode",
            sampler_mode="euler",
            seed=58033,
            repainting_start=0.0,
            repainting_end=-1.0,
            chunk_mask_mode="explicit",
            enable_normalization=False,
        ),
    ]

    adapter = AceStepBaseAdapter(config_path="acestep-v15-base", device="auto", use_mlx_dit=True)
    print(f"[Batch 2] Launching {len(jobs)} ACE-Step 1.5 Base jobs in one model load ...", flush=True)
    batch = adapter.run_batch(jobs, timeout_sec=1800)

    if not all(j.get("success") for j in batch.jobs):
        print(json.dumps(batch.jobs, indent=2))
        raise RuntimeError("One or more Batch 2 jobs failed!")

    # Build Layering Step 3 Trio Mix (`drums + neural_bass + neural_guitar1`)
    step3_trio_wav = layer_dir / "step3_mix_drums_neural_bass_neural_guitar1.wav"
    step3_trio_info = linear_level_matched_mix(
        [
            ("yue2_drums", yue2_drums, -22.0),
            ("ace_lego_bass", layer_bass_wav, -22.0),
            ("ace_lego_guitar1", step3_guitar_wav, -20.5),
        ],
        step3_trio_wav,
    )

    # Gate 4: Selective Guitar Recomposition Ledger + Bars 5-8 Splice + Rollback Verification
    ledger = SelectiveRecompositionLedger(
        project_id="phase058_guitar_recomposition_001",
        protected_tracks={
            "yue2_drums": yue2_drums,
            "yue2_bass": yue2_bass,
            "02_Fixed_Backing_Track": backing_wav,
        },
    )
    ledger.register_take(
        take_id="take_00_guitar_A_initial",
        instrument="guitar",
        wav_path=guitar_a_wav,
        instruction="Initial Raw Alternative Rock guitar",
        target_range="bars_1_8",
    )
    ledger.register_take(
        take_id="take_01_more_aggressive",
        instrument="guitar",
        wav_path=edit1_aggressive_wav,
        instruction="Edit 1: More aggressive fuzz/overdrive riff",
        target_range="bars_1_8",
    )
    ledger.register_take(
        take_id="take_02_sparser_syncopated",
        instrument="guitar",
        wav_path=edit2_sparse_wav,
        instruction="Edit 2: Sparser syncopated stabs with rests",
        target_range="bars_1_8",
    )

    # Splice ONLY Bars 5-8 (10.698s -> 21.333s) from edit3 onto take_00 (keeping Bars 1-4 bit-exact!)
    edit3_spliced_stem = edit_dir / "edit3_guitar_bars5to8_spliced_stem.wav"
    splice_audit = splice_bar_range_stem(
        existing_stem_wav=guitar_a_wav,
        replacement_full_stem_wav=edit3_bends_full_wav,
        output_wav=edit3_spliced_stem,
        start_sec=BAR5_START_SEC,
        end_sec=BAR8_END_SEC,
        crossfade_ms=15.0,
        match_replacement_rms=True,
    )
    ledger.register_take(
        take_id="take_03_bars5to8_bends_harmonics",
        instrument="guitar",
        wav_path=edit3_spliced_stem,
        instruction="Edit 3: Bars 5-8 bends & pinch harmonics (Bars 1-4 preserved bit-exact)",
        target_range="bars_5_8",
        metadata={"splice_audit": splice_audit},
    )

    # Verify non-destructive rollback to take_00 and restore back to take_03
    rolled = ledger.rollback_to("take_00_guitar_A_initial")
    assert rolled.take_id == "take_00_guitar_A_initial"
    restored = ledger.rollback_to("take_03_bars5to8_bends_harmonics")
    assert restored.take_id == "take_03_bars5to8_bends_harmonics"

    protected_audit = ledger.verify_protected_tracks_unchanged()
    assert protected_audit["all_unchanged"], f"Protected tracks mutated: {protected_audit}"
    ledger.save(edit_dir / "selective_recomposition_ledger.json")

    # Export 10_Selective_Guitar_Edit.wav (Fixed Backing Track + Spliced Bars 5-8 Guitar Stem!)
    selective_mix_wav = OUT_DIR / "10_Selective_Guitar_Edit.wav"
    selective_mix_info = linear_level_matched_mix(
        [
            ("02_Fixed_Backing_Track", backing_wav, -19.5),
            ("guitar_bars1to4_orig_bars5to8_bends", edit3_spliced_stem, -20.5),
        ],
        selective_mix_wav,
    )

    # Run Section 11 validations on Batch 2 stems
    print("[Batch 2] Running Section 11 validations ...", flush=True)
    validations = {
        "layer_step3_neural_guitar1": validate_generated_stem(
            step3_guitar_wav, target_instrument="guitar", backing_wav=step2_mix_wav
        ),
        "complete_bass_guitar_from_drums": validate_generated_stem(
            complete_out_wav, target_instrument="guitar", backing_wav=yue2_drums
        ),
        "edit2_guitar_sparser_syncopated": validate_generated_stem(
            edit2_sparse_wav, target_instrument="guitar", backing_wav=backing_wav
        ),
        "edit3_guitar_bars5to8_spliced_stem": validate_generated_stem(
            edit3_spliced_stem, target_instrument="guitar", backing_wav=backing_wav
        ),
    }

    report = {
        "batch": "Batch 2 — Layering Step 3, Complete Task, Selective Guitar Recomposition & Rollback",
        "runtime": {
            "engine": batch.engine,
            "config_path": batch.config_path,
            "device": batch.device,
            "mlx_dit_active": batch.mlx_dit_active,
            "is_turbo_model": batch.is_turbo_model,
            "model_load_sec": batch.model_load_sec,
            "peak_rss_mb": batch.peak_rss_mb,
        },
        "jobs": batch.jobs,
        "layering_mixes": {
            "step2_drums_plus_neural_bass": step2_mix_info,
            "step3_trio": step3_trio_info,
        },
        "selective_edit_gate4": {
            "splice_audit": splice_audit,
            "protected_tracks_audit": protected_audit,
            "rollback_verified": True,
            "10_Selective_Guitar_Edit": selective_mix_info,
        },
        "validations": validations,
    }
    report_path = OUT_DIR / "batch2_layering_and_gate4_report.json"
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\n[Batch 2] Saved report -> {report_path}")
    print(
        json.dumps(
            {
                "mlx_dit_active": batch.mlx_dit_active,
                "peak_rss_mb": batch.peak_rss_mb,
                "timings_sec": {j["job_id"]: j["elapsed_sec"] for j in batch.jobs},
                "splice_untouched_preserved": splice_audit["untouched_regions_preserved"],
                "splice_edited_changed": splice_audit["edited_region_changed"],
                "protected_tracks_all_unchanged": protected_audit["all_unchanged"],
                "verdicts": {
                    k: {
                        "verdict": v["objective_verdict"],
                        "flags": v["flags"],
                        "target_share_pct": v.get("demucs_6s_bleed_audit", {}).get("target_energy_share_pct"),
                        "drums_bass_bleed_pct": v.get("demucs_6s_bleed_audit", {}).get(
                            "backing_drums_plus_bass_bleed_pct"
                        ),
                        "max_xcorr_backing": v.get("context_alignment", {}).get("max_xcorr_with_backing_50ms"),
                    }
                    for k, v in validations.items()
                },
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()

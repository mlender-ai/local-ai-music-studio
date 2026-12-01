"""Unit tests for Phase 05.8 Neural Performance Adapter, Hybrid Pipeline, and Stem Validator."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

from engine.generation.adapters.acestep_base_adapter import AceStepBaseAdapter, AceStepBaseJob
from engine.neural_performance.adapter import (
    ModelConfig,
    MusicalContext,
    NeuralPerformanceEngine,
    NeuralPerformanceRequest,
    TargetRange,
)
from engine.neural_performance.hybrid_pipeline import (
    SelectiveRecompositionLedger,
    linear_level_matched_mix,
    sha256_file,
    splice_bar_range_stem,
)
from engine.neural_performance.validator import evaluate_conditioning_proof, validate_generated_stem


def _write_sine(path: Path, freq_hz: float, dur_sec: float = 2.0, sr: int = 48000, amp: float = 0.25) -> Path:
    t = np.linspace(0.0, dur_sec, int(sr * dur_sec), endpoint=False, dtype=np.float32)
    sig = (amp * np.sin(2.0 * np.pi * freq_hz * t)).astype(np.float32)
    stereo = np.stack([sig, sig], axis=1)
    sf.write(str(path), stereo, sr, subtype="PCM_24")
    return path


def test_adapter_forbids_turbo_checkpoint() -> None:
    with pytest.raises(ValueError, match="forbids Turbo"):
        AceStepBaseAdapter(config_path="acestep-v15-turbo")


def test_job_validation_checks_task_and_track() -> None:
    with pytest.raises(ValueError, match="Unsupported task_type"):
        AceStepBaseJob(job_id="j1", task_type="invalid", output_wav="/tmp/a.wav").validate()

    with pytest.raises(ValueError, match="requires src_audio"):
        AceStepBaseJob(job_id="j2", task_type="lego", track_name="guitar", output_wav="/tmp/a.wav").validate()

    with pytest.raises(ValueError, match="Unsupported track_name"):
        AceStepBaseJob(
            job_id="j3",
            task_type="lego",
            track_name="kazoo",
            src_audio="/tmp/in.wav",
            output_wav="/tmp/a.wav",
        ).validate()


def test_splice_bar_range_preserves_untouched_regions_bit_exact(tmp_path: Path) -> None:
    orig = _write_sine(tmp_path / "orig.wav", 220.0, dur_sec=4.0, amp=0.25)
    repl = _write_sine(tmp_path / "repl.wav", 440.0, dur_sec=4.0, amp=0.25)
    out = tmp_path / "spliced.wav"

    audit = splice_bar_range_stem(
        existing_stem_wav=orig,
        replacement_full_stem_wav=repl,
        output_wav=out,
        start_sec=2.0,
        end_sec=4.0,
        crossfade_ms=15.0,
        match_replacement_rms=True,
    )
    assert audit["untouched_regions_preserved"] is True
    assert audit["edited_region_changed"] is True
    assert audit["untouched_prefix_max_abs_diff"] < 1e-6


def test_selective_recomposition_ledger_immutability_and_rollback(tmp_path: Path) -> None:
    drums = _write_sine(tmp_path / "drums.wav", 80.0, dur_sec=1.0)
    bass = _write_sine(tmp_path / "bass.wav", 110.0, dur_sec=1.0)
    g0 = _write_sine(tmp_path / "g0.wav", 330.0, dur_sec=1.0)
    g1 = _write_sine(tmp_path / "g1.wav", 440.0, dur_sec=1.0)

    ledger = SelectiveRecompositionLedger(
        project_id="proj_test",
        protected_tracks={"drums": drums, "bass": bass},
    )
    rec0 = ledger.register_take(take_id="t0", instrument="guitar", wav_path=g0, instruction="init")
    rec1 = ledger.register_take(take_id="t1", instrument="guitar", wav_path=g1, instruction="aggressive")
    assert ledger.active_take_id == "t1"
    assert rec1.parent_take_id == "t0"

    rolled = ledger.rollback_to("t0")
    assert rolled.sha256 == rec0.sha256
    assert ledger.active_take_id == "t0"
    assert ledger.verify_protected_tracks_unchanged()["all_unchanged"] is True


def test_linear_level_matched_mix_avoids_clipping(tmp_path: Path) -> None:
    a = _write_sine(tmp_path / "a.wav", 200.0, dur_sec=1.0, amp=0.6)
    b = _write_sine(tmp_path / "b.wav", 300.0, dur_sec=1.0, amp=0.6)
    out = tmp_path / "mix.wav"
    info = linear_level_matched_mix([("a", a, -18.0), ("b", b, -18.0)], out, target_peak_dbfs=-1.0)
    assert out.exists()
    assert info["peak_dbfs"] <= -0.95


def test_validator_and_conditioning_proof_offline(tmp_path: Path) -> None:
    ba = _write_sine(tmp_path / "ba.wav", 110.0, dur_sec=2.0)
    bb = _write_sine(tmp_path / "bb.wav", 165.0, dur_sec=1.5)
    ga = _write_sine(tmp_path / "ga.wav", 220.0, dur_sec=2.0)
    gb = _write_sine(tmp_path / "gb.wav", 330.0, dur_sec=1.5)

    val = validate_generated_stem(ga, target_instrument="guitar", backing_wav=ba, run_demucs_bleed_audit=False)
    assert val["subjective_musical_quality"] == "MUSICAL_QUALITY_UNVERIFIED"
    assert val["signal_integrity"]["rms_dbfs"] > -25.0

    proof = evaluate_conditioning_proof(ga, gb, ba, bb)
    assert proof["src_audio_conditioning_proven"] is True


def test_neural_performance_engine_partial_range_splices_cleanly_with_mock_adapter(tmp_path: Path) -> None:
    backing = _write_sine(tmp_path / "backing.wav", 90.0, dur_sec=2.0)
    existing_guitar = _write_sine(tmp_path / "existing_guitar.wav", 220.0, dur_sec=2.0)
    out_wav = tmp_path / "edited_guitar.wav"

    class _FakeAdapter:
        def run_single(self, job: AceStepBaseJob, *, timeout_sec: int = 900) -> dict:
            # Verify engine always calls full-context lego (0.0 .. -1.0)
            assert job.repainting_start == 0.0
            assert job.repainting_end == -1.0
            _write_sine(Path(job.output_wav), 550.0, dur_sec=2.0)
            return {
                "success": True,
                "engine": "acestep-1.5-base",
                "elapsed_sec": 1.2,
                "peak_rss_mb": 4100.0,
                "mlx_dit_active": True,
            }

    engine = NeuralPerformanceEngine(adapter=_FakeAdapter())  # type: ignore[arg-type]
    req = NeuralPerformanceRequest(
        projectId="proj_mock",
        targetInstrument="guitar",
        sourceAudio=str(backing),
        outputWav=str(out_wav),
        existingTargetStemAudio=str(existing_guitar),
        protectedTrackPaths={"backing": str(backing)},
        musicalContext=MusicalContext(bpm=90, key_scale="G major", genre="alt rock"),
        targetRange=TargetRange(start_sec=1.0, end_sec=2.0, start_bar=5, end_bar=8),
        performanceInstruction="expressive bends and pinch harmonics",
        seed=99,
        modelConfig=ModelConfig(config_path="acestep-v15-base"),
        runBleedAudit=False,
    )
    res = engine.generate(req)
    assert res.protectedTracksUnchanged is True
    assert res.subjectiveMusicalQuality == "MUSICAL_QUALITY_UNVERIFIED"
    assert res.spliceAudit is not None
    assert res.spliceAudit["untouched_regions_preserved"] is True
    assert res.spliceAudit["edited_region_changed"] is True
    assert res.outputSha256 == sha256_file(out_wav)

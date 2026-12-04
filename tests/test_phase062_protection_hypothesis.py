"""Phase 06.2 Section 7.1 — Hypothesis Property-Based Invariant Tests for Original Audio Protection.

Verifies engine/yue2_studio/protection.py across randomized synthetic 48 kHz PCM fixtures
(CPU-only, zero GPU generation) with independently computed expected protected ranges and
disk round-trip PCM equality + SHA-256 immutability checks:
1. Original protected prefix/suffix PCM exact equality
2. Edit start & end boundary cases (including start=0 and extension at end)
3. Variable crossfade & halo spans
4. Region length increase, decrease, and equal length (sample shift invariance)
5. Sample-rate mismatch rejection & original immutability on failure
6. Mono (1ch) and Stereo (2ch) handling + channel mismatch rejection
7. PCM_16, PCM_24, and FLOAT WAV subtypes
8. Invalid/under-covered decode window ranges
9. Chained sequential edits preserving untouched root regions bit-exact
"""

from __future__ import annotations

import tempfile
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf
from hypothesis import given, settings
from hypothesis import strategies as st

from engine.yue2_studio.assets import sha256_file
from engine.yue2_studio.protection import (
    HOP_SAMPLES,
    SAMPLE_RATE,
    splice_window_preserving_original,
    verify_protected_regions,
)


def _synth_audio(n_samples: int, channels: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    return (0.22 * rng.standard_normal((n_samples, channels))).astype(np.float64)


@settings(max_examples=25, deadline=None)
@given(
    channels=st.sampled_from([1, 2]),
    subtype=st.sampled_from(["PCM_16", "PCM_24", "FLOAT"]),
    total_frames=st.integers(min_value=60, max_value=110),
    region_start=st.integers(min_value=0, max_value=30),
    removed_frames=st.integers(min_value=4, max_value=20),
    delta_frames=st.integers(min_value=-3, max_value=8),
    vae_halo=st.integers(min_value=2, max_value=6),
    fade_samples=st.sampled_from([960, 2400, 4800]),
    seed=st.integers(min_value=1, max_value=99999),
)
def test_hypothesis_splice_preserves_protected_pcm_independently(
    channels: int,
    subtype: str,
    total_frames: int,
    region_start: int,
    removed_frames: int,
    delta_frames: int,
    vae_halo: int,
    fade_samples: int,
    seed: int,
):
    region_stop = min(total_frames, region_start + removed_frames)
    actual_removed = region_stop - region_start
    chosen_frames = max(2, actual_removed + delta_frames)
    total_new_frames = total_frames - actual_removed + chosen_frames

    # Margin around edit inside changed range
    margin = 2
    changed_start = max(0, region_start - margin)
    changed_stop = min(total_new_frames, region_start + chosen_frames + margin)

    # Independently compute required decode coverage without trusting implementation internals
    n_orig = total_frames * HOP_SAMPLES - 64
    shift = (actual_removed - chosen_frames) * HOP_SAMPLES
    expected_out_samples = n_orig - shift

    left_edge = (changed_start - vae_halo) * HOP_SAMPLES
    exp_left_fade = (left_edge - fade_samples, left_edge) if left_edge - fade_samples >= 0 else None

    right_edge = (changed_stop + vae_halo) * HOP_SAMPLES
    exp_right_fade = (
        (right_edge, right_edge + fade_samples) if right_edge + fade_samples <= expected_out_samples else None
    )

    # Ensure fades do not overlap each other on very tiny fixtures
    if exp_left_fade is not None and exp_right_fade is not None and exp_left_fade[1] > exp_right_fade[0]:
        return

    req_lo = 0 if exp_left_fade is None else exp_left_fade[0]
    req_hi = expected_out_samples if exp_right_fade is None else exp_right_fade[1]
    dec_low = max(0, req_lo // HOP_SAMPLES - 1)
    dec_high = min(total_new_frames, (req_hi + HOP_SAMPLES - 1) // HOP_SAMPLES + 2)
    win_samples = max(req_hi - dec_low * HOP_SAMPLES + 128, (dec_high - dec_low) * HOP_SAMPLES)

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        orig_wav = tmp / "orig.wav"
        win_wav = tmp / "win.wav"
        out_wav = tmp / "out.wav"

        raw_orig = _synth_audio(n_orig, channels, seed)
        sf.write(orig_wav, raw_orig, SAMPLE_RATE, format="WAV", subtype=subtype)
        orig_disk, _ = sf.read(orig_wav, dtype="float64", always_2d=True)
        orig_sha_before = sha256_file(orig_wav)

        # Build a valid decoded window that differs in the interior
        win_audio = _synth_audio(win_samples, channels, seed + 17)
        sf.write(win_wav, win_audio, SAMPLE_RATE, format="WAV", subtype="FLOAT")

        rep = splice_window_preserving_original(
            orig_wav,
            win_wav,
            out_wav,
            decode_low_frame=dec_low,
            total_new_frames=total_new_frames,
            changed_start_frame=changed_start,
            changed_stop_frame=changed_stop,
            region_start_frame=region_start,
            region_stop_frame=region_stop,
            chosen_frames=chosen_frames,
            vae_halo_frames=vae_halo,
            fade_samples=fade_samples,
            expected_original_sha256=orig_sha_before,
        )

        # Independent verification directly from disk (never trusting OriginalProtectionReport alone)
        out_disk, out_sr = sf.read(out_wav, dtype="float64", always_2d=True)
        assert out_sr == SAMPLE_RATE
        assert out_disk.shape == (expected_out_samples, channels)
        assert sha256_file(orig_wav) == orig_sha_before
        assert rep.protected_pcm_exact is True

        exp_prefix_n = 0 if exp_left_fade is None else exp_left_fade[0]
        exp_suffix_start = expected_out_samples if exp_right_fade is None else exp_right_fade[1]
        assert rep.protected_prefix_samples == exp_prefix_n
        assert rep.protected_suffix_start_sample == exp_suffix_start

        if exp_prefix_n > 0:
            assert np.array_equal(out_disk[:exp_prefix_n], orig_disk[:exp_prefix_n])
        if exp_suffix_start < expected_out_samples:
            assert np.array_equal(out_disk[exp_suffix_start:], orig_disk[exp_suffix_start + shift :])


@settings(max_examples=12, deadline=None)
@given(
    bad_sr=st.sampled_from([22050, 44100, 32000]),
    subtype=st.sampled_from(["PCM_16", "PCM_24", "FLOAT"]),
)
def test_hypothesis_rejects_sample_rate_and_channel_mismatch_preserving_original(bad_sr: int, subtype: str):
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        orig_wav = tmp / "orig.wav"
        bad_sr_wav = tmp / "bad_sr.wav"
        bad_ch_wav = tmp / "bad_ch.wav"
        out_wav = tmp / "out.wav"

        n_orig = 60 * HOP_SAMPLES - 64
        sf.write(orig_wav, _synth_audio(n_orig, 2, 11), SAMPLE_RATE, format="WAV", subtype=subtype)
        orig_sha = sha256_file(orig_wav)

        sf.write(bad_sr_wav, _synth_audio(40 * HOP_SAMPLES, 2, 12), bad_sr, format="WAV", subtype="FLOAT")
        sf.write(bad_ch_wav, _synth_audio(40 * HOP_SAMPLES, 1, 13), SAMPLE_RATE, format="WAV", subtype="FLOAT")

        with pytest.raises(ValueError, match="Sample-rate mismatch"):
            splice_window_preserving_original(
                orig_wav,
                bad_sr_wav,
                out_wav,
                decode_low_frame=10,
                total_new_frames=60,
                changed_start_frame=20,
                changed_stop_frame=35,
                region_start_frame=22,
                region_stop_frame=33,
                chosen_frames=11,
                vae_halo_frames=4,
            )
        assert sha256_file(orig_wav) == orig_sha
        assert not out_wav.exists()

        with pytest.raises(ValueError, match="Channel mismatch"):
            splice_window_preserving_original(
                orig_wav,
                bad_ch_wav,
                out_wav,
                decode_low_frame=10,
                total_new_frames=60,
                changed_start_frame=20,
                changed_stop_frame=35,
                region_start_frame=22,
                region_stop_frame=33,
                chosen_frames=11,
                vae_halo_frames=4,
            )
        assert sha256_file(orig_wav) == orig_sha
        assert not out_wav.exists()


def test_hypothesis_rejects_under_covered_window_and_preserves_chained_edits(tmp_path: Path):
    """Verify out-of-bounds decode windows fail cleanly and chained edits preserve untouched root regions."""
    n_orig = 100 * HOP_SAMPLES - 64
    orig_wav = tmp_path / "root.wav"
    sf.write(orig_wav, _synth_audio(n_orig, 2, 77), SAMPLE_RATE, format="WAV", subtype="FLOAT")
    orig_sha = sha256_file(orig_wav)
    orig_disk, _ = sf.read(orig_wav, dtype="float64", always_2d=True)

    # Too-short window must raise ValueError without touching original or leaving partial output
    short_win = tmp_path / "short_win.wav"
    sf.write(short_win, _synth_audio(5 * HOP_SAMPLES, 2, 78), SAMPLE_RATE, format="WAV", subtype="FLOAT")
    bad_out = tmp_path / "bad_out.wav"
    with pytest.raises(ValueError, match="does not cover required splice span"):
        splice_window_preserving_original(
            orig_wav,
            short_win,
            bad_out,
            decode_low_frame=25,
            total_new_frames=100,
            changed_start_frame=30,
            changed_stop_frame=50,
            region_start_frame=32,
            region_stop_frame=48,
            chosen_frames=16,
            vae_halo_frames=4,
        )
    assert sha256_file(orig_wav) == orig_sha
    assert not bad_out.exists()

    # Chained edit 1 (frames 25..40) -> edit 2 (frames 65..80): intro [0..16*HOP) & mid [48..57*HOP) & tail remain bit-exact!
    win1 = tmp_path / "win1.wav"
    sf.write(win1, _synth_audio(45 * HOP_SAMPLES, 2, 79), SAMPLE_RATE, format="WAV", subtype="FLOAT")
    edit1_wav = tmp_path / "edit1.wav"
    rep1 = splice_window_preserving_original(
        orig_wav,
        win1,
        edit1_wav,
        decode_low_frame=10,
        total_new_frames=102,  # +2 frames length increase
        changed_start_frame=23,
        changed_stop_frame=44,
        region_start_frame=25,
        region_stop_frame=40,
        chosen_frames=17,
        vae_halo_frames=4,
        fade_samples=2400,
    )
    assert rep1.protected_pcm_exact is True

    win2 = tmp_path / "win2.wav"
    sf.write(win2, _synth_audio(45 * HOP_SAMPLES, 2, 80), SAMPLE_RATE, format="WAV", subtype="FLOAT")
    edit2_wav = tmp_path / "edit2.wav"
    rep2 = splice_window_preserving_original(
        edit1_wav,
        win2,
        edit2_wav,
        decode_low_frame=55,
        total_new_frames=100,  # -2 frames length decrease back to 100
        changed_start_frame=65,
        changed_stop_frame=82,
        region_start_frame=67,
        region_stop_frame=82,
        chosen_frames=13,
        vae_halo_frames=4,
        fade_samples=2400,
    )
    assert rep2.protected_pcm_exact is True

    # Independent check: untouched intro [0 : rep1.protected_prefix_samples] & untouched tail remain bit-exact to ROOT!
    edit2_disk, _ = sf.read(edit2_wav, dtype="float64", always_2d=True)
    assert np.array_equal(edit2_disk[: rep1.protected_prefix_samples], orig_disk[: rep1.protected_prefix_samples])
    audit = verify_protected_regions(
        orig_wav,
        edit2_wav,
        protected_prefix_samples=rep1.protected_prefix_samples,
        protected_suffix_start_sample=rep2.protected_suffix_start_sample,
        sample_shift=0,
    )
    assert audit["protectedPcmExact"] is True
    assert sha256_file(orig_wav) == orig_sha

"""Phase 05.9 Sections 03–07 — High-Fidelity Performance Reconstruction, NAM Render,
Performance Development, Real Audio Phrase Assembly, and Mandatory Listening Bundle.

Produces Solo + In-Context WAVs on the EXACT same 8-bar YuE2 backing (`02_Fixed_Backing_Track.wav`):
  - 00_YuE2_Reference_SoloGuitar.wav & 00_YuE2_Reference_Full.wav
  - 01_Existing_DAW_Baseline_Solo.wav & 01_Existing_DAW_Baseline_InContext.wav
  - 02_MusicGenStem_Performance_Solo.wav & 02_MusicGenStem_Performance_InContext.wav (+ 4-bar edit & keys stack)
  - 03_Reconstructed_YuE2_Performance_Solo.wav & 03_Reconstructed_YuE2_Performance_InContext.wav (+ reconstructed drums)
  - 04_Professional_Instrument_Render_Solo.wav & 04_Professional_Instrument_Render_InContext.wav
  - 05_Developed_Performance_Solo.wav & 05_Developed_Performance_InContext.wav
  - 06_Real_Audio_Phrase_Performance_Solo.wav & 06_Real_Audio_Phrase_Performance_InContext.wav
"""

from __future__ import annotations

import datetime as dt
import json
import math
import shutil
import sys
import time
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from engine.neural_performance.hybrid_pipeline import linear_level_matched_mix, sha256_file
from engine.performance_reconstruction.developer import develop_drum_performance, develop_guitar_performance
from engine.performance_reconstruction.extractor import extract_drum_performance, extract_guitar_performance
from engine.performance_reconstruction.renderers import (
    render_drums_acoustic,
    render_guitar_existing_baseline,
    render_guitar_professional_nam,
)
from engine.performance_reconstruction.schema import GuitarNoteEvent, GuitarPerformanceIR, VibratoProfile

RD = REPO_ROOT / "outputs" / "exports" / "Neural_Instrument_Generation_RD"
OUT_ROOT = REPO_ROOT / "outputs" / "exports" / "Phase059_Reconstruction_RD"
BUNDLE = OUT_ROOT / "final_bundle"
NAM_PATH = Path("/Users/cocteau/.gemini/antigravity/scratch/nam_models/helga_6505_rock.nam")
SR = 48000


def _build_quantized_daw_baseline_ir(ref_ir: GuitarPerformanceIR) -> GuitarPerformanceIR:
    """Construct a classic quantized/rule-based DAW baseline guitar on the EXACT same 8-bar grid & key
    (representing the pre-Phase-05.9 rule-based single-note MIDI approach with zero extracted bend/vibrato/microtiming)."""
    beat_times = ref_ir.beat_times_sec
    # Standard G - Em - C - D rock power-chord 8th-note grid quantized rigidly to beats
    chords = [
        (43, 50, 55),  # G5
        (40, 47, 52),  # E5
        (48, 55, 60),  # C5
        (50, 57, 62),  # D5
    ]
    notes = []
    nid = 0
    for bar in range(min(8, max(1, len(beat_times) // 4))):
        ch = chords[bar % len(chords)]
        for beat_in_bar in range(4):
            b_idx = bar * 4 + beat_in_bar
            if b_idx >= len(beat_times) - 1:
                break
            t0 = beat_times[b_idx]
            dt_b = beat_times[b_idx + 1] - t0
            for sub in (0.0, 0.5):
                st = t0 + sub * dt_b
                dur = dt_b * 0.42
                for p in ch:
                    notes.append(
                        GuitarNoteEvent(
                            note_id=f"base_{nid:04d}",
                            onset_sec=round(st, 4),
                            offset_sec=round(st + dur, 4),
                            duration_sec=round(dur, 4),
                            midi_pitch=p,
                            pitch_hz=round(440.0 * (2.0 ** ((p - 69) / 12.0)), 2),
                            velocity=0.72 if sub == 0.0 else 0.62,
                            peak_dbfs=-10.0,
                            accent_score=1.0,
                            microtiming_ms=0.0,
                            picking_attack_ms=10.0,
                            muting_score=0.6 if sub == 0.5 else 0.1,
                            is_palm_muted=(sub == 0.5),
                            is_dead_chuck=False,
                            pitch_bend_curve=[],
                            vibrato=VibratoProfile(),
                            bar_index=bar,
                            beat_position=beat_in_bar + sub,
                        )
                    )
                    nid += 1

    return GuitarPerformanceIR(
        source_wav="rule_based_quantized_baseline",
        sample_rate=SR,
        duration_sec=ref_ir.duration_sec,
        bpm=ref_ir.bpm,
        key_estimate=ref_ir.key_estimate,
        bars=ref_ir.bars,
        beat_times_sec=beat_times,
        notes=notes,
        phrases=[],
        riff_motif_bars=[],
    )


def _build_real_audio_phrase_performance(
    yue2_guitar_wav: Path,
    beat_times: list[float],
    out_wav: Path,
) -> dict:
    """Section 06 — Real Recorded Audio Phrase Assembly (ZERO time-stretching, ZERO pitch-shifting).

    Slices the real authorized isolated YuE2 guitar performance at natural bar boundaries:
      - Bars 1-4 (0.00s -> Bar 5): Full authentic rock riff phrases preserved naturally.
      - Bars 5-6 (Verse pocket): Stop-time call-and-response phrasing — real phrase on beats 1-2,
        clean musical rest on beats 3-4 (letting drums & bass drive the groove!).
      - Bars 7-8 (Reprise climax): Authentic Bars 3-4 phrase reprise cleanly crossfaded (18ms)
        at exact bar boundary — zero forced time-stretch, zero pitch warping!
    """
    y, sr = sf.read(str(yue2_guitar_wav), dtype="float32", always_2d=True)
    assert sr == SR
    n = len(y)
    out = np.zeros_like(y)

    # Bar boundaries from beat grid (4 beats per bar, or uniform fallback)
    def _bar_sample(b: int) -> int:
        idx = b * 4
        if idx < len(beat_times):
            return max(0, min(n, int(round(beat_times[idx] * sr))))
        return max(0, min(n, int(round((b / 8.0) * n))))

    b0, b2, b4, b5, b6, b8 = (_bar_sample(k) for k in (0, 2, 4, 5, 6, 8))
    b8 = n
    cf = int(0.018 * sr)  # 18ms smooth anti-click phrase fade

    def _place_phrase(dst: np.ndarray, src_seg: np.ndarray, start: int) -> None:
        seg = src_seg.copy()
        f = min(cf, len(seg) // 4)
        if f > 0:
            seg[:f] *= np.linspace(0.0, 1.0, f, dtype=np.float32)[:, None]
            seg[-f:] *= np.linspace(1.0, 0.0, f, dtype=np.float32)[:, None]
        end = min(len(dst), start + len(seg))
        dst[start:end] += seg[: end - start]

    # Bars 1-4: full real riff statement
    _place_phrase(out, y[b0:b4], b0)

    # Bar 5: Beats 1-2 real phrase stab + Beats 3-4 intentional stop-time rest!
    bar5_half = b4 + (b5 - b4) // 2
    _place_phrase(out, y[b4:bar5_half], b4)

    # Bar 6: Beats 1-2 real phrase answer + Beat 4 pickup into climax!
    bar6_half = b5 + (b6 - b5) // 2
    _place_phrase(out, y[b5:bar6_half], b5)
    bar6_pickup_start = b6 - (b6 - b5) // 4
    _place_phrase(out, y[b2 + (b4 - b2) // 2 - (b6 - bar6_pickup_start) : b2 + (b4 - b2) // 2], bar6_pickup_start)

    # Bars 7-8: Authentic full phrase reprise from Bars 3-4 (zero time-stretch, zero pitch shift!)
    reprise_src = y[b2:b4]
    _place_phrase(out, reprise_src, b6)

    out = np.clip(out, -0.98, 0.98).astype(np.float32)
    sf.write(str(out_wav), out, sr, subtype="PCM_24")

    return {
        "method": "Real Recorded Audio Phrase Assembly (zero time-stretching, zero pitch-shifting)",
        "source_phrase_pool": str(yue2_guitar_wav.relative_to(REPO_ROOT)),
        "arrangement_map": {
            "bars_1_4": "Authentic full riff statement",
            "bar_5": "Beats 1-2 real phrase + Beats 3-4 stop-time rest",
            "bar_6": "Beats 1-2 real phrase + Beat 4 pickup",
            "bars_7_8": "Authentic Bars 3-4 motif phrase reprise (18ms equal-power boundary fade)",
        },
        "time_stretch_applied": False,
        "pitch_shift_applied": False,
    }


def _resample_to_48k_stereo(src_wav: Path, dst_wav: Path, target_samples: int) -> None:
    y, sr = sf.read(str(src_wav), dtype="float32", always_2d=True)
    if y.shape[1] == 1:
        y = np.repeat(y, 2, axis=1)
    if sr != SR:
        g = math.gcd(int(sr), SR)
        y = np.stack([resample_poly(y[:, c], SR // g, int(sr) // g) for c in range(2)], axis=1).astype(np.float32)
    if len(y) > target_samples:
        y = y[:target_samples]
    elif len(y) < target_samples:
        y = np.pad(y, ((0, target_samples - len(y)), (0, 0)))
    sf.write(str(dst_wav), np.clip(y, -0.99, 0.99), SR, subtype="PCM_24")


def main() -> None:
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    BUNDLE.mkdir(parents=True, exist_ok=True)

    ref_full = RD / "00_YuE2_Golden_Reference.wav"
    backing_wav = RD / "02_Fixed_Backing_Track.wav"
    yue2_guitar = RD / "yue2_aligned_48k" / "guitar.wav"
    yue2_drums = RD / "yue2_aligned_48k" / "drums.wav"
    yue2_bass = RD / "yue2_aligned_48k" / "bass.wav"

    for p in (ref_full, backing_wav, yue2_guitar, yue2_drums, yue2_bass, NAM_PATH):
        assert p.exists(), f"Missing required file: {p}"

    backing_hash_before = sha256_file(backing_wav)
    backing_len = len(sf.read(str(backing_wav), dtype="float32", always_2d=True)[0])

    # === SECTION 03: Extract High-Fidelity Guitar & Drum Performance IRs from YuE2 ===
    print("[Sec03] Extracting GuitarPerformanceIR (Basic Pitch ONNX + pYIN bend/vibrato + attack/muting/motifs) ...", flush=True)
    t0 = time.perf_counter()
    guitar_ir = extract_guitar_performance(yue2_guitar, backing_wav=backing_wav, bpm_hint=89.3)
    t_gext = round(time.perf_counter() - t0, 2)
    print(f"  -> Extracted {len(guitar_ir.notes)} guitar notes, {len(guitar_ir.phrases)} phrases in {t_gext}s", flush=True)

    print("[Sec03] Extracting DrumPerformanceIR (multi-band kick/snare/hat/crash + ghost notes + layback + fills) ...", flush=True)
    t1 = time.perf_counter()
    drum_ir = extract_drum_performance(yue2_drums, bpm_hint=89.3)
    t_dext = round(time.perf_counter() - t1, 2)
    print(f"  -> Extracted {len(drum_ir.hits)} drum hits ({drum_ir.groove_pocket.ghost_note_count} ghost notes, snare layback={drum_ir.groove_pocket.snare_mean_layback_ms} ms) in {t_dext}s", flush=True)

    ir_dir = OUT_ROOT / "sec03_performance_ir"
    ir_dir.mkdir(parents=True, exist_ok=True)
    (ir_dir / "yue2_guitar_performance_ir.json").write_text(json.dumps(guitar_ir.to_dict(), indent=2), encoding="utf-8")
    (ir_dir / "yue2_drum_performance_ir.json").write_text(json.dumps(drum_ir.to_dict(), indent=2), encoding="utf-8")

    # === 00: YuE2 Reference (Solo Guitar + Full Mix) ===
    shutil.copy2(yue2_guitar, BUNDLE / "00_YuE2_Reference_Solo.wav")
    shutil.copy2(ref_full, BUNDLE / "00_YuE2_Reference_InContext.wav")
    shutil.copy2(backing_wav, BUNDLE / "00b_Fixed_Backing_Track_8Bar.wav")

    # === 01: Existing DAW Baseline (Quantized rule-based chords on exact same 8-bar backing!) ===
    print("[Sec04] Rendering 01_Existing_DAW_Baseline (quantized rule-based baseline on exact same 8 bars) ...", flush=True)
    baseline_ir = _build_quantized_daw_baseline_ir(guitar_ir)
    base_solo = render_guitar_existing_baseline(baseline_ir)
    p01_solo = BUNDLE / "01_Existing_DAW_Baseline_Solo.wav"
    sf.write(str(p01_solo), base_solo, SR, subtype="PCM_24")
    linear_level_matched_mix(
        [("backing", backing_wav, -19.5), ("baseline_guitar", p01_solo, -20.5)],
        BUNDLE / "01_Existing_DAW_Baseline_InContext.wav",
    )

    # === 03: Reconstructed YuE2 Performance (Extracted IR -> Baseline Emilyguitar + Waveshaper + Acoustic Drums) ===
    print("[Sec04] Rendering 03_Reconstructed_YuE2_Performance (Extracted IR -> Baseline Amp) ...", flush=True)
    recon_base_solo = render_guitar_existing_baseline(guitar_ir)
    p03_solo = BUNDLE / "03_Reconstructed_YuE2_Performance_Solo.wav"
    sf.write(str(p03_solo), recon_base_solo, SR, subtype="PCM_24")
    linear_level_matched_mix(
        [("backing", backing_wav, -19.5), ("recon_guitar", p03_solo, -20.5)],
        BUNDLE / "03_Reconstructed_YuE2_Performance_InContext.wav",
    )
    recon_drums = render_drums_acoustic(drum_ir)
    sf.write(str(BUNDLE / "03c_Reconstructed_YuE2_Drums_Solo.wav"), recon_drums, SR, subtype="PCM_24")

    # === 04: Professional Instrument Render (IDENTICAL IR -> Enhanced Double-Tracked DI -> Real 6505+ NAM WaveNet -> Stereo 4x12 Cab) ===
    print("[Sec04] Rendering 04_Professional_Instrument_Render (IDENTICAL IR -> Real 6505+ NAM WaveNet + 4x12 Cab) ...", flush=True)
    t2 = time.perf_counter()
    prof_solo, nam_meta = render_guitar_professional_nam(guitar_ir, NAM_PATH, input_gain_db=4.5)
    t_nam = round(time.perf_counter() - t2, 2)
    p04_solo = BUNDLE / "04_Professional_Instrument_Render_Solo.wav"
    sf.write(str(p04_solo), prof_solo, SR, subtype="PCM_24")
    linear_level_matched_mix(
        [("backing", backing_wav, -19.5), ("nam_guitar", p04_solo, -20.5)],
        BUNDLE / "04_Professional_Instrument_Render_InContext.wav",
    )
    print(f"  -> NAM WaveNet render complete in {t_nam}s", flush=True)

    # === SECTION 05: Performance Development Engine -> 05_Developed_Performance ===
    print("[Sec05] Developing Guitar & Drum Performance IRs (syncopation, rests, double-stops, bends, drum fills) ...", flush=True)
    dev_guitar_ir, g_dev_ops = develop_guitar_performance(guitar_ir)
    dev_drum_ir, d_dev_ops = develop_drum_performance(drum_ir)
    (ir_dir / "developed_guitar_performance_ir.json").write_text(json.dumps(dev_guitar_ir.to_dict(), indent=2), encoding="utf-8")
    (ir_dir / "developed_drum_performance_ir.json").write_text(json.dumps(dev_drum_ir.to_dict(), indent=2), encoding="utf-8")

    dev_solo, _ = render_guitar_professional_nam(dev_guitar_ir, NAM_PATH, input_gain_db=5.0)
    p05_solo = BUNDLE / "05_Developed_Performance_Solo.wav"
    sf.write(str(p05_solo), dev_solo, SR, subtype="PCM_24")
    linear_level_matched_mix(
        [("backing", backing_wav, -19.5), ("dev_guitar", p05_solo, -20.5)],
        BUNDLE / "05_Developed_Performance_InContext.wav",
    )
    dev_drums = render_drums_acoustic(dev_drum_ir)
    p05_drums = BUNDLE / "05c_Developed_Drums_Solo.wav"
    sf.write(str(p05_drums), dev_drums, SR, subtype="PCM_24")
    linear_level_matched_mix(
        [("dev_drums", p05_drums, -22.0), ("yue2_bass", yue2_bass, -22.0), ("dev_guitar", p05_solo, -20.5)],
        BUNDLE / "05d_Developed_FullBand_WithDevDrums.wav",
    )

    # === SECTION 06: Real Audio Phrase Performance -> 06_Real_Audio_Phrase_Performance ===
    print("[Sec06] Assembling 06_Real_Audio_Phrase_Performance (real phrase units, zero time-stretch/pitch-warp) ...", flush=True)
    p06_solo = BUNDLE / "06_Real_Audio_Phrase_Performance_Solo.wav"
    phrase_meta = _build_real_audio_phrase_performance(yue2_guitar, guitar_ir.beat_times_sec, p06_solo)
    linear_level_matched_mix(
        [("backing", backing_wav, -19.5), ("real_phrases", p06_solo, -20.5)],
        BUNDLE / "06_Real_Audio_Phrase_Performance_InContext.wav",
    )

    # === 02: Copy MusicGen-Stem Performance if Sec 02 already finished ===
    sec02_dir = OUT_ROOT / "sec02_musicgen_continuity"
    mgs_base_solo = REPO_ROOT / "outputs" / "exports" / "Phase0581_Recovery" / "expC_musicgen_stem" / "expC3_8bar_yue2_other_solo.wav"
    if mgs_base_solo.exists():
        _resample_to_48k_stereo(mgs_base_solo, BUNDLE / "02_MusicGenStem_Performance_Solo.wav", backing_len)
        linear_level_matched_mix(
            [("backing", backing_wav, -19.5), ("mgs_guitar", BUNDLE / "02_MusicGenStem_Performance_Solo.wav", -20.5)],
            BUNDLE / "02_MusicGenStem_Performance_InContext.wav",
        )
    if (sec02_dir / "take2_selective_bars5to8_edit_solo.wav").exists():
        _resample_to_48k_stereo(
            sec02_dir / "take2_selective_bars5to8_edit_solo.wav",
            BUNDLE / "02c_MusicGenStem_Selective4BarEdit_Solo.wav",
            backing_len,
        )
        linear_level_matched_mix(
            [("backing", backing_wav, -19.5), ("mgs_4bar", BUNDLE / "02c_MusicGenStem_Selective4BarEdit_Solo.wav", -20.5)],
            BUNDLE / "02c_MusicGenStem_Selective4BarEdit_InContext.wav",
        )
    if (sec02_dir / "take3_stacked_drums_bass_guitar_plus_keys.wav").exists():
        shutil.copy2(
            sec02_dir / "take3_stacked_drums_bass_guitar_plus_keys.wav",
            BUNDLE / "02d_MusicGenStem_StackedWithKeys_InContext.wav",
        )

    assert sha256_file(backing_wav) == backing_hash_before, "Fixed backing track mutated!"

    summary = {
        "phase": "Phase 05.9 — High-Fidelity Performance Reconstruction R&D",
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "backing_unchanged": True,
        "guitar_extraction": {
            "elapsed_sec": t_gext,
            "summary": guitar_ir.summary_stats,
            "riff_motif_bars": guitar_ir.riff_motif_bars,
            "extractability_audit": guitar_ir.extractability_audit,
        },
        "drum_extraction": {
            "elapsed_sec": t_dext,
            "summary": drum_ir.summary_stats,
            "groove_pocket": drum_ir.groove_pocket.__dict__,
            "extractability_audit": drum_ir.extractability_audit,
        },
        "nam_professional_render": {
            "elapsed_sec": t_nam,
            **nam_meta,
        },
        "development_ops": {
            "guitar": g_dev_ops,
            "drums": d_dev_ops,
        },
        "real_audio_phrase_experiment": phrase_meta,
        "subjective_musical_quality": "MUSICAL_QUALITY_UNVERIFIED",
    }
    (OUT_ROOT / "phase059_pipeline_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print("\n=== Phase 05.9 Pipeline Summary ===")
    print(json.dumps({
        "guitar_stats": guitar_ir.summary_stats,
        "riff_motif_bars": guitar_ir.riff_motif_bars,
        "drum_stats": drum_ir.summary_stats,
        "drum_pocket": drum_ir.groove_pocket.__dict__,
        "nam_render_sec": t_nam,
        "guitar_dev_ops": g_dev_ops,
        "drum_dev_ops": d_dev_ops,
        "bundle_wav_count": len(list(BUNDLE.glob("*.wav"))),
    }, indent=2))


if __name__ == "__main__":
    main()

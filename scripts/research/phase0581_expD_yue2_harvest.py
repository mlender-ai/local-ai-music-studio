"""Phase 05.8.1 Experiment D — YuE2 Performance Harvesting.

Protocol (Section 05):
  1. Pass project key (`G major`), tempo (`90 BPM` half-time / `180 BPM` rock), and chord progression
     (`G - Em - C - D`) into native YuE2 (`yue-synth` Metal) with a guitar-featured instrumental prompt.
  2. Separate the freshly generated YuE2 audio with `htdemucs_6s` to extract its `guitar` stem.
  3. Measure harmonic (chroma cosine), tempo (`Δ BPM`), and rhythmic (onset correlation) compatibility
     against our UNTOUCHED `02_Fixed_Backing_Track.wav` WITHOUT any time-stretching or pitch-shifting.
  4. Align only by natural downbeat offset (zero stretch/pitch warp), export Solo + In-Context preview,
     and honestly document YuE2's inability to condition directly on the fixed backing WAV.
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
import time
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from engine.composition.schemas import CompositionPlan
from engine.generation.adapters.yue2_adapter import run_yue2_generation
from engine.neural_performance.hybrid_pipeline import linear_level_matched_mix, sha256_file

OUT_DIR = REPO_ROOT / "outputs" / "exports" / "Phase0581_Recovery" / "expD_yue2_harvest"
BACKING_WAV = REPO_ROOT / "outputs" / "exports" / "Neural_Instrument_Generation_RD" / "02_Fixed_Backing_Track.wav"
DEMUCS_RUNNER = REPO_ROOT / "engine" / "generation" / "adapters" / "_demucs_runner.py"
TARGET_SR = 48000


def _resample(y: np.ndarray, src_sr: int, dst_sr: int) -> np.ndarray:
    if src_sr == dst_sr:
        return y.astype(np.float32)
    g = math.gcd(int(src_sr), int(dst_sr))
    return np.stack([resample_poly(y[:, ch], dst_sr // g, int(src_sr) // g) for ch in range(y.shape[1])], axis=1).astype(np.float32)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    assert BACKING_WAV.exists(), f"Missing backing track: {BACKING_WAV}"
    backing_hash_before = sha256_file(BACKING_WAV)

    # 1. Build instrumental CompositionPlan matching the project's key/tempo/chords
    plan = CompositionPlan(
        projectId="phase0581_expD_yue2_harvest",
        instruction="90s British alternative rock electric guitar riff showcase, prominent crunchy overdriven Marshall tube guitar lead and rhythm, G major, 90 BPM, instrumental",
        musicalIdentity={
            "genre": "90s British alternative rock",
            "mood": "raw, urgent, energetic",
            "bpm": 90,
            "key": "G major",
            "timeSignature": "4/4",
            "instrumentalOnly": True,
            "instrumentation": ["electric guitar", "live rock drums", "electric bass"],
            "styleTags": "90s British alternative rock, overdriven electric guitar riff, crunchy tube amp, prominent guitar lead, instrumental, no vocals",
        },
        chordProgression=["G", "Em", "C", "D"],
        sections=[
            {
                "name": "Intro",
                "label": "intro",
                "bars": 4,
                "chords": ["G", "Em", "C", "D"],
                "energy": 0.78,
                "notes": "Prominent crunchy overdriven electric guitar riff in G major",
            },
            {
                "name": "Verse 1",
                "label": "verse",
                "bars": 4,
                "chords": ["G", "Em", "C", "D"],
                "energy": 0.85,
                "notes": "Expressive electric guitar riffs with bends, double-stops, and rests",
            },
        ],
    )

    raw_yue2_wav = OUT_DIR / "expD_yue2_raw_full_candidate.wav"
    print("[Exp D] Running native YuE2 (yue-synth Metal) guitar-focused instrumental candidate ...", flush=True)
    t0 = time.perf_counter()
    yue_meta = run_yue2_generation(
        plan,
        raw_yue2_wav,
        seed=58101,
        cot="melody",
        cfg_scale=2.4,
        semantic_temperature=0.80,
        use_demucs_vocal_qa=False,
    )
    yue_sec = round(time.perf_counter() - t0, 2)
    print(f"[Exp D] YuE2 generation finished in {yue_sec}s -> {raw_yue2_wav}", flush=True)

    # 2. Separate fresh YuE2 audio via htdemucs_6s to harvest the dedicated guitar stem
    stems_dir = OUT_DIR / "stems_htdemucs_6s"
    stems_dir.mkdir(parents=True, exist_ok=True)
    print("[Exp D] Extracting guitar stem via htdemucs_6s (CPU) ...", flush=True)
    t1 = time.perf_counter()
    subprocess.run(
        [sys.executable, str(DEMUCS_RUNNER), "--input", str(raw_yue2_wav), "--out-dir", str(stems_dir), "--model", "htdemucs_6s"],
        check=True,
    )
    sep_sec = round(time.perf_counter() - t1, 2)

    # 3. Load harvested guitar stem (resampled cleanly to 48kHz, ZERO time-stretch, ZERO pitch-shift)
    g_raw, g_sr = sf.read(str(stems_dir / "guitar.wav"), dtype="float32", always_2d=True)
    g48 = _resample(g_raw, g_sr, TARGET_SR)
    b48, b_sr = sf.read(str(BACKING_WAV), dtype="float32", always_2d=True)
    assert b_sr == TARGET_SR

    # Measure natural tempo & first strong downbeat of harvested guitar (NO time-stretching!)
    g_mono = g48.mean(axis=1)
    b_mono = b48.mean(axis=1)
    g_tempo, g_beats = librosa.beat.beat_track(y=g_mono, sr=TARGET_SR, units="time")
    b_tempo, b_beats = librosa.beat.beat_track(y=b_mono, sr=TARGET_SR, units="time")
    g_bpm = float(np.atleast_1d(g_tempo)[0])
    b_bpm = float(np.atleast_1d(b_tempo)[0])

    # Align first strong beat of harvested guitar to start of backing track (offset ONLY, zero stretch/pitch!)
    # Find first frame where guitar RMS > -30 dBFS, snap to nearest beat
    frame_rms = librosa.feature.rms(y=g_mono, frame_length=2048, hop_length=512)[0]
    active_frames = np.where(20 * np.log10(np.maximum(frame_rms, 1e-9)) > -32.0)[0]
    first_active_sec = float(active_frames[0] * 512 / TARGET_SR) if len(active_frames) else 0.0
    start_sec = first_active_sec
    if len(g_beats):
        later_beats = [float(bt) for bt in g_beats if float(bt) >= max(0.0, first_active_sec - 0.15)]
        if later_beats:
            start_sec = later_beats[0]

    s0 = int(round(start_sec * TARGET_SR))
    n_clip = min(len(b48), 10 * TARGET_SR, max(1, len(g48) - s0))
    g_aligned = g48[s0 : s0 + n_clip].copy()
    # Micro 5ms edge fades to avoid clicks
    fade = min(int(0.005 * TARGET_SR), len(g_aligned) // 20)
    if fade > 0:
        g_aligned[:fade] *= np.linspace(0.0, 1.0, fade, dtype=np.float32)[:, None]
        g_aligned[-fade:] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)[:, None]

    solo_out = OUT_DIR / "expD_yue2_harvested_guitar_solo.wav"
    sf.write(str(solo_out), g_aligned, TARGET_SR, subtype="PCM_24")

    # Save exact 10s slice of untouched backing track for fair comparison
    b_slice_wav = OUT_DIR / "backing_10s_untouched.wav"
    sf.write(str(b_slice_wav), b48[:n_clip], TARGET_SR, subtype="PCM_24")

    in_ctx_out = OUT_DIR / "expD_yue2_harvested_in_context.wav"
    mix_info = linear_level_matched_mix(
        [
            ("02_Fixed_Backing_Track_untouched", b_slice_wav, -19.5),
            ("yue2_harvested_guitar", solo_out, -20.5),
        ],
        in_ctx_out,
    )

    # Objective compatibility diagnostics (tempo diff modulo half/double, chroma cosine, onset corr)
    cg = librosa.feature.chroma_cqt(y=g_aligned.mean(axis=1), sr=TARGET_SR).mean(axis=1)
    cb = librosa.feature.chroma_cqt(y=b48[:n_clip].mean(axis=1), sr=TARGET_SR).mean(axis=1)
    chroma_cos = round(float(np.dot(cg, cb) / (np.linalg.norm(cg) * np.linalg.norm(cb) + 1e-9)), 4)

    og = librosa.onset.onset_strength(y=g_aligned.mean(axis=1), sr=TARGET_SR)
    ob = librosa.onset.onset_strength(y=b48[:n_clip].mean(axis=1), sr=TARGET_SR)
    m_on = min(len(og), len(ob))
    onset_corr = round(float(np.corrcoef(og[:m_on], ob[:m_on])[0, 1]), 4) if m_on > 8 else 0.0

    # Tempo delta accounting for half/double time
    bpm_diffs = [abs(g_bpm - b_bpm), abs(g_bpm * 2 - b_bpm), abs(g_bpm - b_bpm * 2)]
    min_bpm_diff = round(min(bpm_diffs), 2)

    backing_hash_after = sha256_file(BACKING_WAV)
    assert backing_hash_before == backing_hash_after, "Backing track mutated!"

    # High-frequency energy check (> 8 kHz)
    S = np.abs(librosa.stft(g_aligned.mean(axis=1), n_fft=2048)) ** 2
    freqs = librosa.fft_frequencies(sr=TARGET_SR, n_fft=2048)
    hf_pct = round(100.0 * float(np.sum(S[freqs >= 8000])) / (float(np.sum(S)) + 1e-12), 2)

    audit = {
        "experiment": "Experiment D — YuE2 Performance Harvesting",
        "yue2_elapsed_sec": yue_sec,
        "demucs6s_elapsed_sec": sep_sec,
        "direct_backing_audio_conditioning_supported": False,
        "limitation_note": (
            "YuE2 generates a full band mix from text/ABC metadata only; it CANNOT listen to or condition "
            "directly on 02_Fixed_Backing_Track.wav. Harvesting extracts its isolated guitar stem without "
            "time-stretching or pitch-shifting, so beat/tempo/chord-change alignment with a fixed backing is probabilistic."
        ),
        "backing_tempo_bpm": round(b_bpm, 2),
        "harvested_guitar_tempo_bpm": round(g_bpm, 2),
        "min_tempo_diff_bpm": min_bpm_diff,
        "downbeat_align_offset_sec": round(start_sec, 3),
        "clip_duration_sec": round(n_clip / TARGET_SR, 3),
        "chroma_cosine_with_backing": chroma_cos,
        "onset_corr_with_backing": onset_corr,
        "guitar_hf_over_8khz_pct": hf_pct,
        "backing_track_unchanged": True,
        "forced_time_stretch_or_pitch_shift": False,
        "mix_info": mix_info,
        "subjective_musical_quality": "MUSICAL_QUALITY_UNVERIFIED",
    }
    (OUT_DIR / "expD_yue2_harvest_audit.json").write_text(json.dumps(audit, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(audit, indent=2))


if __name__ == "__main__":
    main()

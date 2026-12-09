#!/usr/bin/env python3
"""Deep Quantitative & Stem-Level Analysis of Dabeull - 'You & I' (2e8x3fFZP3Q)
vs Rejected Phase 07 v3 (AFTER_HOURS_Phase07_v3_DynamicFullSong.wav).

Separates measured audio facts vs estimated musical/harmonic features vs
musical interpretation vs YuE2 model instructions (Phase 03.2 strict provenance).
"""
from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path
from typing import Any

import librosa
import numpy as np
import soundfile as sf

REPO = Path("/Users/cocteau/.gemini/antigravity/scratch/local-ai-music-studio")
sys.path.insert(0, str(REPO))

from engine.production_intelligence.reference_v2 import SectionSpec, analyze_reference_audio_v2

SCRATCH = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/ref_you_and_i")
REF_WAV = SCRATCH / "ref_track.wav"
STEM_ROOT = SCRATCH / "stems_6s"
V3_MIX = REPO / "outputs/exports/Phase070_Quality_Recovery/06_gate7_full_song_candidate/AFTER_HOURS_Phase07_v3_DynamicFullSong.wav"
V3_STEM_DIR = REPO / "outputs/exports/Phase070_Quality_Recovery/06_gate7_full_song_candidate/stems_demucs_6s_v3/htdemucs_6s/AFTER_HOURS_Phase07_v3_DynamicFullSong"
OUT_JSON = REPO / "docs/production-tests/phase070_data/ref_you_and_i_deep_analysis.json"

NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def hz_to_note(hz: float | None) -> str | None:
    if hz is None or not np.isfinite(hz) or hz <= 0:
        return None
    midi = int(round(69 + 12 * math.log2(hz / 440.0)))
    return f"{NOTE_NAMES[midi % 12]}{midi // 12 - 1}"


def rms_db(x: np.ndarray) -> float:
    r = float(np.sqrt(np.mean(np.asarray(x, dtype=np.float64) ** 2)) + 1e-12)
    return round(20.0 * math.log10(r), 2)


def stereo_width(x: np.ndarray) -> float:
    if x.ndim != 2 or x.shape[1] < 2:
        return 0.0
    m = 0.5 * (x[:, 0] + x[:, 1])
    s = 0.5 * (x[:, 0] - x[:, 1])
    rm = float(np.sqrt(np.mean(m ** 2)) + 1e-12)
    rs = float(np.sqrt(np.mean(s ** 2)) + 1e-12)
    return round(min(2.0, rs / rm), 4)


def run_demucs_6s(wav_path: Path, out_dir: Path) -> Path:
    stem_dir = out_dir / "htdemucs_6s" / wav_path.stem
    if (stem_dir / "vocals.wav").exists() and (stem_dir / "bass.wav").exists():
        # Sanity check: reject MPS-corrupted silent bass stems (<-45 dB RMS)
        b_arr, _ = sf.read(str(stem_dir / "bass.wav"), always_2d=True)
        if rms_db(b_arr) > -40.0:
            print(f"[Demucs] Valid cached 6-stems found: {stem_dir} (bass={rms_db(b_arr)} dB)")
            return stem_dir
        print(f"[Demucs] Cached bass stem looks MPS-corrupted ({rms_db(b_arr)} dB); re-running cleanly on CPU...")
    out_dir.mkdir(parents=True, exist_ok=True)
    cmd = [
        str(REPO / ".venv/bin/python"),
        "-m", "demucs",
        "-n", "htdemucs_6s",
        "-d", "cpu",
        "-o", str(out_dir),
        str(wav_path),
    ]
    print("[Demucs] Running on CPU (clean, zero MPS scaling bugs):", " ".join(cmd))
    subprocess.run(cmd, check=True)
    return stem_dir


def analyze_melodic_contour(stereo: np.ndarray, sr: int, t0: float, t1: float, fmin: float = 110.0, fmax: float = 880.0) -> dict[str, Any]:
    """Extract detailed melodic contour ('음율') metrics from an isolated vocal or lead stem slice."""
    i0 = max(0, int(round(t0 * sr)))
    i1 = min(len(stereo), int(round(t1 * sr)))
    seg = stereo[i0:i1]
    if len(seg) < sr // 2:
        return {"error": "too_short"}
    mono_full = np.mean(seg, axis=1).astype(np.float32) if seg.ndim == 2 else seg.astype(np.float32)
    dur_s = len(mono_full) / float(sr)
    # Resample to 22050 Hz for fast, accurate pYIN (satisfies >2 periods of 45 Hz in frame_length=2048)
    sr_a = 22050
    mono = librosa.resample(mono_full, orig_sr=sr, target_sr=sr_a) if sr != sr_a else mono_full

    hop = 256
    rms_frames = librosa.feature.rms(y=mono, frame_length=2048, hop_length=hop)[0]
    peak_rms = float(np.max(rms_frames)) + 1e-9
    active_thr = max(0.015, peak_rms * 0.14)
    active_mask = rms_frames > active_thr
    active_ratio = float(np.mean(active_mask))

    # F0 via pYIN (voiced probability aware, clean melodic tracking)
    f0, voiced_flag, voiced_prob = librosa.pyin(
        mono, fmin=max(fmin, 45.0), fmax=fmax, sr=sr_a, frame_length=2048, hop_length=hop
    )
    m = min(len(f0), len(active_mask))
    voiced = (
        voiced_flag[:m]
        & active_mask[:m]
        & np.isfinite(f0[:m])
        & (voiced_prob[:m] > 0.35)
    )
    f0_v = f0[:m][voiced]
    frame_sec = hop / float(sr_a)

    if len(f0_v) < 6:
        return {
            "durationSec": round(dur_s, 2),
            "rmsDb": rms_db(mono),
            "stereoWidth": stereo_width(seg),
            "activeRatio": round(active_ratio, 3),
            "voicedFrames": int(len(f0_v)),
            "note": "insufficient_voiced_frames",
        }

    midi_v = 69.0 + 12.0 * np.log2(f0_v / 440.0)
    p5, p10, p50, p90, p95 = np.percentile(midi_v, [5, 10, 50, 90, 95])
    span_p90_p10 = float(p90 - p10)
    span_p95_p5 = float(p95 - p5)

    # Distinct quantized pitch classes & notes used (melodic richness vs monotone)
    q_notes = np.round(midi_v).astype(int)
    vals_u, counts_u = np.unique(q_notes, return_counts=True)
    # Keep notes held >= 60ms (~5 frames) to reject transient pitch-tracker noise
    real_notes = [int(n) for n, c in zip(vals_u, counts_u) if c >= 5]
    top_note_dominance = float(np.max(counts_u) / np.sum(counts_u))

    # Contiguous sustained-note runs (pitch stable within ±0.65 semitone)
    midi_full = np.full(m, np.nan, dtype=np.float64)
    midi_full[voiced] = midi_v
    sustain_runs_s: list[float] = []
    phrase_runs_s: list[float] = []
    # Phrase durations (voiced continuity allowing up to 150ms micro-gaps)
    gap_tol = int(round(0.15 / frame_sec))
    voiced_dilated = voiced.copy()
    i = 0
    while i < m:
        if voiced_dilated[i]:
            j = i + 1
            while j < m and not voiced_dilated[j]:
                j += 1
            if j < m and (j - i) <= gap_tol:
                voiced_dilated[i:j] = True
            i = j
        else:
            i += 1
    in_p = False
    p_start = 0
    for idx in range(m):
        if voiced_dilated[idx] and not in_p:
            in_p = True
            p_start = idx
        elif not voiced_dilated[idx] and in_p:
            in_p = False
            d = (idx - p_start) * frame_sec
            if d >= 0.18:
                phrase_runs_s.append(d)
    if in_p:
        d = (m - p_start) * frame_sec
        if d >= 0.18:
            phrase_runs_s.append(d)

    # Sustained single-note segments (within ±0.75 st of anchor note)
    idx = 0
    while idx < m:
        if np.isfinite(midi_full[idx]):
            anchor = midi_full[idx]
            j = idx + 1
            while j < m and np.isfinite(midi_full[j]) and abs(midi_full[j] - anchor) <= 0.75:
                anchor = 0.85 * anchor + 0.15 * midi_full[j]
                j += 1
            d = (j - idx) * frame_sec
            if d >= 0.10:
                sustain_runs_s.append(d)
            idx = j
        else:
            idx += 1

    # Melodic motion: step deltas between consecutive ~120ms melodic windows
    win_step = max(1, int(round(0.12 / frame_sec)))
    win_pitches: list[float] = []
    for k in range(0, m - win_step, win_step):
        sl = midi_full[k : k + win_step]
        sl = sl[np.isfinite(sl)]
        if len(sl) >= 2:
            win_pitches.append(float(np.median(sl)))
    diffs = np.diff(win_pitches) if len(win_pitches) >= 2 else np.array([0.0])
    # Melodic contour direction changes (arch/wave shape vs flat line)
    sig_diffs = diffs[np.abs(diffs) >= 0.7]
    direction_changes = int(np.sum(np.diff(np.sign(sig_diffs)) != 0)) if len(sig_diffs) >= 2 else 0
    mean_abs_step_st = float(np.mean(np.abs(diffs))) if len(diffs) else 0.0

    # Onset rate (syllable / note attack density per second)
    onsets = librosa.onset.onset_detect(y=mono, sr=sr_a, units="time", backtrack=False)
    onset_rate = float(len(onsets) / max(dur_s, 1e-6))

    # Spectral centroid (vocal warmth/brightness)
    cent = librosa.feature.spectral_centroid(y=mono, sr=sr_a, hop_length=hop)[0]
    cent_active = float(np.median(cent[:m][active_mask[:m]])) if np.any(active_mask[:m]) else 0.0

    return {
        "durationSec": round(dur_s, 2),
        "rmsDb": rms_db(mono),
        "stereoWidth": stereo_width(seg),
        "activeRatio": round(active_ratio, 3),
        "restSpaceRatio": round(1.0 - active_ratio, 3),
        "voicedRatio": round(float(np.mean(voiced)), 3),
        "f0P10Hz": round(float(440.0 * 2 ** ((p10 - 69.0) / 12.0)), 1),
        "f0MedianHz": round(float(440.0 * 2 ** ((p50 - 69.0) / 12.0)), 1),
        "f0P90Hz": round(float(440.0 * 2 ** ((p90 - 69.0) / 12.0)), 1),
        "noteRangeP10ToP90": f"{hz_to_note(440.0 * 2 ** ((p10 - 69.0) / 12.0))}..{hz_to_note(440.0 * 2 ** ((p90 - 69.0) / 12.0))}",
        "pitchSpanP90P10Semitones": round(span_p90_p10, 2),
        "pitchSpanP95P5Semitones": round(span_p95_p5, 2),
        "distinctHeldNotesCount": len(real_notes),
        "topSingleNoteDominance": round(top_note_dominance, 3),
        "maxSustainedNoteSec": round(max(sustain_runs_s), 2) if sustain_runs_s else 0.0,
        "p90SustainedNoteSec": round(float(np.percentile(sustain_runs_s, 90)), 2) if sustain_runs_s else 0.0,
        "medianSustainedNoteSec": round(float(np.median(sustain_runs_s)), 2) if sustain_runs_s else 0.0,
        "phraseCount": len(phrase_runs_s),
        "meanPhraseSec": round(float(np.mean(phrase_runs_s)), 2) if phrase_runs_s else 0.0,
        "meanAbsStepSemitonesPer120ms": round(mean_abs_step_st, 2),
        "melodicDirectionTurns": direction_changes,
        "onsetDensityPerSec": round(onset_rate, 2),
        "medianCentroidHz": round(cent_active, 1),
    }


def analyze_session_stems(stem_dir: Path, t0: float, t1: float) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for name in ("drums", "bass", "guitar", "piano", "other", "vocals"):
        p = stem_dir / f"{name}.wav"
        if not p.exists():
            continue
        x, sr = sf.read(str(p), always_2d=True)
        i0 = max(0, int(round(t0 * sr)))
        i1 = min(len(x), int(round(t1 * sr)))
        seg = x[i0:i1]
        mono = np.mean(seg, axis=1).astype(np.float32)
        dur = max(len(mono) / float(sr), 1e-6)
        rms_f = librosa.feature.rms(y=mono, frame_length=2048, hop_length=512)[0]
        active = float(np.mean(rms_f > max(0.012, float(np.max(rms_f)) * 0.18)))
        onsets = librosa.onset.onset_detect(y=mono, sr=sr, units="time")
        cent = librosa.feature.spectral_centroid(y=mono, sr=sr)[0]
        entry: dict[str, Any] = {
            "rmsDb": rms_db(mono),
            "stereoWidth": stereo_width(seg),
            "activeRatio": round(active, 3),
            "restSpaceRatio": round(1.0 - active, 3),
            "onsetRatePerSec": round(len(onsets) / dur, 2),
            "medianCentroidHz": round(float(np.median(cent)), 1),
        }
        if name in ("other", "bass", "guitar"):
            fmin = 40.0 if name == "bass" else 130.0
            fmax = 260.0 if name == "bass" else 1200.0
            entry["melodicContour"] = analyze_melodic_contour(seg, sr, 0.0, dur, fmin=fmin, fmax=fmax)
        out[name] = entry
    return out


def make_mp3(wav_path: Path, out_mp3: Path, ss: float, dur: float) -> None:
    subprocess.run(
        [
            "ffmpeg", "-y", "-loglevel", "error",
            "-ss", f"{ss:.2f}", "-t", f"{dur:.2f}",
            "-i", str(wav_path),
            "-ar", "22050", "-ac", "2", "-b:a", "64k",
            str(out_mp3),
        ],
        check=True,
    )


def main() -> None:
    stem_dir = run_demucs_6s(REF_WAV, STEM_ROOT)

    # 1. Standard Reference V2 per-section structural analysis on full ref track
    ref_sections = [
        SectionSpec("Intro", 0.0, 15.0),
        SectionSpec("Verse", 15.0, 33.5),          # Verse 1
        SectionSpec("Chorus", 33.5, 51.5),         # Chorus 1
        SectionSpec("Main Groove", 51.5, 70.0),    # Post-Chorus 1
        SectionSpec("Verse", 70.0, 88.0),          # Verse 2
        SectionSpec("Chorus", 88.0, 106.5),        # Chorus 2
        SectionSpec("Breakdown", 106.5, 125.0),    # Post-Ch2 + Dreamy Vocal Bridge (1:55-2:05)
        SectionSpec("Climax", 125.0, 144.0),       # Final Chorus
        SectionSpec("Instrumental Solo", 144.0, 184.0),  # 2:24 Jam -> 2:38 Bass Break -> 2:42 Talkbox/Synth/Guitar Funk Session!
        SectionSpec("Outro", 184.0, 208.9),        # 3:04-3:29 Groove Outro
    ]
    ref_v2 = analyze_reference_audio_v2(
        reference_id="ref_dabeull_you_and_i",
        title="Dabeull - You & I (2e8x3fFZP3Q)",
        audio_path=REF_WAV,
        source_url="https://www.youtube.com/watch?v=2e8x3fFZP3Q",
        section_specs=ref_sections,
        user_described=[
            "이 가사 그대로 다시해봐 (You & I 전체 가사)",
            "v3는 음율이 없어",
            "1분 56초 솔로도 아니야. 링크 2:24초부터 나오는 세션을 확인해",
            "보컬도 어떻게 하는지 딥하게 분석해봐",
        ],
        musical_interpretation=[
            "French Boogie-Funk masterclass with crisp dry 80s LinnDrum pocket + ultra-bouncy Minimoog synth bass.",
            "Vocal '음율' comes from dramatic contrast between flowing legato melodic verse lines, a SOARING long-sustained Chorus hook ('You~~~ and I~~~') wrapped in lush stacked harmonies, immediately answered by tight bouncy syncopated funk phrases.",
            "The 2:24+ session is NOT a fast neoclassical scale arpeggio — it is a band-pocket groove jam: bass-break turnaround (2:38) into sparse syncopated analog talkbox/synth bends + punchy FM/Prophet chord stabs + crisp muted funk rhythm guitar + active Minimoog slap-synth bass.",
        ],
        model_instructions=[
            "Write genuine singing melodic arcs in V: Vocal ABC with sustained 6-8 beat hook notes on 'You and I' contrasted against syncopated 16th/8th answer phrases.",
            "Keep sparse rhythmic funk rests (z2/z4) and syncopated octave/pentatonic call-and-response in the 2:24+ instrumental funk session — NO dense 16th-note classical scale arpeggios.",
            "Pull drums back completely in the Pre-Final-Chorus Bridge for dreamy stacked vocal harmonies over warm Rhodes chords before launching Final Chorus + 2:24 Funk Session.",
        ],
        run_panns=False,
    )

    # 2. Deep isolated-vocal melodic contour analysis on You & I vs Rejected v3!
    ref_voc, sr_ref = sf.read(str(stem_dir / "vocals.wav"), always_2d=True)
    v3_voc, sr_v3 = sf.read(str(V3_STEM_DIR / "vocals.wav"), always_2d=True)

    ref_vocal_sections = {
        "Verse1_015_033": analyze_melodic_contour(ref_voc, sr_ref, 15.0, 33.5),
        "Chorus1_033_051": analyze_melodic_contour(ref_voc, sr_ref, 33.5, 51.5),
        "PostCh1_051_070": analyze_melodic_contour(ref_voc, sr_ref, 51.5, 70.0),
        "Verse2_070_088": analyze_melodic_contour(ref_voc, sr_ref, 70.0, 88.0),
        "Chorus2_088_106": analyze_melodic_contour(ref_voc, sr_ref, 88.0, 106.5),
        "Bridge_115_125": analyze_melodic_contour(ref_voc, sr_ref, 115.0, 125.0),
        "FinalCh_125_144": analyze_melodic_contour(ref_voc, sr_ref, 125.0, 144.0),
        "SessionAdlibs_144_162": analyze_melodic_contour(ref_voc, sr_ref, 144.0, 162.0),
    }

    v3_vocal_sections = {
        "v3_Verse1_016_034": analyze_melodic_contour(v3_voc, sr_v3, 16.0, 34.0, fmin=85.0, fmax=550.0),
        "v3_Chorus1_034_052": analyze_melodic_contour(v3_voc, sr_v3, 34.0, 52.0, fmin=85.0, fmax=550.0),
        "v3_Verse2_058_076": analyze_melodic_contour(v3_voc, sr_v3, 58.0, 76.0, fmin=85.0, fmax=550.0),
        "v3_Chorus2_076_095": analyze_melodic_contour(v3_voc, sr_v3, 76.0, 95.0, fmin=85.0, fmax=550.0),
    }

    # 3. Deep 6-stem breakdown of 2:24+ session (144-209s) vs v3's rejected 1:54-2:08 solo
    session_breakdown = {
        "ref_224_238_ChorusToJam_BassLift": analyze_session_stems(stem_dir, 144.0, 158.0),
        "ref_238_242_BassDrumTurnaround": analyze_session_stems(stem_dir, 158.0, 162.5),
        "ref_242_304_TalkboxSynthKeysGuitarSession": analyze_session_stems(stem_dir, 162.5, 184.0),
        "ref_304_328_OutroGrooveVamp": analyze_session_stems(stem_dir, 184.0, 208.5),
        "ref_Chorus1_Baseline_033_051": analyze_session_stems(stem_dir, 33.5, 51.5),
        "v3_Rejected_154_208_ClassicalArpSolo": analyze_session_stems(V3_STEM_DIR, 114.0, 128.0),
    }

    # 4. Also detect exact key & tempo from harmonic/drum stems!
    y_harm_ref, _ = sf.read(str(stem_dir / "piano.wav"), always_2d=True)
    y_oth_ref, _ = sf.read(str(stem_dir / "other.wav"), always_2d=True)
    y_bas_ref, _ = sf.read(str(stem_dir / "bass.wav"), always_2d=True)
    y_drm_ref, _ = sf.read(str(stem_dir / "drums.wav"), always_2d=True)
    drm_mono = np.mean(y_drm_ref, axis=1).astype(np.float32)
    tempo_drums, beats_drums = librosa.beat.beat_track(y=drm_mono, sr=sr_ref)
    tempo_drums_f = float(np.asarray(tempo_drums).reshape(-1)[0])
    beat_times = librosa.frames_to_time(beats_drums, sr=sr_ref)
    ibi = np.diff(beat_times)
    exact_bpm = round(60.0 / float(np.median(ibi)), 2) if len(ibi) > 5 else round(tempo_drums_f, 2)

    # Chord progression per bar during Chorus 1 (33.5-51.5) & 2:42 Session (162.5-184)
    harm_sum = np.mean(y_harm_ref + y_oth_ref + y_bas_ref, axis=1).astype(np.float32)
    bar_sec = 4.0 * 60.0 / exact_bpm
    chroma_all = librosa.feature.chroma_cqt(y=harm_sum, sr=sr_ref, hop_length=1024, fmin=65.41, n_octaves=5)
    pc_energy = np.mean(chroma_all, axis=1)
    top_pcs = [NOTE_NAMES[i] for i in np.argsort(pc_energy)[::-1][:7]]

    # Bass root notes per 1-bar window in Chorus 1 (33.5..51.5) & 2:42 Session (162.5..180.5)
    def bass_roots_per_bar(start_s: float, n_bars: int) -> list[str]:
        roots = []
        bas_m = librosa.resample(np.mean(y_bas_ref, axis=1).astype(np.float32), orig_sr=sr_ref, target_sr=22050)
        for b in range(n_bars):
            s0 = int((start_s + b * bar_sec) * 22050)
            s1 = int((start_s + (b + 1) * bar_sec) * 22050)
            seg = bas_m[s0:s1]
            if len(seg) < 2048:
                break
            f0b, vb, _ = librosa.pyin(seg, fmin=45.0, fmax=190.0, sr=22050, frame_length=2048, hop_length=256)
            v = f0b[vb & np.isfinite(f0b)]
            if len(v) > 3:
                midi_b = np.round(69.0 + 12.0 * np.log2(v / 440.0)).astype(int)
                u, c = np.unique(midi_b % 12, return_counts=True)
                roots.append(NOTE_NAMES[int(u[int(np.argmax(c))])])
            else:
                roots.append("N")
        return roots

    report = {
        "referenceTrack": {
            "title": "Dabeull - You & I",
            "url": "https://www.youtube.com/watch?v=2e8x3fFZP3Q",
            "durationSec": round(len(ref_voc) / float(sr_ref), 2),
            "measuredFromDrumsExactBpm": exact_bpm,
            "barSec": round(bar_sec, 4),
            "topChromaPitchClasses": top_pcs,
            "estimatedBassRootsChorus1_8bars": bass_roots_per_bar(33.5, 8),
            "estimatedBassRootsSession242_8bars": bass_roots_per_bar(162.5, 8),
        },
        "referenceV2Summary": ref_v2,
        "deepVocalComparison": {
            "ref_YouAndI_vocals": ref_vocal_sections,
            "v3_Rejected_vocals": v3_vocal_sections,
        },
        "deepSession224Comparison": session_breakdown,
    }

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(report, indent=2, ensure_ascii=False))
    print(f"[Saved] {OUT_JSON}")

    # Create lightweight audition MP3s of isolated vocal & 2:24 session stems so we can listen directly!
    make_mp3(stem_dir / "vocals.wav", SCRATCH / "iso_ref_vocals_v1_ch1.mp3", 14.0, 40.0)
    make_mp3(stem_dir / "vocals.wav", SCRATCH / "iso_ref_vocals_bridge_finalch.mp3", 112.0, 35.0)
    make_mp3(stem_dir / "other.wav", SCRATCH / "iso_ref_224_other_talkbox_synth.mp3", 144.0, 42.0)
    make_mp3(stem_dir / "bass.wav", SCRATCH / "iso_ref_224_bass.mp3", 144.0, 42.0)
    make_mp3(stem_dir / "guitar.wav", SCRATCH / "iso_ref_224_guitar.mp3", 144.0, 42.0)
    print("[Audition MP3s created in scratch/ref_you_and_i/]")

    # Print crisp terminal summary
    print("\n=== EXACT TEMPO & HARMONY ===")
    print("BPM:", exact_bpm, "| Bar(s):", round(bar_sec, 3), "| Top PCs:", top_pcs)
    print("Chorus1 Bass Roots (8 bars):", report["referenceTrack"]["estimatedBassRootsChorus1_8bars"])
    print("2:42 Session Bass Roots (8 bars):", report["referenceTrack"]["estimatedBassRootsSession242_8bars"])

    print("\n=== VOCAL CONTOUR ('음율'): You & I vs Rejected v3 ===")
    for label, d in {**ref_vocal_sections, **v3_vocal_sections}.items():
        if "pitchSpanP90P10Semitones" not in d:
            print(f"  {label:24s}: {d}")
            continue
        print(
            f"  {label:24s} | range={d['noteRangeP10ToP90']:10s} span90={d['pitchSpanP90P10Semitones']:5.1f}st "
            f"span95={d['pitchSpanP95P5Semitones']:5.1f}st | notes={d['distinctHeldNotesCount']:2d} "
            f"dom={d['topSingleNoteDominance']:.2f} | maxSust={d['maxSustainedNoteSec']:.2f}s p90Sust={d['p90SustainedNoteSec']:.2f}s "
            f"| turns={d['melodicDirectionTurns']:2d} | width={d['stereoWidth']:.3f} | rest={d['restSpaceRatio']:.2f}"
        )

    print("\n=== 2:24+ SESSION 6-STEM BREAKDOWN vs v3 REJECTED 1:56 SOLO ===")
    for sec_name, stems in session_breakdown.items():
        print(f"\n  [{sec_name}]")
        for st_name, m in stems.items():
            mc = m.get("melodicContour", {})
            mc_str = ""
            if "pitchSpanP90P10Semitones" in mc:
                mc_str = (
                    f" | span={mc['pitchSpanP90P10Semitones']:.1f}st maxSust={mc['maxSustainedNoteSec']:.2f}s "
                    f"notes={mc['distinctHeldNotesCount']} turns={mc['melodicDirectionTurns']}"
                )
            print(
                f"    {st_name:7s}: rms={m['rmsDb']:6.1f}dB width={m['stereoWidth']:.3f} "
                f"act={m['activeRatio']:.2f} rest={m['restSpaceRatio']:.2f} "
                f"onsets={m['onsetRatePerSec']:4.2f}/s cent={m['medianCentroidHz']:6.0f}Hz{mc_str}"
            )


if __name__ == "__main__":
    main()

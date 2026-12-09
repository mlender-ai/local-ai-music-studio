"""Phase 03 — Reference Intelligence V2 (Provenance-Separated Per-Section Analysis & Feature Mapping).

Replaces flat single-average / genre-label reference summaries with:
1. Strict Audio-Access Guard: refuses to mark analysis complete when only a URL exists.
2. Strict Provenance Separation (Phase 03.2):
   - `measured`: directly measured from audio PCM
   - `estimated`: model/DSP guesses (chords, likely synth types, vocal range)
   - `user_described`: verbatim user statements/preferences
   - `musical_interpretation`: human/agent musical reading
   - `model_instructions`: concrete controllable inputs for generation models
   - `uncontrollable`: attributes outside current model control
3. Per-Section Structural Analysis (Phase 03.3):
   Intro, Main Groove, Verse, Chorus, Breakdown, Instrumental Solo, Climax, Outro —
   never collapsing a song to one global average.
4. Multi-Reference Feature Map (Phase 03.4):
   Separates exactly which features to adopt from each reference (and which to keep
   from an approved core groove) instead of mashing conflicting descriptors into one prompt.
"""

from __future__ import annotations

import dataclasses
import math
from pathlib import Path
from typing import Any

import librosa
import numpy as np
import soundfile as sf
from scipy import signal

from engine.generation.adapters.yue2_adapter import run_panns_audio_tags

PC_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
STANDARD_SECTION_ROLES = (
    "Intro",
    "Main Groove",
    "Verse",
    "Chorus",
    "Breakdown",
    "Instrumental Solo",
    "Climax",
    "Outro",
)


def _rms(x: np.ndarray) -> float:
    return float(np.sqrt(np.mean(np.asarray(x, dtype=np.float64) ** 2)) + 1e-12)


def _db(x: float) -> float:
    return round(20.0 * math.log10(max(x, 1e-12)), 2)


def _band_ratio(mono: np.ndarray, sr: int, lo: float, hi: float) -> float:
    nperseg = min(4096, max(256, len(mono)))
    f, p = signal.welch(mono, fs=sr, nperseg=nperseg)
    tot = float(np.sum(p)) + 1e-18
    return round(float(np.sum(p[(f >= lo) & (f < min(hi, sr * 0.48))]) / tot), 4)


def _stereo_width(stereo: np.ndarray) -> float:
    if stereo.ndim != 2 or stereo.shape[1] < 2:
        return 0.0
    mid = 0.5 * (stereo[:, 0] + stereo[:, 1])
    side = 0.5 * (stereo[:, 0] - stereo[:, 1])
    return round(min(2.0, _rms(side) / max(_rms(mid), 1e-12)), 4)


def _estimate_section_chords(mono: np.ndarray, sr: int, bar_sec: float) -> list[str]:
    bar_n = max(2048, int(round(bar_sec * sr)))
    templates: list[tuple[str, np.ndarray]] = []
    for r in range(12):
        for q_name, ivs in [("", (0, 4, 7)), ("m", (0, 3, 7)), ("7", (0, 4, 7, 10)), ("m7", (0, 3, 7, 10))]:
            v = np.zeros(12, dtype=np.float64)
            for iv in ivs:
                v[(r + iv) % 12] = 1.0
            v /= np.linalg.norm(v)
            templates.append((f"{PC_NAMES[r]}{q_name}", v))

    chords: list[str] = []
    n_bars = min(16, max(1, len(mono) // bar_n))
    for b in range(n_bars):
        seg = mono[b * bar_n : (b + 1) * bar_n]
        if _rms(seg) < 1e-3:
            chords.append("N")
            continue
        yh = librosa.effects.harmonic(seg.astype(np.float32), margin=2.0)
        ch = librosa.feature.chroma_cqt(y=yh, sr=sr, hop_length=512, fmin=130.81, n_octaves=4)
        vec = np.mean(ch ** 2, axis=1)
        nrm = float(np.linalg.norm(vec))
        if nrm < 1e-9:
            chords.append("N")
            continue
        vec /= nrm
        best = max(templates, key=lambda kv: float(np.dot(vec, kv[1])))[0]
        chords.append(best)
    return chords


def _drum_bass_pocket_offset_ms(mono: np.ndarray, sr: int) -> float | None:
    """Estimate median timing delta between percussive kick attack and harmonic sub-bass onset (ms)."""
    if len(mono) < sr * 2:
        return None
    y_h, y_p = librosa.effects.hpss(mono.astype(np.float32), margin=2.0)
    sos_low = signal.butter(3, [35.0, 140.0], btype="bandpass", fs=sr, output="sos")
    k_sig = signal.sosfilt(sos_low, y_p.astype(np.float64)).astype(np.float32)
    b_sig = signal.sosfilt(sos_low, y_h.astype(np.float64)).astype(np.float32)
    kt = librosa.onset.onset_detect(y=k_sig, sr=sr, units="time")
    bt = librosa.onset.onset_detect(y=b_sig, sr=sr, units="time")
    if len(kt) < 2 or len(bt) < 2:
        return None
    offsets: list[float] = []
    for k in kt:
        idx = int(np.argmin(np.abs(bt - k)))
        dt = float(bt[idx] - k) * 1000.0
        if abs(dt) <= 85.0:
            offsets.append(dt)
    return round(float(np.median(offsets)), 2) if offsets else None


def _vocal_band_phrasing(mono: np.ndarray, sr: int) -> dict[str, Any]:
    """Estimate vocal-band F0 pitch range and rest/phrase density (explicitly ESTIMATED)."""
    sos_v = signal.butter(3, [140.0, 2600.0], btype="bandpass", fs=sr, output="sos")
    vs = signal.sosfilt(sos_v, mono).astype(np.float32)
    rms = librosa.feature.rms(y=vs, frame_length=2048, hop_length=512)[0]
    thr = float(np.percentile(rms, 45)) if len(rms) else 0.0
    active_ratio = float(np.mean(rms > max(thr, 1e-3))) if len(rms) else 0.0
    # Phrase transitions (breaths / spaces)
    active = (rms > max(thr, 1e-3)).astype(int)
    phrase_starts = int(np.sum(np.diff(active) == 1))
    dur_s = max(len(mono) / float(sr), 1e-6)
    f0 = librosa.yin(vs, fmin=85.0, fmax=660.0, sr=sr, frame_length=4096, hop_length=512)
    m = min(len(f0), len(rms))
    valid = (rms[:m] > float(np.percentile(rms[:m], 60))) & np.isfinite(f0[:m]) & (f0[:m] > 88.0) & (f0[:m] < 640.0)
    vals = f0[:m][valid]
    if len(vals) >= 4:
        p10, p50, p90 = [round(float(x), 1) for x in np.percentile(vals, [10, 50, 90])]
    else:
        p10 = p50 = p90 = None
    return {
        "estimatedF0P10Hz": p10,
        "estimatedF0MedianHz": p50,
        "estimatedF0P90Hz": p90,
        "activeDensityRatio": round(active_ratio, 3),
        "phraseEntriesPerSec": round(phrase_starts / dur_s, 3),
    }


def _motif_self_similarity(mono: np.ndarray, sr: int) -> float:
    """Measure chroma self-similarity across halves of a section (0..1 recurrence strength)."""
    if len(mono) < sr * 4:
        return 0.0
    half = len(mono) // 2
    c1 = librosa.feature.chroma_cqt(y=mono[:half].astype(np.float32), sr=sr, hop_length=1024, fmin=130.81, n_octaves=4)
    c2 = librosa.feature.chroma_cqt(y=mono[half : 2 * half].astype(np.float32), sr=sr, hop_length=1024, fmin=130.81, n_octaves=4)
    v1 = np.mean(c1, axis=1)
    v2 = np.mean(c2, axis=1)
    denom = float(np.linalg.norm(v1) * np.linalg.norm(v2)) + 1e-12
    return round(float(np.dot(v1, v2) / denom), 4)


@dataclasses.dataclass
class SectionSpec:
    role: str  # One of STANDARD_SECTION_ROLES or custom label
    start_sec: float
    end_sec: float
    musical_notes: str = ""


def _auto_detect_sections(mono: np.ndarray, sr: int) -> list[SectionSpec]:
    """Automatic structural segmentation fallback when explicit section timestamps aren't given."""
    dur = len(mono) / float(sr)
    if dur <= 20.0:
        return [SectionSpec("Main Groove", 0.0, round(dur, 2))]
    # Partition into musically meaningful windows using novelty peaks on chroma + RMS
    hop = 2048
    rms = librosa.feature.rms(y=mono.astype(np.float32), hop_length=hop)[0]
    chroma = librosa.feature.chroma_cqt(y=mono.astype(np.float32), sr=sr, hop_length=hop, fmin=130.81, n_octaves=4)
    feats = np.vstack([chroma, (rms / (np.max(rms) + 1e-9))[None, :]])
    k = min(8, max(3, int(round(dur / 32.0))))
    bounds = librosa.segment.agglomerative(feats, k)
    bound_times = sorted(set([0.0] + [round(float(librosa.frames_to_time(b, sr=sr, hop_length=hop)), 2) for b in bounds if b > 0] + [round(dur, 2)]))
    roles = ["Intro", "Main Groove", "Verse", "Chorus", "Breakdown", "Instrumental Solo", "Climax", "Outro"]
    specs: list[SectionSpec] = []
    for idx in range(len(bound_times) - 1):
        t0, t1 = bound_times[idx], bound_times[idx + 1]
        if t1 - t0 < 2.0:
            continue
        r = roles[min(idx, len(roles) - 1)]
        if idx == len(bound_times) - 2 and len(bound_times) > 2:
            r = "Outro"
        specs.append(SectionSpec(r, t0, t1))
    return specs or [SectionSpec("Main Groove", 0.0, round(dur, 2))]


def analyze_reference_audio_v2(
    *,
    reference_id: str,
    title: str,
    source_url: str | None = None,
    audio_path: Path | str | None = None,
    section_specs: list[SectionSpec] | None = None,
    user_described: list[str] | None = None,
    musical_interpretation: list[str] | None = None,
    model_instructions: list[str] | None = None,
    uncontrollable: list[str] | None = None,
    run_panns: bool = True,
) -> dict[str, Any]:
    """Perform Phase 03 Reference Intelligence V2 analysis with strict provenance separation.

    NEVER claims analysis complete if `audio_path` is absent or unreadable!
    """
    ap = Path(audio_path) if audio_path else None
    if ap is None or not ap.is_file():
        return {
            "schemaVersion": 2,
            "referenceId": reference_id,
            "title": title,
            "sourceUrl": source_url,
            "status": "AUDIO_INACCESSIBLE",
            "analysisComplete": False,
            "error": (
                "Reference audio file is missing or inaccessible. "
                "URL metadata alone NEVER constitutes completed reference analysis."
            ),
            "provenance": {
                "measured": None,
                "estimated": None,
                "userDescribed": list(user_described or []),
                "musicalInterpretation": [],
                "modelInstructions": [],
                "uncontrollable": list(uncontrollable or []),
            },
        }

    audio, sr = sf.read(str(ap), dtype="float64", always_2d=True)
    if audio.shape[1] == 1:
        audio = np.repeat(audio, 2, axis=1)
    mono = audio.mean(axis=1)
    dur_sec = round(len(mono) / float(sr), 3)

    # Global measured tempo map & beats
    tempo_val, beat_frames = librosa.beat.beat_track(y=mono.astype(np.float32), sr=sr, units="frames")
    bpm_global = round(float(np.atleast_1d(tempo_val)[0]), 2)
    beat_times = librosa.frames_to_time(beat_frames, sr=sr)
    ibis = np.diff(beat_times)
    local_bpms = 60.0 / np.maximum(ibis, 1e-4) if len(ibis) else np.array([bpm_global])
    tempo_std = round(float(np.std(local_bpms[(local_bpms > bpm_global * 0.7) & (local_bpms < bpm_global * 1.3)])), 2) if len(local_bpms) > 2 else 0.0
    bar_sec = 4.0 * 60.0 / max(bpm_global, 40.0)

    specs = section_specs or _auto_detect_sections(mono, sr)
    sections_out: list[dict[str, Any]] = []
    prev_tags: set[str] = set()

    for spec in specs:
        s0 = max(0, int(round(spec.start_sec * sr)))
        s1 = min(len(mono), int(round(spec.end_sec * sr)))
        if s1 - s0 < sr:
            continue
        seg_st = audio[s0:s1]
        seg_m = mono[s0:s1]

        # Measured tempo inside section
        t_sec, b_sec = librosa.beat.beat_track(y=seg_m.astype(np.float32), sr=sr, start_bpm=bpm_global, units="time")
        sec_bpm = round(float(np.atleast_1d(t_sec)[0]), 2)

        # Measured spectral, dynamics & spatial metrics
        f, p = signal.welch(seg_m, fs=sr, nperseg=min(4096, len(seg_m)))
        tot = float(np.sum(p)) + 1e-18
        centroid = round(float((f * p).sum() / tot), 1)
        cumsum = np.cumsum(p) / tot
        rolloff85 = round(float(f[min(int(np.searchsorted(cumsum, 0.85)), len(f) - 1)]), 1)
        rms_db = _db(_rms(seg_m))
        peak_db = _db(float(np.max(np.abs(seg_st))))
        crest_db = round(peak_db - rms_db, 2)
        width = _stereo_width(seg_st)

        # Band breakdowns: sub-bass, bass/low, guitar/keys mid, hi-perc/air
        sub_r = _band_ratio(seg_m, sr, 30.0, 90.0)
        bass_r = _band_ratio(seg_m, sr, 90.0, 240.0)
        mid_r = _band_ratio(seg_m, sr, 240.0, 2800.0)
        hi_r = _band_ratio(seg_m, sr, 2800.0, 14000.0)

        # Guitar/mid rhythmic density & syncopation (onset rate in 350-3200 Hz harmonic-percussive band)
        sos_gtr = signal.butter(3, [350.0, 3200.0], btype="bandpass", fs=sr, output="sos")
        gtr_sig = signal.sosfilt(sos_gtr, seg_m).astype(np.float32)
        gtr_onsets = librosa.onset.onset_detect(y=gtr_sig, sr=sr, units="time")
        gtr_density = round(len(gtr_onsets) / max(len(seg_m) / float(sr), 1e-6), 2)

        # High percussion onset density (3.5-12 kHz)
        sos_hp = signal.butter(3, [3500.0, min(12000.0, sr * 0.46)], btype="bandpass", fs=sr, output="sos")
        hp_sig = signal.sosfilt(sos_hp, seg_m).astype(np.float32)
        hp_onsets = librosa.onset.onset_detect(y=hp_sig, sr=sr, units="time")
        perc_density = round(len(hp_onsets) / max(len(seg_m) / float(sr), 1e-6), 2)

        pocket_ms = _drum_bass_pocket_offset_ms(seg_m, sr)
        motif_sim = _motif_self_similarity(seg_m, sr)
        est_chords = _estimate_section_chords(seg_m, sr, bar_sec)
        est_vocal = _vocal_band_phrasing(seg_m, sr)

        panns_tags: dict[str, float] = {}
        entered: list[str] = []
        exited: list[str] = []
        if run_panns:
            p_res = run_panns_audio_tags(seg_st.astype(np.float32), sr)
            if p_res:
                panns_tags = dict(p_res.get("topInstrumentTags") or {})
                cur_tags = {k for k, v in panns_tags.items() if float(v) >= 0.06}
                entered = sorted(cur_tags - prev_tags)
                exited = sorted(prev_tags - cur_tags)
                prev_tags = cur_tags

        sections_out.append({
            "role": spec.role,
            "startSec": round(spec.start_sec, 2),
            "endSec": round(spec.end_sec, 2),
            "durationSec": round(spec.end_sec - spec.start_sec, 2),
            "measured": {
                "localBpm": sec_bpm,
                "beatCount": int(len(b_sec)),
                "rmsDbfs": rms_db,
                "crestFactorDb": crest_db,
                "stereoWidth": width,
                "spectralCentroidHz": centroid,
                "rolloff85Hz": rolloff85,
                "bandEnergyRatio": {"sub30_90": sub_r, "bass90_240": bass_r, "mid240_2800": mid_r, "high2800_14k": hi_r},
                "midGuitarOnsetsPerSec": gtr_density,
                "highPercOnsetsPerSec": perc_density,
                "drumToBassPocketOffsetMs": pocket_ms,
                "motifHalfSimilarity": motif_sim,
            },
            "estimated": {
                "chordSequence": est_chords,
                "vocalBandPhrasing": est_vocal,
                "pannsTopTags": panns_tags,
                "instrumentEntries": entered,
                "instrumentExits": exited,
            },
            "musicalInterpretation": spec.musical_notes,
        })

    return {
        "schemaVersion": 2,
        "referenceId": reference_id,
        "title": title,
        "sourceUrl": source_url,
        "audioPath": str(ap),
        "status": "ANALYZED",
        "analysisComplete": True,
        "provenance": {
            "measured": {
                "sampleRate": sr,
                "durationSec": dur_sec,
                "globalBpm": bpm_global,
                "tempoStabilityStdBpm": tempo_std,
                "totalBeatsDetected": int(len(beat_times)),
                "globalRmsDbfs": _db(_rms(mono)),
                "globalStereoWidth": _stereo_width(audio),
                "sectionCount": len(sections_out),
            },
            "estimated": {
                "hardwareOrSynthNote": (
                    "Exact hardware synths, plugins, and mixer settings CANNOT be proven from a stereo mix alone; "
                    "any instrument/gear resemblance is strictly an estimate."
                ),
            },
            "userDescribed": list(user_described or []),
            "musicalInterpretation": list(musical_interpretation or []),
            "modelInstructions": list(model_instructions or []),
            "uncontrollable": list(uncontrollable or [
                "Exact vintage hardware circuit/preset settings",
                "External reference-WAV audio-prompt conditioning (AudioTokenizer/MERT GGUF not installed locally)",
                "Exact DAW mix stems of copyrighted stereo reference mixes",
            ]),
        },
        "sections": sections_out,
    }


@dataclasses.dataclass
class ReferenceSourceContribution:
    source_id: str
    title: str
    role: str  # e.g., "core_identity" | "groove_solo_reference" | "vocal_texture_reference"
    adopt_features: list[str]
    exclude_features: list[str]
    target_sections: list[str]
    priority: int = 1


@dataclasses.dataclass
class ReferenceFeatureMap:
    project_name: str
    target_bpm: float
    target_key: str
    chord_progression: list[str]
    sources: list[ReferenceSourceContribution]
    conflict_resolution_rules: list[str]

    def to_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)

    def compile_section_prompt(
        self,
        section_role: str,
        *,
        base_genre_tags: str,
        vocal_mode: str = "instrumental",
        extra_focus: str = "",
    ) -> dict[str, Any]:
        """Compile a clean, conflict-free YuE2 style tag string for a SPECIFIC section
        (never mashing unrelated/conflicting reference descriptors together!).
        """
        active_feats: list[str] = []
        active_sources: list[str] = []
        for src in sorted(self.sources, key=lambda s: s.priority):
            if ("ALL" in src.target_sections) or (section_role in src.target_sections):
                active_sources.append(src.source_id)
                active_feats.extend(src.adopt_features[:3])

        # Deduplicate preserving order
        dedup: list[str] = []
        for f in active_feats:
            if f not in dedup:
                dedup.append(f)

        parts = [
            base_genre_tags.strip(),
            f"{int(round(self.target_bpm))} bpm",
            self.target_key,
            vocal_mode,
        ]
        parts.extend(dedup[:6])
        if extra_focus.strip():
            parts.append(extra_focus.strip())

        return {
            "sectionRole": section_role,
            "activeSources": active_sources,
            "styleTags": ", ".join(p for p in parts if p),
            "adoptedFeatures": dedup[:6],
            "conflictRulesApplied": self.conflict_resolution_rules,
        }


def validate_yue2_style_prompt(
    style: str,
    *,
    allow_resonant_wah: bool = False,
) -> dict[str, Any]:
    """Screen a YuE2 style prompt for known neural-generation failure triggers:
    1. Negative instrument phrases ("zero violin", "no strings") — YuE2's text encoder
       activates the mentioned instrument instead of negating it!
    2. Extreme resonant-filter descriptors ("wah", "squelchy", "auto-wah") — frequently
       produce creaky, alien-sounding formant squawks on guitar/clav textures unless
       explicitly opted in.
    """
    low = (style or "").lower()
    issues: list[str] = []
    warnings: list[str] = []

    neg_triggers = [
        "zero violin", "no violin", "without violin",
        "zero strings", "no strings", "without strings",
        "zero orchestral", "no orchestral",
        "no sax", "zero sax",
    ]
    found_neg = [p for p in neg_triggers if p in low]
    if found_neg:
        issues.append(
            f"NEGATIVE_PROMPT_ACTIVATION_TRAP: Phrases {found_neg} activate unwanted instruments in YuE2. "
            "Remove negative phrases and describe ONLY desired positive timbres."
        )

    wah_triggers = ["squelchy", "auto-wah", "wah-funk", "wah funk", "wah guitar", "envelope filter"]
    found_wah = [p for p in wah_triggers if p in low]
    if found_wah and not allow_resonant_wah:
        issues.append(
            f"RESONANT_WAH_ARTIFACT_RISK: Descriptors {found_wah} trigger creaky alien-like filter squawks "
            "in YuE2. Use clean descriptors like 'clean muted rhythmic electric guitar' or 'crisp funk guitar strums'."
        )

    return {
        "verdict": "FAIL" if issues else ("WARNING" if warnings else "PASS"),
        "safeForYue2": len(issues) == 0,
        "negativePromptTraps": found_neg,
        "resonantWahRisks": found_wah,
        "issues": issues,
        "warnings": warnings,
    }


def check_yue2_audio_conditioning_capability(models_dir: Path | str) -> dict[str, Any]:
    """Honestly report what conditioning modes the installed local YuE2 runtime supports."""
    mdir = Path(models_dir)
    ggufs = sorted(p.name for p in mdir.glob("*.gguf")) if mdir.is_dir() else []
    has_backbone = any("yue2-3b" in g.lower() for g in ggufs)
    has_vae = any("vae" in g.lower() for g in ggufs)
    has_audio_tok = any("tokenizer" in g.lower() or "mert" in g.lower() for g in ggufs)
    has_sheetsage = any("sheetsage" in g.lower() for g in ggufs)

    return {
        "modelsDir": str(mdir),
        "installedGgufs": ggufs,
        "textAndStyleConditioning": has_backbone and has_vae,
        "symbolicAbcScoreConditioning": has_backbone and has_vae,
        "nativeSemanticTokenContinuation": has_backbone and has_vae,
        "externalWavAudioPromptConditioning": has_audio_tok,
        "builtInSheetsageTranscription": has_sheetsage,
        "honestSummary": (
            "Local YuE2 supports (1) text style/lyrics, (2) symbolic ABC score (`cot=full/melody`), "
            "and (3) semantic-token continuation (`source_tokens`) from existing YuE2-generated songs. "
            "External arbitrary-WAV audio-prompt conditioning is NOT available locally because "
            "AudioTokenizer/MERT GGUF weights are not installed."
            if not has_audio_tok
            else "Local YuE2 supports text, ABC, semantic continuation, and AudioTokenizer audio conditioning."
        ),
    }

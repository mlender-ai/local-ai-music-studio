"""Music Continuity Quality Gate (Gates A-F), Style Drift Detection & Continuity Report (Sections 30-32).

Independently evaluates:
- Gate A: Intent Fidelity
- Gate B: Prompt Continuity (distinguishing pre-generation Prompt Drift)
- Gate C: Structural Continuity (HARD_LOCK vs PREFERRED_LOCK vs FREE)
- Gate D: Actual Audio Continuity (Chroma, Tempo/Onset, Spectral Profile, PANNs Tag Distribution, Energy Curve, Stereo Width)
- Gate E: Protected Asset Integrity (SHA-256 + PCM comparison for protected prefix/assets)
- Gate F: Subjective Musical Continuity (strictly UNVERIFIED until explicit user listening confirmation!)
"""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf
from scipy import signal

from engine.generation.adapters.yue2_adapter import run_panns_audio_tags

from .prompt_evolution import validate_prompt_diff
from .schema import DriftStatus, MusicDNA, PromptVersion


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def inspect_continuation_integrity(audio: np.ndarray, sample_rate: int, join_seconds: float) -> dict[str, Any]:
    """Measure signal integrity without replacing listening or inferring instrumentation."""
    if not len(audio) or not np.isfinite(audio).all():
        return {"status": "FAIL", "reason": "Missing or non-finite PCM"}
    hop = max(1, sample_rate // 4)
    count = len(audio) // hop
    blocks = audio[:count*hop].reshape(count, hop, audio.shape[1])
    magnitude = np.max(np.abs(blocks), axis=(1, 2))
    quiet = np.flatnonzero(magnitude < .001)
    runs = np.split(quiet, np.where(np.diff(quiet) != 1)[0] + 1)
    quiet_ranges = [
        {"startSec": int(run[0])*hop/sample_rate, "endSec": (int(run[-1])+1)*hop/sample_rate}
        for run in runs if len(run)*hop >= sample_rate
    ]
    tail = audio[round(join_seconds*sample_rate):]
    repeated = sum(np.array_equal(blocks[i - 1], blocks[i]) and magnitude[i] >= .001
                   for i in range(1, count))
    clipped = int(np.count_nonzero(np.abs(tail) >= 1))
    suspect_gaps = [r for r in quiet_ranges if r["startSec"] >= join_seconds and
                    r["endSec"] < len(audio)/sample_rate-1]
    stereo = None
    if audio.shape[1] == 2 and min(np.std(audio, axis=0)) > 1e-10:
        stereo = float(np.corrcoef(audio.T)[0, 1])
    return {
        "status": "FAIL" if not len(tail) or clipped else ("UNCERTAIN" if repeated or suspect_gaps else "PASS"),
        "quietRanges": quiet_ranges, "interiorTailQuietRanges": suspect_gaps,
        "repeatedAdjacentNonSilentBlocks": repeated, "clippedTailSamples": clipped,
        "stereoCorrelation": stereo, "musicalListeningStatus": "UNVERIFIED",
    }


def _chroma_profile(mono: np.ndarray, sr: int) -> np.ndarray:
    """12-bin harmonic chroma energy vector over 55-2000 Hz."""
    if len(mono) < 512:
        return np.ones(12, dtype=np.float64) / np.sqrt(12.0)
    win = mono * np.hanning(len(mono))
    spec = np.abs(np.fft.rfft(win))
    freqs = np.fft.rfftfreq(len(win), 1.0 / sr)
    mask = (freqs >= 55.0) & (freqs <= 2000.0)
    ch = np.zeros(12, dtype=np.float64)
    if np.any(mask):
        midi = 69.0 + 12.0 * np.log2(freqs[mask] / 440.0)
        bins = np.round(midi).astype(int) % 12
        np.add.at(ch, bins, spec[mask] ** 2)
    norm = float(np.linalg.norm(ch))
    return ch / norm if norm > 1e-12 else (np.ones(12, dtype=np.float64) / np.sqrt(12.0))


def _windowed_chroma_similarity(a_mono: np.ndarray, b_mono: np.ndarray, sr: int) -> float:
    """Average cosine similarity across 2-second aligned harmonic windows."""
    L = min(len(a_mono), len(b_mono))
    win = max(sr, 2 * sr)
    if L < win:
        return float(np.dot(_chroma_profile(a_mono[:L], sr), _chroma_profile(b_mono[:L], sr)))
    sims: list[float] = []
    for st in range(0, L - win + 1, win):
        ca = _chroma_profile(a_mono[st : st + win], sr)
        cb = _chroma_profile(b_mono[st : st + win], sr)
        sims.append(float(np.dot(ca, cb)))
    return float(np.mean(sims)) if sims else 0.0


def _spectral_profile(mono: np.ndarray, sr: int) -> dict[str, float]:
    nperseg = min(4096, max(256, len(mono)))
    f, p = signal.welch(mono.astype(np.float64), fs=sr, nperseg=nperseg)
    tot = float(np.sum(p)) + 1e-18
    centroid = float(np.sum(f * p) / tot)
    cumsum = np.cumsum(p) / tot
    rolloff_idx = int(np.searchsorted(cumsum, 0.85))
    rolloff = float(f[min(rolloff_idx, len(f) - 1)])
    low_r = float(np.sum(p[(f >= 20) & (f < 250)]) / tot)
    mid_r = float(np.sum(p[(f >= 250) & (f < 2500)]) / tot)
    high_r = float(np.sum(p[(f >= 2500) & (f <= 16000)]) / tot)
    return {
        "centroidHz": round(centroid, 1),
        "rolloff85Hz": round(rolloff, 1),
        "lowRatio": round(low_r, 4),
        "midRatio": round(mid_r, 4),
        "highRatio": round(high_r, 4),
    }


def _onset_and_energy_correlation(a_mono: np.ndarray, b_mono: np.ndarray, sr: int) -> tuple[float, float]:
    L = min(len(a_mono), len(b_mono))
    step = max(1, sr // 25)  # 25 Hz frames matching semantic rate
    n_frames = L // step
    if n_frames < 8:
        return 0.0, 0.0
    ae = np.sqrt(np.mean(a_mono[: n_frames * step].reshape(n_frames, step) ** 2, axis=1) + 1e-12)
    be = np.sqrt(np.mean(b_mono[: n_frames * step].reshape(n_frames, step) ** 2, axis=1) + 1e-12)
    env_corr = float(np.corrcoef(ae, be)[0, 1]) if np.std(ae) > 1e-9 and np.std(be) > 1e-9 else 0.0
    ao = np.maximum(0.0, np.diff(ae))
    bo = np.maximum(0.0, np.diff(be))
    onset_corr = float(np.corrcoef(ao, bo)[0, 1]) if np.std(ao) > 1e-9 and np.std(bo) > 1e-9 else 0.0
    return round(env_corr, 4), round(onset_corr, 4)


def _stereo_width(audio: np.ndarray) -> float:
    if audio.ndim != 2 or audio.shape[1] < 2:
        return 0.0
    mid = 0.5 * (audio[:, 0].astype(np.float64) + audio[:, 1].astype(np.float64))
    side = 0.5 * (audio[:, 0].astype(np.float64) - audio[:, 1].astype(np.float64))
    m_rms = float(np.sqrt(np.mean(mid * mid))) + 1e-9
    s_rms = float(np.sqrt(np.mean(side * side)))
    return round(min(2.0, s_rms / m_rms), 4)


def _panns_tag_cosine(tags_a: dict[str, float], tags_b: dict[str, float]) -> float | None:
    keys = sorted(set(tags_a.keys()) | set(tags_b.keys()))
    if not keys:
        return None
    va = np.array([float(tags_a.get(k, 0.0)) for k in keys], dtype=np.float64)
    vb = np.array([float(tags_b.get(k, 0.0)) for k in keys], dtype=np.float64)
    denom = float(np.linalg.norm(va) * np.linalg.norm(vb))
    if denom < 1e-12:
        return None
    return round(float(np.dot(va, vb) / denom), 4)


def analyze_audio_continuity(
    parent_wav: Path | None,
    candidate_wav: Path | None,
    *,
    edit_method: str = "score_conditioned_variation",
    requested_changes: list[str] | None = None,
    protected_prefix_sec: float | None = None,
    run_panns: bool = True,
) -> dict[str, Any]:
    """Compute real Gate D Actual Audio Continuity metrics comparing parent WAV vs candidate WAV."""
    if not parent_wav or not candidate_wav or not parent_wav.is_file() or not candidate_wav.is_file():
        return {
            "measured": False,
            "status": "UNCERTAIN",
            "note": "Parent or candidate WAV missing; audio continuity cannot be measured.",
        }

    pa, psr = sf.read(str(parent_wav), dtype="float32", always_2d=True)
    ca, csr = sf.read(str(candidate_wav), dtype="float32", always_2d=True)
    if psr != csr:
        g = int(np.gcd(psr, csr))
        ca = signal.resample_poly(ca, psr // g, csr // g, axis=0).astype(np.float32)
        csr = psr

    p_mono = pa.mean(axis=1).astype(np.float64)
    c_mono = ca.mean(axis=1).astype(np.float64)

    # For continuation, compare BOTH protected prefix AND new tail vs parent!
    prefix_pcm_exact = None
    prefix_max_diff = None
    if protected_prefix_sec and protected_prefix_sec > 0.5:
        pref_n = min(len(pa), len(ca), int(round(protected_prefix_sec * psr)))
        if pref_n > 0:
            diff = float(np.max(np.abs(pa[:pref_n] - ca[:pref_n])))
            prefix_max_diff = round(diff, 6)
            prefix_pcm_exact = diff < 1e-3

    # For continuation compare new section tonal/harmonic affinity against parent; otherwise compare overlapping range
    if edit_method == "native_continuation" and protected_prefix_sec and len(c_mono) > int(protected_prefix_sec * psr) + psr:
        tail_start = int(protected_prefix_sec * psr)
        tail_mono = c_mono[tail_start:]
        chroma_global = round(float(np.dot(_chroma_profile(p_mono, psr), _chroma_profile(tail_mono, psr))), 4)
        chroma_seq = round(_windowed_chroma_similarity(p_mono[-len(tail_mono):], tail_mono, psr), 4)
        p_spec = _spectral_profile(p_mono, psr)
        c_spec = _spectral_profile(tail_mono, psr)
        env_corr, onset_corr = _onset_and_energy_correlation(p_mono[-len(tail_mono):], tail_mono, psr)
    else:
        chroma_global = round(float(np.dot(_chroma_profile(p_mono, psr), _chroma_profile(c_mono, psr))), 4)
        chroma_seq = round(_windowed_chroma_similarity(p_mono, c_mono, psr), 4)
        p_spec = _spectral_profile(p_mono, psr)
        c_spec = _spectral_profile(c_mono, psr)
        env_corr, onset_corr = _onset_and_energy_correlation(p_mono, c_mono, psr)

    p_width = _stereo_width(pa)
    c_width = _stereo_width(ca)
    centroid_delta_hz = round(c_spec["centroidHz"] - p_spec["centroidHz"], 1)

    # Clipping & peak integrity on candidate
    cand_peak = float(np.max(np.abs(ca))) if len(ca) else 0.0
    cand_peak_dbfs = round(20.0 * float(np.log10(max(cand_peak, 1e-9))), 2)
    clipping_samples = int(np.sum(np.abs(ca) >= 0.9999))

    panns_parent = run_panns_audio_tags(pa, psr) if run_panns else None
    panns_cand = run_panns_audio_tags(ca, csr) if run_panns else None
    panns_cos = None
    if panns_parent and panns_cand:
        panns_cos = _panns_tag_cosine(
            panns_parent.get("topInstrumentTags") or {},
            panns_cand.get("topInstrumentTags") or {},
        )

    # Separate preserved vs expected-changed interpretation (Section 30.4)
    req_set = set(requested_changes or [])
    expected_timbre_shift = bool(
        edit_method in ("studio_sound_design", "full_reinterpretation")
        or any(r.startswith("instrument:") or r in ("soundProfile", "mood") for r in req_set)
    )

    # Style drift heuristic on observed audio (NEVER discards solely on one tag!)
    audio_drift: DriftStatus = "PASS"
    drift_reasons: list[str] = []
    if edit_method == "studio_sound_design":
        if chroma_global < 0.96 or env_corr < 0.90:
            audio_drift = "WARNING"
            drift_reasons.append("Sound design shifted harmonic/envelope contour more than expected for pure FX.")
    elif edit_method == "native_continuation":
        if prefix_pcm_exact is False:
            audio_drift = "FAIL"
            drift_reasons.append(f"Protected original prefix modified (max diff {prefix_max_diff}).")
        elif chroma_global < 0.55:
            audio_drift = "WARNING"
            drift_reasons.append(f"Continuation harmonic affinity is low (chroma={chroma_global:.3f}).")
    else:
        if chroma_global < 0.50 and not expected_timbre_shift:
            audio_drift = "USER_REVIEW_REQUIRED"
            drift_reasons.append(f"Low harmonic chroma similarity ({chroma_global:.3f}) — listen to verify continuity.")
        elif panns_cos is not None and panns_cos < 0.45 and not expected_timbre_shift:
            audio_drift = "WARNING"
            drift_reasons.append(f"Instrument tag distribution shifted noticeably (PANNs cosine={panns_cos:.3f}).")

    return {
        "measured": True,
        "status": "PASS" if (clipping_samples == 0 and audio_drift != "FAIL") else "FAIL",
        "parentDurationSec": round(len(pa) / psr, 3),
        "candidateDurationSec": round(len(ca) / csr, 3),
        "chromaSimilarity": chroma_global,
        "harmonicSequenceSimilarity": chroma_seq,
        "energyCurveCorrelation": env_corr,
        "onsetPatternCorrelation": onset_corr,
        "parentSpectralProfile": p_spec,
        "candidateSpectralProfile": c_spec,
        "spectralCentroidDeltaHz": centroid_delta_hz,
        "parentStereoWidth": p_width,
        "candidateStereoWidth": c_width,
        "stereoWidthDelta": round(c_width - p_width, 4),
        "pannsTagCosine": panns_cos,
        "pannsParentTopTags": (panns_parent or {}).get("topInstrumentTags"),
        "pannsCandidateTopTags": (panns_cand or {}).get("topInstrumentTags"),
        "protectedPrefixPcmExact": prefix_pcm_exact,
        "protectedPrefixMaxDiff": prefix_max_diff,
        "candidatePeakDbfs": cand_peak_dbfs,
        "clippingSamples": clipping_samples,
        "expectedTimbreShiftFromRequest": expected_timbre_shift,
        "observedAudioDriftStatus": audio_drift,
        "observedAudioDriftReasons": drift_reasons,
    }


def evaluate_music_continuity_gate(
    *,
    parent_version_id: str | None,
    new_version_id: str,
    parent_dna: MusicDNA,
    candidate_dna: MusicDNA,
    prompt_version: PromptVersion,
    intent: str,
    edit_method: str,
    requested_change_summary: list[str],
    parent_wav: Path | None = None,
    candidate_wav: Path | None = None,
    expected_parent_audio_sha256: str | None = None,
    protected_prefix_sec: float | None = None,
    protected_layers_report: dict[str, Any] | None = None,
    run_panns: bool = True,
) -> dict[str, Any]:
    """Run all 6 Continuity Quality Gates (A-F) + Style Drift Detection and build compact Continuity Report."""
    # Gate A: Intent Fidelity
    gate_a_issues: list[str] = []
    if intent != "NEW_MUSIC" and not parent_version_id:
        gate_a_issues.append("Follow-up edit missing parentVersionId.")
    if intent == "SOUND_DESIGN" and edit_method not in ("studio_sound_design", "direct_audio_edit"):
        gate_a_issues.append(f"SOUND_DESIGN routed to '{edit_method}' instead of non-regenerative Studio FX.")
    gate_a = {
        "status": "PASS" if not gate_a_issues else "FAIL",
        "intent": intent,
        "editMethod": edit_method,
        "issues": gate_a_issues,
    }

    # Gate B: Prompt Continuity (Prompt Drift Detection)
    gate_b = validate_prompt_diff(
        parent_dna,
        candidate_dna,
        prompt_version,
        allow_genre_change=(intent == "NEW_MUSIC" or "genre" in prompt_version.updatedFields),
    )

    # Gate C: Structural Continuity (HARD_LOCK vs PREFERRED_LOCK vs FREE)
    struct_preserved: list[str] = []
    struct_changed: list[str] = []
    struct_issues: list[str] = []
    checks = [
        ("genre", parent_dna.identity.genre, candidate_dna.identity.genre, parent_dna.preservationPolicy.genre),
        ("bpm", parent_dna.musicalStructure.bpm, candidate_dna.musicalStructure.bpm, parent_dna.preservationPolicy.bpm),
        ("key", parent_dna.musicalStructure.key, candidate_dna.musicalStructure.key, parent_dna.preservationPolicy.key),
        ("chords", parent_dna.musicalStructure.chordProgression, candidate_dna.musicalStructure.chordProgression, parent_dna.preservationPolicy.chordProgression),
        ("vocalPolicy", parent_dna.vocalProfile.instrumentalPolicy, candidate_dna.vocalProfile.instrumentalPolicy, parent_dna.preservationPolicy.vocalProfile),
    ]
    for field_name, old_v, new_v, lock_lvl in checks:
        if old_v == new_v:
            struct_preserved.append(field_name)
        else:
            struct_changed.append(field_name)
            if lock_lvl == "HARD_LOCK" and field_name not in prompt_version.updatedFields:
                struct_issues.append(f"HARD_LOCK field '{field_name}' mutated unexpectedly ({old_v} -> {new_v}).")

    gate_c = {
        "status": "PASS" if not struct_issues else "FAIL",
        "preservedInPlan": list(dict.fromkeys([*prompt_version.preservedFields, *struct_preserved])),
        "changedInPlan": list(dict.fromkeys([*prompt_version.updatedFields, *struct_changed])),
        "exactInstrumentPreservationGuaranteed": edit_method in ("direct_audio_edit", "studio_sound_design", "native_continuation"),
        "issues": struct_issues,
    }

    # Gate D: Actual Audio Continuity
    gate_d = analyze_audio_continuity(
        parent_wav,
        candidate_wav,
        edit_method=edit_method,
        requested_changes=prompt_version.updatedFields,
        protected_prefix_sec=protected_prefix_sec,
        run_panns=run_panns,
    )

    # Gate E: Protected Asset Integrity (SHA-256 + PCM)
    e_issues: list[str] = []
    parent_hash_ok = None
    if parent_wav and parent_wav.is_file() and expected_parent_audio_sha256:
        actual_sha = _sha256_file(parent_wav)
        parent_hash_ok = actual_sha == expected_parent_audio_sha256
        if not parent_hash_ok:
            e_issues.append("Original parent WAV SHA-256 hash changed — original audio protection violated!")
    if protected_layers_report and not protected_layers_report.get("allProtectedIntact", True):
        e_issues.append("Protected track fingerprint violation detected.")
    if edit_method == "native_continuation" and gate_d.get("protectedPrefixPcmExact") is False:
        e_issues.append("Continuation output altered original audio prefix.")

    gate_e = {
        "status": "PASS" if not e_issues else "FAIL",
        "originalAudioHashIntact": parent_hash_ok,
        "protectedPrefixPcmExact": gate_d.get("protectedPrefixPcmExact"),
        "protectedLayersIntact": (protected_layers_report or {}).get("allProtectedIntact", True),
        "issues": e_issues,
    }

    # Gate F: Subjective Musical Continuity — ALWAYS UNVERIFIED until user confirms!
    gate_f = {
        "status": "UNVERIFIED",
        "approvedByUser": False,
        "note": "자동 지표는 사용자 청취를 대체하지 않습니다. 직접 청취 후 승인 상태를 확정해 주세요.",
    }

    # Overall Style Drift Detection (Section 31)
    prompt_drift = bool(gate_b.get("promptDriftDetected"))
    audio_drift: DriftStatus = gate_d.get("observedAudioDriftStatus", "UNCERTAIN") if gate_d.get("measured") else "UNCERTAIN"
    overall_drift: DriftStatus = "FAIL" if prompt_drift else audio_drift

    # Technical overall status (distinct from subjective Gate F!)
    tech_statuses = [gate_a["status"], gate_b["status"], gate_c["status"], gate_e["status"]]
    if gate_d.get("measured"):
        tech_statuses.append(gate_d["status"])
    technical_overall = "FAIL" if "FAIL" in tech_statuses else ("PASS" if all(s == "PASS" for s in tech_statuses) else "UNCERTAIN")

    return {
        "schemaVersion": 1,
        "parentVersionId": parent_version_id,
        "newVersionId": new_version_id,
        "requestedChange": list(requested_change_summary),
        "preservedInPlan": gate_c["preservedInPlan"],
        "changedInPlan": gate_c["changedInPlan"],
        "method": edit_method,
        "exactInstrumentPreservation": (
            "Guaranteed (original WAV untouched)"
            if edit_method in ("direct_audio_edit", "studio_sound_design")
            else (
                "Original prefix preserved verbatim; new continuation section generated"
                if edit_method == "native_continuation"
                else "Not guaranteed (Native Audio reinterpretation changes waveforms)"
            )
        ),
        "styleDrift": {
            "promptDriftDetected": prompt_drift,
            "observedAudioDriftStatus": audio_drift,
            "overallDriftStatus": overall_drift,
            "reasons": list(gate_b.get("issues", [])) + list(gate_d.get("observedAudioDriftReasons", [])),
        },
        "gates": {
            "gateA_intentFidelity": gate_a,
            "gateB_promptContinuity": gate_b,
            "gateC_structuralContinuity": gate_c,
            "gateD_actualAudioContinuity": gate_d,
            "gateE_protectedAssetIntegrity": gate_e,
            "gateF_subjectiveContinuity": gate_f,
        },
        "technicalOverallStatus": technical_overall,
        "userListeningStatus": "UNVERIFIED",
    }

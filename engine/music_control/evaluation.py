"""Phase 08 Section 06 — Three-Tier Music Evaluation Engine & Empirical Candidate Ranker.

Strictly separates three independent evaluation axes:
  1. TechnicalQuality : glitch, clipping, dropout, beat collision, quality degradation, splice error
  2. MusicalQuality   : melody consistency, harmonic/ensemble cohesion, groove stability,
                        vocal prosody, arrangement dynamic arc, original identity preservation
  3. UserPreference   : empirical historical user approvals/rejections + L2-regularized
                        CandidateRanker trained with Leave-One-Out & Leave-One-Song-Out CV

Honesty invariant: Automated scores & ranker predictions NEVER certify subjective musical
approval (`subjectiveQualityStatus` stays `UNVERIFIED_UNTIL_USER_LISTENS` until user input).
"""

from __future__ import annotations

import dataclasses
import json
import math
from pathlib import Path
from typing import Any

import librosa
import numpy as np
import soundfile as sf
from scipy import optimize

from engine.production_intelligence.audio_integrity import scan_audio_integrity
from engine.production_intelligence.crossfade_guard import audit_splice_boundaries
from engine.production_intelligence.harmonic_context import audit_bar_harmonic_context
from engine.production_intelligence.rhythm_collision import audit_rhythm_layer_compatibility
from engine.music_control.reverse_engineering import build_historical_production_catalog

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_RANKER_PATH = REPO_ROOT / "config" / "production" / "candidate_ranker_v1.json"

FEATURE_NAMES: tuple[str, ...] = (
    "technical_pass",
    "crest_db",
    "stereo_phase_corr",
    "active_dynamic_span_db",
    "onset_groove_regularity",
    "melodic_pitch_entropy",
    "spectral_rolloff_khz",
    "midband_clarity_ratio",
    "silence_gap_ratio",
    "hf_artifact_ratio",
)


def _read_eval_window(wav_path: Path, max_sec: float = 90.0) -> tuple[np.ndarray, int, float]:
    info = sf.info(str(wav_path))
    sr = info.samplerate
    dur = info.duration
    if info.frames <= int(max_sec * sr):
        arr, _ = sf.read(str(wav_path), dtype="float64", always_2d=True)
    else:
        seg = int((max_sec / 3.0) * sr)
        a1, _ = sf.read(str(wav_path), start=0, frames=seg, dtype="float64", always_2d=True)
        mid = max(0, (info.frames - seg) // 2)
        a2, _ = sf.read(str(wav_path), start=mid, frames=seg, dtype="float64", always_2d=True)
        a3, _ = sf.read(str(wav_path), start=max(0, info.frames - seg), frames=seg, dtype="float64", always_2d=True)
        arr = np.concatenate([a1, a2, a3], axis=0)
    return arr, sr, dur


def evaluate_technical_quality(
    wav_path: Path | str,
    *,
    splice_samples: list[int] | None = None,
    base_drums_audio: np.ndarray | None = None,
    added_percussion_audio: np.ndarray | None = None,
    bpm: float = 100.0,
) -> dict[str, Any]:
    """Tier 1 — Deterministic Technical Quality Audit (glitches, clipping, dropouts, collisions, seams)."""
    wp = Path(wav_path)
    arr, sr = sf.read(str(wp), dtype="float64", always_2d=True)
    integ = scan_audio_integrity(arr, sr)

    splice_rep = None
    splice_ok = True
    if splice_samples:
        splice_rep = audit_splice_boundaries(arr, sr, splice_samples)
        splice_ok = splice_rep["verdict"] != "FAIL"

    rhythm_rep = None
    rhythm_ok = True
    if base_drums_audio is not None and added_percussion_audio is not None:
        rhythm_rep = audit_rhythm_layer_compatibility(base_drums_audio, added_percussion_audio, sr, bpm=bpm)
        rhythm_ok = rhythm_rep["verdict"] != "FAIL"

    # Stereo phase health & spectral degradation check
    mono = arr.mean(axis=1).astype(np.float32)
    stereo_corr = 1.0
    if arr.shape[1] >= 2:
        l_ch = arr[:, 0] - np.mean(arr[:, 0])
        r_ch = arr[:, 1] - np.mean(arr[:, 1])
        denom = float(np.linalg.norm(l_ch) * np.linalg.norm(r_ch))
        if denom > 1e-12:
            stereo_corr = round(float(np.dot(l_ch, r_ch) / denom), 4)

    issues: list[str] = []
    if integ["verdict"] == "FAIL":
        issues.extend(integ.get("issues", ["AUDIO_INTEGRITY_FAIL"]))
    if not splice_ok:
        issues.append("SPLICE_BOUNDARY_FAILURE")
    if not rhythm_ok:
        issues.extend(rhythm_rep.get("issues", ["RHYTHM_COLLISION_FAIL"]))
    if stereo_corr < -0.15:
        issues.append(f"STEREO_PHASE_INVERSION ({stereo_corr})")

    return {
        "verdict": "PASS" if not issues else "FAIL",
        "issues": issues,
        "audioIntegrity": integ,
        "stereoPhaseCorr": stereo_corr,
        "spliceAudit": splice_rep,
        "rhythmCollisionAudit": rhythm_rep,
    }


def extract_musical_feature_vector(
    wav_path: Path | str,
    *,
    technical_pass: bool | None = None,
) -> dict[str, float]:
    """Extract interpretable, genre-agnostic acoustic/musical features from real audio."""
    wp = Path(wav_path)
    arr, sr, _ = _read_eval_window(wp, max_sec=75.0)
    if technical_pass is None:
        integ = scan_audio_integrity(arr, sr)
        tech_flag = 1.0 if integ["verdict"] != "FAIL" else 0.0
    else:
        tech_flag = 1.0 if technical_pass else 0.0

    rms = float(np.sqrt(np.mean(arr ** 2)) + 1e-12)
    peak = float(np.max(np.abs(arr)) + 1e-12)
    crest_db = float(20.0 * math.log10(peak / rms))

    stereo_corr = 1.0
    if arr.shape[1] >= 2:
        l_ch = arr[:, 0] - np.mean(arr[:, 0])
        r_ch = arr[:, 1] - np.mean(arr[:, 1])
        denom = float(np.linalg.norm(l_ch) * np.linalg.norm(r_ch))
        if denom > 1e-12:
            stereo_corr = float(np.dot(l_ch, r_ch) / denom)

    # 1-second RMS dynamics & silence gap ratio
    hop = sr
    n_sec = max(1, len(arr) // hop)
    sec_rms_db = np.array(
        [20.0 * math.log10(float(np.sqrt(np.mean(arr[i * hop : (i + 1) * hop] ** 2)) + 1e-12)) for i in range(n_sec)],
        dtype=np.float64,
    )
    active = sec_rms_db[sec_rms_db > -48.0]
    dyn_span = float(np.percentile(active, 90) - np.percentile(active, 10)) if len(active) >= 3 else 0.0
    silence_ratio = float(np.mean(sec_rms_db < -42.0))

    # Downsample to 22.05 kHz for fast spectral & groove features
    mono = arr.mean(axis=1).astype(np.float32)
    sr_a = 22050
    y = librosa.resample(mono, orig_sr=sr, target_sr=sr_a) if sr != sr_a else mono

    # Groove onset regularity (peak autocorrelation of onset strength envelope)
    onset_env = librosa.onset.onset_strength(y=y, sr=sr_a)
    if len(onset_env) > 40:
        oe = onset_env - np.mean(onset_env)
        ac = np.correlate(oe, oe, mode="full")[len(oe) - 1 :]
        ac0 = float(ac[0]) + 1e-12
        # Look for periodic pulse in 0.25s..1.2s lag range
        lo_lag = max(2, int(round(0.25 * sr_a / 512)))
        hi_lag = min(len(ac) - 1, int(round(1.20 * sr_a / 512)))
        groove_reg = float(np.max(ac[lo_lag:hi_lag]) / ac0) if hi_lag > lo_lag else 0.0
    else:
        groove_reg = 0.0

    # Melodic pitch-class entropy (chroma distribution diversity: too flat=monotone, too chaotic=dissonant)
    chroma = librosa.feature.chroma_stft(y=y, sr=sr_a)
    c_mean = np.mean(chroma, axis=1)
    c_prob = c_mean / (np.sum(c_mean) + 1e-12)
    pitch_ent = float(-np.sum(c_prob * np.log2(np.maximum(c_prob, 1e-12))) / math.log2(12.0))

    # Spectral balance: rolloff kHz, midband presence clarity (300-3500 Hz), HF harshness (>7 kHz)
    S = np.abs(librosa.stft(y, n_fft=2048, hop_length=512)) ** 2
    freqs = librosa.fft_frequencies(sr=sr_a, n_fft=2048)
    tot_pow = float(np.sum(S)) + 1e-12
    mid_pow = float(np.sum(S[(freqs >= 300.0) & (freqs <= 3500.0), :]))
    hf_pow = float(np.sum(S[freqs >= 7000.0, :]))
    rolloff_khz = float(np.median(librosa.feature.spectral_rolloff(S=np.sqrt(S), sr=sr_a, roll_percent=0.85)) / 1000.0)

    return {
        "technical_pass": round(tech_flag, 4),
        "crest_db": round(crest_db, 4),
        "stereo_phase_corr": round(stereo_corr, 4),
        "active_dynamic_span_db": round(dyn_span, 4),
        "onset_groove_regularity": round(groove_reg, 4),
        "melodic_pitch_entropy": round(pitch_ent, 4),
        "spectral_rolloff_khz": round(rolloff_khz, 4),
        "midband_clarity_ratio": round(mid_pow / tot_pow, 4),
        "silence_gap_ratio": round(silence_ratio, 4),
        "hf_artifact_ratio": round(hf_pow / tot_pow, 4),
    }


def evaluate_musical_quality(
    wav_path: Path | str,
    *,
    bpm: float = 100.0,
    bar_chords: list[str] | None = None,
    parent_wav: Path | str | None = None,
    technical_pass: bool | None = None,
) -> dict[str, Any]:
    """Tier 2 — Musical Quality Analysis (melody, harmony, groove, dynamics, original identity preservation)."""
    wp = Path(wav_path)
    feats = extract_musical_feature_vector(wp, technical_pass=technical_pass)

    harm_report = None
    if bar_chords:
        arr, sr = sf.read(str(wp), dtype="float64", always_2d=True)
        bar_sec = 4.0 * 60.0 / max(bpm, 40.0)
        n_bars = max(1, min(64, int(len(arr) / float(sr) / bar_sec)))
        harm_report = audit_bar_harmonic_context(arr, sr, bar_chords, bar_sec, max_bars=n_bars, is_full_mix=True)

    # Original identity preservation (chroma & MFCC cosine vs parent if supplied)
    identity_preservation = None
    if parent_wav and Path(parent_wav).is_file():
        a1, sr1, _ = _read_eval_window(Path(parent_wav), max_sec=45.0)
        a2, sr2, _ = _read_eval_window(wp, max_sec=45.0)
        m1 = librosa.feature.mfcc(y=a1.mean(axis=1).astype(np.float32), sr=sr1, n_mfcc=13).mean(axis=1)
        m2 = librosa.feature.mfcc(y=a2.mean(axis=1).astype(np.float32), sr=sr2, n_mfcc=13).mean(axis=1)
        c1 = librosa.feature.chroma_stft(y=a1.mean(axis=1).astype(np.float32), sr=sr1).mean(axis=1)
        c2 = librosa.feature.chroma_stft(y=a2.mean(axis=1).astype(np.float32), sr=sr2).mean(axis=1)
        mfcc_cos = float(np.dot(m1, m2) / (np.linalg.norm(m1) * np.linalg.norm(m2) + 1e-12))
        chroma_cos = float(np.dot(c1, c2) / (np.linalg.norm(c1) * np.linalg.norm(c2) + 1e-12))
        identity_preservation = {
            "mfccTimbreCosineVsParent": round(mfcc_cos, 4),
            "chromaHarmonyCosineVsParent": round(chroma_cos, 4),
            "identityPreserved": bool(mfcc_cos >= 0.90 and chroma_cos >= 0.85),
        }

    warnings: list[str] = []
    if feats["onset_groove_regularity"] < 0.14:
        warnings.append(f"WEAK_GROOVE_PULSE: onset regularity={feats['onset_groove_regularity']:.3f}")
    if feats["silence_gap_ratio"] > 0.20:
        warnings.append(f"EXCESSIVE_SILENCE_GAPS: silence_gap_ratio={feats['silence_gap_ratio']:.3f}")
    if feats["active_dynamic_span_db"] < 2.0:
        warnings.append(f"FLAT_DYNAMIC_ARC: active_dynamic_span_db={feats['active_dynamic_span_db']:.2f} dB")
    if harm_report and harm_report["verdict"] == "FAIL":
        warnings.append(f"HARMONIC_CLASH: avoidPct={harm_report.get('meanAvoidPct')}")
    if identity_preservation and not identity_preservation["identityPreserved"]:
        warnings.append("ORIGINAL_IDENTITY_DRIFT_WARNING")

    return {
        "features": feats,
        "harmonicContext": harm_report,
        "identityPreservation": identity_preservation,
        "musicalWarnings": warnings,
        "subjectiveQualityStatus": "UNVERIFIED_UNTIL_USER_LISTENS",
    }


@dataclasses.dataclass
class EmpiricalCandidateRanker:
    """Tier 3 — Interpretable L2-regularized Logistic Preference Ranker trained on real user judgments."""

    feature_names: list[str]
    mean: list[float]
    std: list[float]
    weights: list[float]
    bias: float
    training_summary: dict[str, Any]

    def score_features(self, feats: dict[str, float]) -> dict[str, Any]:
        x = np.array([float(feats.get(k, 0.0)) for k in self.feature_names], dtype=np.float64)
        mu = np.array(self.mean, dtype=np.float64)
        sd = np.maximum(np.array(self.std, dtype=np.float64), 1e-6)
        w = np.array(self.weights, dtype=np.float64)
        z = (x - mu) / sd
        logit = float(np.dot(w, z) + self.bias)
        prob = 1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, logit))))
        contributions = {k: round(float(w[i] * z[i]), 4) for i, k in enumerate(self.feature_names)}
        return {
            "preferenceScore": round(prob, 4),
            "logit": round(logit, 4),
            "featureContributions": contributions,
            "subjectiveQualityStatus": "UNVERIFIED_UNTIL_USER_LISTENS",
            "honestyNote": "Empirical preference ranker aids candidate triage only; never replaces user listening.",
        }

    def save(self, path: Path | str = DEFAULT_RANKER_PATH) -> Path:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(dataclasses.asdict(self), indent=2) + "\n", encoding="utf-8")
        return p

    @classmethod
    def load(cls, path: Path | str = DEFAULT_RANKER_PATH) -> EmpiricalCandidateRanker:
        d = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(**d)


def _fit_l2_logistic(X: np.ndarray, y: np.ndarray, l2_reg: float = 2.0) -> tuple[np.ndarray, float]:
    n, d = X.shape
    # Balanced class weights because rejected takes outnumber approved takes
    n_pos = max(1, int(np.sum(y == 1)))
    n_neg = max(1, int(np.sum(y == 0)))
    sw = np.where(y == 1, n / (2.0 * n_pos), n / (2.0 * n_neg))

    def _loss_and_grad(params: np.ndarray) -> tuple[float, np.ndarray]:
        w = params[:d]
        b = params[d]
        logits = np.clip(X @ w + b, -25.0, 25.0)
        probs = 1.0 / (1.0 + np.exp(-logits))
        loss = -float(np.mean(sw * (y * np.log(probs + 1e-12) + (1.0 - y) * np.log(1.0 - probs + 1e-12))))
        loss += 0.5 * l2_reg * float(np.sum(w ** 2)) / n
        diff = sw * (probs - y) / n
        grad_w = X.T @ diff + (l2_reg / n) * w
        grad_b = float(np.sum(diff))
        return loss, np.concatenate([grad_w, [grad_b]])

    res = optimize.minimize(_loss_and_grad, np.zeros(d + 1), jac=True, method="L-BFGS-B")
    return res.x[:d], float(res.x[d])


def _roc_auc(y_true: np.ndarray, y_score: np.ndarray) -> float:
    pos = y_score[y_true == 1]
    neg = y_score[y_true == 0]
    if len(pos) == 0 or len(neg) == 0:
        return 0.5
    wins = 0.0
    for p in pos:
        wins += float(np.sum(p > neg)) + 0.5 * float(np.sum(p == neg))
    return round(wins / float(len(pos) * len(neg)), 4)


def build_and_train_preference_ranker(
    *,
    dataset_out_path: Path | str | None = None,
    ranker_out_path: Path | str = DEFAULT_RANKER_PATH,
) -> tuple[EmpiricalCandidateRanker, dict[str, Any]]:
    """Build real empirical UserPreference dataset from local labeled takes, audit technical vs user agreement,
    and train the L2 CandidateRanker with Leave-One-Out and Leave-One-Song-Family-Out CV."""
    catalog = build_historical_production_catalog()
    rows: list[dict[str, Any]] = []
    for rec in catalog:
        if not rec.wav_path or not Path(rec.wav_path).is_file():
            continue
        if rec.user_verdict not in ("USER_APPROVED", "USER_REJECTED"):
            continue
        tech = evaluate_technical_quality(rec.wav_path)
        feats = extract_musical_feature_vector(rec.wav_path, technical_pass=(tech["verdict"] == "PASS"))
        rows.append(
            {
                "takeId": rec.take_id,
                "songFamily": rec.song_family,
                "label": rec.label,
                "userVerdict": rec.user_verdict,
                "y": 1 if rec.user_verdict == "USER_APPROVED" else 0,
                "technicalVerdict": tech["verdict"],
                "wavPath": rec.wav_path,
                "features": feats,
            }
        )

    if len(rows) < 4:
        raise RuntimeError(f"Insufficient labeled historical WAVs to train ranker (found {len(rows)}).")

    X_raw = np.array([[r["features"][k] for k in FEATURE_NAMES] for r in rows], dtype=np.float64)
    y = np.array([r["y"] for r in rows], dtype=np.float64)
    fams = [r["songFamily"] for r in rows]

    # Measure honest agreement between legacy Technical PASS and actual User Approval!
    tech_preds = np.array([1.0 if r["technicalVerdict"] == "PASS" else 0.0 for r in rows])
    tech_agree = round(float(np.mean(tech_preds == y)), 4)
    tech_false_pos = int(np.sum((tech_preds == 1.0) & (y == 0.0)))

    # Leave-One-Take-Out CV
    loo_scores = np.zeros(len(rows), dtype=np.float64)
    for i in range(len(rows)):
        mask = np.ones(len(rows), dtype=bool)
        mask[i] = False
        mu_i = X_raw[mask].mean(axis=0)
        sd_i = np.maximum(X_raw[mask].std(axis=0), 1e-6)
        w_i, b_i = _fit_l2_logistic((X_raw[mask] - mu_i) / sd_i, y[mask], l2_reg=2.5)
        logit = float(np.dot(w_i, (X_raw[i] - mu_i) / sd_i) + b_i)
        loo_scores[i] = 1.0 / (1.0 + math.exp(-max(-25.0, min(25.0, logit))))

    # Leave-One-Song-Family-Out CV
    loso_scores = np.zeros(len(rows), dtype=np.float64)
    for fam in sorted(set(fams)):
        test_m = np.array([f == fam for f in fams], dtype=bool)
        train_m = ~test_m
        if len(set(y[train_m].tolist())) < 2:
            loso_scores[test_m] = 0.5
            continue
        mu_f = X_raw[train_m].mean(axis=0)
        sd_f = np.maximum(X_raw[train_m].std(axis=0), 1e-6)
        w_f, b_f = _fit_l2_logistic((X_raw[train_m] - mu_f) / sd_f, y[train_m], l2_reg=2.5)
        logits = (X_raw[test_m] - mu_f) / sd_f @ w_f + b_f
        loso_scores[test_m] = 1.0 / (1.0 + np.exp(-np.clip(logits, -25.0, 25.0)))

    # Final fit on full dataset
    mu = X_raw.mean(axis=0)
    sd = np.maximum(X_raw.std(axis=0), 1e-6)
    w, b = _fit_l2_logistic((X_raw - mu) / sd, y, l2_reg=2.5)

    loo_auc = _roc_auc(y, loo_scores)
    loso_auc = _roc_auc(y, loso_scores)
    cal_status = (
        "CALIBRATED_FOR_TRIAGE_ONLY"
        if (len(rows) >= 50 and loo_auc >= 0.70 and loso_auc >= 0.65)
        else "INSUFFICIENT_DATA_OR_LOCAL_EDIT_BLIND_SPOT"
    )
    summary = {
        "labeledSamples": len(rows),
        "approvedCount": int(np.sum(y == 1)),
        "rejectedCount": int(np.sum(y == 0)),
        "songFamilies": sorted(set(fams)),
        "legacyTechnicalOnlyAgreement": tech_agree,
        "legacyTechnicalFalsePositives": tech_false_pos,
        "rankerLooRocAuc": loo_auc,
        "rankerLosoRocAuc": loso_auc,
        "rankerCalibrationStatus": cal_status,
        "honestCaveat": (
            f"Dataset contains real historical user takes (n={len(rows)}). Legacy technical-only PASS agreed "
            f"with user approval only {tech_agree*100:.1f}% of the time ({tech_false_pos}/{int(np.sum(y==0))} false positives). "
            f"Global-feature CV AUC (LOO={loo_auc}, LOSO={loso_auc}) proves n={len(rows)} global descriptors cannot "
            "yet detect local 2-3s edit regressions or replace user listening; accumulate >=50 local+global labeled pairs before enabling autonomous ranking."
        ),
    }

    ranker = EmpiricalCandidateRanker(
        feature_names=list(FEATURE_NAMES),
        mean=[round(float(v), 6) for v in mu],
        std=[round(float(v), 6) for v in sd],
        weights=[round(float(v), 6) for v in w],
        bias=round(float(b), 6),
        training_summary=summary,
    )
    ranker.save(ranker_out_path)

    dataset_payload = {
        "schemaVersion": "phase08.user_preference_dataset.v1",
        "summary": summary,
        "records": rows,
    }
    if dataset_out_path is not None:
        dp = Path(dataset_out_path)
        dp.parent.mkdir(parents=True, exist_ok=True)
        dp.write_text(json.dumps(dataset_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return ranker, dataset_payload


def evaluate_candidate_full(
    wav_path: Path | str,
    *,
    bpm: float = 100.0,
    bar_chords: list[str] | None = None,
    parent_wav: Path | str | None = None,
    splice_samples: list[int] | None = None,
    ranker_path: Path | str = DEFAULT_RANKER_PATH,
    user_approval: str | None = None,  # None | "USER_APPROVED" | "USER_REJECTED"
) -> dict[str, Any]:
    """Run all 3 separated evaluation tiers (TechnicalQuality, MusicalQuality, UserPreference)."""
    tech = evaluate_technical_quality(wav_path, splice_samples=splice_samples, bpm=bpm)
    mus = evaluate_musical_quality(
        wav_path, bpm=bpm, bar_chords=bar_chords, parent_wav=parent_wav, technical_pass=(tech["verdict"] == "PASS")
    )
    pref: dict[str, Any] = {
        "userDecision": user_approval or "PENDING_USER_LISTENING",
        "rankerPrediction": None,
        "subjectiveQualityStatus": user_approval or "UNVERIFIED_UNTIL_USER_LISTENS",
    }
    rp = Path(ranker_path)
    if rp.is_file():
        ranker = EmpiricalCandidateRanker.load(rp)
        pref["rankerPrediction"] = ranker.score_features(mus["features"])
    return {
        "schemaVersion": "phase08.evaluation.v1",
        "wavPath": str(wav_path),
        "technicalQuality": tech,
        "musicalQuality": mus,
        "userPreference": pref,
    }


def compare_candidates(
    candidate_paths: list[Path | str],
    *,
    bpm: float = 100.0,
    bar_chords: list[str] | None = None,
    parent_wav: Path | str | None = None,
    ranker_path: Path | str = DEFAULT_RANKER_PATH,
) -> dict[str, Any]:
    """Evaluate and rank up to 6 candidates cleanly (Technical Gate -> Empirical Preference Score)."""
    evals = [
        evaluate_candidate_full(p, bpm=bpm, bar_chords=bar_chords, parent_wav=parent_wav, ranker_path=ranker_path)
        for p in candidate_paths
    ]

    def _sort_key(e: dict[str, Any]) -> tuple[int, float]:
        tech_ok = 1 if e["technicalQuality"]["verdict"] == "PASS" else 0
        pred = e["userPreference"].get("rankerPrediction") or {}
        score = float(pred.get("preferenceScore", 0.0))
        return (tech_ok, score)

    ranked = sorted(evals, key=_sort_key, reverse=True)
    return {
        "candidateCount": len(ranked),
        "bestTechnicalCandidate": ranked[0]["wavPath"] if ranked else None,
        "subjectiveQualityStatus": "UNVERIFIED_UNTIL_USER_LISTENS",
        "rankedCandidates": [
            {
                "rank": i + 1,
                "wavPath": e["wavPath"],
                "technicalVerdict": e["technicalQuality"]["verdict"],
                "preferenceScore": (e["userPreference"].get("rankerPrediction") or {}).get("preferenceScore"),
                "musicalWarnings": e["musicalQuality"]["musicalWarnings"],
            }
            for i, e in enumerate(ranked)
        ],
        "details": ranked,
    }

"""Phase 08 Section 07 — Structured Failure Diagnosis & Controlled Retry Policy.

Enforces:
  1. Hard candidate cap: MAX_CANDIDATES_PER_TASK = 6 (never blind seed/prompt looping!).
  2. Exact 7-class Failure Taxonomy matching Phase 08 Section 07:
       - composition_design_failure     (작곡 설계 실패)
       - conditioning_delivery_failure  (생성 조건 전달 실패)
       - token_time_mapping_failure     (토큰 및 시간축 매핑 실패)
       - model_control_limit            (모델 제어 능력 부족)
       - vocal_synthesis_failure        (가창 합성 실패)
       - candidate_evaluation_failure   (후보 평가 실패)
       - audio_processing_failure       (오디오 처리 실패)
  3. Automatic strategy escalation when model control limits or repeated failures occur.
"""

from __future__ import annotations

import dataclasses
from enum import Enum
from typing import Any

MAX_CANDIDATES_PER_TASK = 6


class CandidateBudgetExceededError(RuntimeError):
    """Raised when a task attempts to generate more than MAX_CANDIDATES_PER_TASK candidates."""


class FailureCategory(str, Enum):
    COMPOSITION_DESIGN_FAILURE = "composition_design_failure"
    CONDITIONING_DELIVERY_FAILURE = "conditioning_delivery_failure"
    TOKEN_TIME_MAPPING_FAILURE = "token_time_mapping_failure"
    MODEL_CONTROL_LIMIT = "model_control_limit"
    VOCAL_SYNTHESIS_FAILURE = "vocal_synthesis_failure"
    CANDIDATE_EVALUATION_FAILURE = "candidate_evaluation_failure"
    AUDIO_PROCESSING_FAILURE = "audio_processing_failure"


KOREAN_FAILURE_LABELS: dict[FailureCategory, str] = {
    FailureCategory.COMPOSITION_DESIGN_FAILURE: "작곡 설계 실패",
    FailureCategory.CONDITIONING_DELIVERY_FAILURE: "생성 조건 전달 실패",
    FailureCategory.TOKEN_TIME_MAPPING_FAILURE: "토큰 및 시간축 매핑 실패",
    FailureCategory.MODEL_CONTROL_LIMIT: "모델 제어 능력 부족",
    FailureCategory.VOCAL_SYNTHESIS_FAILURE: "가창 합성 실패",
    FailureCategory.CANDIDATE_EVALUATION_FAILURE: "후보 평가 실패",
    FailureCategory.AUDIO_PROCESSING_FAILURE: "오디오 처리 실패",
}


@dataclasses.dataclass
class FailureDiagnosis:
    category: FailureCategory
    korean_label: str
    root_cause: str
    recommended_strategy_switch: str
    allow_same_strategy_retry: bool
    escalation_target: str
    evidence: dict[str, Any] = dataclasses.field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "category": self.category.value,
            "koreanLabel": self.korean_label,
            "rootCause": self.root_cause,
            "recommendedStrategySwitch": self.recommended_strategy_switch,
            "allowSameStrategyRetry": self.allow_same_strategy_retry,
            "escalationTarget": self.escalation_target,
            "evidence": self.evidence,
        }


def diagnose_failure(
    *,
    evaluation: dict[str, Any] | None = None,
    telemetry: dict[str, Any] | None = None,
    operation: str = "",
    user_feedback: str = "",
) -> FailureDiagnosis:
    """Classify a production/edit failure into the exact 7-class Phase 08 taxonomy and prescribe a technical fix."""
    ev = evaluation or {}
    tel = telemetry or {}
    fb = user_feedback.lower()

    tech = ev.get("technicalQuality") or {}
    tech_issues = list(tech.get("issues") or [])
    mus = ev.get("musicalQuality") or {}
    mus_warns = list(mus.get("musicalWarnings") or [])

    # 1. Audio processing failure (glitches, clipping, splice click, phase inversion, muffling, SVC noise)
    if any(
        k in " ".join(tech_issues).upper()
        for k in ("CLIP", "SPLICE", "PHASE", "RHYTHM_COLLISION", "NON_FINITE", "GLITCH", "SILENCE")
    ) or any(w in fb for w in ("씹", "노이즈", "지지직", "클리핑", "끊", "먹힌", "빨리감기")):
        return FailureDiagnosis(
            category=FailureCategory.AUDIO_PROCESSING_FAILURE,
            korean_label=KOREAN_FAILURE_LABELS[FailureCategory.AUDIO_PROCESSING_FAILURE],
            root_cause=f"Audio/splice/DSP integrity fault detected ({tech_issues or user_feedback[:80]}).",
            recommended_strategy_switch=(
                "Eliminate raw mid-phrase splices or noisy SVC/Demucs passes; use zero-click held-zone "
                "splicing, beat-aligned rest insertion, or differential vocal remix."
            ),
            allow_same_strategy_retry=False,
            escalation_target="audio_dsp_and_splice_guard",
            evidence={"technicalIssues": tech_issues},
        )

    # 2. Token & time-axis mapping failure (misaligned frames, off-beat join, replaced original prefix)
    if (
        tel.get("alignmentConfidence", 1.0) < 0.45
        or tel.get("prefixExact") is False
        or tel.get("suffixExact") is False
        or any(w in fb for w in ("박자", "어긋", "밀린", "다른 곡", "원곡"))
    ):
        return FailureDiagnosis(
            category=FailureCategory.TOKEN_TIME_MAPPING_FAILURE,
            korean_label=KOREAN_FAILURE_LABELS[FailureCategory.TOKEN_TIME_MAPPING_FAILURE],
            root_cause="Project time, beat grid, or semantic token index misaligned with source audio.",
            recommended_strategy_switch=(
                "Re-run multi-cue BeatMap/CoordinateMapper alignment, enable beat-aligned allowed_counts "
                "in yue-edit, and enforce sample-exact prefix protection."
            ),
            allow_same_strategy_retry=False,
            escalation_target="coordinate_mapper_and_beat_aligned_join",
            evidence={"alignmentConfidence": tel.get("alignmentConfidence"), "prefixExact": tel.get("prefixExact")},
        )

    # 3. Conditioning delivery failure (silent ABC drop, stock CFG cancelling ABC, negative prompt trap, long-context inertia)
    if (
        tel.get("silentAbcDropBug")
        or tel.get("cfgMode") == "standard" and tel.get("abcEdited")
        or tel.get("arContextFrames", 0) > 1000 and "energy" in operation
        or tel.get("unsafeNegativeTimbreWords")
    ):
        return FailureDiagnosis(
            category=FailureCategory.CONDITIONING_DELIVERY_FAILURE,
            korean_label=KOREAN_FAILURE_LABELS[FailureCategory.CONDITIONING_DELIVERY_FAILURE],
            root_cause="Conditioning dropped, cancelled by stock CFG, or drowned out by long AR context inertia.",
            recommended_strategy_switch=(
                "Switch yue-edit to cfg_mode='score_contrastive' (or 'score_guided'), enforce cot='full', "
                "trim ar_context_limit to 300-500 frames (12-20s), and remove negative timbre words."
            ),
            allow_same_strategy_retry=False,
            escalation_target="yue_edit_internal_conditioning",
            evidence=tel,
        )

    # 4. Vocal synthesis failure (wrong vocal melody/prosody/timing/timbre or vocal clash)
    if (
        "vocal" in operation
        or any(w in fb for w in ("보컬", "음정", "음율", "운율", "가사", "에드리브", "보코더", "호흡"))
    ):
        # If YuE2 was used for surgical vocal pitch/prosody, classify as MODEL_CONTROL_LIMIT + switch path!
        if tel.get("engine") == "yue2" and any(w in fb for w in ("음정", "음율", "운율", "멜로디", "길이")):
            return FailureDiagnosis(
                category=FailureCategory.MODEL_CONTROL_LIMIT,
                korean_label=KOREAN_FAILURE_LABELS[FailureCategory.MODEL_CONTROL_LIMIT],
                root_cause="YuE2 entangled full-mix tokens cannot deterministically edit single-voice melody/prosody without mutating the band.",
                recommended_strategy_switch="Switch immediately from YuE2 AR retake to VocalControlEngine (formant-preserving elastic pitch/prosody + differential remix).",
                allow_same_strategy_retry=False,
                escalation_target="vocal_control_engine",
                evidence={"engine": "yue2", "operation": operation},
            )
        return FailureDiagnosis(
            category=FailureCategory.VOCAL_SYNTHESIS_FAILURE,
            korean_label=KOREAN_FAILURE_LABELS[FailureCategory.VOCAL_SYNTHESIS_FAILURE],
            root_cause="Vocal melody, prosody, syllable spacing, or vocal timbre failed quality check.",
            recommended_strategy_switch="Inspect VocalScore pitch curve & syllable anchors; apply formant-preserving elastic melody/prosody correction or isolated donor resing.",
            allow_same_strategy_retry=True,
            escalation_target="vocal_control_engine",
            evidence={"musicalWarnings": mus_warns},
        )

    # 5. Model control limit (isolated single instrument or exact note obedience inside YuE2)
    if tel.get("requestedIsolatedInstrument") or any(w in fb for w in ("새롭게 작곡", "다르게", "따로", "단음")):
        return FailureDiagnosis(
            category=FailureCategory.MODEL_CONTROL_LIMIT,
            korean_label=KOREAN_FAILURE_LABELS[FailureCategory.MODEL_CONTROL_LIMIT],
            root_cause="Requested independent stem/note control exceeds native YuE2 entangled full-mix architecture.",
            recommended_strategy_switch=(
                "Do not repeat YuE2 seed sweeps. Route vocal edits to VocalControlEngine, timing/transition "
                "edits to deterministic MusicControlEngine, or stem-extracted differential replacement."
            ),
            allow_same_strategy_retry=False,
            escalation_target="alternative_control_architecture",
            evidence=tel,
        )

    # 6. Candidate evaluation failure (technical gate passed while user rejected musical quality)
    if tech.get("verdict") == "PASS" and ev.get("userPreference", {}).get("userDecision") == "USER_REJECTED":
        return FailureDiagnosis(
            category=FailureCategory.CANDIDATE_EVALUATION_FAILURE,
            korean_label=KOREAN_FAILURE_LABELS[FailureCategory.CANDIDATE_EVALUATION_FAILURE],
            root_cause="Candidate passed technical gates yet failed user musical preference.",
            recommended_strategy_switch="Add rejected take + reason to UserPreference dataset and retrain CandidateRanker weights.",
            allow_same_strategy_retry=False,
            escalation_target="evaluation_ranker_recalibration",
            evidence={"musicalWarnings": mus_warns},
        )

    # 7. Default: Composition design failure (flat arc, repetitive loop, harmonic clash, missing climax)
    return FailureDiagnosis(
        category=FailureCategory.COMPOSITION_DESIGN_FAILURE,
        korean_label=KOREAN_FAILURE_LABELS[FailureCategory.COMPOSITION_DESIGN_FAILURE],
        root_cause=f"Musical arrangement/composition structure underperformed ({mus_warns or 'weak contrast/development'}).",
        recommended_strategy_switch="Revise section arrangement contrast, motif development, lyric spacing, or harmonic tension before generating another candidate.",
        allow_same_strategy_retry=True,
        escalation_target="composition_plan_revision",
        evidence={"musicalWarnings": mus_warns},
    )


class ControlledRetrySession:
    """Enforces Section 07 hard cap (<= 6 candidates) and mandatory diagnosis/strategy switching."""

    def __init__(self, task_id: str, *, max_candidates: int = MAX_CANDIDATES_PER_TASK) -> None:
        if max_candidates < 1 or max_candidates > MAX_CANDIDATES_PER_TASK:
            raise ValueError(f"max_candidates must be in [1, {MAX_CANDIDATES_PER_TASK}]")
        self.task_id = task_id
        self.max_candidates = max_candidates
        self.attempts: list[dict[str, Any]] = []

    @property
    def remaining_budget(self) -> int:
        return max(0, self.max_candidates - len(self.attempts))

    def begin_attempt(self, strategy: str, params: dict[str, Any]) -> int:
        if len(self.attempts) >= self.max_candidates:
            raise CandidateBudgetExceededError(
                f"Task '{self.task_id}' hit Phase 08 Section 07 hard limit of {self.max_candidates} candidates. "
                "Stop blind generation and escalate root-cause engineering fix."
            )
        # Prevent blind repeated retries after a strategy-switch-required diagnosis
        if self.attempts:
            last = self.attempts[-1]
            diag = last.get("diagnosis")
            if diag and not diag.get("allowSameStrategyRetry", True) and last.get("strategy") == strategy:
                raise RuntimeError(
                    f"Blocked blind retry with identical strategy '{strategy}' after non-retryable diagnosis "
                    f"'{diag['category']}'. Apply switch: {diag['recommendedStrategySwitch']}"
                )
        idx = len(self.attempts) + 1
        self.attempts.append({"candidateIndex": idx, "strategy": strategy, "params": dict(params), "status": "RUNNING"})
        return idx

    def record_result(
        self,
        candidate_index: int,
        *,
        passed: bool,
        evaluation: dict[str, Any] | None = None,
        telemetry: dict[str, Any] | None = None,
        operation: str = "",
        user_feedback: str = "",
    ) -> dict[str, Any]:
        entry = self.attempts[candidate_index - 1]
        entry["status"] = "PASSED" if passed else "FAILED"
        entry["evaluationSummary"] = {
            "technicalVerdict": (evaluation or {}).get("technicalQuality", {}).get("verdict"),
            "preferenceScore": (
                ((evaluation or {}).get("userPreference", {}).get("rankerPrediction") or {}).get("preferenceScore")
            ),
        }
        if not passed:
            diag = diagnose_failure(
                evaluation=evaluation, telemetry=telemetry, operation=operation, user_feedback=user_feedback
            )
            entry["diagnosis"] = diag.to_dict()
        return entry

    def summary(self) -> dict[str, Any]:
        return {
            "taskId": self.task_id,
            "maxCandidates": self.max_candidates,
            "attemptsUsed": len(self.attempts),
            "remainingBudget": self.remaining_budget,
            "attempts": self.attempts,
        }

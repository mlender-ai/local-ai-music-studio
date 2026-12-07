"""Phase 08 — Revision Intelligence: Structured Intent, Change Budget, Parent-vs-Candidate Gate & Rollback.

Stops the destructive cycle where fixing one flaw breaks three approved strengths:
1. `RevisionRequest`: explicitly separates `liked_elements`, `requested_changes`,
   `must_preserve`, `target_section`, `change_method`, and `expected_side_effects`.
2. `enforce_change_budget()` (Phase 08.2): limits each revision to at most ONE
   musical variable category (default `max_variables=1`) so we can always isolate
   what improved or degraded the music!
3. `compare_parent_vs_candidate()` (Phase 08.3): Dual-Condition Gate requiring BOTH:
   - Condition 1: Requested improvement actually occurred (measured + listening verification),
   - Condition 2: Non-target approved strengths were preserved (protected regions untouched,
     no new audio/rhythm/harmonic regressions).
   If either condition fails -> REJECT & NEVER auto-apply!
4. `RevisionHistoryLedger` (Phase 08.4): Rollback Policy always reverting to the
   LAST USER-APPROVED parent version (never stacking edits on top of rejected versions!).
"""

from __future__ import annotations

import dataclasses
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf

from engine.continuity.quality_gate import analyze_audio_continuity
from engine.production_intelligence.audio_integrity import scan_audio_integrity
from engine.yue2_studio.assets import sha256_file

CHANGE_VARIABLE_CATEGORIES = (
    "solo_expression",
    "guitar_texture",
    "percussion_accent",
    "vocal_phrasing",
    "harmony_progression",
    "drum_fill",
    "arrangement_continuation",
    "mix_balance",
)


@dataclasses.dataclass
class RevisionRequest:
    request_id: str
    parent_version_id: str
    raw_user_feedback: str
    liked_elements: list[str]
    requested_changes: list[str]
    must_preserve: list[str]
    target_section: str
    target_variables: list[str]  # drawn from CHANGE_VARIABLE_CATEGORIES
    change_method: str
    expected_side_effects: list[str] = dataclasses.field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)


def enforce_change_budget(
    request: RevisionRequest,
    *,
    max_variables: int = 1,
) -> dict[str, Any]:
    """Phase 08.2 — Reject multi-variable shotgun revisions."""
    vars_clean = sorted(set(v.strip() for v in request.target_variables if v.strip()))
    issues: list[str] = []
    if len(vars_clean) == 0:
        issues.append("EMPTY_CHANGE_BUDGET: Revision request names zero target musical variables.")
    if len(vars_clean) > max_variables:
        issues.append(
            f"CHANGE_BUDGET_EXCEEDED: Request changes {len(vars_clean)} variables ({vars_clean}) "
            f"exceeding budget of {max_variables}. Split into sequential isolated revisions."
        )
    if not request.must_preserve:
        issues.append("MISSING_PRESERVATION_LIST: Must explicitly specify elements to preserve.")

    return {
        "verdict": "PASS" if not issues else "FAIL",
        "allowed": len(issues) == 0,
        "variableCount": len(vars_clean),
        "maxVariables": max_variables,
        "variables": vars_clean,
        "issues": issues,
    }


def compare_parent_vs_candidate(
    parent_wav: Path | str,
    candidate_wav: Path | str,
    *,
    request: RevisionRequest,
    requested_improvement_verified: bool | None = None,
    requested_improvement_notes: str = "",
    protected_prefix_sec: float | None = None,
    edit_method: str = "native_continuation",
    run_panns: bool = False,
) -> dict[str, Any]:
    """Phase 08.3 — Dual-Condition Parent vs Candidate Comparison Gate.

    Auto-apply is ONLY allowed when:
      1. `requested_improvement_verified is True` (requested change actually improved), AND
      2. Preserved strengths have zero regressions (integrity PASS, protected prefix exact if set,
         no unrequested style/harmonic collapse).
    """
    p_path = Path(parent_wav)
    c_path = Path(candidate_wav)

    budget = enforce_change_budget(request)
    c_integ = scan_audio_integrity(audio_path=c_path)
    cont = analyze_audio_continuity(
        p_path,
        c_path,
        edit_method=edit_method,
        requested_changes=request.target_variables,
        protected_prefix_sec=protected_prefix_sec,
        run_panns=run_panns,
    )

    preservation_issues: list[str] = []
    if not budget["allowed"]:
        preservation_issues.extend(budget["issues"])
    if c_integ["verdict"] != "PASS":
        preservation_issues.extend([f"CANDIDATE_INTEGRITY: {x}" for x in c_integ["issues"]])
    if protected_prefix_sec and cont.get("protectedPrefixPcmExact") is False:
        preservation_issues.append(
            f"PROTECTED_PREFIX_ALTERED: maxDiff={cont.get('protectedPrefixMaxDiff')} on protected region."
        )
    if cont.get("observedAudioDriftStatus") == "FAIL":
        preservation_issues.extend(cont.get("observedAudioDriftReasons") or ["Audio continuity drift FAIL."])

    # Check overall loudness regression (sudden > 4 dB loudness collapse vs parent)
    pa, psr = sf.read(str(p_path), dtype="float64", always_2d=True)
    ca, csr = sf.read(str(c_path), dtype="float64", always_2d=True)
    p_rms_db = 20.0 * float(np.log10(np.sqrt(np.mean(pa ** 2)) + 1e-12))
    c_rms_db = 20.0 * float(np.log10(np.sqrt(np.mean(ca ** 2)) + 1e-12))
    rms_delta_db = round(c_rms_db - p_rms_db, 2)
    if abs(rms_delta_db) > 4.5 and "mix_balance" not in request.target_variables:
        preservation_issues.append(f"UNREQUESTED_LEVEL_SHIFT: Candidate RMS shifted {rms_delta_db:+.2f} dB vs parent.")

    cond2_preserved = len(preservation_issues) == 0

    if not cond2_preserved:
        verdict = "REJECT"
        auto_apply = False
        action = "ROLLBACK_TO_LAST_APPROVED_PARENT"
    elif requested_improvement_verified is False:
        verdict = "REJECT"
        auto_apply = False
        action = "ROLLBACK_TO_LAST_APPROVED_PARENT"
    elif requested_improvement_verified is None:
        verdict = "UNVERIFIED_NEEDS_LISTENING"
        auto_apply = False
        action = "AWAIT_EAR_VERIFICATION"
    else:
        verdict = "ACCEPT"
        auto_apply = True
        action = "PROMOTE_CANDIDATE"

    return {
        "verdict": verdict,
        "autoApplyAllowed": auto_apply,
        "recommendedAction": action,
        "condition1ImprovementVerified": requested_improvement_verified,
        "condition1Notes": requested_improvement_notes,
        "condition2StrengthsPreserved": cond2_preserved,
        "preservationIssues": preservation_issues,
        "changeBudget": budget,
        "candidateIntegrity": c_integ,
        "audioContinuity": cont,
        "rmsDeltaVsParentDb": rms_delta_db,
    }


@dataclasses.dataclass
class VersionRecord:
    version_id: str
    parent_version_id: str | None
    wav_path: str
    wav_sha256: str
    status: str  # "USER_APPROVED" | "CANDIDATE_UNVERIFIED" | "REJECTED"
    notes: str = ""


class RevisionHistoryLedger:
    """Phase 08.4 — Enforces rollback strictly to the last USER_APPROVED version."""

    def __init__(self) -> None:
        self.records: list[VersionRecord] = []

    def register(
        self,
        version_id: str,
        wav_path: Path | str,
        *,
        parent_version_id: str | None = None,
        status: str = "CANDIDATE_UNVERIFIED",
        notes: str = "",
    ) -> VersionRecord:
        wp = Path(wav_path)
        sha = sha256_file(wp) if wp.is_file() else "missing"
        # Enforce Phase 08.4: never branch a new revision from a REJECTED version!
        if parent_version_id is not None:
            parent = self.get(parent_version_id)
            if parent is not None and parent.status == "REJECTED":
                raise ValueError(
                    f"Rollback policy violation: refusing to branch '{version_id}' from REJECTED "
                    f"version '{parent_version_id}'. Branch from last approved version '{self.last_approved().version_id}' instead."
                )
        rec = VersionRecord(
            version_id=version_id,
            parent_version_id=parent_version_id,
            wav_path=str(wp),
            wav_sha256=sha,
            status=status,
            notes=notes,
        )
        self.records.append(rec)
        return rec

    def get(self, version_id: str) -> VersionRecord | None:
        for r in self.records:
            if r.version_id == version_id:
                return r
        return None

    def mark_status(self, version_id: str, status: str, notes: str = "") -> VersionRecord:
        rec = self.get(version_id)
        if rec is None:
            raise KeyError(f"Unknown version_id: {version_id}")
        rec.status = status
        if notes:
            rec.notes = notes
        return rec

    def last_approved(self) -> VersionRecord:
        for r in reversed(self.records):
            if r.status == "USER_APPROVED":
                return r
        raise LookupError("No USER_APPROVED version exists in ledger.")

    def rollback_target(self) -> VersionRecord:
        """Return the exact version to roll back to after any rejection."""
        return self.last_approved()

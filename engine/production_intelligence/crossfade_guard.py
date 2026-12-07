"""Phase 02.2 — Context-Aware Crossfade Guard & Splice Boundary Auditor.

Fixes the `place_section()` defect where new audio downbeats were crossfaded
against empty silence (`0.0`), chopping off 14-21 dB of beat-1 kick/chord attacks.

Core rules:
1. NEVER crossfade a new clip against empty/silent timeline samples.
2. Require true overlapping audio tail/pre-roll context before applying a crossfade.
3. Protect kick/snare downbeat attacks by placing micro-crossfades slightly BEFORE
   the downbeat (using real pre-roll audio) rather than fading Beat 1 up from zero.
4. Detect downbeat attack dips, unexpected boundary silences, double-attack flams,
   and abrupt vocal syllable cuts on any rendered timeline.
"""

from __future__ import annotations

import dataclasses
import math
from typing import Any

import numpy as np

MIN_CONTEXT_RMS = 1e-3  # -60 dBFS: below this, the timeline is effectively empty silence!


@dataclasses.dataclass
class CrossfadeValidationResult:
    valid: bool
    reason_code: str
    existing_overlap_rms_db: float
    incoming_overlap_rms_db: float
    recommended_action: str
    message: str

    def to_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)


def _rms(x: np.ndarray) -> float:
    return float(np.sqrt(np.mean(np.asarray(x, dtype=np.float64) ** 2)) + 1e-12)


def _db(v: float) -> float:
    return round(20.0 * math.log10(max(v, 1e-12)), 2)


def validate_crossfade_context(
    existing_overlap: np.ndarray,
    incoming_overlap: np.ndarray,
    *,
    min_context_rms: float = MIN_CONTEXT_RMS,
) -> CrossfadeValidationResult:
    """Block crossfading incoming audio into empty/silent timeline samples."""
    ex_rms = _rms(existing_overlap)
    in_rms = _rms(incoming_overlap)
    if len(existing_overlap) == 0 or len(incoming_overlap) == 0:
        return CrossfadeValidationResult(
            valid=False,
            reason_code="ZERO_LENGTH_OVERLAP",
            existing_overlap_rms_db=_db(ex_rms),
            incoming_overlap_rms_db=_db(in_rms),
            recommended_action="PROVIDE_REAL_OVERLAP_CONTEXT",
            message="Overlap buffer is empty; cannot crossfade.",
        )

    if ex_rms < min_context_rms and in_rms >= min_context_rms * 2.0:
        return CrossfadeValidationResult(
            valid=False,
            reason_code="EMPTY_TIMELINE_CROSSFADE",
            existing_overlap_rms_db=_db(ex_rms),
            incoming_overlap_rms_db=_db(in_rms),
            recommended_action="PLACE_WITH_PREROLL_OR_TAIL_OVERLAP",
            message=(
                f"Blocked empty-timeline crossfade: existing timeline overlap is silent "
                f"({_db(ex_rms)} dBFS) while incoming audio is active ({_db(in_rms)} dBFS). "
                "Crossfading here cuts off downbeat kick/snare/chord attacks."
            ),
        )

    if in_rms < min_context_rms and ex_rms >= min_context_rms * 2.0:
        return CrossfadeValidationResult(
            valid=False,
            reason_code="EMPTY_INCOMING_CROSSFADE",
            existing_overlap_rms_db=_db(ex_rms),
            incoming_overlap_rms_db=_db(in_rms),
            recommended_action="PRESERVE_EXISTING_TAIL",
            message=(
                f"Blocked crossfade into silent incoming buffer ({_db(in_rms)} dBFS) "
                f"over active existing audio ({_db(ex_rms)} dBFS)."
            ),
        )

    return CrossfadeValidationResult(
        valid=True,
        reason_code="OK",
        existing_overlap_rms_db=_db(ex_rms),
        incoming_overlap_rms_db=_db(in_rms),
        recommended_action="APPLY_PRE_DOWNBEAT_CROSSFADE",
        message="Both existing tail and incoming pre-roll contain real overlapping audio context.",
    )


def place_section_with_overlap_guard(
    timeline: np.ndarray,
    section_audio: np.ndarray,
    downbeat_sample: int,
    *,
    preroll_samples: int = 0,
    xfade_samples: int = 720,  # 15 ms at 48 kHz placed BEFORE the downbeat!
    sr: int = 48000,
    protect_downbeat: bool = True,
) -> dict[str, Any]:
    """Place `section_audio` (which includes `preroll_samples` before its downbeat) onto `timeline`.

    - Places the raised-cosine crossfade strictly inside the PRE-ROLL window
      `[downbeat_sample - xfade_samples : downbeat_sample]` so Beat 1's kick/snare
      transient plays at 100% unmodified amplitude!
    - Refuses crossfading against empty silence: if prior timeline is empty, uses a
      micro 2 ms de-click edge ONLY before the downbeat or raises if forced over Beat 1.
    """
    n_tl = len(timeline)
    if section_audio.ndim == 1:
        seg = np.stack([section_audio, section_audio], axis=1).astype(np.float64)
    else:
        seg = np.asarray(section_audio, dtype=np.float64)

    if preroll_samples < 0 or preroll_samples >= len(seg):
        raise ValueError(f"Invalid preroll_samples={preroll_samples} for section length {len(seg)}.")

    # Region on timeline starting at the exact downbeat
    core = seg[preroll_samples:]
    core_len = min(len(core), n_tl - downbeat_sample)
    if core_len <= 0:
        raise ValueError("downbeat_sample falls past end of timeline.")

    # Attempt safe pre-downbeat crossfade using real pre-roll
    xf = min(int(xfade_samples), preroll_samples, downbeat_sample)
    if xf >= 32 and protect_downbeat:
        ex_ov = timeline[downbeat_sample - xf : downbeat_sample]
        in_ov = seg[preroll_samples - xf : preroll_samples]
        chk = validate_crossfade_context(ex_ov, in_ov)
        if chk.valid:
            idx = np.arange(xf, dtype=np.float64) + 0.5
            ramp = (0.5 - 0.5 * np.cos(math.pi * idx / float(xf)))[:, None]
            timeline[downbeat_sample - xf : downbeat_sample] = ex_ov * (1.0 - ramp) + in_ov * ramp
            timeline[downbeat_sample : downbeat_sample + core_len] = core[:core_len]
            return {
                "mode": "pre_downbeat_context_crossfade",
                "xfadeSamples": xf,
                "downbeatProtected": True,
                "validation": chk.to_dict(),
            }

    # If no overlapping pre-roll exists, check whether timeline already has audio at downbeat
    micro = min(int(0.002 * sr), core_len // 8)  # 2 ms de-click only
    ex_at_db = timeline[downbeat_sample : downbeat_sample + max(micro, 64)]
    in_at_db = core[: max(micro, 64)]
    chk_db = validate_crossfade_context(ex_at_db, in_at_db)

    if not chk_db.valid and chk_db.reason_code == "EMPTY_TIMELINE_CROSSFADE":
        # Existing timeline is empty at downbeat: do NOT fade Beat 1 from zero over 45-70ms!
        # Preserve Beat 1 attack intact (only 0.5ms zero-crossing de-click if needed).
        declick = min(24, core_len // 16)
        out_core = core[:core_len].copy()
        if declick > 2 and downbeat_sample > 0 and _rms(timeline[max(0, downbeat_sample - 64) : downbeat_sample]) > MIN_CONTEXT_RMS:
            out_core[:declick] *= np.linspace(0.0, 1.0, declick)[:, None]
        timeline[downbeat_sample : downbeat_sample + core_len] = out_core
        return {
            "mode": "direct_downbeat_attack_preserved",
            "xfadeSamples": 0,
            "downbeatProtected": True,
            "validation": chk_db.to_dict(),
        }

    # Both have audio at downbeat (e.g., previous section intentionally extended a real tail past downbeat!)
    xf_post = min(int(xfade_samples), core_len // 6)
    if xf_post >= 32:
        ex_ov = timeline[downbeat_sample : downbeat_sample + xf_post]
        in_ov = core[:xf_post]
        chk_post = validate_crossfade_context(ex_ov, in_ov)
        if not chk_post.valid:
            raise ValueError(f"Crossfade guard blocked unsafe splice at sample {downbeat_sample}: {chk_post.message}")
        idx = np.arange(xf_post, dtype=np.float64) + 0.5
        ramp = (0.5 - 0.5 * np.cos(math.pi * idx / float(xf_post)))[:, None]
        timeline[downbeat_sample : downbeat_sample + xf_post] = ex_ov * (1.0 - ramp) + in_ov * ramp
        timeline[downbeat_sample + xf_post : downbeat_sample + core_len] = core[xf_post:core_len]
        return {
            "mode": "overlapping_tail_crossfade",
            "xfadeSamples": xf_post,
            "downbeatProtected": True,
            "validation": chk_post.to_dict(),
        }

    timeline[downbeat_sample : downbeat_sample + core_len] = core[:core_len]
    return {
        "mode": "direct_copy",
        "xfadeSamples": 0,
        "downbeatProtected": True,
        "validation": chk_db.to_dict(),
    }


def audit_splice_boundaries(
    audio: np.ndarray,
    sr: int,
    splice_samples: list[int],
    *,
    reference_downbeat_samples: list[int] | None = None,
    vocal_audio: np.ndarray | None = None,
    attack_dip_threshold_db: float = -6.0,
) -> dict[str, Any]:
    """Audit rendered timeline splice boundaries for:
    - Downbeat attack dip caused by empty-timeline crossfading (catches v8's -14 to -21 dB dips!),
    - Boundary silence / dropout gaps,
    - Double-attack flam spikes right after Beat 1 (15-65 ms),
    - Vocal syllable discontinuity / mid-phoneme truncation at splice edge.
    """
    arr = np.asarray(audio, dtype=np.float64)
    if arr.ndim == 2:
        mono = arr.mean(axis=1)
    else:
        mono = arr

    voc_m = None
    if vocal_audio is not None:
        v = np.asarray(vocal_audio, dtype=np.float64)
        voc_m = v.mean(axis=1) if v.ndim == 2 else v

    # Baseline natural downbeat attack ratio if reference downbeats provided
    ref_ratios: list[float] = []
    for r0 in reference_downbeat_samples or []:
        if r0 >= int(0.06 * sr) and r0 + int(0.18 * sr) < len(mono):
            atk = _rms(mono[r0 : r0 + int(0.015 * sr)])
            post = _rms(mono[r0 + int(0.060 * sr) : r0 + int(0.180 * sr)])
            ref_ratios.append(20.0 * math.log10(atk / max(post, 1e-12)))
    baseline_ratio_db = float(np.median(ref_ratios)) if ref_ratios else -1.0

    results: list[dict[str, Any]] = []
    failing: list[dict[str, Any]] = []
    for s0 in splice_samples:
        if s0 < int(0.06 * sr) or s0 + int(0.20 * sr) >= len(mono):
            continue
        pre_rms = _rms(mono[s0 - int(0.050 * sr) : s0])
        atk_rms = _rms(mono[s0 : s0 + int(0.015 * sr)])
        mid_rms = _rms(mono[s0 + int(0.015 * sr) : s0 + int(0.060 * sr)])
        post_rms = _rms(mono[s0 + int(0.060 * sr) : s0 + int(0.180 * sr)])

        atk_vs_post_db = round(20.0 * math.log10(atk_rms / max(post_rms, 1e-12)), 2)
        dip_vs_baseline_db = round(atk_vs_post_db - baseline_ratio_db, 2)

        # Boundary micro-silence check (5 ms window immediately across splice)
        gap_rms = _rms(mono[s0 - int(0.002 * sr) : s0 + int(0.004 * sr)])
        silence_gap = (gap_rms < min(pre_rms, post_rms) * 0.12) and (post_rms > MIN_CONTEXT_RMS * 3.0)

        # Double-attack / flam check: two sharp envelope peaks within 18-65 ms
        env_win = int(0.005 * sr)
        local = np.abs(mono[s0 : s0 + int(0.090 * sr)])
        frames = np.array([_rms(local[i : i + env_win]) for i in range(0, len(local) - env_win, env_win // 2)])
        double_attack = False
        if len(frames) >= 12 and float(np.max(frames)) > MIN_CONTEXT_RMS * 5.0:
            norm_f = frames / (float(np.max(frames)) + 1e-12)
            # Peak 1 near downbeat (0..15ms) and a second strong peak after a valley in 20..65ms
            p1 = float(np.max(norm_f[:6]))
            valley = float(np.min(norm_f[4:12]))
            p2 = float(np.max(norm_f[8:min(len(norm_f), 26)]))
            if p1 > 0.72 and valley < 0.35 and p2 > 0.78:
                double_attack = True

        # Vocal syllable cut check: abrupt drop > 18 dB within 3 ms right at splice on vocal stem
        vocal_cut = False
        if voc_m is not None and s0 + int(0.01 * sr) < len(voc_m):
            v_pre = _rms(voc_m[s0 - int(0.010 * sr) : s0 - int(0.001 * sr)])
            v_edge = _rms(voc_m[s0 : s0 + int(0.004 * sr)])
            if v_pre > 0.015 and (v_edge / max(v_pre, 1e-12)) < 0.12:
                vocal_cut = True

        issues: list[str] = []
        if atk_vs_post_db < attack_dip_threshold_db and dip_vs_baseline_db < -5.0:
            issues.append(
                f"Downbeat attack dip ({atk_vs_post_db:+.2f} dB vs baseline {baseline_ratio_db:+.2f} dB) — "
                "indicates empty-timeline crossfade chopping beat-1 attack."
            )
        if silence_gap:
            issues.append("Unexpected micro-silence dropout across splice boundary.")
        if double_attack:
            issues.append("Possible double-attack/flam detected 20-65 ms after splice downbeat.")
        if vocal_cut:
            issues.append("Abrupt vocal energy drop at splice boundary (possible syllable truncation).")

        entry = {
            "sample": int(s0),
            "timeSec": round(s0 / float(sr), 3),
            "attackVsPostDb": atk_vs_post_db,
            "dipVsBaselineDb": dip_vs_baseline_db,
            "preDb": _db(pre_rms),
            "postDb": _db(post_rms),
            "silenceGap": silence_gap,
            "doubleAttack": double_attack,
            "vocalCut": vocal_cut,
            "passed": len(issues) == 0,
            "issues": issues,
        }
        results.append(entry)
        if issues:
            failing.append(entry)

    return {
        "boundariesAudited": len(results),
        "baselineNaturalDownbeatDb": round(baseline_ratio_db, 2),
        "failingBoundaryCount": len(failing),
        "verdict": "PASS" if len(failing) == 0 else "FAIL",
        "boundaries": results,
    }

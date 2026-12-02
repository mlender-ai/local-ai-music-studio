"""Phase 06.1 — Real YuE2 Metal Audio Proof for Expressive Natural-Language-to-ABC Edit Compiler.

Compares Phase 06.0 prompt-only retake (02_Section_Retake_B.wav) head-to-head against
3 real expressive edits compiled automatically from Korean natural-language prompts
on the exact same root song (00_Original_YuE2.wav, Bars 9-12, 15.56-23.28 s), and
exports both full 45s tracks and 20s focused A/B comparison excerpts (Original vs Edited).
"""

from __future__ import annotations

import json
import shutil
import sys
import time
from pathlib import Path

import numpy as np
import soundfile as sf

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.yue2_studio import (
    YuE2EditingEngine,
    YuE2StudioStore,
    compute_edit_delta_metrics,
    sha256_file,
)

PHASE060_DIR = REPO_ROOT / "outputs" / "exports" / "Phase060_YuE2_Native_Studio"
OUT_DIR = REPO_ROOT / "outputs" / "exports" / "Phase061_Expressive_Studio"


def _write_focused_ab_excerpt(
    orig_wav: Path,
    edited_wav: Path,
    out_wav: Path,
    *,
    start_sec: float = 14.5,
    stop_sec: float = 24.5,
    gap_sec: float = 0.6,
) -> dict:
    """Create a ~21s A/B clip: [Original target ±1s] | 0.6s silence | [Edited target ±1s]."""
    orig, sr = sf.read(str(orig_wav), dtype="float64", always_2d=True)
    edited, sr2 = sf.read(str(edited_wav), dtype="float64", always_2d=True)
    assert sr == sr2
    s0 = max(0, int(round(start_sec * sr)))
    s1 = min(len(orig), len(edited), int(round(stop_sec * sr)))
    gap = np.zeros((int(round(gap_sec * sr)), orig.shape[1]), dtype=np.float64)
    # 20ms soft fade on excerpt endpoints only (for clean listening start/stop)
    fade_n = int(round(0.02 * sr))
    ramp = np.linspace(0.0, 1.0, fade_n)[:, None]

    def _seg(arr: np.ndarray) -> np.ndarray:
        seg = arr[s0:s1].copy()
        seg[:fade_n] *= ramp
        seg[-fade_n:] *= ramp[::-1]
        return seg

    combined = np.concatenate([_seg(orig), gap, _seg(edited)], axis=0)
    sf.write(out_wav, combined, sr, format="WAV", subtype="PCM_24")
    return {
        "path": str(out_wav),
        "durationSec": round(len(combined) / float(sr), 2),
        "windowSec": [start_sec, stop_sec],
        "sha256": sha256_file(out_wav),
    }


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    src_studio_dir = PHASE060_DIR / "studio_project"
    dst_studio_dir = OUT_DIR / "studio_project"

    # Seed isolated studio store from Phase 06.0 root song (never mutating Phase 06.0 manifest)
    src_store = YuE2StudioStore.open(src_studio_dir)
    root_song = src_store.get_song(src_store.root_song_id)

    if dst_studio_dir.exists():
        shutil.rmtree(dst_studio_dir)
    dst_store = YuE2StudioStore(dst_studio_dir, project_id="phase061_expressive_studio")
    dst_store.register_song(root_song, set_active=True)
    engine = YuE2EditingEngine(dst_store)

    orig_wav = Path(root_song.master_wav_path)
    p060_prompt_only_wav = PHASE060_DIR / "02_Section_Retake_B.wav"

    results: dict = {
        "rootSongId": root_song.song_id,
        "originalWav": str(orig_wav),
        "originalSha256": sha256_file(orig_wav),
        "baselinePromptOnlyPhase060": {
            "wav": str(p060_prompt_only_wav),
            "editDelta": compute_edit_delta_metrics(
                orig_wav, p060_prompt_only_wav, start_sec=15.56, stop_sec=23.28
            ),
        },
        "expressiveTests": [],
    }
    print("[Phase 06.1] Baseline Prompt-Only (02_Section_Retake_B.wav) delta:", json.dumps(results["baselinePromptOnlyPhase060"]["editDelta"]))

    tests = [
        {
            "id": "01_Strip_Vocal_Drums",
            "prompt": "9~12마디 기타 빼고 보컬이랑 드럼만 남겨줘.",
            "seed": 761101,
        },
        {
            "id": "02_Lift_Explosive",
            "prompt": "9~12마디 더 높고 격하게 폭발시켜줘.",
            "seed": 761202,
        },
        {
            "id": "03_Riff_Variation",
            "prompt": "9~12마디 기타 리프 화려하게 변주해줘.",
            "seed": 761303,
        },
    ]

    for spec in tests:
        t0 = time.time()
        print(f"\n[Phase 06.1] Running {spec['id']}: {spec['prompt']}", flush=True)
        song, edit, prot, plan = engine.expressive_edit(
            root_song.song_id,
            prompt=spec["prompt"],
            start_bar=9,
            end_bar=12,
            lm_seed=spec["seed"],
            take_version=spec["id"],
            set_active=False,
        )
        full_export = OUT_DIR / f"{spec['id']}.wav"
        shutil.copy2(song.master_wav_path, full_export)
        ab_export = OUT_DIR / f"{spec['id']}_AB_14s_25s.wav"
        ab_info = _write_focused_ab_excerpt(orig_wav, full_export, ab_export, start_sec=14.5, stop_sec=24.5)
        elapsed = round(time.time() - t0, 2)

        entry = {
            "id": spec["id"],
            "prompt": spec["prompt"],
            "mode": plan.mode,
            "modeLabel": plan.mode_label,
            "expectedChangeSummary": plan.expected_change_summary,
            "barDiffs": [b.to_dict() for b in plan.bar_diffs],
            "wallSec": elapsed,
            "songId": song.song_id,
            "fullWav": str(full_export),
            "fullSha256": sha256_file(full_export),
            "abExcerpt": ab_info,
            "protectedPcmExact": prot.protected_pcm_exact,
            "overlapCorr": [prot.left_overlap_corr, prot.right_overlap_corr],
            "seamClickDetected": prot.seam_click_detected,
            "joinScore": edit.metrics.get("joinScore"),
            "editDelta": edit.metrics.get("editDelta"),
        }
        results["expressiveTests"].append(entry)
        print(
            f"[Phase 06.1] DONE {spec['id']} ({elapsed}s) | pcmExact={prot.protected_pcm_exact} "
            f"| overlap={entry['overlapCorr']} | delta={json.dumps(entry['editDelta'])}",
            flush=True,
        )

    out_json = OUT_DIR / "phase061_results.json"
    out_json.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\n[Phase 06.1] Complete! Saved results to {out_json}", flush=True)


if __name__ == "__main__":
    main()

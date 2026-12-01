"""Phase 05.8.1 — Build Final Deliverable Bundle & Manifest (`outputs/exports/Phase0581_Recovery/final_bundle/`).

Strictly organizes all required Section 10 deliverables:
  - 00_YuE2_Golden_Reference.wav
  - 01_Fixed_Backing_Track_8s.wav  &  01b_Fixed_Backing_Track_8Bar.wav
  - 02_ExpA_Cpp_2B_Base_Guitar_Solo.wav  &  02b_ExpA_Cpp_2B_Base_InContext.wav  (FAILED)
  - 03_ExpB_Cpp_4B_XL_Base_Guitar_Solo.wav  &  03b_ExpB_Cpp_4B_XL_Base_InContext.wav  (FAILED)
  - 04_ExpC_MusicGenStem_GuitarOther_10s_Solo.wav  &  04b_ExpC_MusicGenStem_GuitarOther_10s_InContext.wav
  - 05_ExpC2_MusicGenStem_Em128_Solo.wav  &  05b_ExpC2_MusicGenStem_Em128_InContext.wav
  - 06_ExpC3_MusicGenStem_8Bar_Solo.wav  &  06b_ExpC3_MusicGenStem_8Bar_InContext.wav
  - 07_ExpD_YuE2_Harvested_Guitar_Solo.wav  &  07b_ExpD_YuE2_Harvested_InContext.wav
  - phase0581_manifest.json
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import math
import shutil
import sys
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from engine.neural_performance.hybrid_pipeline import linear_level_matched_mix

RD = REPO_ROOT / "outputs" / "exports" / "Neural_Instrument_Generation_RD"
REC = REPO_ROOT / "outputs" / "exports" / "Phase0581_Recovery"
BUNDLE = REC / "final_bundle"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def audio_metrics(path: Path) -> dict:
    y, sr = sf.read(str(path), dtype="float32", always_2d=True)
    m = y.mean(axis=1)
    rms = round(20.0 * math.log10(max(float(np.sqrt(np.mean(y**2))), 1e-12)), 2)
    pk = round(20.0 * math.log10(max(float(np.max(np.abs(y))), 1e-12)), 2)
    S = np.abs(librosa.stft(m, n_fft=2048)) ** 2
    freqs = librosa.fft_frequencies(sr=sr, n_fft=2048)
    hf8 = round(100.0 * float(np.sum(S[freqs >= 8000])) / (float(np.sum(S)) + 1e-12), 2)
    return {
        "file": path.name,
        "relative_path": str(path.relative_to(REPO_ROOT)),
        "size_bytes": path.stat().st_size,
        "sha256": sha256_file(path),
        "sample_rate": int(sr),
        "channels": int(y.shape[1]),
        "duration_sec": round(len(y) / max(sr, 1), 3),
        "rms_dbfs": rms,
        "peak_dbfs": pk,
        "hf_over_8khz_pct": hf8,
    }


def main() -> None:
    BUNDLE.mkdir(parents=True, exist_ok=True)

    backing_8s = RD / "diagnostics" / "backing_8s.wav"
    backing_8bar = RD / "02_Fixed_Backing_Track.wav"
    ref_8bar = RD / "00_YuE2_Golden_Reference.wav"

    expA_solo = REC / "expA_cpp_2b_base" / "req_expA_2b_base0.wav"
    expB_solo = REC / "expB_cpp_4b_xl_base" / "req_expB_4b_xl_base0.wav"
    expB_cfg1_solo = REC / "expB_cpp_4b_xl_base" / "req_expB2_xl_cfg10.wav"

    expC_solo = REC / "expC_musicgen_stem" / "expC_musicgen_stem_other.wav"
    expC_ctx = REC / "expC_musicgen_stem" / "expC_musicgen_stem_in_context.wav"
    expC2_solo = REC / "expC_musicgen_stem" / "expC2_eminor128_other_solo.wav"
    expC2_ctx = REC / "expC_musicgen_stem" / "expC2_eminor128_in_context.wav"
    expC3_solo = REC / "expC_musicgen_stem" / "expC3_8bar_yue2_other_solo.wav"
    expC3_ctx = REC / "expC_musicgen_stem" / "expC3_8bar_yue2_in_context.wav"

    expD_solo = REC / "expD_yue2_harvest" / "expD_yue2_harvested_guitar_solo.wav"
    expD_ctx = REC / "expD_yue2_harvest" / "expD_yue2_harvested_in_context.wav"

    # Copy references & solo/in-context previews cleanly
    copies = [
        (ref_8bar, BUNDLE / "00_YuE2_Golden_Reference.wav"),
        (backing_8s, BUNDLE / "01a_Fixed_Backing_Track_8s.wav"),
        (backing_8bar, BUNDLE / "01b_Fixed_Backing_Track_8Bar.wav"),
        (expA_solo, BUNDLE / "02a_ExpA_Cpp_2B_Base_Guitar_Solo.wav"),
        (expB_solo, BUNDLE / "03a_ExpB_Cpp_4B_XL_Base_Cfg7_Solo.wav"),
        (expB_cfg1_solo, BUNDLE / "03b_ExpB_Cpp_4B_XL_Base_Cfg1_Solo.wav"),
        (expC_solo, BUNDLE / "04a_ExpC_MusicGenStem_10s_Solo.wav"),
        (expC_ctx, BUNDLE / "04b_ExpC_MusicGenStem_10s_InContext.wav"),
        (expC2_solo, BUNDLE / "05a_ExpC2_MusicGenStem_Em128_Solo.wav"),
        (expC2_ctx, BUNDLE / "05b_ExpC2_MusicGenStem_Em128_InContext.wav"),
        (expC3_solo, BUNDLE / "06a_ExpC3_MusicGenStem_8Bar_Solo.wav"),
        (expC3_ctx, BUNDLE / "06b_ExpC3_MusicGenStem_8Bar_InContext.wav"),
        (expD_solo, BUNDLE / "07a_ExpD_YuE2_Harvested_Guitar_Solo.wav"),
        (expD_ctx, BUNDLE / "07b_ExpD_YuE2_Harvested_InContext.wav"),
    ]
    for src, dst in copies:
        if src.exists():
            shutil.copy2(src, dst)

    # Build clean In-Context previews for Exp A & Exp B (so every candidate has Solo + In-Context!)
    if expA_solo.exists():
        linear_level_matched_mix(
            [("backing_8s", backing_8s, -19.5), ("expA_2b", expA_solo, -20.5)],
            BUNDLE / "02b_ExpA_Cpp_2B_Base_InContext.wav",
        )
    if expB_solo.exists():
        linear_level_matched_mix(
            [("backing_8s", backing_8s, -19.5), ("expB_4b_xl", expB_solo, -20.5)],
            BUNDLE / "03c_ExpB_Cpp_4B_XL_Base_InContext.wav",
        )

    files_meta = {}
    for p in sorted(BUNDLE.glob("*.wav")):
        files_meta[p.name] = audio_metrics(p)

    manifest = {
        "phase": "Phase 05.8.1 — Neural Performance Engine Recovery",
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "subjective_user_approval_status": "MUSICAL_QUALITY_UNVERIFIED",
        "bundle_files": files_meta,
    }
    (BUNDLE / "phase0581_manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Built bundle ({len(files_meta)} WAVs) -> {BUNDLE}")
    for k, v in files_meta.items():
        print(f"  {k:48s} {v['sample_rate']:5d}Hz {v['channels']}ch {v['duration_sec']:6.2f}s rms={v['rms_dbfs']:6.2f} pk={v['peak_dbfs']:6.2f} HF>8k={v['hf_over_8khz_pct']:5.2f}%")


if __name__ == "__main__":
    main()

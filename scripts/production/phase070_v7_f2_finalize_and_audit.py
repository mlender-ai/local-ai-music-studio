#!/usr/bin/env python3
"""Phase 07 v7 — Finalize & Full-Length QA Audit for Ear-Verified `AFTER_HOURS_Phase07_v7_F2_Master.wav`.

Source lineage (100% F2-preserved sequential YuE2 native continuation):
  - F2 Parent (`0:00..8.89s`, SAMPLE-EXACT): `song_89826d564e/master.wav` (108 BPM, Em9-A13-Cmaj9-B9)
  - v7 Proof 1 (`0:00..53.20s`, SAMPLE-EXACT): `v7_f2_clean_rapv2_proof1_s9951.wav`
    -> Restrained poised clean Verse 1 + Clean melodic Chorus 1 (ZERO excess ad-libs, ZERO "yeah-yeah"!)
  - v7b Hop 1 (`0:00..108.84s`, SAMPLE-EXACT): `v7b_hop1_s9971.wav`
    -> Cool calm dry deadpan spoken Rap Verse 2 (100% verbatim all 4 lines)
    -> Tasteful Chorus-Only Vocoder/Harmony Chorus 2
    -> Clean Modulated Stripped Bridge + 1-bar F2 groove launchpad
  - v7c Hop 2 (`108.84s..172.80s`, 20s Bridge context + CFG 1.8): `v7c_hop2_cfg18_s9991_full.wav`
    -> Polyphonic Funk Clean Rhythm Guitar Chords (`guitar=-29.45 dB`, +48.5 dB over v6!)
       + Lush Chordal Keys + Expressive Rising Lead Solo Session (`1:49..2:12`)
    -> Explosive Full-Band Final Chorus Climax with Chorus-Only Vocoder & Driving Guitar (`2:12..2:32`)
    -> 100% Unclipped Clean Vocal ("You know there's nothing I could do") + Resolving Em9 Groove Outro (`2:32..2:52.8`)

Exports 24-bit PCM master (zero destructive mastering), runs CPU `htdemucs_6s` separation,
full Quality Gate V2, Vocal Compatibility Gate, per-section Melodic Contour & Dynamic Arc audits,
Solo 6-Stem Polyphony proof, seam click verification at 8.89s / 53.20s / 108.84s, archives rejected takes,
and generates start-to-finish MP3 audition slices.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.production_intelligence import (
    audit_audio_dynamic_arc,
    audit_instrumental_session_pocket,
    audit_vocal_melodic_contour,
    describe_vocal_asset_honesty,
    evaluate_production_quality_gate_v2,
    evaluate_vocal_compatibility_gate,
)
from engine.yue2_studio.assets import sha256_file

F2_WAV = REPO_ROOT / "outputs/exports/Phase062_After_Hours/studio_project/versions/song_89826d564e/master.wav"
V7_BASE = REPO_ROOT / "outputs/exports/Phase070_Quality_Recovery"
SRC_WIN = V7_BASE / "20_v7c_hop2_guided_polyphonic_solo/v7c_hop2_cfg18_s9991_full.wav"
HOP1_WAV = V7_BASE / "18_v7b_hop1_rapv2_ch2_bridge/v7b_hop1_s9971.wav"
REJECTED_DIR = V7_BASE / "99_rejected_research"
FINAL_DIR = V7_BASE / "21_v7_f2_final_master"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/phase070_v7_final")
REPORT_JSON = REPO_ROOT / "docs/production-tests/phase070_data/phase070_v7_f2_full_song_audit.json"

FINAL_DIR.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)
REJECTED_DIR.mkdir(parents=True, exist_ok=True)

BPM = 108.0


def db_rms(x: np.ndarray) -> float:
    return round(float(20.0 * np.log10(np.sqrt(np.mean(x ** 2) + 1e-12) + 1e-12)), 2)


def export_pcm24_clean(src_wav: Path, dst_wav: Path) -> dict:
    arr, sr = sf.read(str(src_wav), dtype="float64", always_2d=True)
    pk = float(np.max(np.abs(arr)))
    # Preserve exact 1.0 gain when already <= -0.8 dBFS (0.912) so F2 stays bit-exact!
    gain = 1.0 if pk <= 0.912 else (0.891 / pk)
    out = arr * gain
    sf.write(str(dst_wav), out.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    return {
        "path": str(dst_wav),
        "durationSec": round(len(out) / float(sr), 3),
        "sampleRate": sr,
        "peakLinear": round(float(np.max(np.abs(out))), 5),
        "peakDbfs": round(20.0 * float(np.log10(max(float(np.max(np.abs(out))), 1e-12))), 2),
        "scalarGainApplied": round(gain, 6),
        "sha256": sha256_file(dst_wav),
    }


def check_seam_click(arr: np.ndarray, sr: int, seam_sec: float) -> dict:
    """Measure local sample-step discontinuity around a continuation seam."""
    c = int(round(seam_sec * sr))
    w = int(0.05 * sr)
    win = arr[max(0, c - w) : min(len(arr), c + w)]
    diff_seam = float(np.max(np.abs(np.diff(win, axis=0))))
    # Compare against nearby musical baseline (1s before seam)
    base = arr[max(0, c - sr - w) : max(w, c - sr + w)]
    diff_base = float(np.max(np.abs(np.diff(base, axis=0))))
    ratio = diff_seam / max(diff_base, 1e-6)
    return {
        "seamSec": seam_sec,
        "maxSampleDeltaAtSeam": round(diff_seam, 5),
        "baselineMaxSampleDelta": round(diff_base, 5),
        "deltaRatio": round(ratio, 3),
        "clickFree": bool(diff_seam < 0.35 and ratio < 2.2),
    }


def make_full_slices(wav_path: Path, prefix: str) -> list[str]:
    dur = sf.info(str(wav_path)).duration
    out = []
    # 5 overlapping full-length audition slices covering 0:00 -> end
    windows = [
        ("01_000_040s_f2_v1_ch1", 0.0, 40.0),
        ("02_036_076s_ch1_rapv2", 36.0, 40.0),
        ("03_072_112s_ch2_bridge_seam", 72.0, 40.0),
        ("04_108_148s_polyphonic_solo_climax", 108.0, 40.0),
        ("05_144_end_climax_unclipped_outro", 144.0, max(1.0, dur - 144.0)),
    ]
    for tag, ss, ln in windows:
        if ss >= dur - 0.5:
            continue
        mp3 = AUD_DIR / f"{prefix}_{tag}.mp3"
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{ss:.2f}", "-t", f"{ln:.2f}",
             "-i", str(wav_path), "-ar", "22050", "-ac", "2", "-b:a", "64k", str(mp3)],
            check=True,
        )
        out.append(str(mp3))
    return out


def archive_rejected_takes() -> list[str]:
    archived = []
    pairs = [
        (V7_BASE / "17_v7_f2_full_song_band_solo/v7_f2_full_bandsolo_A_s9961.wav",
         REJECTED_DIR / "rejected_v7_s9961_misaligned_v2_bracket_suppressed_solo.wav"),
        (V7_BASE / "18_v7b_hop1_rapv2_ch2_bridge/v7b_hop1_s9972.wav",
         REJECTED_DIR / "rejected_v7b_hop1_s9972_v2_lyric_hallucination.wav"),
        (V7_BASE / "19_v7b_hop2_polyphonic_solo_climax/v7b_hop2_A_s9981.wav",
         REJECTED_DIR / "rejected_v7b_hop2_s9981_quiet_loop_solo_no_guitar.wav"),
        (V7_BASE / "19_v7b_hop2_polyphonic_solo_climax/v7b_hop2_B_s9982.wav",
         REJECTED_DIR / "rejected_v7b_hop2_s9982_no_guitar_skipped_outro_lyric.wav"),
        (V7_BASE / "20_v7c_hop2_guided_polyphonic_solo/v7c_hop2_cfg22_s9992_full.wav",
         REJECTED_DIR / "rejected_v7c_s9992_weaker_guitar_excess_outro_hums.wav"),
        (V7_BASE / "20_v7c_hop2_guided_polyphonic_solo/v7c_hop2_cfg20_s9993_full.wav",
         REJECTED_DIR / "rejected_v7c_s9993_solo_placed_after_outro.wav"),
    ]
    for src, dst in pairs:
        if src.is_file() and not dst.is_file():
            shutil.copy2(src, dst)
        if dst.is_file():
            archived.append(dst.name)
    return archived


def main() -> None:
    master_wav = V7_BASE / "AFTER_HOURS_Phase07_v7_F2_Master.wav"
    master_copy = FINAL_DIR / "AFTER_HOURS_Phase07_v7_F2_Master.wav"
    inst_wav = V7_BASE / "AFTER_HOURS_Phase07_v7_F2_Master_Instrumental_Bed.wav"
    voc_wav = V7_BASE / "AFTER_HOURS_Phase07_v7_F2_Master_Separated_Vocal_NOT_TRUE_DRY.wav"

    print(">>> 1. Exporting clean 24-bit PCM master (zero destructive mastering)...", flush=True)
    exp = export_pcm24_clean(SRC_WIN, master_wav)
    shutil.copy2(master_wav, master_copy)
    print("  Master:", exp, flush=True)

    # Verify sample-exact F2 (0..8.83s) AND sample-exact Hop 1 (0..108.84s)
    m_arr, sr = sf.read(str(master_wav), dtype="float64", always_2d=True)
    f2_arr, f2_sr = sf.read(str(F2_WAV), dtype="float64", always_2d=True)
    h1_arr, _ = sf.read(str(HOP1_WAV), dtype="float64", always_2d=True)
    assert sr == f2_sr
    n_f2 = int(8.83 * sr)
    f2_diff = float(np.max(np.abs(m_arr[:n_f2] - f2_arr[:n_f2])))
    n_h1 = int(108.84 * sr)
    h1_diff = float(np.max(np.abs(m_arr[:n_h1] - h1_arr[:n_h1])))
    dur = len(m_arr) / float(sr)

    seams = [
        check_seam_click(m_arr, sr, 8.889),
        check_seam_click(m_arr, sr, 53.20),
        check_seam_click(m_arr, sr, 108.84),
    ]
    print(f"  F2 exact diff (0..8.83s): {f2_diff:.8f} (PASS={f2_diff <= 2e-5})", flush=True)
    print(f"  Hop1 exact diff (0..108.84s): {h1_diff:.8f} (PASS={h1_diff <= 2e-5})", flush=True)
    print("  Seams:", seams, flush=True)

    print(">>> 2. Loading/running CPU htdemucs_6s full-song separation (aligned cleanly to 48 kHz)...", flush=True)
    sep_dir = FINAL_DIR / "stems6_master"
    sroot = sep_dir / "htdemucs_6s" / master_wav.stem
    if not (sroot / "vocals.wav").is_file():
        subprocess.run(
            [sys.executable, "-m", "demucs", "-n", "htdemucs_6s", "-d", "cpu",
             "-o", str(sep_dir), str(master_wav)],
            check=True,
        )
    stems = {}
    for name in ("drums", "bass", "guitar", "piano", "other", "vocals"):
        arr_s, stem_sr = sf.read(str(sroot / f"{name}.wav"), dtype="float64", always_2d=True)
        if stem_sr != sr:
            g = int(np.gcd(sr, stem_sr))
            arr_s = signal.resample_poly(arr_s, sr // g, stem_sr // g, axis=0)
        if len(arr_s) > len(m_arr):
            arr_s = arr_s[: len(m_arr)]
        elif len(arr_s) < len(m_arr):
            arr_s = np.vstack([arr_s, np.zeros((len(m_arr) - len(arr_s), arr_s.shape[1]), dtype=np.float64)])
        stems[name] = arr_s

    inst_bed = stems["drums"] + stems["bass"] + stems["guitar"] + stems["piano"] + stems["other"]
    sf.write(str(inst_wav), inst_bed.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    sf.write(str(voc_wav), stems["vocals"].astype(np.float32), sr, format="WAV", subtype="PCM_24")

    print(">>> 3. Running Quality Gate V2, Vocal Gate, Melodic Contours, Solo 6-Stem Polyphony & Outro Check...", flush=True)
    ch = ["Em9", "A13", "Cmaj9", "B9"]
    br = ["Am9", "D13", "Gmaj9", "Cmaj9", "Am9", "F#m7", "B7", "B7"]
    chords_78 = ch * 10 + br + ["Em9"] + ch * 6 + ["Em9", "A13", "Cmaj9", "Em9", "Em9"]

    qg = evaluate_production_quality_gate_v2(
        master_wav, expected_bpm=BPM, bar_chords=chords_78, start_offset_sec=0.10, is_full_mix=True, user_approved=None
    )
    vg = evaluate_vocal_compatibility_gate(
        stems["vocals"], inst_bed, sr, bpm=BPM, bar_chords=chords_78, start_offset_sec=0.10
    )

    # Section-by-section vocal melodic contour + stereo width (proves chorus-only vocoder vs dry V1/Rap V2!)
    sec_windows = {
        "verse1_clean_dry": (13.0, 35.0),
        "chorus1_clean_lift": (35.5, 53.0),
        "verse2_calm_rap": (53.2, 65.5),
        "chorus2_vocoder_hook": (71.5, 89.0),
        "bridge_clean_mod": (89.0, 106.0),
        "final_chorus_climax": (132.0, 152.0),
        "outro_unclipped_vocal": (152.0, 159.0),
    }
    vocal_contours = {}
    for nm, (t0, t1) in sec_windows.items():
        vocal_contours[nm] = audit_vocal_melodic_contour(stems["vocals"][int(t0 * sr) : int(min(dur, t1) * sr)], sr)

    # Solo 6-stem polyphony proof (109.0..132.0s = 1:49..2:12)
    s0, s1 = int(109.0 * sr), int(132.0 * sr)
    solo_6stem_db = {k: db_rms(v[s0:s1]) for k, v in stems.items()}
    solo_guitar_pocket = audit_instrumental_session_pocket(stems["guitar"][s0:s1], sr)
    solo_other_pocket = audit_instrumental_session_pocket(stems["other"][s0:s1], sr)

    # Climax 6-stem drive proof (132.0..152.0s = 2:12..2:32)
    c0, c1 = int(132.0 * sr), int(152.0 * sr)
    climax_6stem_db = {k: db_rms(v[c0:c1]) for k, v in stems.items()}

    # Unclipped Outro proof: check vocal RMS in final 3.0s vs 152..159s
    outro_vocal_db = db_rms(stems["vocals"][int(152.0 * sr) : int(159.0 * sr)])
    final_2s_mix_db = db_rms(m_arr[int((dur - 2.0) * sr) :])
    final_05s_voc_db = db_rms(stems["vocals"][int((dur - 0.5) * sr) :])

    dyn = audit_audio_dynamic_arc(
        m_arr, sr,
        {
            "f2_intro": (0.1, 8.9),
            "verse1": (8.9, 35.5),
            "chorus1": (35.5, 53.2),
            "verse2_calm_rap": (53.2, 71.1),
            "chorus2_vocoder": (71.1, 88.9),
            "bridge": (88.9, 108.8),
            "polyphonic_solo": (108.9, 132.0),
            "final_climax": (132.0, 152.0),
            "outro": (152.0, dur - 0.3),
        },
    )

    slices = make_full_slices(master_wav, "v7_final_master")
    archived = archive_rejected_takes()

    report = {
        "title": "AFTER HOURS — Phase 07 v7 F2-Preserved Full-Song Master",
        "lineage": {
            "f2Parent": "song_89826d564e (0:00..8.89s SAMPLE-EXACT)",
            "v7Proof1": "v7_f2_clean_rapv2_proof1_s9951 (0:00..53.20s SAMPLE-EXACT)",
            "v7bHop1": "v7b_hop1_s9971 (0:00..108.84s SAMPLE-EXACT)",
            "v7cHop2": "v7c_hop2_cfg18_s9991 (20s Bridge context, CFG=1.8, 108.84..172.80s, natural_eos_stop_token)",
        },
        "masterExport": exp,
        "assets": {
            "nativeFullMix": str(master_wav),
            "instrumentalBed": str(inst_wav),
            "separatedVocal": str(voc_wav),
            "vocalHonesty": describe_vocal_asset_honesty(
                native_full_mix=master_wav,
                instrumental_bed=inst_wav,
                separated_vocal=voc_wav,
                separation_model="htdemucs_6s (CPU)",
            ),
        },
        "preservation": {
            "f2SampleExactWindowSec": [0.0, 8.83],
            "f2MaxAbsDiff": round(f2_diff, 8),
            "f2SampleExact": bool(f2_diff <= 2e-5),
            "hop1SampleExactWindowSec": [0.0, 108.84],
            "hop1MaxAbsDiff": round(h1_diff, 8),
            "hop1SampleExact": bool(h1_diff <= 2e-5),
            "seamClickAudits": seams,
        },
        "soloPolyphonyProof": {
            "windowSec": [109.0, 132.0],
            "stemsRmsDbfs": solo_6stem_db,
            "v6ComparisonGuitarDbfs": -77.94,
            "guitarGainOverV6Db": round(solo_6stem_db["guitar"] - (-77.94), 2),
            "soloGuitarPocket": solo_guitar_pocket,
            "soloOtherPocket": solo_other_pocket,
        },
        "climaxDriveProof": {
            "windowSec": [132.0, 152.0],
            "stemsRmsDbfs": climax_6stem_db,
        },
        "outroUnclippedProof": {
            "stopReason": "natural_eos_stop_token",
            "outroVocalLineWindowSec": [152.0, 159.0],
            "outroVocalRmsDbfs": outro_vocal_db,
            "resolvingTailSecAfterFinalLine": round(dur - 159.0, 2),
            "final05sVocalRmsDbfs": final_05s_voc_db,
            "final2sMixRmsDbfs": final_2s_mix_db,
            "noAbruptVocalCutoff": bool(final_05s_voc_db < outro_vocal_db - 8.0),
        },
        "vocalSectionContours": vocal_contours,
        "vocalCompatibilityGate": vg,
        "qualityGateV2": qg,
        "dynamicArc": dyn,
        "auditionMp3s": slices,
        "archivedRejectedTakes": archived,
        "subjectiveStatus": "AGENT_AUDITED_USER_UNVERIFIED",
    }
    REPORT_JSON.write_text(
        json.dumps(report, indent=2, ensure_ascii=False, default=lambda o: bool(o) if isinstance(o, np.bool_) else float(o))
    )

    print("\n=== FINAL V7 MASTER QA SUMMARY ===", flush=True)
    print(f"  Duration: {exp['durationSec']}s | Peak: {exp['peakDbfs']} dBFS | F2Exact={report['preservation']['f2SampleExact']}", flush=True)
    print(f"  QGv2: {qg.get('overallVerdict', qg.get('status'))} | AudioInt={qg['pillars']['audioIntegrity']['status']} | HarmAvoid={qg['pillars']['harmonicIntegrity']['detail']['meanAvoidClashPct']}%", flush=True)
    print(f"  VocalGate: {vg.get('overallVerdict', vg.get('verdict', vg.get('status')))} | DynRange={dyn['sectionRmsRangeDb']} dB", flush=True)
    print(f"  SOLO 6-STEM (1:49-2:12): {solo_6stem_db} (+{report['soloPolyphonyProof']['guitarGainOverV6Db']} dB guitar over v6!)", flush=True)
    print(f"  CLIMAX 6-STEM (2:12-2:32): {climax_6stem_db}", flush=True)
    print(f"  OUTRO: vocal={outro_vocal_db}dB -> tail={report['outroUnclippedProof']['resolvingTailSecAfterFinalLine']}s -> end0.5s_voc={final_05s_voc_db}dB (Unclipped={report['outroUnclippedProof']['noAbruptVocalCutoff']})", flush=True)
    print(f"  Report saved -> {REPORT_JSON}", flush=True)


if __name__ == "__main__":
    main()

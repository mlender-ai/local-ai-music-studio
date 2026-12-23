#!/usr/bin/env python3
"""DUST SIGNAL OST 06 — Rev2 Dark B-Element Stage 1 Candidates Export (`-15.0 LUFS-I`, 48 kHz / 24-bit Stereo).

Preserves prior `Stage1_Candidates/` untouched and exports the 3 directly ear-audited, 100% pure-instrumental,
STRICTLY DARK (zero major-key bright synthwave lift!) B-element candidates into `Stage1_Rev2_DarkB/`:
  - Rev2 Candidate A (`D1` — Dark Valkyrie): Bit-exact dark rework of `T4` @ `28.24s` via Metal `yue-edit`
    `score_contrastive` — keeps `T4`'s dark alien siren, heavy industrial power chords & snarling 16th-note Moog
    sequencer (`0:00-0:28.24`) and replaces the bright 0:30 major synth with crushing dark `D# minor` industrial bass
    and cyberpunk rock drums (`123.05 BPM`, `D# minor`, `vocals = -54.89 dB`).
  - Rev2 Candidate B (`D2` — Iron Pulse): Relentless dark 16th-note analog acid/Moog bass sequencer + metallic
    filter sweeps (`0:00-0:40`) detonating into crushing palm-muted industrial metal guitar riffs & dark rock drums
    (`117.45 BPM`, `D# minor`, `vocals = -85.84 dB`, `cent2nd = 1676.8 Hz`).
  - Rev2 Candidate C (`D4` — Void Protocol): Cold desolate deep-space sub-drone, eerie sci-fi synth siren & dark
    chord stabs (`0:00-0:21`) -> metallic industrial percussion breach roll (`0:21-0:27`) -> icy menacing dark
    16th-note industrial bass sequencer & cold dark minor workstation synth melody (`89.10 BPM` stomp, `vocals = -87.45 dB`,
    `cent2nd = 1479.0 Hz`).
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pedalboard
import soundfile as sf
from scipy import signal

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.production_intelligence import scan_audio_integrity
from scripts.production.dust_signal_06_export_stage1_candidates import (
    TARGET_LUFS,
    TARGET_TP_DBTP,
    measure_ebur128,
    sha256_file,
    true_peak_dbtp,
)


def master_dark_candidate(wav_path: Path, out_path: Path) -> dict:
    raw, sr = sf.read(str(wav_path), dtype="float64", always_2d=True)
    assert sr == 48000
    pk = float(np.max(np.abs(raw))) + 1e-12
    x = raw * (10.0 ** (-2.5 / 20.0) / pk)

    sos_hp = signal.butter(2, 26.0, btype="highpass", fs=sr, output="sos")
    sos_lp = signal.butter(2, 16500.0, btype="lowpass", fs=sr, output="sos")
    x = signal.sosfiltfilt(sos_hp, x, axis=0)
    x = signal.sosfiltfilt(sos_lp, x, axis=0)

    board = pedalboard.Pedalboard([
        pedalboard.PeakFilter(cutoff_frequency_hz=2800.0, gain_db=-0.55, q=0.85),
        pedalboard.HighShelfFilter(cutoff_frequency_hz=9200.0, gain_db=-0.50, q=0.7),
        pedalboard.Compressor(threshold_db=-13.5, ratio=1.30, attack_ms=12.0, release_ms=190.0),
    ])
    y = board(x.T.astype(np.float32), sr).T.astype(np.float64)

    fn = int(round(0.80 * sr))
    y[-fn:] *= (0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, fn))))[:, None]

    tmp = OUT_ROOT / "_tmp_probe.wav"
    sf.write(str(tmp), y.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    ebu0 = measure_ebur128(tmp)
    tmp.unlink(missing_ok=True)

    gain_db = float(np.clip(TARGET_LUFS - float(ebu0["integratedLufs"]), -6.0, 10.0))
    y = y * (10.0 ** (gain_db / 20.0))

    tp = true_peak_dbtp(y)
    if tp > TARGET_TP_DBTP:
        # Smooth C-infinity soft-knee peak ceiling (avoids Pedalboard Limiter transient discontinuity clicks)
        ceil_lin = 10.0 ** (-1.80 / 20.0)
        knee_lin = 10.0 ** (-3.00 / 20.0)
        ay = np.abs(y)
        mask = ay > knee_lin
        if np.any(mask):
            over = (ay[mask] - knee_lin) / max(ceil_lin - knee_lin, 1e-6)
            y[mask] = np.sign(y[mask]) * (knee_lin + (ceil_lin - knee_lin) * np.tanh(over))
        sf.write(str(tmp), y.astype(np.float32), sr, format="WAV", subtype="PCM_24")
        ebu1 = measure_ebur128(tmp)
        tmp.unlink(missing_ok=True)
        fine_db = float(np.clip(TARGET_LUFS - float(ebu1["integratedLufs"]), -4.0, 4.0))
        y = y * (10.0 ** (fine_db / 20.0))
        tp = true_peak_dbtp(y)
        if tp > TARGET_TP_DBTP:
            y *= 10.0 ** ((TARGET_TP_DBTP - tp) / 20.0)
            tp = true_peak_dbtp(y)

    ai = scan_audio_integrity(y, sr)
    assert ai["verdict"] == "PASS", f"AudioIntegrity failed for {out_path.name}: {ai}"

    sf.write(str(out_path), y.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    final_ebu = measure_ebur128(out_path)
    return {
        "durationSec": round(len(y) / float(sr), 3),
        "sizeMb": round(os.path.getsize(out_path) / (1024 * 1024), 2),
        "ebuR128": final_ebu,
        "truePeakDbtp": round(tp, 2),
        "audioIntegrity": ai["verdict"],
        "sha256": sha256_file(out_path),
    }

OUT_ROOT = REPO_ROOT / "outputs/exports/DUST_SIGNAL_06_Theme06/Stage1_Rev2_DarkB"
RAW_DIR = OUT_ROOT / "raw_takes"
DATA_DIR = REPO_ROOT / "docs/production-tests/dust_signal_06_data"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_06_rev2_exported"
)
for d in (OUT_ROOT, DATA_DIR, AUD_DIR):
    d.mkdir(parents=True, exist_ok=True)

SELECTIONS = [
    {
        "slot": "A",
        "title": "Dark Valkyrie",
        "outName": "DUST_SIGNAL_06_Rev2_Candidate_A.wav",
        "runId": "ost06_rev2_D1_dark_valkyrie_rework_s14101",
        "bpm": 123.05,
        "key": "D# minor",
        "demucsVocalsDb": -54.89,
        "spectralCentroid30_59sHz": 1961.6,
        "description": (
            "Bit-exact dark rework of T4 from 0:28.24 via Metal yue-edit score_contrastive: keeps T4's sinister dark "
            "sub-bass drop, eerie sci-fi synth siren, heavy power chords & snarling 16th-note Moog sequencer (0:00-0:28.24), "
            "then locks into crushing dark D# minor industrial synth-bass & gritty cyberpunk rock drums with zero bright major lift."
        ),
    },
    {
        "slot": "B",
        "title": "Iron Pulse",
        "outName": "DUST_SIGNAL_06_Rev2_Candidate_B.wav",
        "runId": "ost06_rev2_D2_iron_pulse_dark_seq_Dm_s14102",
        "bpm": 117.45,
        "key": "D# minor",
        "demucsVocalsDb": -85.84,
        "spectralCentroid30_59sHz": 1676.8,
        "description": (
            "Relentless prowling dark 16th-note analog acid/Moog bass sequencer with cold metallic filter sweeps (0:00-0:40), "
            "detonating into heavy palm-muted industrial metal distorted guitar riffs and tight dark rock drums (0:40-1:00)."
        ),
    },
    {
        "slot": "C",
        "title": "Void Protocol",
        "outName": "DUST_SIGNAL_06_Rev2_Candidate_C.wav",
        "runId": "ost06_rev2_D4_void_protocol_cold_workstation_Fm_s14104",
        "bpm": 89.10,
        "key": "C minor / F minor dark modal",
        "demucsVocalsDb": -87.45,
        "spectralCentroid30_59sHz": 1479.0,
        "description": (
            "Cold desolate deep-space sub-drone, eerie high sci-fi synth siren & dark echoing chord stabs (0:00-0:21) -> "
            "metallic industrial percussion breach roll (0:21-0:27) -> icy menacing dark 16th-note industrial bass sequencer "
            "and cold sinister minor workstation synth melody (0:27-1:00)."
        ),
    },
]


def main() -> None:
    manifest = {
        "project": "DUST SIGNAL — Original Game Soundtrack 06 Rev2 (Dark B-Element Stage 1 Candidates)",
        "userFeedbackAddressed": "b 요소를 가지고 다시 3개를 뽑아야겠는데 b는 너무 밝은 느낌이야.",
        "priorCandidateBStatus": "USER_FEEDBACK_TOO_BRIGHT_REWORKED_IN_REV2 (D# major shift at 0:30 replaced with dark minor/Phrygian)",
        "rejectedTakesInRev2": [
            {
                "runId": "ost06_rev2_D3_abyssal_reactor_dark_prog_Cm_s14103",
                "status": "REJECTED_BY_AGENT_EAR_AUDIT",
                "reason": "Stayed on slow ambient synth-horn drone without rhythm/sequencer drive (drums=-54.28 dB).",
            }
        ],
        "candidates": [],
        "subjectiveStatus": "AGENT_AUDITED_USER_UNVERIFIED",
    }

    for sel in SELECTIONS:
        src = RAW_DIR / f"{sel['runId']}.wav"
        dst = OUT_ROOT / sel["outName"]
        stats = master_dark_candidate(src, dst)
        aud = AUD_DIR / f"{dst.stem}.mp3"
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", str(dst), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(aud)],
            check=True,
        )
        entry = {
            **sel,
            "path": str(dst),
            "sourceRawPath": str(src),
            "sourceTokensPath": str(RAW_DIR / f"{sel['runId']}_tokens.csv"),
            "sourceLatentsPath": str(RAW_DIR / f"{sel['runId']}_latents.vae"),
            "sourceRequestPath": str(RAW_DIR / f"{sel['runId']}_request.json"),
            "auditionClip": str(aud),
            **stats,
        }
        manifest["candidates"].append(entry)
        print(
            f"  EXPORTED [Rev2 {sel['slot']}] {dst.name}: dur={stats['durationSec']}s | "
            f"EBU={stats['ebuR128']} | AI={stats['audioIntegrity']} | sha={stats['sha256'][:16]}",
            flush=True,
        )

    out_json = DATA_DIR / "stage1_rev2_dark_b_final3_manifest.json"
    out_json.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()

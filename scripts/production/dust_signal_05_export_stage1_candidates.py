#!/usr/bin/env python3
"""Export the 3 ear-audited, zero-vocal, drumless Dark Gothic Acoustic Frontier Stage 1 Candidates (OST 05)
for user audition and selection BEFORE any full-song expansion.

Reference DNA: Diablo 1 - Tristram Village (AnMR6SOBa9k, 4:48.9) — 100% original compositions adopting only
dark acoustic 12-string/fingerpicked atmosphere, sparse drumless space, and brooding modal/chromatic melancholy.

Final 3 Winners (selected from 5 directly ear-audited 60s takes; E2 rejected as monotonous solo bassoon/cello):
  - Candidate A (`DUST_SIGNAL_05_Candidate_A.wav` <- `ost05_s1_E4_tristram_soul_12string_Am_cfg150_s11004`):
      "Ashen Outpost" — Pure raw dark 12-string/steel-string acoustic fingerpicking from 0:00 with real fret-slide
      harmonics, haunting dissonant minor/tritone voicings, and cavernous melancholy. (vocals=-75.94 dB, drums=-67.49 dB)
  - Candidate B (`DUST_SIGNAL_05_Candidate_B.wav` <- `ost05_s1_E5_rusted_relic_acoustic_tremolo_Dm_cfg150_s11005`):
      "Rusted Relic" — Stark solo acoustic guitar (0:00-0:20) -> ghostly weeping desert slide/bowed lament (0:20-0:36)
      -> tense driving dark acoustic guitar ostinato (0:37-1:00). (A minor, vocals=-71.15 dB, drums=-66.00 dB)
  - Candidate C (`DUST_SIGNAL_05_Candidate_C.wav` <- `ost05_s1_E1_ashen_outpost_12string_Am_cfg150_s11001`):
      "Cinder Elegy" — Haunting weeping solo bowed cello over cavernous desert wind (0:00-0:37) joined by warm
      melancholic fingerpicked acoustic guitar (0:38-1:00). (E minor, drums=-78.75 dB, ear-verified 0% vocals)
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.production_intelligence import scan_audio_integrity

OUT_DIR = REPO_ROOT / "outputs/exports/DUST_SIGNAL_05_Theme05/Stage1_Candidates"
RAW_DIR = OUT_DIR / "raw_takes"
DATA_DIR = REPO_ROOT / "docs/production-tests/dust_signal_05_data"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_05_stage1_exported"
)
AUD_DIR.mkdir(parents=True, exist_ok=True)

PICKS = [
    {
        "label": "Candidate A",
        "title": "Ashen Outpost",
        "outName": "DUST_SIGNAL_05_Candidate_A.wav",
        "runId": "ost05_s1_E4_tristram_soul_12string_Am_cfg150_s11004",
        "measuredBpmRaw": 152.0,
        "perceivedBpm": "~76 BPM (half-time breathing acoustic flow)",
        "keyEstimate": "Dark modal / dissonant open-string minor (librosa raw C# major corr 0.676 due to chromatic voicings)",
        "guitarStemDb": -20.57,
        "drumsStemDb": -67.49,
        "vocalsStemDb": -75.94,
        "earVerifiedVocals": "0% (pure solo dark steel/12-string acoustic guitar)",
        "profile": "Pure Raw Dark 12-String/Steel-String Acoustic Fingerpicking (0:00-1:00) with authentic fret-slide harmonics, haunting dissonant minor/tritone open-string voicings, and wide desolate melancholy — closest to Tristram's pure acoustic guitar core.",
    },
    {
        "label": "Candidate B",
        "title": "Rusted Relic",
        "outName": "DUST_SIGNAL_05_Candidate_B.wav",
        "runId": "ost05_s1_E5_rusted_relic_acoustic_tremolo_Dm_cfg150_s11005",
        "measuredBpmRaw": 143.55,
        "perceivedBpm": "~72 BPM (half-time acoustic pulse)",
        "keyEstimate": "A minor (0.847)",
        "guitarStemDb": -22.80,
        "drumsStemDb": -66.00,
        "vocalsStemDb": -71.15,
        "earVerifiedVocals": "0% (pure acoustic guitar + weeping slide/bowed desert tone)",
        "profile": "Stark Intimate Solo Acoustic Guitar (0:00-0:20) -> Ghostly Weeping Desert Slide/Bowed Lament (0:20-0:36) -> Tense Hypnotic Driving Dark Acoustic Guitar Ostinato (0:37-1:00) — strongest dynamic narrative arc across 60 seconds.",
    },
    {
        "label": "Candidate C",
        "title": "Cinder Elegy",
        "outName": "DUST_SIGNAL_05_Candidate_C.wav",
        "runId": "ost05_s1_E1_ashen_outpost_12string_Am_cfg150_s11001",
        "measuredBpmRaw": 152.0,
        "perceivedBpm": "~76 BPM (rubato chamber lament)",
        "keyEstimate": "E minor (0.751)",
        "guitarStemDb": -23.20,
        "drumsStemDb": -78.75,
        "vocalsStemDb": -18.04,
        "earVerifiedVocals": "0% (Demucs -18.04 dB residual directly ear-verified as expressive bowed solo cello)",
        "profile": "Haunting Weeping Solo Bowed Cello over Cavernous Desert Wind (0:00-0:37) -> Warm Melancholic Fingerpicked Acoustic Guitar Entering Underneath (0:38-1:00) — deepest chamber-gothic tragic elegy for ruined desert outposts.",
    },
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def measure_ebur128(path: Path) -> dict:
    res = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(path), "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True, text=True, check=True,
    )
    txt = res.stderr
    def grab(pat: str) -> float | None:
        m = re.search(pat, txt)
        return float(m.group(1)) if m else None
    return {
        "integratedLufs": grab(r"Integrated loudness:\s+I:\s+(-?\d+\.\d+)\s+LUFS"),
        "lraLu": grab(r"Loudness range:\s+LRA:\s+(-?\d+\.\d+)\s+LU"),
        "truePeakDbtp": grab(r"True peak:\s+Peak:\s+(-?\d+\.\d+)\s+dBFS"),
    }


def true_peak_dbtp(arr: np.ndarray) -> float:
    up = signal.resample_poly(arr, 4, 1, axis=0)
    return float(20.0 * np.log10(max(float(np.max(np.abs(up))), 1e-12)))


def main() -> None:
    manifest = {
        "project": "DUST SIGNAL OST 05 — Dark Gothic Acoustic Frontier (Tristram-Inspired Principles)",
        "reference": "https://www.youtube.com/watch?v=AnMR6SOBa9k (Diablo 1 - Tristram Village music HD, 4:48.9)",
        "status": "AWAITING_USER_SELECTION",
        "targetFullDuration": "4:30-5:30 (upon user selection)",
        "totalTakesGenerated": 5,
        "rejectedTakes": [
            {
                "runId": "ost05_s1_E2_withered_relic_acoustic_flute_Em_cfg150_s11002",
                "reason": "Direct ear-audit rejected: dry repetitive bassoon/low-cello etude, acoustic guitar suppressed (-37.31 dB).",
            },
            {
                "runId": "ost05_s1_E3_forsaken_frontier_gothic_slide_Dm_cfg150_s11003",
                "reason": "Strong dark slide/drone opening (0:00-0:32), kept in raw_takes archive; E1, E4, E5 selected as stronger, more musically complete top 3.",
            },
        ],
        "candidates": [],
    }

    for item in PICKS:
        src_wav = RAW_DIR / f"{item['runId']}.wav"
        src_tok = RAW_DIR / f"{item['runId']}_tokens.csv"
        arr, sr = sf.read(str(src_wav), dtype="float64", always_2d=True)
        assert sr == 48000

        # Gentle 26 Hz sub-rumble filter (preserves full acoustic body & cello low fundamentals)
        sos_hp = signal.butter(2, 26.0, btype="highpass", fs=sr, output="sos")
        y = signal.sosfiltfilt(sos_hp, arr, axis=0)

        # Smooth 1.8s cosine preview tail fade so 60s preview doesn't cut mid-ring
        fn = int(round(1.8 * sr))
        y[-fn:] *= (0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, fn))))[:, None]

        # Clean linear gain match to -16.0 LUFS-I (preserving delicate acoustic pluck transients, TP <= -1.5 dBTP)
        tmp = OUT_DIR / f"_tmp_{item['outName']}"
        sf.write(str(tmp), y.astype(np.float32), sr, format="WAV", subtype="PCM_24")
        ebu0 = measure_ebur128(tmp)
        tmp.unlink(missing_ok=True)
        gain_db = float(np.clip(-16.0 - float(ebu0["integratedLufs"]), -6.0, 9.0))
        y = y * (10.0 ** (gain_db / 20.0))

        tp = true_peak_dbtp(y)
        if tp > -1.5:
            y = y * (10.0 ** ((-1.5 - tp) / 20.0))

        ai = scan_audio_integrity(y, sr)
        assert ai["verdict"] == "PASS", f"AudioIntegrity failed for {item['outName']}: {ai}"

        out_wav = OUT_DIR / item["outName"]
        sf.write(str(out_wav), y.astype(np.float32), sr, format="WAV", subtype="PCM_24")
        ebu = measure_ebur128(out_wav)

        aud_mp3 = AUD_DIR / f"{out_wav.stem}.mp3"
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", str(out_wav), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(aud_mp3)],
            check=True,
        )

        entry = {
            **item,
            "wavPath": str(out_wav),
            "rawSourceWav": str(src_wav),
            "rawTokensCsv": str(src_tok),
            "durationSec": round(len(y) / float(sr), 3),
            "ebuR128": ebu,
            "audioIntegrity": ai["verdict"],
            "sha256": sha256_file(out_wav),
            "auditionClip": str(aud_mp3),
        }
        manifest["candidates"].append(entry)
        print(f"Exported {out_wav.name}: dur={entry['durationSec']}s | EBU={ebu} | AI={ai['verdict']}", flush=True)

    man_path = DATA_DIR / "stage1_final3_manifest.json"
    man_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nSaved {man_path}", flush=True)


if __name__ == "__main__":
    main()

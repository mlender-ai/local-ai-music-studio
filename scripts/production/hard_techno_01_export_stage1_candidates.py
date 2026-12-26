#!/usr/bin/env python3
"""HardTechno_01 — Club-Master & Export Top 3 Siren Hard Techno Stage 1 Candidates.

Reference DNA (`026Qn5Fsn-Q` — Brodinski feat. Louisahhh!!! — Nobody Rules The Streets):
  - subVsMid = +8.49 dB, bass - other = +10.84 dB, drums - other = +12.74 dB, 4-bar motif sim = 0.848
  - User Direction: "사이렌소리가 들리는 하드 테크노 곡 후보 3개 뽑아봐 중독적으로 가사없는걸로 단어정도만 들리게"

Top 3 Ear-Selected & Quantitatively Audited Candidates (from 10 total takes across R1 + R2):
  - Candidate A (S5 — Bunker Siren 144, 143.55 BPM, G minor, subVsMid=+7.39 dB, AI=PASS):
      Unmistakable two-tone electronic rave siren / emergency alarm hook (0:05-1:00) + screaming pitch-up
      siren riser (0:39-0:44) + crushing heavy-sub 143.55 BPM hard techno drop (0:45-1:00), 100% zero lyrics.
  - Candidate B (R3 — Klaxon Warning 144, 143.55 BPM, D# minor/modal, subVsMid=+8.15 dB, sim4=0.959, vocAct=1.7%):
      Massive warehouse air-raid bunker klaxon blasts (0:00-0:15, 0:53-1:00) + echoing cold robotic single
      word "WARNING..." (0:03, 0:10) + frantic 143.55 BPM acid-stutter buildup slamming into a locked heavy drop.
  - Candidate C (R4 — Sub Siren Pulse 144, 143.55 BPM, G minor/modal, subVsMid=+11.82 dB, sim4=0.904, AI=PASS):
      Sweeping dark warehouse siren intro (0:00-0:05) -> ultra-addictive hypnotic bouncing dark acid-alarm
      riff -> subwoofer-earthquake (+11.82 dB) 143.55 BPM industrial hard techno stomp with siren sweep risers.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from scripts.production.go_loco_01_export_stage1_candidates import master_club_candidate

OUT_ROOT = REPO_ROOT / "outputs/exports/HardTechno_01_Siren/Stage1_Candidates"
RAW_DIR = OUT_ROOT / "raw_takes"
DATA_DIR = REPO_ROOT / "docs/production-tests/ref_hard_techno_01_data"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/hard_techno_01_exported"
)
for d in (OUT_ROOT, DATA_DIR, AUD_DIR):
    d.mkdir(parents=True, exist_ok=True)

SELECTIONS = [
    {
        "slot": "A",
        "title": "Bunker Siren 144",
        "outName": "HardTechno_01_Candidate_A.wav",
        "runId": "ht01_s5_bunker_alarm_145_Dm_s17005",
        "bpm": 143.55,
        "key": "G minor",
        "subVsMidDb": 7.39,
        "bassMinusOtherDb": 4.16,
        "motif4BarSim": 0.811,
        "vocalActivePct": 0.0,
        "vocalCue": "None (100% pure instrumental rave siren lead)",
        "lowShelfDb": 0.0,
        "description": (
            "Unmistakable two-tone electronic rave siren / air-raid alarm lead hook (0:05-0:32) building through "
            "a screaming rising-pitch alarm riser (0:39-0:44) into a crushing 143.55 BPM heavy-sub hard techno drop "
            "(subVsMid=+7.39 dB) where the siren hook slices right over the distorted kick & sub-bass, zero lyrics."
        ),
    },
    {
        "slot": "B",
        "title": "Klaxon Warning 144",
        "outName": "HardTechno_01_Candidate_B.wav",
        "runId": "ht01_r3_bunker_klaxon_warning_146_Fm_s17103",
        "bpm": 143.55,
        "key": "D# minor / modal",
        "subVsMidDb": 8.15,
        "bassMinusOtherDb": 7.39,
        "motif4BarSim": 0.959,
        "vocalActivePct": 1.7,
        "vocalCue": "Single echoing cold robotic word 'Warning' (0:03, 0:10)",
        "lowShelfDb": 0.0,
        "description": (
            "Dark Berlin bunker air-raid klaxon horn blasts (0:00-0:15) paired with cold echoing single-word "
            "'WARNING...' cues (0:03, 0:10) -> relentless 143.55 BPM acid-industrial stutter & alarm sweep riser -> "
            "massive chest-crushing locked warehouse hard techno drop (subVsMid=+8.15 dB, sim4=0.959) with klaxon return (0:53)."
        ),
    },
    {
        "slot": "C",
        "title": "Sub Siren Pulse 144",
        "outName": "HardTechno_01_Candidate_C.wav",
        "runId": "ht01_r4_dub_alarm_alert_144_Gm_s17104",
        "bpm": 143.55,
        "key": "G minor / D# modal",
        "subVsMidDb": 11.82,
        "bassMinusOtherDb": 6.36,
        "motif4BarSim": 0.904,
        "vocalActivePct": 0.0,
        "vocalCue": "None (pure sweeping siren + bouncing dark synth-alarm hook)",
        "lowShelfDb": 0.0,
        "description": (
            "Sweeping dark warehouse siren opener (0:00-0:05) straight into an ultra-addictive hypnotic bouncing "
            "dark acid-alarm motif -> subwoofer-earthquake (+11.82 dB sub-vs-mid) 143.55 BPM pounding industrial "
            "hard techno stomp (0:14-1:00) with sweeping siren transitions (0:27, 0:52), zero lyrics."
        ),
    },
]


def main() -> None:
    manifest = {
        "project": "HardTechno_01_Siren — Stage 1 Siren Hard Techno Candidates",
        "reference": {
            "youtubeId": "026Qn5Fsn-Q",
            "title": "BROMANCE #3 - BRODINSKI FEAT. LOUISAHHH!!! - Nobody Rules The Streets",
            "bpm": 127.84,
            "subVsMidDb": 8.49,
            "bassMinusOtherDb": 10.84,
            "motif4BarSim": 0.848,
        },
        "userRequest": "사이렌소리가 들리는 하드 테크노 곡 후보 3개 뽑아봐 중독적으로 가사없는걸로 단어정도만 들리게",
        "rejectedAndRunnerUpTakes": [
            {"runId": "ht01_s1_street_siren_138_Am_s17001", "status": "REJECTED", "reason": "Addictive 136 BPM groove but no real siren + brief vocalise intro."},
            {"runId": "ht01_s2_airraid_rumble_144_Fm_s17002", "status": "RUNNER_UP", "reason": "Cool 'Warning' + drop, but lighter subVsMid (+2.92 dB) & softer banshee/flute opening vs S5/R3/R4."},
            {"runId": "ht01_s3_acid_klaxon_142_Em_s17003", "status": "REJECTED", "reason": "No sub-bass (-31.07 dB subVsMid) and distorted horn noise without kick."},
            {"runId": "ht01_s4_dub_siren_stomp_140_Gm_s17004", "status": "REJECTED", "reason": "Exotic/operatic vocal wailing 0:00-0:26 triggered by 'wailing' prompt word."},
            {"runId": "ht01_s6_midnight_patrol_136_Am_s17006", "status": "REJECTED", "reason": "Choral female vocalise intro 0:00-0:08 and missing siren."},
            {"runId": "ht01_r1_police_siren_lockdown_142_Am_s17101", "status": "REJECTED", "reason": "Female vocalise 0:00-0:12 before techno rhythm."},
            {"runId": "ht01_r2_street_alarm_danger_138_Am_s17102", "status": "RUNNER_UP", "reason": "Great 136 BPM Brodinski-style acid groove + 'Danger.' cue (+7.00 dB sub), but acid-riff led rather than unmistakable siren."},
        ],
        "candidates": [],
        "subjectiveStatus": "AGENT_AUDITED_USER_UNVERIFIED",
    }

    for sel in SELECTIONS:
        src = RAW_DIR / f"{sel['runId']}.wav"
        dst = OUT_ROOT / sel["outName"]
        stats = master_club_candidate(src, dst, low_shelf_db=sel["lowShelfDb"])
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
            f"  EXPORTED [HardTechno {sel['slot']}] {dst.name}: dur={stats['durationSec']}s | "
            f"EBU={stats['ebuR128']} | TP={stats['truePeakDbtp']} dBTP | AI={stats['audioIntegrity']} | sha={stats['sha256'][:16]}",
            flush=True,
        )

    out_json = DATA_DIR / "stage1_hard_techno_final3_manifest.json"
    out_json.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()

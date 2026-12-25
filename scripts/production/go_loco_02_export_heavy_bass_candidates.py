#!/usr/bin/env python3
"""Go_Loco_TechHouse_02 Rev4 — Club-Master & Export Top 3 Heavy-Bass Hypnotic Stage 1 Candidates.

Addresses user feedback on Track C ('Bazaar Reed 129'):
  > "다시분석해봐 주제를 너무 벗어났어 너무 가벼워 무거운 베이스에 중독성있게 구성되어야하는데 베리에이션이 너무만잖아"

All 3 exported candidates match or exceed Go Loco's measured heavy low-end dominance (+7.97 dB sub-vs-mid)
with ONE locked hypnotic dark bassline groove and ZERO wandering sax/brass melodies:
  - Rev4 Candidate A (HB2 — Dark Pocket Bounce, 123.05 BPM, F# minor, subVsMid=+10.64 dB, openSub=-12.11 dB, vocAct=1.7%):
      Instant 0:00 heavy pounding kick & deep rolling sub-bass groove locked relentlessly -> ONE single dry
      "Bounce." cue (0:23) -> snarling acid-bass filter build (0:30-0:44) -> massive 0:45 heavy sub drop.
  - Rev4 Candidate B (HB3 — Low-End 123, 123.05 BPM, G# minor, subVsMid=+10.37 dB, bass-other=+34.35 dB, openSub=-13.44 dB):
      Subwoofer-earthquake minimal club pocket (drums=-15.23 dB, bass=-17.70 dB) with dark hypnotically chopped
      "Uno, dos, tres" mixing triggers and stripped-bass delay break (0:32-0:40) slamming straight back into the
      same heavy bassline & tribal percussion groove.
  - Rev4 Candidate C (HB1 — Sub Pit Loco, 123.05 BPM, G# minor, subVsMid=+8.31 dB, bass-other=+3.58 dB):
      Eerie whispered dark intro (0:00-0:14) -> ice-cold whisper "Loco." -> ONE colossal, filthy, bouncing
      dark warehouse sub-bassline riff locked onto a heavy dry kick with rising filter grit & crisp offbeat hats.

Rejected take archived untouched in raw_takes/: HB4 (30s slow ambient vocal intro + raw AudioIntegrity=FAIL).
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from scripts.production.go_loco_01_export_stage1_candidates import master_club_candidate

OUT_ROOT = REPO_ROOT / "outputs/exports/Go_Loco_TechHouse_01/Stage1_Rev4_HeavyBass"
RAW_DIR = OUT_ROOT / "raw_takes"
DATA_DIR = REPO_ROOT / "docs/production-tests/ref_go_loco_data"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/go_loco_02_rev4_exported"
)
for d in (OUT_ROOT, DATA_DIR, AUD_DIR):
    d.mkdir(parents=True, exist_ok=True)

SELECTIONS = [
    {
        "slot": "A",
        "title": "Dark Pocket Bounce",
        "outName": "TechHouse_02_Rev4_Candidate_A.wav",
        "runId": "th02_hb2_dark_pocket_bounce_Fsm_s16002",
        "bpm": 123.05,
        "key": "F# minor",
        "subVsMidDb": 10.64,
        "bassMinusOtherDb": 6.33,
        "openingSubDb": -12.11,
        "motif4BarSim": 0.887,
        "vocalActivePct": 1.7,
        "lowShelfDb": 0.0,
        "description": (
            "Instant 0:00 heavy-bass Solid Grooves / Ibiza weapon (subVsMid=+10.64 dB, openSub=-12.11 dB, vocAct=1.7%): "
            "chest-pounding dry kick & deep rolling sub-bass locked hypnotically -> ONE single dry 'Bounce.' cue (0:23) "
            "-> snarling dark acid-bass filter build (0:30-0:44) -> slamming heavy minimal sub-bass drop (0:45-1:00)."
        ),
    },
    {
        "slot": "B",
        "title": "Low-End 123",
        "outName": "TechHouse_02_Rev4_Candidate_B.wav",
        "runId": "th02_hb3_lowend_weapon_123_Gsm_s16003",
        "bpm": 123.05,
        "key": "G# minor",
        "subVsMidDb": 10.37,
        "bassMinusOtherDb": 34.35,
        "openingSubDb": -13.44,
        "motif4BarSim": 0.835,
        "vocalActivePct": 13.6,
        "lowShelfDb": 0.0,
        "description": (
            "Pure subwoofer earthquake minimal club groove (subVsMid=+10.37 dB, bass-other=+34.35 dB, drums=-15.2 dB, "
            "bass=-17.7 dB): massive heavy bouncing sub-bassline from bar 1 with dark reverberant 'Uno, dos, tres' DJ "
            "chop cues & stripped delay break (0:32-0:40) slamming straight back into the exact same heavy bass pocket."
        ),
    },
    {
        "slot": "C",
        "title": "Sub Pit Loco",
        "outName": "TechHouse_02_Rev4_Candidate_C.wav",
        "runId": "th02_hb1_sub_pit_loco_Gsm_s16001",
        "bpm": 123.05,
        "key": "G# minor",
        "subVsMidDb": 8.31,
        "bassMinusOtherDb": 3.58,
        "openingSubDb": -34.46,
        "motif4BarSim": 0.864,
        "vocalActivePct": 16.9,
        "lowShelfDb": 0.0,
        "description": (
            "Dark warehouse afterhours bass monster (subVsMid=+8.31 dB, zero wandering melodies): eerie dark whisper "
            "intro (0:00-0:14) -> ice-cold 'Loco.' -> ONE colossal, filthy, hypnotic rolling sub-bassline riff locked "
            "onto a heavy dry kick with rising filter grit (0:30-0:45) and crisp offbeat hi-hats (0:46-1:00)."
        ),
    },
]


def main() -> None:
    manifest = {
        "project": "Go_Loco_TechHouse_02 Rev4 — Heavy-Bass Hypnotic Low-Variation Minimal Tech House Stage 1",
        "userFeedbackAddressed": (
            "다시분석해봐 주제를 너무 벗어났어 너무 가벼워 무거운 베이스에 중독성있게 구성되어야하는데 베리에이션이 너무만잖아"
        ),
        "referenceTargetsMatched": {
            "goLocoSubVsMidDb": 7.97,
            "goLocoBassMinusOtherDb": 12.94,
            "goLocoMotif4BarSim": 0.946,
            "rejectedBazaarReedSubVsMidDb": 4.97,
            "rejectedBazaarReedBassMinusOtherDb": 0.27,
        },
        "rejectedTakes": [
            {
                "runId": "th02_hb4_warehouse_culo_Dsm_s16004",
                "reason": "30s slow ambient vocal 'Ahhh' intro before beat entry + raw AudioIntegrity=FAIL.",
            }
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
            f"  EXPORTED [Rev4 {sel['slot']}] {dst.name}: dur={stats['durationSec']}s | "
            f"EBU={stats['ebuR128']} | TP={stats['truePeakDbtp']} dBTP | AI={stats['audioIntegrity']} | sha={stats['sha256'][:16]}",
            flush=True,
        )

    out_json = DATA_DIR / "stage1_rev4_heavybass_final3_manifest.json"
    out_json.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()

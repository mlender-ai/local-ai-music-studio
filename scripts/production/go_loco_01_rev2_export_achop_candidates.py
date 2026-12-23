#!/usr/bin/env python3
"""Go_Loco_TechHouse_01 Rev2 — Club-Master & Export Top 3 Pure Word-Chop DJ Tech-House Candidates.

Addresses user feedback:
  > "a로 다시 후보 3개. 피드백은 가사가 없어. 그냥 단어의 조합이야 링크 다시 들어봐.
  >  가사가없어. 제일중요해 가사가없어. 단어의 조합 챠핑 ,믹싱, 보컬은 하나의 믹싱요소야 .
  >  꼴로 세뇨리따, 로꼬 , 바운스, 우노또뜨레스 이런 단어들로만 조합해봐 후보 3개 다시 ."

All 3 exported candidates have ZERO sentence lyrics / ZERO storytelling — ONLY chopped & stuttered
club trigger words ("Culo", "Señorita", "Loco", "Bounce", "Uno, dos, tres", "Dale") mixed as a
percussive DJ instrument over pounding club kicks, rolling sub-bass & Balkan/Latin sax/synth hooks:
  - Rev2 Candidate A (R2 — Señorita Bounce): Dirty bouncing sax opener + whisper-chopped "Señorita /
      se-se-señorita / bounce" + "Uno, dos, tres / Culo / Loco" -> slamming minimal tech-house bassline
      drop (0:31) with groove-locked "Uno, dos, tres / Culo Señorita Loco" & sax stabs.
  - Rev2 Candidate B (R4 — Bazaar Chop Drop, 129.2 BPM): Explosive stuttered vocal-chop riser -> slamming
      129.2 BPM kick + "Bounce / Uno, dos, tres / Lo-lo-loco" + funky Balkan/Latin sax & horn riff ->
      huge snare + vocal-stutter build ("ba-ba-ba-ba-BRRR!") -> devastating peak-hour Ibiza club drop!
  - Rev2 Candidate C (R3 — Culo Fuego Chop, 123.05 BPM): Hypnotic dark underground club weapon —
      "Culo cu-cu-culo / Uno, dos, tres!" -> snarling dark Balkan/acid bass groove + relentless Latin
      conga & hi-hat pocket + ultra-minimal "Loco bounce / Señorita dale bounce" DJ vocal triggers.

Runner-up archived untouched in raw_takes/: R1 (thin sub-bass: bass=-77.91 dB, centroid=4499 Hz).
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from scripts.production.go_loco_01_export_stage1_candidates import master_club_candidate

OUT_ROOT = REPO_ROOT / "outputs/exports/Go_Loco_TechHouse_01/Stage1_Rev2_AChop"
RAW_DIR = OUT_ROOT / "raw_takes"
DATA_DIR = REPO_ROOT / "docs/production-tests/ref_go_loco_data"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/go_loco_01_rev2_exported"
)
for d in (OUT_ROOT, DATA_DIR, AUD_DIR):
    d.mkdir(parents=True, exist_ok=True)

SELECTIONS = [
    {
        "slot": "A",
        "title": "Señorita Bounce",
        "outName": "TechHouse_01_Rev2_Candidate_A.wav",
        "runId": "th01_rev2_R2_senorita_bounce_Fsm_s15102",
        "bpmAudited": "~129 BPM (4-on-the-floor club pocket; librosa 3/4 sub-harmonic=99.38)",
        "key": "F# minor",
        "lowShelfDb": 1.0,
        "description": (
            "Zero-lyric DJ club weapon: dirty bouncing sax-riff opener + whisper-chopped 'Señorita / se-se-señorita / "
            "bounce, bounce' + 'Uno, dos, tres / Culo / Lo-lo-loco' -> slamming minimal tech-house bassline drop (0:31) "
            "riding groove-locked 'Uno, dos, tres / Culo Señorita Loco' chops and exotic sax stabs."
        ),
    },
    {
        "slot": "B",
        "title": "Bazaar Chop Drop",
        "outName": "TechHouse_01_Rev2_Candidate_B.wav",
        "runId": "th01_rev2_R4_bazaar_chop_drop_Em_s15104",
        "bpmAudited": "129.2 BPM",
        "key": "E minor / A modal",
        "lowShelfDb": 0.5,
        "description": (
            "Peak-hour Ibiza mainstage chop weapon (129.2 BPM): explosive stuttered vocal-chop riser -> pounding kick + "
            "'Bounce / Uno, dos, tres / Lo-lo-loco' + funky Balkan/Latin sax & horn riff -> accelerating snare + vocal "
            "stutter roll ('ba-ba-ba-ba-BRRR!') into a massive 0:51 club drop."
        ),
    },
    {
        "slot": "C",
        "title": "Culo Fuego Chop",
        "outName": "TechHouse_01_Rev2_Candidate_C.wav",
        "runId": "th01_rev2_R3_culo_fuego_chop_Dm_s15103",
        "bpmAudited": "123.05 BPM",
        "key": "D# minor / Phrygian",
        "lowShelfDb": 1.6,
        "description": (
            "Dark hypnotic underground minimal tech house (123.05 BPM): 'Culo, cu-cu-culo / Uno, dos, tres!' -> "
            "snarling dark acid-Balkan synth-bass hook + relentless Latin congas & crisp hi-hats + ultra-minimal "
            "'Loco bounce / Señorita dale bounce' DJ vocal triggers (vocals=-36.12 dB)."
        ),
    },
]


def main() -> None:
    manifest = {
        "project": "Go_Loco_TechHouse_01 Rev2 — Candidate A-Style Pure Chopped-Word DJ Tech House (Zero Sentence Lyrics)",
        "userFeedbackAddressed": (
            "a로 다시 후보 3개. 피드백은 가사가 없어. 그냥 단어의 조합이야. "
            "단어의 조합 챠핑, 믹싱, 보컬은 하나의 믹싱요소야. 꼴로 세뇨리따, 로꼬, 바운스, 우노또뜨레스."
        ),
        "runnerUpNotExported": [
            {
                "runId": "th01_rev2_R1_uno_dos_tres_loco_Gsm_s15101",
                "reason": "Clean chopped words but lacked sub-bass weight (Demucs bass=-77.91 dB, centroid=4499 Hz); R2/R4/R3 all delivered pounding low-end and massive club drops.",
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
            f"  EXPORTED [Rev2 {sel['slot']}] {dst.name}: dur={stats['durationSec']}s | "
            f"EBU={stats['ebuR128']} | TP={stats['truePeakDbtp']} dBTP | AI={stats['audioIntegrity']} | sha={stats['sha256'][:16]}",
            flush=True,
        )

    out_json = DATA_DIR / "stage1_rev2_achop_final3_manifest.json"
    out_json.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()

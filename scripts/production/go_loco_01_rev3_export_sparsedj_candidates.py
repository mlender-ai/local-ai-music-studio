#!/usr/bin/env python3
"""Go_Loco_TechHouse_01 Rev3 — Club-Master & Export Top 3 Sparse-Cue Instrumental-First Ibiza Tech House Candidates.

Addresses user feedback on Rev2:
  > "아니 가사를 어쩌다가 한번나와야지 뭘 계속갖다붙히고 있냐 그리고 그리고 가사처럼이어붙혀서 얘기하잖아. ㅡㅡ
  >  가끔나오게해야지 더 이상하잖아. 왜이렇게 빡빡하게 보이스를넣을려고하냐고 다시 후보 세개 다시 뽑아"

All 3 exported candidates are 85-98% PURE INSTRUMENTAL IBIZA CLUB TECH HOUSE (pounding kicks, deep rolling
sub-bass, Latin percussion & explosive Balkan/Latin sax/reed/brass hooks) with ONLY ultra-sparse, occasional
isolated vocal drop cues / textures — ZERO chained words, ZERO sentences, ZERO nonstop vocal chatter:
  - Rev3 Candidate A (V1 — Loco Sax Groove, E minor, vocAct=1.7%):
      Dirty hypnotic Balkan/Latin saxophone hook over tight rolling minimal tech-house groove & shakers,
      punctuated ONLY by a rare isolated dry "Loco" drop cue (0:14, 0:59) before the 0:45 club drop.
  - Rev3 Candidate B (V2 — Señorita Tribal Drop, F# minor, 123 BPM, vocAct=1.7%):
      Tribal Latin percussion roll -> single isolated "Señorita (ta-ta-ta delay chop)" (0:03) -> sharp Latin
      horn stabs & rolling tribal congas -> single isolated "Uno, dos, tres (tres-tres delay chop)" (0:31) ->
      filthy minimal sub-bass & horn club drop (0:45-1:00).
  - Rev3 Candidate C (V3 — Bazaar Reed 129, 129.2 BPM, D# minor/modal, pure club drop 0:24-1:00):
      Sultry solo Middle-Eastern/Balkan clarinet/sax intro (0:00-0:07) -> deep tribal Latin congas & subtle
      wordless vocal hum texture (0:07-0:16) -> staccato Latin brass buildup -> 36 straight seconds of slamming
      129.2 BPM rolling tech-house kick, sub-bass & brass/reed club drop with ZERO vocal clutter.

Runner-up archived untouched in raw_takes/: V4 (Uno Dos Tres Elrow drop; lighter bass=-27.26 dB & big-room synth build).
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from scripts.production.go_loco_01_export_stage1_candidates import master_club_candidate

OUT_ROOT = REPO_ROOT / "outputs/exports/Go_Loco_TechHouse_01/Stage1_Rev3_SparseDJ"
RAW_DIR = OUT_ROOT / "raw_takes"
DATA_DIR = REPO_ROOT / "docs/production-tests/ref_go_loco_data"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/go_loco_01_rev3_exported"
)
for d in (OUT_ROOT, DATA_DIR, AUD_DIR):
    d.mkdir(parents=True, exist_ok=True)

SELECTIONS = [
    {
        "slot": "A",
        "title": "Loco Sax Groove",
        "outName": "TechHouse_01_Rev3_Candidate_A.wav",
        "runId": "th01_rev3_V1_balkan_sax_loco_Gsm_s15201",
        "bpmAudited": "~125 BPM (4-on-the-floor club pocket; librosa 2/3 sub-harmonic=83.35)",
        "key": "E minor",
        "vocalActivePct": 1.7,
        "lowShelfDb": 1.2,
        "description": (
            "98% pure instrumental Ibiza club groove (vocAct=1.7%): dirty Balkan/Latin saxophone hook over tight "
            "rolling minimal tech-house kick, sub-bass & Latin shakers, punctuated ONLY by a single rare dry 'Loco' "
            "cue (0:14, 0:59) and an explosive 0:45 sax club drop."
        ),
    },
    {
        "slot": "B",
        "title": "Señorita Tribal Drop",
        "outName": "TechHouse_01_Rev3_Candidate_B.wav",
        "runId": "th01_rev3_V2_senorita_horn_Fsm_s15202",
        "bpmAudited": "123.05 BPM",
        "key": "F# minor",
        "vocalActivePct": 1.7,
        "lowShelfDb": 0.8,
        "description": (
            "Ultra-sparse Solid Grooves / Ibiza DJ weapon (vocAct=1.7%): tribal Latin percussion roll -> single "
            "isolated 'Señorita' delay chop (0:03) -> sharp Latin horn stabs & rolling tribal congas -> single "
            "isolated 'Uno, dos, tres' delay chop (0:31) -> filthy minimal sub-bass & horn club drop (0:45-1:00)."
        ),
    },
    {
        "slot": "C",
        "title": "Bazaar Reed 129",
        "outName": "TechHouse_01_Rev3_Candidate_C.wav",
        "runId": "th01_rev3_V3_culo_minimal_Dm_s15203",
        "bpmAudited": "129.2 BPM",
        "key": "D# Phrygian / modal",
        "vocalActivePct": 15.3,
        "lowShelfDb": 1.3,
        "description": (
            "Slamming 129.2 BPM underground Balkan-Latin club drop: exotic solo Middle-Eastern reed/sax intro "
            "(0:00-0:07) -> tribal congas & brief wordless vocal hum texture (0:07-0:16) -> staccato Latin brass "
            "buildup -> 36 straight seconds of pounding 129.2 BPM tech-house kick, bassline & brass/reed drop."
        ),
    },
]


def main() -> None:
    manifest = {
        "project": "Go_Loco_TechHouse_01 Rev3 — Instrumental-First Ibiza Tech House with Ultra-Sparse Isolated DJ Cues",
        "userFeedbackAddressed": (
            "가사를 어쩌다가 한번 나와야지 계속 갖다 붙히고 이어붙혀 얘기하면 이상함. "
            "가끔 나오게 해야지 보이스를 빡빡하게 넣지 말고 후보 세개 다시 뽑기."
        ),
        "runnerUpNotExported": [
            {
                "runId": "th01_rev3_V4_uno_dos_tres_sax_Em_s15204",
                "reason": "Clean sparse 'Uno, dos, tres' opener & brass break, but 0:15-0:45 leaned toward big-room synth build with lighter bass (-27.26 dB); V1/V2/V3 stayed pure underground Ibiza tech house.",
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
            f"  EXPORTED [Rev3 {sel['slot']}] {dst.name}: dur={stats['durationSec']}s | "
            f"EBU={stats['ebuR128']} | TP={stats['truePeakDbtp']} dBTP | AI={stats['audioIntegrity']} | sha={stats['sha256'][:16]}",
            flush=True,
        )

    out_json = DATA_DIR / "stage1_rev3_sparsedj_final3_manifest.json"
    out_json.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()

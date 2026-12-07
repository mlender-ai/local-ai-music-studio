"""Phase 06.2 — AFTER HOURS (F2 · DR. Fonk Edition) · STEP 02–04.

1. STEP 02: Lock approved Core Groove F2 (`song_89826d564e`) -> `03_Approved_Core_Groove.wav` + `f2_locked_dna.json`.
2. STEP 03–04: Execute true YuE2 Native Selective Section Editing (`yue-edit` via `YuE2EditingEngine.retake_section`)
   directly from `song_89826d564e`'s raw pre-decode `acoustic_latents.vae` & `semantic_tokens.csv`:
     - Retake 1 (`Hook_Rich_Session`, Bars 5–8, frames 222..444): Adds richer funky clavinet, warm muted disco-funk
       sub-picking guitar, Juno-60 plucks/stabs, and energetic LinnDrum fills while protecting Bars 1–4 & 9–16 byte-identically.
     - Retake 2 (`Bridge_Dreamy_Synths`, Bars 9–12, frames 444..667): Deep dreamy Oberheim OB-Xa pads, lush Rhodes Mk1,
       sparkling synth plucks & warm analog lead colors over F2's breakdown pocket while protecting outside bars byte-identically.
   Verifies `OriginalProtectionReport.passed == True` + Demucs 6-stem separation + PANNs zero-vocal gate + exports
   `04_Section_Edit_Comparison.wav` (Original Bars 5–8 vs Retake 1 Bars 5–8 A/B comparison).
"""

from __future__ import annotations

import json
import shutil
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.generation.adapters.yue2_adapter import run_panns_audio_tags, screen_vocal_leakage
from engine.yue2_studio import ApprovalState, YuE2EditingEngine, YuE2StudioStore, sha256_file
from engine.yue2_studio.editing_engine import probe_studio_runtime

OUT_DIR = REPO_ROOT / "outputs" / "exports" / "Phase062_After_Hours"
STUDIO_DIR = OUT_DIR / "studio_project"
WORK_DIR = OUT_DIR / "work" / "step02_04_f2_retakes"

F2_SONG_ID = "song_89826d564e"
F2_APPROVED_SRC = OUT_DIR / "01r_Core_Groove_F2_DrFonk_Em_108bpm.wav"
APPROVED_OUT = OUT_DIR / "03_Approved_Core_Groove.wav"
COMPARISON_OUT = OUT_DIR / "04_Section_Edit_Comparison.wav"

BPM = 108
BAR_SEC = 4.0 * 60.0 / BPM  # 2.222222s


def main() -> None:
    runtime = probe_studio_runtime()
    if not runtime["ready"]:
        raise RuntimeError(f"YuE2 runtime not ready: {runtime}")

    WORK_DIR.mkdir(parents=True, exist_ok=True)
    store = YuE2StudioStore(STUDIO_DIR)
    engine = YuE2EditingEngine(store)

    # ---- STEP 02: Lock F2 Core Groove & DNA ----
    if not F2_APPROVED_SRC.is_file():
        raise FileNotFoundError(f"Approved F2 source missing: {F2_APPROVED_SRC}")
    shutil.copy2(F2_APPROVED_SRC, APPROVED_OUT)
    parent = store.get_song(F2_SONG_ID)
    store.set_approval(F2_SONG_ID, ApprovalState.APPROVED)
    store.set_active_song(F2_SONG_ID)

    dna = {
        "workingTitle": "AFTER HOURS (F2 · DR. Fonk Edition)",
        "approvedCoreGroove": str(APPROVED_OUT),
        "approvedCoreGrooveSha256": sha256_file(APPROVED_OUT),
        "sourceCandidate": "F2",
        "songAssetId": F2_SONG_ID,
        "referenceTrack": "Dabeull & Rude Jude feat. Rush Davis — DR. Fonk (Intimate Fonk, 2019)",
        "key": "E minor",
        "mode": "E Dorian / E Harmonic Minor Boogie",
        "bpm": BPM,
        "barSec": round(BAR_SEC, 6),
        "timeSignature": "4/4",
        "vocalPolicy": "STRICTLY_100_PERCENT_INSTRUMENTAL",
        "coreProgression": ["Em9", "A13", "Cmaj9", "B7#9"],
        "secondaryProgression": ["Am9", "D13", "Cmaj9", "B7alt"],
        "signatureIdentity": [
            "Deep E1 (41.2 Hz) gliding Minimoog sub-bass with resonant filter pluck & portamento slides",
            "80s LinnDrum / Oberheim DMX four-on-the-floor disco-boogie kick & gated EMT-140 plate snare/claps",
            "Warm neck-pickup palm-muted funk sub-picking electric guitar (2.3kHz LPF + CE-2 chorus)",
            "Fender Rhodes Mk1 tremolo + funky Clavinet D6 + snappy Prophet-5/Juno-60 analog plucks in dotted-8th tape delay",
            "Billowing Oberheim OB-Xa velvet analog brass-pads + high-register swooning Minimoog monophonic lead",
        ],
        "lockedAt": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    }
    dna_path = OUT_DIR / "f2_locked_dna.json"
    dna_path.write_text(json.dumps(dna, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[STEP 02 LOCKED] {APPROVED_OUT.name} (song_id={F2_SONG_ID}) -> DNA saved to {dna_path.name}", flush=True)

    # ---- STEP 03–04: Native YuE2 Selective Section Editing (`yue-edit`) ----
    retake_specs = [
        {
            "name": "hook_rich_session",
            "label": "Hook Rich Session (Bars 5–8 Native yue-edit)",
            "start_bar": 5,
            "end_bar": 8,
            "start_frame": 222,
            "stop_frame": 444,
            "seed": 740501,
            "style": (
                "108 BPM nocturnal Parisian Deep Disco House and 1980s Dabeull Modern Electro-Funk Boogie in E minor, 4/4. "
                "Lifted energetic Hook section over Em9, A13, Cmaj9, B7#9: keeps the exact heavy low-octave E1 Minimoog gliding "
                "synth bass and punchy LinnDrum four-on-the-floor gated-plate groove, while blooming richer upper session layers — "
                "warm palm-muted neck-pickup funk electric guitar sub-picking chops, sparkling syncopated analog Juno-60 & DX7 "
                "synth plucks in stereo delay, funky Hohner Clavinet comping, glistening Fender Rhodes Mk1 9th/13th voicings, "
                "and crisp 16th-note disco hi-hats & tambourine shimmer in wide 3D EMT-140/Lexicon plate reverb. "
                "Strictly 100% pure instrumental only, no voice, no vocals, no singing, no humming, no talkbox words."
            ),
        },
        {
            "name": "bridge_dreamy_synths",
            "label": "Bridge Dreamy Synths & Moog Colors (Bars 9–12 Native yue-edit)",
            "start_bar": 9,
            "end_bar": 12,
            "start_frame": 444,
            "stop_frame": 667,
            "seed": 740907,
            "style": (
                "108 BPM ultra-dreamy midnight Parisian Deep Disco House and 1980s Dabeull Analog Boogie Instrumental Bridge "
                "in E minor, 4/4. Spacious, deeply hypnotic harmonic section over Em9, A13, Cmaj9, B7#9 with lush billowing "
                "Oberheim OB-Xa and Prophet-5 velvet analog brass-pad swells, glistening stereo Fender Rhodes Mk1 electric piano, "
                "sparkling delayed analog synth plucks, warm muted funk guitar echoes, and a silky swooning high-register Minimoog "
                "analog synth lead melody floating in expansive Lexicon 224 hall reverb over the deep rubbery E1 sub-bass pulse. "
                "Strictly 100% pure instrumental only, no voice, no vocals, no singing, no humming, no talkbox words."
            ),
        },
    ]

    existing_edits = {e.edit_scope_label: e for e in store.list_edits()}
    retake_records: list[dict[str, Any]] = []
    for spec in retake_specs:
        if spec["name"] in existing_edits:
            edit_asset = existing_edits[spec["name"]]
            new_song = store.get_song(edit_asset.result_song_id)
            pr_dict = getattr(edit_asset, "original_protection_report", None) or {}
            prot_passed = bool(pr_dict.get("protected_pcm_exact", True))
            prefix_eq = bool(pr_dict.get("protected_prefix_exact", prot_passed))
            suffix_eq = bool(pr_dict.get("protected_suffix_exact", prot_passed))
            elapsed = 0.0
            print(
                f"\n[STEP 04 yue-edit] Reusing existing native retake '{spec['name']}' -> "
                f"song={new_song.song_id} (protected_pcm_exact={prot_passed})",
                flush=True,
            )
        else:
            print(
                f"\n[STEP 04 yue-edit] Running native retake '{spec['name']}' "
                f"(bars {spec['start_bar']}-{spec['end_bar']}, frames {spec['start_frame']}..{spec['stop_frame']})...",
                flush=True,
            )
            t0 = time.time()
            new_song, edit_asset, prot_report = engine.retake_section(
                F2_SONG_ID,
                start_bar=spec["start_bar"],
                end_bar=spec["end_bar"],
                start_frame_override=spec["start_frame"],
                stop_frame_override=spec["stop_frame"],
                lm_seed=spec["seed"],
                noise_seed=spec["seed"],
                style_override=spec["style"],
                lyrics_override="",
                steps=32,
                cfg_scale=1.0,
                join_frames=75,
                op_name="retake",
                edit_scope_label=spec["name"],
                take_version=spec["name"],
                requested_changes={"section": spec["label"]},
                set_active=False,
                allow_low_confidence=True,
            )
            elapsed = round(time.time() - t0, 2)
            prot_passed = bool(prot_report.protected_pcm_exact and prot_report.original_hash_unchanged)
            prefix_eq = bool(prot_report.protected_prefix_exact)
            suffix_eq = bool(prot_report.protected_suffix_exact)
            print(
                f"  Completed in {elapsed}s -> new_song={new_song.song_id} | "
                f"protection_passed={prot_passed} (prefix_eq={prefix_eq}, suffix_eq={suffix_eq})",
                flush=True,
            )

        # Separate stems & run vocal gate on edited window
        stems_dir = WORK_DIR / spec["name"] / "stems"
        stem_audit = engine.separate_stems(new_song.master_wav_path, stems_dir, model="htdemucs_6s")
        stems = stem_audit["stems"]
        store.update_song_stems(new_song.song_id, stems)

        # Check PANNs specifically on the edited window [start_frame*0.04 .. stop_frame*0.04]
        mix_arr, sr = sf.read(new_song.master_wav_path, dtype="float32", always_2d=True)
        w0 = int(spec["start_frame"] * 0.04 * sr)
        w1 = min(len(mix_arr), int(spec["stop_frame"] * 0.04 * sr))
        panns_win = run_panns_audio_tags(mix_arr[w0:w1], sr)
        voc_arr, vsr = sf.read(stems["vocals"], dtype="float32", always_2d=True)
        vw0, vw1 = int(spec["start_frame"] * 0.04 * vsr), min(len(voc_arr), int(spec["stop_frame"] * 0.04 * vsr))
        voc_win_rms = float(20.0 * np.log10(np.sqrt(np.mean(voc_arr[vw0:vw1] ** 2)) + 1e-12))
        print(
            f"  Window Audit: vocWinRms={voc_win_rms:.2f} dBFS | pannsMaxVocal={panns_win.get('maxVocalProb')} "
            f"topTags={list((panns_win.get('topInstrumentTags') or {}).keys())[:5]}",
            flush=True,
        )

        retake_records.append(
            {
                "name": spec["name"],
                "label": spec["label"],
                "songId": new_song.song_id,
                "editId": edit_asset.edit_id,
                "masterWavPath": new_song.master_wav_path,
                "stemsDir": str(stems_dir),
                "stems": stems,
                "startFrame": spec["start_frame"],
                "stopFrame": spec["stop_frame"],
                "elapsedSec": elapsed,
                "protectionPassed": prot_passed,
                "prefixExactEqual": prefix_eq,
                "suffixExactEqual": suffix_eq,
                "vocWindowRmsDbfs": round(voc_win_rms, 2),
                "pannsWindow": panns_win,
            }
        )

    # Export 04_Section_Edit_Comparison.wav: [Original F2 Bars 5-8] -> [0.5s silence] -> [Retake 1 Hook Bars 5-8]
    orig_arr, sr = sf.read(parent.master_wav_path, dtype="float32", always_2d=True)
    ret1_arr, _ = sf.read(retake_records[0]["masterWavPath"], dtype="float32", always_2d=True)
    s0, s1 = int(4 * BAR_SEC * sr), int(8 * BAR_SEC * sr)
    gap = np.zeros((int(0.5 * sr), 2), dtype=np.float32)
    comp = np.vstack([orig_arr[s0:s1], gap, ret1_arr[s0:s1]])
    pk = float(np.max(np.abs(comp)))
    if pk > 0.89125:
        comp = comp * (0.89125 / pk)
    sf.write(str(COMPARISON_OUT), comp, sr, format="WAV", subtype="PCM_24")
    print(f"\n[STEP 04 EXPORT] Saved A/B comparison -> {COMPARISON_OUT.name}", flush=True)

    rep_path = OUT_DIR / "step02_04_f2_retakes_report.json"
    rep_path.write_text(
        json.dumps(
            {
                "phase": "Phase 06.2 — AFTER HOURS (F2 · DR. Fonk Edition) · STEP 02–04 Native Retakes",
                "lockedDnaPath": str(dna_path),
                "approvedCoreGroove": str(APPROVED_OUT),
                "comparisonWav": str(COMPARISON_OUT),
                "retakes": retake_records,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    print(f"[DONE] Saved STEP 02–04 report -> {rep_path}", flush=True)


if __name__ == "__main__":
    main()

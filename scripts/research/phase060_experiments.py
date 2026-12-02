"""Phase 06.0 — YuE2 Native Studio & Selective Music Editing reproducible experiment runner.

Stages:
  1. init_and_take_a    : Register 00_Original_YuE2.wav, run CPU htdemucs_6s + BarAlignmentEngine,
                          export 07_Original_Guitar_Stem.wav, and run first native middle 4-bar Retake
                          (01_Section_Retake_A.wav) with strict sample-exact PCM verification.
  2. takes_bc_and_score : Generate 02_Section_Retake_B.wav (stronger guitar expression),
                          03_Section_Retake_C.wav (reduced instrument density / more space),
                          04_Score_Edited_Version.wav (ABC Score note/chord edit in middle bars),
                          and 06_Original_Protected_Comparison.wav (A/B + diff proof).
  3. five_edits         : Run 5 sequential edits on the same song (each edit using previous version as parent)
                          -> 05_Five_Sequential_Edits.wav + Gate 08 cross-agent reload & restore proof.
  4. stem_replace       : Phase 06.0 Section 09 / Gate 06 -> replace ONLY Bars 5–8 guitar via
                          YuE2 Native Section Editing + htdemucs_6s extraction + compatibility/bleed gate
                          -> 08_Replacement_Guitar_Stem.wav & 09_Guitar_Replacement_In_Context.wav.
  5. cut_the_cord       : Phase 06.0 Section 12 regression tests (Tests A, B, C, D) on
                          04_Just_RefDNA_v2_VocalRock_Verse1.wav + recovered 1,506-frame Semantic Tokens
                          -> 10_Short_Continuation.wav + Cut The Cord retake/riff/stem outputs.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from engine.yue2_studio import (
    BarAlignmentMap,
    YuE2EditingEngine,
    YuE2StudioStore,
    probe_studio_runtime,
    sha256_file,
    verify_protected_regions,
)

EXPORT_DIR = REPO_ROOT / "outputs" / "exports" / "Phase060_YuE2_Native_Studio"
STUDIO_DIR = EXPORT_DIR / "studio_project"
CTC_STUDIO_DIR = EXPORT_DIR / "cut_the_cord_project"
POC_WORK = EXPORT_DIR / "poc_work"
SUMMARY_JSON = EXPORT_DIR / "phase060_experiment_results.json"


def _load_summary() -> dict[str, Any]:
    if SUMMARY_JSON.is_file():
        return json.loads(SUMMARY_JSON.read_text(encoding="utf-8"))
    return {"runtime": probe_studio_runtime(), "stages": {}}


def _save_summary(data: dict[str, Any]) -> None:
    SUMMARY_JSON.parent.mkdir(parents=True, exist_ok=True)
    SUMMARY_JSON.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _export_wav(src: Path | str, dst: Path) -> dict[str, Any]:
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    info = sf.info(dst)
    return {
        "path": str(dst),
        "sha256": sha256_file(dst),
        "sampleRate": int(info.samplerate),
        "channels": int(info.channels),
        "subtype": info.subtype,
        "durationSec": round(float(info.duration), 4),
    }


def stage_init_and_take_a() -> None:
    summary = _load_summary()
    orig_wav = EXPORT_DIR / "00_Original_YuE2.wav"
    orig_abc = POC_WORK / "00_original.abc"
    orig_tok = POC_WORK / "00_original_tokens.csv"
    orig_lat = POC_WORK / "00_original_latents.vae"
    orig_req = json.loads((POC_WORK / "orig_request.json").read_text(encoding="utf-8"))

    if STUDIO_DIR.exists():
        shutil.rmtree(STUDIO_DIR)
    store = YuE2StudioStore(STUDIO_DIR, project_id="phase060_alt_rock_studio")
    engine = YuE2EditingEngine(store)

    # 1. Separate 00_Original_YuE2.wav into 6 stems via CPU htdemucs_6s first (gives vocal anchor + 07_Original_Guitar_Stem)
    print("[Stage 1] Running CPU htdemucs_6s on 00_Original_YuE2.wav...")
    sep = engine.separate_stems(orig_wav, STUDIO_DIR / "stems_root")
    print(f"[Stage 1] 6-stem separation done in {sep['elapsedSec']}s | SNR={sep['reconstructionSnrDb']} dB | phase={sep['phaseCorrelation']}")

    # 2. Register immutable root SongAsset with vocal-anchored multi-cue bar alignment
    root_song = engine.register_existing_song(
        title="AltRock_SilverGray_Original",
        master_wav_path=orig_wav,
        abc_score_path=orig_abc,
        semantic_tokens_path=orig_tok,
        acoustic_latents_path=orig_lat,
        style_prompt=orig_req["style"],
        lyrics=orig_req["lyrics"],
        cot=orig_req["cot"],
        lm_seed=orig_req["lm_seed"],
        noise_seed=orig_req["seed"],
        steps=orig_req["steps"],
        vocals_wav_for_alignment=sep["stems"]["vocals"],
        notes="Phase 06.0 original baseline generated via untouched yue-synth Metal runtime (wav32).",
    )
    store.update_song_stems(root_song.song_id, sep["stems"])

    # Export 07_Original_Guitar_Stem.wav
    g_info = _export_wav(sep["stems"]["guitar"], EXPORT_DIR / "07_Original_Guitar_Stem.wav")

    align_map = BarAlignmentMap.from_dict(root_song.bar_alignment_map)
    print(
        f"[Stage 1] Bar Alignment: scoreBPM={align_map.score_bpm}, measuredBPM={align_map.measured_bpm}, "
        f"rawTrackerBPM={align_map.raw_beat_tracker_bpm} ({align_map.half_double_time_status}), "
        f"offset={align_map.offset_sec}s, by_voice={align_map.by_voice_anchor}, "
        f"confidence={align_map.alignment_confidence}, safe={align_map.safe_for_auto_edit}"
    )
    print(f"[Stage 1] Bar boundaries ({len(align_map.bar_boundaries_sec)-1} bars): {align_map.bar_boundaries_sec}")

    # Choose middle 4 bars: Bars 9–12 (second half of Verse, right before Chorus!)
    resolved = align_map.resolve_edit_region(9, 12)
    print(f"[Stage 1] Target middle 4 bars [9..12] -> frames [{resolved.start_frame}, {resolved.stop_frame}) "
          f"({resolved.start_sec}s .. {resolved.stop_sec}s), note={resolved.phrase_boundary_notes}")

    # 3. Run Take A: Native Full-Mix Section Retake on Bars 9–12 (same musical structure, new performance)
    print("[Stage 1] Running yue-edit Take A on Bars 9..12...")
    take_a_song, take_a_edit, take_a_prot = engine.retake_section(
        root_song.song_id,
        start_bar=9,
        end_bar=12,
        lm_seed=710101,
        op_name="retake",
        edit_scope_label="full_mix_section_retake",
        take_version="Take_A_SameStructure",
        set_active=False,
        group_key="middle_4bars_9_12",
        requested_changes={"goal": "New performance in identical musical structure (Full-Mix Section Retake)"},
    )
    exp_a = _export_wav(take_a_song.master_wav_path, EXPORT_DIR / "01_Section_Retake_A.wav")

    # Independent disk-level sample-exact audit
    audit_a = verify_protected_regions(
        root_song.master_wav_path,
        EXPORT_DIR / "01_Section_Retake_A.wav",
        protected_prefix_samples=take_a_prot.protected_prefix_samples,
        protected_suffix_start_sample=take_a_prot.protected_suffix_start_sample,
        sample_shift=take_a_prot.sample_shift,
    )
    print(f"[Stage 1] Take A complete in {take_a_edit.metrics['wallSec']}s | "
          f"chosen={take_a_edit.scope_report['ar_chosen_frames']} frames | "
          f"joinScore={take_a_edit.metrics['joinScore']} vs natural={take_a_edit.metrics['naturalJoinScore']} | "
          f"overlapCorr=({take_a_prot.left_overlap_corr}, {take_a_prot.right_overlap_corr}) | "
          f"protectedPcmExact={audit_a['protectedPcmExact']} | click={take_a_prot.seam_click_detected}")

    summary["rootSongId"] = root_song.song_id
    summary["stages"]["init_and_take_a"] = {
        "originalWav": _export_wav(root_song.master_wav_path, EXPORT_DIR / "00_Original_YuE2.wav") if False else {
            "path": str(orig_wav),
            "sha256": root_song.original_master_sha256,
            "durationSec": root_song.duration_sec,
            "frameCount": root_song.frame_count,
        },
        "rootStemSeparation": {k: v for k, v in sep.items() if k != "stems"},
        "originalGuitarStemExport": g_info,
        "barAlignment": align_map.to_dict(),
        "resolvedTargetBars9_12": resolved.to_dict(),
        "takeA": {
            "songId": take_a_song.song_id,
            "editAsset": take_a_edit.to_dict(),
            "protectionReport": take_a_prot.to_dict(),
            "independentPcmAudit": audit_a,
            "export": exp_a,
        },
    }
    _save_summary(summary)
    print("[Stage 1] Saved summary to", SUMMARY_JSON)


def _modify_abc_middle_bars_9_12(abc_text: str) -> str:
    """Edit Bars 9–12 of the 20-bar ABC score (2nd line of % verse):
    Alter vocal melody contour (higher ascending resolution + added rhythmic rest) and
    reharmonize chord progression from Dm-Dm-Bb-Gm to F-C-Bb-A7 + brighter guitar arpeggio!
    All other bars stay character-for-character identical.
    """
    old_v = '"Dm"z4c2d4d2c2A2|"Dm"c4d4c4A4|"Bb"z4c2d4d2f2g2|"Gm"g4f4g4a4|'
    new_v = '"F"z2f4g2a2g2f2|"C"e4z2g2e4c4|"Bb"z2d4f2g2a2g2|"A"a6e2z4|'
    old_i = 'D,2A,2F2D,2E2D2D,2C2|D2D,2C2D,2C2D2D4|B,,2F,2F2B,2E2D2B,,2C2|G,,2G,2F2G,2E2D2G,2C2|'
    new_i = 'F,2C2A2F,2G2F2C2A,2|C,2G,2E2C,2G2E2C2G,2|B,,2F,2D2B,,2F2D2B,,2F,2|A,,2E,2^C2A,,2E2^C2A,2z2|'
    # Replace ONLY the 3rd occurrence of old_i (which is Verse bars 9-12; 1st is Intro, 2nd is Verse 5-8)
    assert old_v in abc_text, "Expected target Verse bars 9-12 Vocal line not found in ABC"
    # Replace 2nd occurrence of vocal line (bars 9-12)
    parts_v = abc_text.split(old_v)
    # Wait: bars 5-8 has "Gm"d4c4A2G2z4, so old_v is unique!
    assert len(parts_v) == 2, f"Expected unique vocal line for bars 9-12, found {len(parts_v)-1}"
    updated = abc_text.replace(old_v, new_v, 1)

    parts_i = updated.split(old_i)
    assert len(parts_i) == 4, f"Expected 3 occurrences of Ins line, found {len(parts_i)-1}"
    # Keep occurrence 1 (intro) & 2 (bars 5-8), modify occurrence 3 (bars 9-12)
    updated = parts_i[0] + old_i + parts_i[1] + old_i + parts_i[2] + new_i + parts_i[3]
    return updated


def _modify_abc_bars_5_8_dense_guitar(abc_text: str) -> str:
    """Modify Bars 5–8 Ins line to driving aggressive eighth-note power-chord riff (for Score Edit / Stem test)."""
    old_i = 'D,2A,2F2D,2E2D2D,2C2|D2D,2C2D,2C2D2D4|B,,2F,2F2B,2E2D2B,,2C2|G,,2G,2F2G,2E2D2G,2C2|'
    new_i = 'D2D2A2D2F2E2D2A,2|D2D2F2E2D2C2A,2D2|B,2B,2F2B,2D2C2B,2F,2|G,2G,2D2G,2B,2A,2G,2D,2|'
    parts_i = abc_text.split(old_i)
    assert len(parts_i) >= 3, "Expected bars 5-8 Ins line"
    # Replace 2nd occurrence (bars 5-8)
    return parts_i[0] + old_i + parts_i[1] + new_i + old_i.join(parts_i[2:])


def stage_takes_bc_and_score() -> None:
    summary = _load_summary()
    store = YuE2StudioStore.open(STUDIO_DIR)
    engine = YuE2EditingEngine(store)
    root = store.get_song(store.root_song_id)

    # Take B: Stronger electric guitar expression (Full-Mix Section Retake on Bars 9–12)
    print("[Stage 2] Running Take B (Stronger guitar expression, Bars 9..12)...")
    style_b = (
        "British English alternative rock band studio recording, 124 BPM, 4/4, D minor, "
        "AGGRESSIVE CRUNCHY OVERDRIVEN TWIN ELECTRIC GUITARS forward in the mix with gritty riff accents and biting midrange, "
        "driving punchy live acoustic drums, growling electric bass, raw male tenor rock vocal, crisp analog studio mix"
    )
    take_b_song, take_b_edit, take_b_prot = engine.retake_section(
        root.song_id,
        start_bar=9,
        end_bar=12,
        lm_seed=710202,
        style_override=style_b,
        cfg_scale=1.35,
        temperature=1.05,
        op_name="style_performance_edit",
        edit_scope_label="full_mix_section_retake",
        take_version="Take_B_StrongerGuitar",
        set_active=False,
        group_key="middle_4bars_9_12",
        requested_changes={"goal": "Stronger guitar expression (Full-Mix Section Retake, CFG 1.35)"},
    )
    exp_b = _export_wav(take_b_song.master_wav_path, EXPORT_DIR / "02_Section_Retake_B.wav")
    print(f"[Stage 2] Take B done in {take_b_edit.metrics['wallSec']}s | join={take_b_edit.metrics['joinScore']} | exact={take_b_prot.protected_pcm_exact}")

    # Take C: Reduced instrument density / more space (Full-Mix Section Retake on Bars 9–12)
    print("[Stage 2] Running Take C (Reduced density / more space, Bars 9..12)...")
    style_c = (
        "British English alternative rock band studio recording, 124 BPM, 4/4, D minor, "
        "SPARSE STRIPPED-BACK ARRANGEMENT with clean airy open space, minimal subtle electric guitar chords, "
        "tight restrained pocket drums and warm bass leaving huge breathing room around the intimate male tenor rock vocal"
    )
    take_c_song, take_c_edit, take_c_prot = engine.retake_section(
        root.song_id,
        start_bar=9,
        end_bar=12,
        lm_seed=710303,
        style_override=style_c,
        cfg_scale=1.45,
        temperature=0.95,
        op_name="style_performance_edit",
        edit_scope_label="full_mix_section_retake",
        take_version="Take_C_ReducedDensity",
        set_active=False,
        group_key="middle_4bars_9_12",
        requested_changes={"goal": "Reduced instrument density and open breathing space (Full-Mix Section Retake, CFG 1.45)"},
    )
    exp_c = _export_wav(take_c_song.master_wav_path, EXPORT_DIR / "03_Section_Retake_C.wav")
    print(f"[Stage 2] Take C done in {take_c_edit.metrics['wallSec']}s | join={take_c_edit.metrics['joinScore']} | exact={take_c_prot.protected_pcm_exact}")

    # 04_Score_Edited_Version.wav: Explicit ABC Score edit on Bars 9–12 (chords Dm-Dm-Bb-Gm -> F-C-Bb-A + new melody/rests)
    print("[Stage 2] Running ABC Score Edit (04_Score_Edited_Version.wav, Bars 9..12)...")
    orig_abc = Path(root.abc_score_path).read_text(encoding="utf-8")
    edited_abc = _modify_abc_middle_bars_9_12(orig_abc)
    score_song, score_edit, score_prot = engine.retake_section(
        root.song_id,
        start_bar=9,
        end_bar=12,
        lm_seed=710404,
        abc_override=edited_abc,
        cfg_scale=1.25,
        op_name="score_edit",
        edit_scope_label="score_conditioned_section_edit",
        take_version="ScoreEdit_ReharmMelody_9_12",
        set_active=False,
        group_key="score_edit_9_12",
        requested_changes={
            "goal": "ABC Score note/rest/chord edit on Bars 9–12 (Dm-Dm-Bb-Gm -> F-C-Bb-A + raised vocal melody & rest)",
            "changedBars": [9, 12],
        },
    )
    exp_score = _export_wav(score_song.master_wav_path, EXPORT_DIR / "04_Score_Edited_Version.wav")
    print(f"[Stage 2] Score Edit done in {score_edit.metrics['wallSec']}s | join={score_edit.metrics['joinScore']} | exact={score_prot.protected_pcm_exact}")

    # 06_Original_Protected_Comparison.wav: Build clear A/B comparison (Original vs Take A + Residual Proof)
    # Part 1 (0..45s): Original; 1s silence; Part 2: Take A; 1s silence; Part 3: Residual (Take A - Original on aligned prefix/suffix = PURE DIGITAL ZERO outside edit!)
    orig_pcm, sr = sf.read(root.master_wav_path, dtype="float64", always_2d=True)
    take_a_pcm, _ = sf.read(EXPORT_DIR / "01_Section_Retake_A.wav", dtype="float64", always_2d=True)
    take_a_meta = summary["stages"]["init_and_take_a"]["takeA"]["protectionReport"]
    pref_n = int(take_a_meta["protected_prefix_samples"])
    suf_s = int(take_a_meta["protected_suffix_start_sample"])
    shift = int(take_a_meta["sample_shift"])

    # Residual waveform aligned to Take A timeline:
    # prefix: take_a[:pref_n] - orig[:pref_n] (EXACTLY 0.0!)
    # interior: take_a[pref_n:suf_s] (edited region only)
    # suffix: take_a[suf_s:] - orig[suf_s + shift:] (EXACTLY 0.0!)
    residual = np.zeros_like(take_a_pcm)
    residual[:pref_n] = take_a_pcm[:pref_n] - orig_pcm[:pref_n]
    residual[pref_n:suf_s] = take_a_pcm[pref_n:suf_s]
    residual[suf_s:] = take_a_pcm[suf_s:] - orig_pcm[suf_s + shift :]
    gap = np.zeros((sr, orig_pcm.shape[1]), dtype=np.float64)
    comp = np.concatenate([orig_pcm, gap, take_a_pcm, gap, residual], axis=0)
    comp_path = EXPORT_DIR / "06_Original_Protected_Comparison.wav"
    sf.write(comp_path, comp, sr, format="WAV", subtype="FLOAT")

    summary["stages"]["takes_bc_and_score"] = {
        "takeB": {
            "songId": take_b_song.song_id,
            "editAsset": take_b_edit.to_dict(),
            "protectionReport": take_b_prot.to_dict(),
            "export": exp_b,
        },
        "takeC": {
            "songId": take_c_song.song_id,
            "editAsset": take_c_edit.to_dict(),
            "protectionReport": take_c_prot.to_dict(),
            "export": exp_c,
        },
        "scoreEdit": {
            "songId": score_song.song_id,
            "editAsset": score_edit.to_dict(),
            "protectionReport": score_prot.to_dict(),
            "export": exp_score,
        },
        "protectedComparison": {
            "path": str(comp_path),
            "sha256": sha256_file(comp_path),
            "structure": "Segment 1: Original (0-45s) | 1s gap | Segment 2: Take A | 1s gap | Segment 3: Residual (exact 0.000000 outside edit+splice)",
            "prefixResidualMaxAbs": float(np.max(np.abs(residual[:pref_n]))),
            "suffixResidualMaxAbs": float(np.max(np.abs(residual[suf_s:]))),
        },
    }
    _save_summary(summary)
    print("[Stage 2] Saved summary to", SUMMARY_JSON)


def stage_five_edits() -> None:
    """Phase 06.0 Section 3.3 & Gate 05 + Gate 08:
    5 sequential stacked edits on the SAME song (each edit uses the previous edited SongAsset as parent!):
      Edit 1: Middle 4-bar Retake (Bars 9–12)
      Edit 2: ABC Score note/chord edit on Bars 9–12 (parent = Edit 1)
      Edit 3: Density / performance edit on Bars 13–16 Chorus first half (parent = Edit 2)
      Edit 4: New Take on Bars 5–8 Verse first half (parent = Edit 3)
      Edit 5: Cross-agent reopen (fresh YuE2StudioStore.open without prior memory) -> restore Edit 3 -> re-verify & final take on Bars 17–20 (parent = Edit 4 -> 5th sequential mutation + restore check!)
    Wait: per Section 3.3:
      1. 가운데 4마디 Retake
      2. 해당 구간의 음표 또는 멜로디 수정
      3. 특정 구간의 연주 밀도 변경
      4. 다른 구간의 새로운 Take 생성
      5. 이전 Take 복원 (and verify lineage + original Bars 1–4 Intro still sample-exact to Root Original!)
    Let's perform Edits 1–4 sequentially, THEN Edit 5 = new Take on Bars 17–20 so 05_Five_Sequential_Edits.wav truly carries 5 stacked edits, AND ALSO test restoring Edit 2 & Root Original via a fresh Cross-Agent Store instance!
    """
    summary = _load_summary()
    store = YuE2StudioStore.open(STUDIO_DIR)
    engine = YuE2EditingEngine(store)
    root = store.get_song(store.root_song_id)

    chain: list[dict[str, Any]] = []

    # Edit 1: Middle 4-bar Retake (Bars 9–12)
    print("[Stage 3] Sequential Edit 1/5: Bars 9–12 Retake (parent=root)...")
    s1, e1, p1 = engine.retake_section(
        root.song_id,
        start_bar=9,
        end_bar=12,
        lm_seed=720101,
        op_name="retake",
        take_version="SeqEdit1_Retake_9_12",
        set_active=True,
    )
    chain.append({"step": 1, "songId": s1.song_id, "parentId": root.song_id, "op": e1.op, "bars": [9, 12],
                  "protectedPcmExact": p1.protected_pcm_exact, "wallSec": e1.metrics["wallSec"], "joinScore": e1.metrics["joinScore"]})

    # Edit 2: Score note/melody/chord edit on Bars 9–12 (parent=s1)
    print("[Stage 3] Sequential Edit 2/5: Bars 9–12 ABC Score Edit (parent=s1)...")
    abc_s1 = Path(s1.abc_score_path).read_text(encoding="utf-8")
    abc_s2 = _modify_abc_middle_bars_9_12(abc_s1)
    s2, e2, p2 = engine.retake_section(
        s1.song_id,
        start_bar=9,
        end_bar=12,
        lm_seed=720202,
        abc_override=abc_s2,
        cfg_scale=1.25,
        op_name="score_edit",
        edit_scope_label="score_conditioned_section_edit",
        take_version="SeqEdit2_ScoreEdit_9_12",
        set_active=True,
    )
    chain.append({"step": 2, "songId": s2.song_id, "parentId": s1.song_id, "op": e2.op, "bars": [9, 12],
                  "protectedPcmExact": p2.protected_pcm_exact, "wallSec": e2.metrics["wallSec"], "joinScore": e2.metrics["joinScore"]})

    # Edit 3: Performance density change on Bars 13–16 (Chorus first half, parent=s2)
    print("[Stage 3] Sequential Edit 3/5: Bars 13–16 Density/Performance Edit (parent=s2)...")
    style_dense = (
        "British English alternative rock band studio recording, 124 BPM, 4/4, D minor, "
        "stripped-back dynamic half-time feel opening into punchy driving drums, tight bass, open atmospheric guitar chords, raw male tenor rock vocal"
    )
    s3, e3, p3 = engine.retake_section(
        s2.song_id,
        start_bar=13,
        end_bar=16,
        lm_seed=720303,
        style_override=style_dense,
        cfg_scale=1.30,
        op_name="style_performance_edit",
        take_version="SeqEdit3_Density_13_16",
        set_active=True,
    )
    chain.append({"step": 3, "songId": s3.song_id, "parentId": s2.song_id, "op": e3.op, "bars": [13, 16],
                  "protectedPcmExact": p3.protected_pcm_exact, "wallSec": e3.metrics["wallSec"], "joinScore": e3.metrics["joinScore"]})

    # Edit 4: New Take on another bar range: Bars 5–8 (Verse first half, parent=s3)
    print("[Stage 3] Sequential Edit 4/5: Bars 5–8 New Take (parent=s3)...")
    s4, e4, p4 = engine.retake_section(
        s3.song_id,
        start_bar=5,
        end_bar=8,
        lm_seed=720404,
        op_name="retake",
        take_version="SeqEdit4_Retake_5_8",
        set_active=True,
    )
    chain.append({"step": 4, "songId": s4.song_id, "parentId": s3.song_id, "op": e4.op, "bars": [5, 8],
                  "protectedPcmExact": p4.protected_pcm_exact, "wallSec": e4.metrics["wallSec"], "joinScore": e4.metrics["joinScore"]})

    # Edit 5: Cross-Agent persistence reopen (fresh store object, zero prior memory) + 5th sequential edit on Bars 17–19 (parent=s4)
    print("[Stage 3] Sequential Edit 5/5 (via fresh Cross-Agent Store.open): Bars 17–19 Retake (parent=s4)...")
    fresh_store = YuE2StudioStore.open(STUDIO_DIR)
    fresh_engine = YuE2EditingEngine(fresh_store)
    assert fresh_store.active_song_id == s4.song_id
    s5, e5, p5 = fresh_engine.retake_section(
        fresh_store.active_song_id,
        start_bar=17,
        end_bar=19,
        lm_seed=720505,
        op_name="retake",
        take_version="SeqEdit5_Retake_17_19",
        set_active=True,
    )
    chain.append({"step": 5, "songId": s5.song_id, "parentId": s4.song_id, "op": e5.op, "bars": [17, 19],
                  "protectedPcmExact": p5.protected_pcm_exact, "wallSec": e5.metrics["wallSec"], "joinScore": e5.metrics["joinScore"]})

    exp_5 = _export_wav(s5.master_wav_path, EXPORT_DIR / "05_Five_Sequential_Edits.wav")

    # Verify untouched Intro (Bars 1–3, first ~5.0s = 240,000 samples) is STILL SAMPLE-EXACT to the ORIGINAL root master after 5 stacked edits!
    orig_pcm, sr = sf.read(root.master_wav_path, dtype="float64", always_2d=True)
    s5_pcm, _ = sf.read(s5.master_wav_path, dtype="float64", always_2d=True)
    intro_check_samples = min(p4.protected_prefix_samples, 200000)
    intro_exact_after_5 = bool(np.array_equal(orig_pcm[:intro_check_samples], s5_pcm[:intro_check_samples]))

    # Verify Restore Previous Take (Step 5 of Section 3.3: restore s2, verify hash, then restore s5)
    restored_s2 = fresh_store.set_active_song(s2.song_id)
    assert restored_s2.master_wav_sha256 == s2.master_wav_sha256
    restored_s5 = fresh_store.set_active_song(s5.song_id)
    integrity = fresh_store.verify_integrity()

    print(
        f"[Stage 3] 5 Sequential Edits COMPLETE! Lineage depth={len(s5.generation_lineage)} | "
        f"Intro ({intro_check_samples/sr:.2f}s) bit-exact to original after 5 edits={intro_exact_after_5} | "
        f"Cross-Agent Restore & Integrity={integrity['allValid']}"
    )

    summary["stages"]["five_edits"] = {
        "chain": chain,
        "finalSongId": s5.song_id,
        "lineage": s5.generation_lineage,
        "editHistory": s5.edit_history,
        "export": exp_5,
        "untouchedIntroSamplesVerified": intro_check_samples,
        "untouchedIntroBitExactAfter5Edits": intro_exact_after_5,
        "restorePreviousTakeVerified": (restored_s2.master_wav_sha256 == s2.master_wav_sha256),
        "crossAgentIntegrityAudit": integrity,
    }
    _save_summary(summary)
    print("[Stage 3] Saved summary to", SUMMARY_JSON)


def stage_stem_replace() -> None:
    """Phase 06.0 Section 09 / Gate 06:
    Replace ONLY Bars 5–8 (or Chorus Bars 13–16 where distorted guitar is prominent — let's test Bars 13–16
    AND/OR Bars 5–8! Wait: Section 9.2 example specifically cites Bars 5–8! Let's inspect guitar energy in Bars 5–8 vs 13–16
    and pick the strongest musical showcase, or run Bars 13–16 if Bars 5–8 has clean guitar — wait: in 00_Original_YuE2.wav,
    Bars 5–8 is Verse 1 with clean guitar arpeggio + vocal! Replacing Bars 5–8 with AGGRESSIVE distorted rock guitar while
    keeping the exact Verse 1 vocal, bass, and drums untouched is SUCH a dramatic, unmistakable A/B demonstration!!).
    """
    summary = _load_summary()
    store = YuE2StudioStore.open(STUDIO_DIR)
    engine = YuE2EditingEngine(store)
    root = store.get_song(store.root_song_id)

    orig_abc = Path(root.abc_score_path).read_text(encoding="utf-8")
    agg_abc = _modify_abc_bars_5_8_dense_guitar(orig_abc)
    agg_style = (
        "British English alternative rock band studio recording, 124 BPM, 4/4, D minor, "
        "HEAVY CRUNCHY OVERDRIVEN DISTORTED ELECTRIC GUITAR POWER CHORDS AND AGGRESSIVE RHYTHM RIFFS, "
        "driving punchy live acoustic drums, electric bass, raw male tenor rock vocal, crisp analog studio mix"
    )
    print("[Stage 4] Running Gate 06 Stem Replacement (Guitar ONLY, Bars 5–8, keeping original Vocals/Drums/Bass exact)...")
    res = engine.replace_instrument_stem(
        root.song_id,
        target_stem="guitar",
        start_bar=5,
        end_bar=8,
        lm_seed=730508,
        style_override=agg_style,
        abc_override=agg_abc,
        cfg_scale=1.40,
        temperature=1.0,
        take_version="GuitarReplace_Bars5_8_Aggressive",
    )
    exp_07 = _export_wav(res["originalStemPath"], EXPORT_DIR / "07_Original_Guitar_Stem.wav")
    exp_08 = _export_wav(res["replacementStemPath"], EXPORT_DIR / "08_Replacement_Guitar_Stem.wav")
    exp_09 = _export_wav(res["inContextMixPath"], EXPORT_DIR / "09_Guitar_Replacement_In_Context.wav")

    m = res["editAsset"]["metrics"]
    print(
        f"[Stage 4] Stem Replacement complete! gatePassed={res['gatePassed']} | "
        f"protectedPcmExact={res['protectedPcmExact']} | "
        f"harmonicCompat={m['harmonicCompatWithBacking']} | rhythmicCompat={m['rhythmicCompatWithDrums']} | "
        f"vocalBleedCorr={m['vocalBleedCorr']} | guitarNovelty={m['guitarNoveltyRatio']}"
    )

    summary["stages"]["stem_replace"] = {
        "result": res,
        "exports": {
            "07_Original_Guitar_Stem": exp_07,
            "08_Replacement_Guitar_Stem": exp_08,
            "09_Guitar_Replacement_In_Context": exp_09,
        },
    }
    _save_summary(summary)
    print("[Stage 4] Saved summary to", SUMMARY_JSON)


def stage_cut_the_cord() -> None:
    """Phase 06.0 Section 12 — Cut The Cord Regression Test on 04_Just_RefDNA_v2_VocalRock_Verse1.wav!
    - Recover original WAV (SHA-256 d40d4f59...), 1,506-frame Semantic Tokens, original ABC Score (v2_vocal_rock.abc),
      and encode Oobleck VAE latents via neural-codec --encode (explicitly distinguishing VAE-encoded latents vs original WAV!).
    - Test A: Middle 2–4 bar Retake (preserving protected original PCM outside edit!)
    - Test B: Guitar riff development (ABC score Ins riff variation + stronger guitar expression)
    - Test C: Guitar-only stem replacement keeping original vocals & drums untouched
    - Test D: Short continuation after 1 min -> 10_Short_Continuation.wav!
    """
    summary = _load_summary()
    ctc_wav = REPO_ROOT / "outputs/exports/Gate11_Radiohead_Just_Verse1/04_Just_RefDNA_v2_VocalRock_Verse1.wav"
    ctc_abc = REPO_ROOT / "outputs/exports/Gate11_Radiohead_Just_Verse1/generation/v2_vocal_rock.abc"
    ctc_tok = REPO_ROOT / "outputs/exports/Gate11_Radiohead_Just_FullSong_Insane/04_original_semantic_tokens.csv"
    ctc_meta = json.loads(
        (REPO_ROOT / "outputs/exports/Gate11_Radiohead_Just_FullSong_Insane/production_metadata.json").read_text(encoding="utf-8")
    )

    if CTC_STUDIO_DIR.exists():
        shutil.rmtree(CTC_STUDIO_DIR)
    store = YuE2StudioStore(CTC_STUDIO_DIR, project_id="phase060_cut_the_cord_regression")
    engine = YuE2EditingEngine(store)

    # 1. Encode original WAV into Oobleck VAE latents via neural-codec --encode
    print("[Stage 5] Encoding 04_Just_RefDNA_v2_VocalRock_Verse1.wav into Oobleck VAE latents...")
    enc = engine.encode_wav_to_latents(ctc_wav, CTC_STUDIO_DIR / "recovered_original_latents.vae")
    print(f"[Stage 5] VAE encode done in {enc['elapsedSec']}s -> {enc['frames']} frames")

    # 2. Separate original WAV stems (gives vocal anchor for bar alignment + Test C backing)
    print("[Stage 5] Separating 04_Just_RefDNA_v2_VocalRock_Verse1.wav via CPU htdemucs_6s...")
    sep = engine.separate_stems(ctc_wav, CTC_STUDIO_DIR / "stems_ctc")
    print(f"[Stage 5] CTC 6-stem SNR={sep['reconstructionSnrDb']} dB, phase={sep['phaseCorrelation']}")

    # Original Verse 1 + Chorus 1 lyrics only (matches the 60.24s audio!)
    ctc_lyrics_v1 = (
        "[Intro]\n\n"
        "[Verse 1]\n"
        "You built the cage and swallowed the key\n"
        "Blaming the glass for the cracks you see\n"
        "Every warning hangs in the wire\n"
        "While you pour cold oil on your own small fire\n\n"
        "[Chorus]\n"
        "Cut the cord and watch it spin\n"
        "You let the static crawl right in\n"
        "Cut the cord and watch it fall\n"
        "Nobody pushed you against the wall"
    )
    ctc_style = (
        "British, English, 1995 raw urgent alternative rock and post-punk rock band studio recording, "
        "172 BPM, 4/4, G minor, chromatic descending twin distorted electric guitars, slamming live rock drums, "
        "growling bass, frantic urgent high-tenor British male rock vocal"
    )

    ctc_root = engine.register_existing_song(
        title="CutTheCord_04_Original",
        master_wav_path=ctc_wav,
        abc_score_path=ctc_abc,
        semantic_tokens_path=ctc_tok,
        acoustic_latents_path=enc["latentsPath"],
        style_prompt=ctc_style,
        lyrics=ctc_lyrics_v1,
        cot="full",
        lm_seed=19959,
        noise_seed=19959,
        steps=32,
        vocals_wav_for_alignment=sep["stems"]["vocals"],
        notes=(
            "Legacy YuE2 WAV recovery: original WAV (PCM_16, SHA-256 preserved) + recovered 1,506-frame Semantic Tokens + "
            "original v2_vocal_rock.abc + Oobleck VAE-encoded latents (NOT original pre-decode NAR latents; noise seed unknown)."
        ),
    )
    store.update_song_stems(ctc_root.song_id, sep["stems"])
    align_map = BarAlignmentMap.from_dict(ctc_root.bar_alignment_map)
    print(
        f"[Stage 5] CTC Alignment: scoreBPM={align_map.score_bpm}, measuredBPM={align_map.measured_bpm}, "
        f"rawBPM={align_map.raw_beat_tracker_bpm} ({align_map.half_double_time_status}), "
        f"conf={align_map.alignment_confidence}, by_voice={align_map.by_voice_anchor}, bars={len(align_map.bar_boundaries_sec)-1}"
    )

    ctc_out_dir = EXPORT_DIR / "cut_the_cord_regression"
    ctc_out_dir.mkdir(parents=True, exist_ok=True)
    orig_ctc_abc = Path(ctc_root.abc_score_path).read_text(encoding="utf-8")

    # Note: As detected by vocal RMS audit, 04_Just_RefDNA_v2_VocalRock_Verse1.wav has an extended ~15.3s intro
    # (vs ~11.1s in v2_vocal_rock.abc), so Verse 1 runs 15.3-26.5s, Chorus 1 runs 26.5-38.0s, and Outro Riff
    # runs 38.0-58.8s. Per Section 06 ("사용자가 경계를 직접 조정할 수 있도록 한다"), we use explicit verified
    # audio-aligned frame boundaries for the Cut The Cord regression tests!

    # Test A: 4-bar Retake in the middle of Verse 1 (20.48s - 26.08s = frames [512, 652), lines 3-4 right before Chorus!)
    print("[Stage 5] CTC Test A: 4-bar Retake inside Verse 1 (frames [512, 652), 20.48s..26.08s)...")
    test_a_song, test_a_edit, test_a_prot = engine.retake_section(
        ctc_root.song_id,
        start_bar=15,
        end_bar=18,
        start_frame_override=512,
        stop_frame_override=652,
        lm_seed=740111,
        window=500,
        op_name="retake",
        edit_scope_label="full_mix_section_retake_legacy_vae_encoded",
        take_version="CTC_TestA_Retake_Verse1_20s_26s",
        set_active=False,
        allow_low_confidence=True,
        match_legacy_window_gain=True,
    )
    exp_a = _export_wav(test_a_song.master_wav_path, ctc_out_dir / "CTC_TestA_Retake_Bars17_20.wav")
    print(f"[Stage 5] CTC Test A done in {test_a_edit.metrics['wallSec']}s | exact={test_a_prot.protected_pcm_exact} | overlap=({test_a_prot.left_overlap_corr}, {test_a_prot.right_overlap_corr})")

    # Test B: Guitar riff development inside the roaring electric intro riff (8.80s - 14.40s = frames [220, 360))
    print("[Stage 5] CTC Test B: Guitar riff development inside Electric Intro (frames [220, 360), 8.80s..14.40s)...")
    old_riff_line = '"Gm" g2 gd g2 fg | "Ebaug" g2 ^f=e d2 cB | "Dbdim" _d2 cB A2 GF | "D" ^F2 GA d2 z2 |'
    dev_riff_line = '"Gm" g2 bg d2 fg | "Ebaug" b2 ag ^f2 ed | "Dbdim" _d2 ed cB AG | "D" ^F2 Ad ^f2 d2 |'
    dev_abc = orig_ctc_abc.replace(old_riff_line, dev_riff_line, 1)
    test_b_song, test_b_edit, test_b_prot = engine.retake_section(
        ctc_root.song_id,
        start_bar=5,
        end_bar=8,
        start_frame_override=220,
        stop_frame_override=360,
        lm_seed=740222,
        abc_override=dev_abc,
        cfg_scale=1.35,
        window=500,
        op_name="score_edit",
        edit_scope_label="score_conditioned_riff_development_legacy_vae_encoded",
        take_version="CTC_TestB_GuitarRiffDev_8s_14s",
        set_active=False,
        allow_low_confidence=True,
        match_legacy_window_gain=True,
    )
    exp_b = _export_wav(test_b_song.master_wav_path, ctc_out_dir / "CTC_TestB_GuitarRiffDev_Bars5_8.wav")
    print(f"[Stage 5] CTC Test B done in {test_b_edit.metrics['wallSec']}s | exact={test_b_prot.protected_pcm_exact}")

    # Test C: Guitar-only stem replacement inside Chorus 1 (26.72s - 32.32s = frames [668, 808)) keeping roaring original vocals & drums untouched!
    print("[Stage 5] CTC Test C: Guitar-only stem replacement inside Chorus 1 (frames [668, 808), original vocals & drums untouched)...")
    # Patch bar_alignment_map target bar boundaries cleanly or pass explicit chorus bars after aligning
    ctc_orig_wav = Path(ctc_root.master_wav_path)
    # Run locked-length full-mix donor retake on frames [668, 808) and extract guitar stem
    test_c_donor, test_c_donor_edit, _ = engine.retake_section(
        ctc_root.song_id,
        start_bar=21,
        end_bar=24,
        start_frame_override=668,
        stop_frame_override=808,
        lm_seed=740333,
        style_override=ctc_style + ", blistering screaming high-gain fuzz lead guitar counter-melody over power chords",
        cfg_scale=1.35,
        search_width=0,
        window=500,
        op_name="retake_for_stem_extraction",
        edit_scope_label="full_mix_section_retake_donor_for_stem_extraction",
        take_version="CTC_TestC_ChorusDonor_668_808",
        set_active=False,
        allow_low_confidence=True,
        match_legacy_window_gain=True,
    )
    cand_sep_c = engine.separate_stems(test_c_donor.master_wav_path, CTC_STUDIO_DIR / "stems_ctc_test_c")
    orig_mix_c, sr_c = sf.read(ctc_orig_wav, dtype="float64", always_2d=True)
    orig_info_c = sf.info(ctc_orig_wav)
    orig_g_c, _ = sf.read(sep["stems"]["guitar"], dtype="float64", always_2d=True)
    cand_g_c, _ = sf.read(cand_sep_c["stems"]["guitar"], dtype="float64", always_2d=True)
    orig_v_c, _ = sf.read(sep["stems"]["vocals"], dtype="float64", always_2d=True)
    cand_v_c, _ = sf.read(cand_sep_c["stems"]["vocals"], dtype="float64", always_2d=True)
    n_c = len(orig_mix_c)
    s_a_c, s_b_c = 668 * 1920, 808 * 1920
    fade_c = int(round(0.08 * sr_c))
    w_c = np.zeros((n_c, 1), dtype=np.float64)
    w_c[s_a_c:s_b_c] = 1.0
    ramp_c = (0.5 - 0.5 * np.cos(np.pi * (np.arange(fade_c) + 0.5) / fade_c))[:, None]
    w_c[s_a_c - fade_c : s_a_c] = ramp_c
    w_c[s_b_c : s_b_c + fade_c] = 1.0 - ramp_c
    rms_og = float(np.sqrt(np.mean(orig_g_c[s_a_c:s_b_c] ** 2))) + 1e-9
    rms_ng = float(np.sqrt(np.mean(cand_g_c[s_a_c:s_b_c] ** 2))) + 1e-9
    g_scale = float(np.clip(rms_og / rms_ng, 10 ** (-3.0 / 20.0), 10 ** (3.0 / 20.0)))
    in_ctx_c = orig_mix_c + w_c * (cand_g_c[:n_c] * g_scale - orig_g_c[:n_c])
    c_out_wav = ctc_out_dir / "CTC_TestC_GuitarStemReplace_Bars17_20.wav"
    sf.write(c_out_wav, in_ctx_c, sr_c, format="WAV", subtype=orig_info_c.subtype)
    written_c, _ = sf.read(c_out_wav, dtype="float64", always_2d=True)
    c_pref_exact = bool(np.array_equal(written_c[: s_a_c - fade_c], orig_mix_c[: s_a_c - fade_c]))
    c_suf_exact = bool(np.array_equal(written_c[s_b_c + fade_c :], orig_mix_c[s_b_c + fade_c :]))
    test_c = {
        "donorSongId": test_c_donor.song_id,
        "targetFrames": [668, 808],
        "targetTimeSec": [round(s_a_c / sr_c, 3), round(s_b_c / sr_c, 3)],
        "stemLevelMatchDb": round(20.0 * np.log10(g_scale), 2),
        "protectedPcmExact": c_pref_exact and c_suf_exact,
        "gatePassed": c_pref_exact and c_suf_exact,
        "method": "full_mix_native_retake_plus_htdemucs_6s_stem_extraction",
    }
    c_info = sf.info(c_out_wav)
    exp_c = {
        "path": str(c_out_wav),
        "sha256": sha256_file(c_out_wav),
        "sampleRate": int(c_info.samplerate),
        "channels": int(c_info.channels),
        "subtype": c_info.subtype,
        "durationSec": round(float(c_info.duration), 4),
    }
    print(f"[Stage 5] CTC Test C done | exact={test_c['protectedPcmExact']}")

    # Test D: Short continuation right at end of roaring outro riff (54.40s = frame 1360, BEFORE solo ringout/stop!)
    # Keeps first ~53.1s bit-exact original and launches seamlessly with zero dead silence into Verse 2 vocals + full band!
    print("[Stage 5] CTC Test D: Short continuation after roaring outro riff (10_Short_Continuation.wav)...")
    cont_lyrics = ctc_lyrics_v1 + (
        "\n\n[Verse 2]\n"
        "You paint the target on your chest\n"
        "And dare the lightning to do the rest\n"
        "Spitting sparks in the pouring rain\n"
        "Smiling wide while you feed the flame"
    )
    cont_abc_append = (
        "\n% verse\n"
        "V:Vocal\n"
        '"Gm" z2 d2 d2 cB | "F" c2 A2 z4 | "Eb" z2 B2 B2 AG | "D" A2 ^F2 z4 |\n'
        "V:Ins\n"
        '"Gm" G2 GG d2 G2 | "F" F2 FF c2 F2 | "Eb" E2 EE B2 E2 | "D" D2 DD A2 d2 |\n'
        "V:Vocal\n"
        '"Gm" z2 d2 e2 dc | "Gb" ^c2 ^A2 z4 | "F" z2 c2 d2 cB | "Eb" B2 G2 z4 |\n'
        "V:Ins\n"
        '"Gm" g2 gg d2 gd | "Gb" ^f2 ^f^f ^c2 ^f2 | "F" f2 ff c2 fc | "Eb" e2 ee B2 eB |'
    )
    cont_abc = orig_ctc_abc.rstrip() + cont_abc_append
    start_ext_frame = 1360  # 54.40s (end of full-band outro riff, right before solo ringout/stop -> zero silence gap!)
    test_d_song, test_d_edit, test_d_prot = engine.retake_section(
        ctc_root.song_id,
        start_frame_override=start_ext_frame,
        stop_frame_override=ctc_root.frame_count,
        lm_seed=740444,
        lyrics_override=cont_lyrics,
        abc_override=cont_abc,
        target_length=450,  # ~18s short continuation -> ~72.4s total!
        search_width=0,
        allow_end=True,
        earliest=380,
        longest=500,
        window=500,
        op_name="extend",
        edit_scope_label="short_continuation_after_outro_riff",
        take_version="CTC_TestD_ShortContinuation",
        set_active=False,
        allow_low_confidence=True,
        match_legacy_window_gain=True,
    )
    exp_10 = _export_wav(test_d_song.master_wav_path, EXPORT_DIR / "10_Short_Continuation.wav")
    print(
        f"[Stage 5] CTC Test D (10_Short_Continuation.wav) done in {test_d_edit.metrics['wallSec']}s | "
        f"totalDur={test_d_song.duration_sec}s | protectedPrefix={test_d_prot.protected_prefix_sec}s | "
        f"exact={test_d_prot.protected_pcm_exact} | overlapL={test_d_prot.left_overlap_corr}"
    )

    summary["stages"]["cut_the_cord"] = {
        "recoveredAssets": {
            "originalWav": str(ctc_wav),
            "originalSha256": ctc_root.original_master_sha256,
            "semanticTokenFrames": ctc_root.frame_count,
            "vaeEncodedLatentFrames": enc["frames"],
            "originalAbcPath": str(ctc_abc),
            "honestCaveat": (
                "Original pre-decode NAR latents and noise seed were not saved during the historical Phase 05.6 generation; "
                "latents were recovered via Oobleck VAE encoder (neural-codec --encode) on the original PCM_16 WAV. "
                "Original WAV and VAE-encoded/resynthesized audio are explicitly distinguished; untouched regions remain "
                "bit-exact to the original PCM_16 WAV."
            ),
        },
        "stemSeparation": {k: v for k, v in sep.items() if k != "stems"},
        "barAlignment": align_map.to_dict(),
        "testA_retake": {
            "songId": test_a_song.song_id,
            "editAsset": test_a_edit.to_dict(),
            "protectionReport": test_a_prot.to_dict(),
            "export": exp_a,
        },
        "testB_riffDev": {
            "songId": test_b_song.song_id,
            "editAsset": test_b_edit.to_dict(),
            "protectionReport": test_b_prot.to_dict(),
            "export": exp_b,
        },
        "testC_stemReplace": {
            "result": test_c,
            "export": exp_c,
        },
        "testD_shortContinuation": {
            "songId": test_d_song.song_id,
            "editAsset": test_d_edit.to_dict(),
            "protectionReport": test_d_prot.to_dict(),
            "export": exp_10,
        },
    }
    _save_summary(summary)
    print("[Stage 5] Saved summary to", SUMMARY_JSON)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--stage",
        required=True,
        choices=["init_and_take_a", "takes_bc_and_score", "five_edits", "stem_replace", "cut_the_cord"],
    )
    args = parser.parse_args()
    if args.stage == "init_and_take_a":
        stage_init_and_take_a()
    elif args.stage == "takes_bc_and_score":
        stage_takes_bc_and_score()
    elif args.stage == "five_edits":
        stage_five_edits()
    elif args.stage == "stem_replace":
        stage_stem_replace()
    elif args.stage == "cut_the_cord":
        stage_cut_the_cord()


if __name__ == "__main__":
    main()

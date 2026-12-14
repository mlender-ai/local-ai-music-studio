"""Phase 08 Section 02 — Reverse-Engineering Historical Music Productions.

Forensically analyzes actual local generation metadata, ABC scores, semantic tokens,
latents, request configs, and real audio takes across:
  - AFTER HOURS (F2, v6-v10 failures, Phase 07 v2-v7)
  - December Table (native 10225, chorus edit, vocal phrasing, instrumental remakes)
  - Kieru Yume (v1 s7101, v1-Rev..v1-Rev6.16, SVC v1-Rev7 rejection)
  - Cut The Cord (v1-v3, cot=full + abc_override breakthrough)
  - Additional studio baselines (Pale Blue Dot, Phase060 Studio)

Produces generalized, non-song-specific engineering priors and causal rules
for the Controllable Music Production Engine.
"""

from __future__ import annotations

import dataclasses
import json
import math
import re
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf


REPO_ROOT = Path(__file__).resolve().parents[2]
CODEX_ROOT = Path("/Users/cocteau/Documents/ChatGPT/ai music studio")


@dataclasses.dataclass
class HistoricalTakeRecord:
    take_id: str
    song_family: str  # "AFTER_HOURS" | "DECEMBER_TABLE" | "KIERU_YUME" | "CUT_THE_CORD" | "OTHER"
    label: str
    user_verdict: str  # "USER_APPROVED" | "USER_REJECTED" | "AGENT_AUDITED_PENDING"
    user_feedback_summary: str
    failure_mechanisms: list[str]
    wav_path: str | None
    request_path: str | None
    abc_path: str | None
    tokens_path: str | None
    latents_path: str | None
    generation_params: dict[str, Any]
    abc_stats: dict[str, Any]
    audio_stats: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)


def _inspect_abc_text(text: str) -> dict[str, Any]:
    if not text or not text.strip():
        return {
            "present": False,
            "charCount": 0,
            "barMarkers": 0,
            "hasVocalVoice": False,
            "hasInsVoice": False,
            "hasBracketChordsInIns": False,
            "chordSymbolCount": 0,
            "quotedChords": [],
            "sectionComments": [],
        }
    ins_lines = []
    in_ins = False
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("V:"):
            in_ins = "ins" in s.lower()
        elif in_ins and not s.startswith("%"):
            ins_lines.append(s)
    ins_body = "\n".join(ins_lines)
    # Detect bracket polyphony like [E2G2B2] inside V:Ins (known Phase 07 arrangement trap)
    has_bracket_chords = bool(re.search(r"\[[A-Ga-g][#b^_=0-9',/]+[A-Ga-g]", ins_body))
    quoted = re.findall(r'"([A-G][#b]?[a-zA-Z0-9#b/+]*)"', text)
    sections = re.findall(r"%\s*\[([^\]]+)\]", text)
    return {
        "present": True,
        "charCount": len(text),
        "barMarkers": text.count("|"),
        "hasVocalVoice": bool(re.search(r"V:\s*Vocal", text, re.IGNORECASE)),
        "hasInsVoice": bool(re.search(r"V:\s*Ins", text, re.IGNORECASE)),
        "hasBracketChordsInIns": has_bracket_chords,
        "chordSymbolCount": len(quoted),
        "quotedChords": list(dict.fromkeys(quoted))[:16],
        "sectionComments": sections[:16],
    }


def _inspect_audio_quick(wav_path: Path | None) -> dict[str, Any]:
    if not wav_path or not wav_path.is_file():
        return {"exists": False}
    info = sf.info(str(wav_path))
    # Sample up to 60s across start/mid/end to keep forensic scan fast (<0.1s/file)
    sr = info.samplerate
    total_frames = info.frames
    if total_frames <= sr * 60:
        arr, _ = sf.read(str(wav_path), dtype="float64", always_2d=True)
    else:
        seg = sr * 20
        a1, _ = sf.read(str(wav_path), start=0, frames=seg, dtype="float64", always_2d=True)
        mid = max(0, (total_frames - seg) // 2)
        a2, _ = sf.read(str(wav_path), start=mid, frames=seg, dtype="float64", always_2d=True)
        a3, _ = sf.read(str(wav_path), start=max(0, total_frames - seg), frames=seg, dtype="float64", always_2d=True)
        arr = np.concatenate([a1, a2, a3], axis=0)

    rms = float(np.sqrt(np.mean(arr ** 2)) + 1e-12)
    peak = float(np.max(np.abs(arr)) + 1e-12)
    clip_cnt = int(np.sum(np.abs(arr) >= 0.999))
    stereo_corr = None
    if arr.shape[1] >= 2:
        l_ch = arr[:, 0] - np.mean(arr[:, 0])
        r_ch = arr[:, 1] - np.mean(arr[:, 1])
        denom = float(np.linalg.norm(l_ch) * np.linalg.norm(r_ch))
        if denom > 1e-12:
            stereo_corr = round(float(np.dot(l_ch, r_ch) / denom), 4)
    # 1-second RMS dynamic range
    hop = sr
    n_sec = len(arr) // hop
    sec_rms = [
        20.0 * math.log10(float(np.sqrt(np.mean(arr[i * hop : (i + 1) * hop] ** 2)) + 1e-12))
        for i in range(max(1, n_sec))
    ]
    active_rms = [v for v in sec_rms if v > -50.0]
    dyn_p90_p10 = round(float(np.percentile(active_rms, 90) - np.percentile(active_rms, 10)), 2) if len(active_rms) >= 3 else 0.0
    return {
        "exists": True,
        "durationSec": round(info.duration, 3),
        "sampleRate": sr,
        "channels": info.channels,
        "subtype": info.subtype,
        "rmsDbfs": round(20.0 * math.log10(rms), 2),
        "peakDbfs": round(20.0 * math.log10(peak), 2),
        "crestDb": round(20.0 * math.log10(peak / rms), 2),
        "clippedSamples": clip_cnt,
        "stereoPhaseCorr": stereo_corr,
        "activeDynamicSpanDb": dyn_p90_p10,
    }


def _inspect_request(req_path: Path | None, tok_path: Path | None, abc_path: Path | None) -> tuple[dict[str, Any], dict[str, Any]]:
    params: dict[str, Any] = {"requestExists": False}
    abc_text = ""
    if req_path and req_path.is_file():
        d = json.loads(req_path.read_text(encoding="utf-8"))
        src_tok = (d.get("source_tokens") or "").strip()
        src_count = len([x for x in src_tok.replace("\n", ",").split(",") if x.strip()]) if src_tok else 0
        cot = d.get("cot", "full")
        abc_in = d.get("abc") or ""
        # Detect silent ABC drop bug: cot="off" with non-empty abc!
        silent_abc_drop = (cot == "off") and bool(abc_in.strip())
        # Detect CFG score cancellation: cfg_scale > 1.0 in stock yue2.cpp puts identical abc in uncond!
        cfg_val = d.get("cfg_scale", -1.0)
        cfg_cancels_abc = (cot != "off") and (cfg_val is not None and float(cfg_val) > 1.0)
        params = {
            "requestExists": True,
            "cot": cot,
            "cfgScale": cfg_val,
            "steps": d.get("steps"),
            "lmSeed": d.get("lm_seed"),
            "noiseSeed": d.get("seed"),
            "requestedDurationSec": d.get("duration"),
            "hasInputAbc": bool(abc_in.strip()),
            "inputAbcChars": len(abc_in),
            "styleChars": len(d.get("style") or ""),
            "lyricsChars": len(d.get("lyrics") or ""),
            "hasSourceTokens": bool(src_tok),
            "sourceTokenFrames": src_count,
            "sourceStartSec": d.get("source_start"),
            "sourceEndSec": d.get("source_end"),
            "contextDurationSec": (
                round(float(d.get("source_end") or 0.0) - float(d.get("source_start") or 0.0), 2)
                if src_tok and d.get("source_end") is not None
                else 0.0
            ),
            "silentAbcDropBug": silent_abc_drop,
            "stockCfgCancelsAbc": cfg_cancels_abc,
            "semanticSampling": d.get("semantic_sampling"),
        }
        if abc_in.strip():
            abc_text = abc_in
    if abc_path and abc_path.is_file():
        abc_text = abc_path.read_text(encoding="utf-8")
    if tok_path and tok_path.is_file():
        toks = [x for x in tok_path.read_text(encoding="utf-8").strip().replace("\n", ",").split(",") if x.strip()]
        params["outputTokenFrames"] = len(toks)
        params["outputTokenSec"] = round(len(toks) / 25.0, 2)
    return params, _inspect_abc_text(abc_text)


def build_historical_production_catalog() -> list[HistoricalTakeRecord]:
    """Assemble ground-truth empirical catalog across AFTER HOURS, December Table, Kieru Yume, and Cut The Cord."""
    specs: list[dict[str, Any]] = [
        # --- AFTER HOURS ---
        dict(
            take_id="ah_f2_core",
            song_family="AFTER_HOURS",
            label="F2 Approved Core Groove (8.89s YuE2 Native)",
            user_verdict="USER_APPROVED",
            user_feedback_summary="User approved F2 groove, bass pocket, and 108 BPM Em9-A13-Cmaj9-B7#9 funk identity.",
            failure_mechanisms=[],
            wav=REPO_ROOT / "outputs/exports/Phase070_Quality_Recovery/00_approved_baselines/F2_core_groove_song_89826d564e.wav",
            req=None, abc=None, tok=None, lat=None,
        ),
        dict(
            take_id="ah_s2_native_band",
            song_family="AFTER_HOURS",
            label="AFTER HOURS s2 YuE2 Native Vocal + Band Baseline",
            user_verdict="USER_APPROVED",
            user_feedback_summary="User preferred native YuE2 full-band cohesion before destructive external edits.",
            failure_mechanisms=[],
            wav=REPO_ROOT / "outputs/exports/Phase070_Quality_Recovery/00_approved_baselines/s2_native_vocal_band_song_771fd2a329.wav",
            req=None, abc=None, tok=None, lat=None,
        ),
        dict(
            take_id="ah_v10_vst_fail",
            song_family="AFTER_HOURS",
            label="AFTER HOURS v10 CleanStudio EXS24/VST3 Instrumental Attempt",
            user_verdict="USER_REJECTED",
            user_feedback_summary="VST/sampler solo & session sounded unnatural compared to native YuE2 cohesion.",
            failure_mechanisms=["composition_design_failure", "audio_processing_failure"],
            wav=REPO_ROOT / "outputs/exports/Phase062_After_Hours/10_Instrumental_AFTER_HOURS_CleanStudio_Master.wav",
            req=None, abc=None, tok=None, lat=None,
        ),
        dict(
            take_id="ah_v8_release_fail",
            song_family="AFTER_HOURS",
            label="AFTER HOURS v8 Release Master (np.interp + loop fatigue + muffled fill)",
            user_verdict="USER_REJECTED",
            user_feedback_summary="Drum fill muffled/eaten, solo behind chorus clashed, 2nd half repeated like a static loop.",
            failure_mechanisms=["audio_processing_failure", "composition_design_failure", "rhythm_collision"],
            wav=REPO_ROOT / "outputs/exports/Phase062_After_Hours/07_Final_Master_AFTER_HOURS_F2_DrFonk.wav",
            req=None, abc=None, tok=None, lat=None,
        ),
        dict(
            take_id="ah_v9_perc_collision_fail",
            song_family="AFTER_HOURS",
            label="AFTER HOURS v9 External Loop + Synth Overlay (Beat Masking & Clash)",
            user_verdict="USER_REJECTED",
            user_feedback_summary="Added percussion/break ate the original beat; severe dissonance; unlistenable.",
            failure_mechanisms=["rhythm_collision", "audio_processing_failure", "candidate_evaluation_failure"],
            wav=REPO_ROOT / "outputs/exports/Phase062_After_Hours/08d_AFTER_HOURS_F2_With_Dreamy_Vocal_Master.wav",
            req=None, abc=None, tok=None, lat=None,
        ),
        dict(
            take_id="ah_v2_alienwah_fail",
            song_family="AFTER_HOURS",
            label="AFTER HOURS Phase07 v2 (Alien Guitar / Late Ch2 / Identical Verses)",
            user_verdict="USER_REJECTED",
            user_feedback_summary="Weird squeaking alien guitar, Ch2 arrived too late, Verse 1 & 2 identical, no climax.",
            failure_mechanisms=["composition_design_failure", "model_control_limit"],
            wav=REPO_ROOT / "outputs/exports/Phase070_Quality_Recovery/99_rejected_research/rejected_gate7_v2_user_critique_alienwah_flat_latech2.wav",
            req=None, abc=None, tok=None, lat=None,
        ),
        dict(
            take_id="ah_v3_flat_vocal_fail",
            song_family="AFTER_HOURS",
            label="AFTER HOURS Phase07 v3 (Flat Vocal / Unfitting 1:56 Solo)",
            user_verdict="USER_REJECTED",
            user_feedback_summary="Vocal lacked melodic contour ('음율'), 1:56 classical arpeggio solo broke funk vibe.",
            failure_mechanisms=["vocal_synthesis_failure", "composition_design_failure"],
            wav=REPO_ROOT / "outputs/exports/Phase070_Quality_Recovery/99_rejected_research/rejected_v3_user_critique_no_melody_bad_156_solo.wav",
            req=None, abc=None, tok=None, lat=None,
        ),
        dict(
            take_id="ah_v4_replaced_f2_fail",
            song_family="AFTER_HOURS",
            label="AFTER HOURS Phase07 v4 (Replaced F2 With Brand New Song)",
            user_verdict="USER_REJECTED",
            user_feedback_summary="User explicitly demanded improving existing F2 instrumental, not inventing a new song.",
            failure_mechanisms=["conditioning_delivery_failure", "token_time_mapping_failure"],
            wav=REPO_ROOT / "outputs/exports/Phase070_Quality_Recovery/99_rejected_research/rejected_v4_off_track_replaced_F2_with_new_song.wav",
            req=None, abc=None, tok=None, lat=None,
        ),
        dict(
            take_id="ah_v5_sparse_gaps_fail",
            song_family="AFTER_HOURS",
            label="AFTER HOURS Phase07 v5 (Excess Rest Gaps / Flat Pulse / Missing Vocoder)",
            user_verdict="USER_REJECTED",
            user_feedback_summary="Too many empty rest gaps, unclear bridge/chorus/climax progression, monotonous vocal rhythm.",
            failure_mechanisms=["composition_design_failure", "conditioning_delivery_failure"],
            wav=REPO_ROOT / "outputs/exports/Phase070_Quality_Recovery/99_rejected_research/rejected_v5_f2_sparse_flat_novocoder_weaksolo.wav",
            req=None, abc=None, tok=None, lat=None,
        ),
        dict(
            take_id="ah_v6_over_vocoder_mono_solo_fail",
            song_family="AFTER_HOURS",
            label="AFTER HOURS Phase07 v6 (Excess Ad-Libs / Monophonic Solo / Clipped End)",
            user_verdict="USER_REJECTED",
            user_feedback_summary="2min+ session energy liked, but over-adlibbed vocal, vocoder everywhere, monophonic solo, cut ending.",
            failure_mechanisms=["conditioning_delivery_failure", "model_control_limit"],
            wav=REPO_ROOT / "outputs/exports/Phase070_Quality_Recovery/99_rejected_research/rejected_v6_f2_over_vocoder_mono_solo_clipped_end.wav",
            req=None, abc=None, tok=None, lat=None,
        ),
        dict(
            take_id="ah_v7_f2_master",
            song_family="AFTER_HOURS",
            label="AFTER HOURS Phase07 v7 F2 Master (Short-Context Hop2 + Guided CFG 1.8)",
            user_verdict="AGENT_AUDITED_PENDING",
            user_feedback_summary="20s sliced Bridge context + CFG 1.8 broke 109s inertia (+48.96 dB solo guitar), bit-exact F2 prefix.",
            failure_mechanisms=[],
            wav=REPO_ROOT / "outputs/exports/Phase070_Quality_Recovery/AFTER_HOURS_Phase07_v7_F2_Master.wav",
            req=REPO_ROOT / "outputs/exports/Phase070_Quality_Recovery/18_v7b_hop1_rapv2_ch2_bridge/v7b_hop1_s9971_request.json",
            abc=REPO_ROOT / "outputs/exports/Phase070_Quality_Recovery/18_v7b_hop1_rapv2_ch2_bridge/v7b_hop1_s9971_score.abc",
            tok=REPO_ROOT / "outputs/exports/Phase070_Quality_Recovery/18_v7b_hop1_rapv2_ch2_bridge/v7b_hop1_s9971_tokens.csv",
            lat=None,
        ),
        # --- DECEMBER TABLE (Codex Production History) ---
        dict(
            take_id="dt_native_10225",
            song_family="DECEMBER_TABLE",
            label="December Table Native 10225 (cot=full self-planned 244-bar City Pop)",
            user_verdict="USER_APPROVED",
            user_feedback_summary="Strong 1980s Tokyo city-pop groove & vocal cohesion; user kept original playing, wanted 4:21-4:26 vocal line fixed.",
            failure_mechanisms=[],
            wav=CODEX_ROOT / "outputs/december-table-native/december-native-10225.wav",
            req=CODEX_ROOT / "outputs/december-table-native/december-native-10225_request.json",
            abc=CODEX_ROOT / "outputs/december-table-native/december-native-10225_score.abc",
            tok=CODEX_ROOT / "outputs/december-table-native/december-native-10225_tokens.csv",
            lat=CODEX_ROOT / "outputs/december-table-native/december-native-10225_latents.vae",
        ),
        dict(
            take_id="dt_chorus_edit_fail",
            song_family="DECEMBER_TABLE",
            label="December Table YuE2 Chorus Edit (source_tokens + stock CFG 1.3)",
            user_verdict="USER_REJECTED",
            user_feedback_summary="Stock YuE2 continuation could not surgically change a single sung vocal melody without altering band/timbre.",
            failure_mechanisms=["model_control_limit", "vocal_synthesis_failure", "conditioning_delivery_failure"],
            wav=CODEX_ROOT / "outputs/december-table-chorus-edit/chorus-final.wav",
            req=CODEX_ROOT / "outputs/december-table-chorus-edit/chorus-final_request.json",
            abc=CODEX_ROOT / "outputs/december-table-chorus-edit/chorus-final_score.abc",
            tok=CODEX_ROOT / "outputs/december-table-chorus-edit/chorus-final_tokens.csv",
            lat=CODEX_ROOT / "outputs/december-table-chorus-edit/chorus-final_latents.vae",
        ),
        dict(
            take_id="dt_studio_drums_mechanical_fail",
            song_family="DECEMBER_TABLE",
            label="December Table Studio Drums / MIDI Remake (Mechanical Drums & Guitar)",
            user_verdict="USER_REJECTED",
            user_feedback_summary="Replacing native band with rule-based MIDI stems sounded mechanical and lost original studio chemistry.",
            failure_mechanisms=["composition_design_failure", "audio_processing_failure"],
            wav=CODEX_ROOT / "outputs/exports/december-table-drum/December Table - Studio Drums.wav",
            req=None, abc=None, tok=None, lat=None,
        ),
        dict(
            take_id="dt_original_vocal_master",
            song_family="DECEMBER_TABLE",
            label="December Table Original Vocal Master (Mastered Native City Pop)",
            user_verdict="USER_APPROVED",
            user_feedback_summary="Mastered native December Table baseline preserving original band & vocal cohesion.",
            failure_mechanisms=[],
            wav=CODEX_ROOT / "outputs/exports/december-table-original-vocal/December Table - Original Vocal.wav",
            req=None, abc=None, tok=None, lat=None,
        ),
        dict(
            take_id="dt_session_groove_fail",
            song_family="DECEMBER_TABLE",
            label="December Table Session Groove (Too-Frequent MIDI Drum Fills)",
            user_verdict="USER_REJECTED",
            user_feedback_summary="User found drum fills too frequent across the MIDI remake.",
            failure_mechanisms=["composition_design_failure"],
            wav=CODEX_ROOT / "outputs/exports/december-table-session/December Table - Session Groove.wav",
            req=None, abc=None, tok=None, lat=None,
        ),
        dict(
            take_id="dt_straight_beat_fail",
            song_family="DECEMBER_TABLE",
            label="December Table Straight Beat (Missing Opening Fill / Band Timing Issues)",
            user_verdict="USER_REJECTED",
            user_feedback_summary="User missed the opening fill and reported timing and harmony issues across the band.",
            failure_mechanisms=["composition_design_failure", "token_time_mapping_failure"],
            wav=CODEX_ROOT / "outputs/exports/december-table-steady/December Table - Straight Beat.wav",
            req=None, abc=None, tok=None, lat=None,
        ),
        dict(
            take_id="dt_rising_phrase_elastic",
            song_family="DECEMBER_TABLE",
            label="December Table Relaxed Chorus + Rising Phrase (Formant-Preserving Elastic Vocal)",
            user_verdict="AGENT_AUDITED_PENDING",
            user_feedback_summary="Formant-preserving elastic pitch/time warping edited vocal melody & cadence over untouched backing.",
            failure_mechanisms=[],
            wav=CODEX_ROOT / "outputs/exports/december-table-chorus-phrasing/December Table - Relaxed Chorus.wav",
            req=None, abc=None, tok=None, lat=None,
        ),
        # --- KIERU YUME ---
        dict(
            take_id="ky_v1_s7101_anchor",
            song_family="KIERU_YUME",
            label="Kieru Yume v1 s7101 (cot=full, CFG 1.6 — User-Beloved Original Groove & Intro)",
            user_verdict="USER_APPROVED",
            user_feedback_summary="User praised v1 instrumental & vibe as the best baseline; wanted tighter runtime, longer explosive solo, cleaner vocal breathing.",
            failure_mechanisms=[],
            wav=REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume/01_proof1_intro_to_interlude/kieru_proof1_A_cotfull_s7101.wav",
            req=REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume/01_proof1_intro_to_interlude/kieru_proof1_A_cotfull_s7101_request.json",
            abc=REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume/01_proof1_intro_to_interlude/kieru_proof1_A_cotfull_s7101_score.abc",
            tok=REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume/01_proof1_intro_to_interlude/kieru_proof1_A_cotfull_s7101_tokens.csv",
            lat=None,
        ),
        dict(
            take_id="ky_v1rev6_clean3seam",
            song_family="KIERU_YUME",
            label="Kieru Yume v1-Rev6.1 (Pure Native 3-Seam Clean Master, Approved Instrumental)",
            user_verdict="USER_APPROVED",
            user_feedback_summary="User praised instrumental & song structure ('인스트루멘탈은 지금 완벽하거든?', '곡구성은 너무 좋은데'), requested 2 transition symmetries.",
            failure_mechanisms=[],
            wav=REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev6/Kieru_Yume_wo_Daite_Phase07_v1Rev6_PreMaster_48k24.wav",
            req=REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev/01_stage1_tight_clean_from_s7101/kieru_v1rev_s1_B_cfg125_s7402_request.json",
            abc=None, tok=None, lat=None,
        ),
        dict(
            take_id="ky_v1rev7_svc_noise_fail",
            song_family="KIERU_YUME",
            label="Kieru Yume v1-Rev7 YingMusic-SVC Vocal Replacement (Noise Rejection)",
            user_verdict="USER_REJECTED",
            user_feedback_summary="Demucs vocal separation bleed + SVC resynthesis introduced audible noise ('노이즈가 너무 심해').",
            failure_mechanisms=["vocal_synthesis_failure", "audio_processing_failure"],
            wav=REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_Vocal_AB/FINAL_AB_COMPARE/01_YingMusicSVC_PureHuman_Chorus2.wav",
            req=None, abc=None, tok=None, lat=None,
        ),
        dict(
            take_id="ky_v1rev614_rushed_fail",
            song_family="KIERU_YUME",
            label="Kieru Yume v1-Rev6.14 (Off-Beat 2nd Pre-Chorus Crash & Awkward Bridge Collage)",
            user_verdict="USER_REJECTED",
            user_feedback_summary="2nd chorus crashed immediately after konomamade without breathing; ending collage sounded awkward.",
            failure_mechanisms=["token_time_mapping_failure", "audio_processing_failure"],
            wav=REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev614/Kieru_Yume_wo_Daite_Phase07_v1Rev614_PreMaster_48k24.wav",
            req=None, abc=None, tok=None, lat=None,
        ),
        dict(
            take_id="ky_v1rev615_new_comp_fail",
            song_family="KIERU_YUME",
            label="Kieru Yume v1-Rev6.15 Native Spot Retake (2:59 Chew / 3:12 New Comp / 4:01 Noise)",
            user_verdict="USER_REJECTED",
            user_feedback_summary="Splicing newly generated YuE2 segments chewed 2:59, altered 3:12 melody, and introduced 4:01 fast-forward/VAE noise.",
            failure_mechanisms=["model_control_limit", "token_time_mapping_failure", "audio_processing_failure"],
            wav=REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev615/Kieru_Yume_wo_Daite_Phase07_v1Rev615_PreMaster_48k24.wav",
            req=None, abc=None, tok=None, lat=None,
        ),
        dict(
            take_id="ky_v1rev616_orig_only",
            song_family="KIERU_YUME",
            label="Kieru Yume v1-Rev6.16 100% Original-Audio Only Master (Bar-1 Breath + Full Fill)",
            user_verdict="AGENT_AUDITED_PENDING",
            user_feedback_summary="Zero new composition; exact Bar-1 Beat-1 1.31s breath on Spot A, 2-beat breath + uncut s7604 fill on Spot B.",
            failure_mechanisms=[],
            wav=REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev616/Kieru_Yume_wo_Daite_Phase07_v1Rev616_PreMaster_48k24.wav",
            req=None, abc=None, tok=None, lat=None,
        ),
        # --- CUT THE CORD ---
        dict(
            take_id="ctc_v3_final",
            song_family="CUT_THE_CORD",
            label="Cut The Cord v3 FINAL (cot=full + abc_override 16th-Note Break, 57.4s Bit-Exact)",
            user_verdict="AGENT_AUDITED_PENDING",
            user_feedback_summary="Demonstrated cot=full + explicit ABC chord-pick break with 0.0 max diff on 57.4s prefix and overlapCorr=1.0.",
            failure_mechanisms=[],
            wav=REPO_ROOT / "outputs/exports/Cut_The_Cord_v3_Final/Cut_The_Cord_v3_FINAL.wav",
            req=None, abc=None, tok=None, lat=None,
        ),
        dict(
            take_id="p60_orig_yue2",
            song_family="OTHER",
            label="Phase 06.0 YuE2 Native Studio Baseline (00_Original_YuE2)",
            user_verdict="AGENT_AUDITED_PENDING",
            user_feedback_summary="Verified 4-stage yue-edit baseline (AR perform + KV join + NAR RePaint + sample-exact splice).",
            failure_mechanisms=[],
            wav=REPO_ROOT / "outputs/exports/Phase060_YuE2_Native_Studio/00_Original_YuE2.wav",
            req=None, abc=None, tok=None, lat=None,
        ),
    ]

    records: list[HistoricalTakeRecord] = []
    for sp in specs:
        req_p = sp["req"]
        abc_p = sp["abc"]
        tok_p = sp["tok"]
        lat_p = sp["lat"]
        wav_p = sp["wav"]
        gen_params, abc_stats = _inspect_request(req_p, tok_p, abc_p)
        audio_stats = _inspect_audio_quick(wav_p)
        records.append(
            HistoricalTakeRecord(
                take_id=sp["take_id"],
                song_family=sp["song_family"],
                label=sp["label"],
                user_verdict=sp["user_verdict"],
                user_feedback_summary=sp["user_feedback_summary"],
                failure_mechanisms=list(sp["failure_mechanisms"]),
                wav_path=str(wav_p) if (wav_p and wav_p.is_file()) else None,
                request_path=str(req_p) if (req_p and req_p.is_file()) else None,
                abc_path=str(abc_p) if (abc_p and abc_p.is_file()) else None,
                tokens_path=str(tok_p) if (tok_p and tok_p.is_file()) else None,
                latents_path=str(lat_p) if (lat_p and lat_p.is_file()) else None,
                generation_params=gen_params,
                abc_stats=abc_stats,
                audio_stats=audio_stats,
            )
        )
    return records


def derive_generalized_engineering_priors(records: list[HistoricalTakeRecord]) -> dict[str, Any]:
    """Extract generalizable (non-song-specific) causal findings from the empirical catalog."""
    by_verdict = {"USER_APPROVED": 0, "USER_REJECTED": 0, "AGENT_AUDITED_PENDING": 0}
    fail_counts: dict[str, int] = {}
    silent_abc_drops = []
    stock_cfg_cancels = []
    for r in records:
        by_verdict[r.user_verdict] = by_verdict.get(r.user_verdict, 0) + 1
        for fm in r.failure_mechanisms:
            fail_counts[fm] = fail_counts.get(fm, 0) + 1
        if r.generation_params.get("silentAbcDropBug"):
            silent_abc_drops.append(r.take_id)
        if r.generation_params.get("stockCfgCancelsAbc"):
            stock_cfg_cancels.append(r.take_id)

    return {
        "totalRecords": len(records),
        "verdictCounts": by_verdict,
        "failureMechanismFrequency": dict(sorted(fail_counts.items(), key=lambda kv: -kv[1])),
        "detectedSilentAbcDropBugs": silent_abc_drops,
        "detectedStockCfgScoreCancellation": stock_cfg_cancels,
        "generalizedCausalFindings": [
            {
                "factor": "ABC Score & Chain-of-Thought Interaction",
                "causalEffect": (
                    "Self-planned cot='full' (abc='') consistently produced the strongest full-song musical cohesion "
                    "(December Table 10225, Kieru Yume s7101). Passing abc!='' with cot='off' silently drops the entire "
                    "score in prompt.h:93. Bracket polyphony like [E2G2B2] inside V:Ins suppresses real guitar/synth solos."
                ),
                "engineRule": "Reject cot='off' when abc is supplied; sanitize V:Ins to clean monophonic/melodic cues + quoted chords.",
            },
            {
                "factor": "CFG Score Cancellation Bug in Stock yue2.cpp",
                "causalEffect": (
                    "In prompt.h:113, yue2_build_negative_ids() copies identical abc_ids into the unconditional CFG stream. "
                    "Raising cfg_scale > 1.0 therefore amplifies ONLY style/lyrics while CANCELLING ABC score edits!"
                ),
                "engineRule": "Implement cfg_mode='score_guided' and 'score_contrastive' directly in yue-edit.cpp.",
            },
            {
                "factor": "AR Context Length vs Arrangement Inertia",
                "causalEffect": (
                    "Long prior semantic context (>40-100s) locks YuE2 into previous instrumentation density (AFTER HOURS v6/v7b "
                    "monophonic solo; Kieru Yume Hop1/2). Trimming AR context to 12-25s before a transition/solo while preserving "
                    "full parent latents/tokens for NAR RePaint & sample-exact splicing broke inertia (+48.96 dB guitar lift)."
                ),
                "engineRule": "Expose explicit ar_context_limit in yue-edit.cpp while keeping full held latents for NAR RePaint.",
            },
            {
                "factor": "Entangled Full-Mix Stream vs Independent Vocal Control",
                "causalEffect": (
                    "YuE2 encodes vocals + entire band in a single 25 Hz token stream. Re-running YuE2 to fix one vocal line's "
                    "melody/prosody (December Table chorus-edit) or one transition (Kieru Yume v1-Rev6.15) mutates band timbre, "
                    "timing, or melody. Conversely, formant-preserving elastic pitch/time warping + differential remix edits "
                    "vocal melody/prosody EXACTLY while keeping the original instrumental untouched."
                ),
                "engineRule": "Route vocal melody/duration/timing/formant edits to deterministic VocalControlEngine; reserve YuE2 for full-mix composition or phrase donor generation.",
            },
            {
                "factor": "Unconstrained Join Lengths Break Beat Phase",
                "causalEffect": (
                    "Stock yue-edit score_joins() searches every frame offset (+-50 frames), permitting off-beat jumps and "
                    "causing splice chews (Kieru Yume 2:59, 4:01). Constraining join frame counts to exact beat-grid multiples "
                    "preserves bar/beat phase across boundaries."
                ),
                "engineRule": "Add explicit allowed_counts beat-grid filter to score_joins() in yue-edit.cpp.",
            },
            {
                "factor": "Technical-Only Metrics Miss Musical & Preference Failures",
                "causalEffect": (
                    "Multiple user-rejected takes (AFTER HOURS v3, v5, v6; Kieru Yume v1-Rev6.15; December Table Studio Drums) "
                    "passed LUFS/peak/clipping technical gates while failing melodic contour, groove feel, or original-identity preservation."
                ),
                "engineRule": "Strictly separate TechnicalQuality, MusicalQuality, and UserPreference; train empirical CandidateRanker on real labeled takes.",
            },
        ],
    }


def export_reverse_engineering_dataset(out_path: Path | str | None = None) -> dict[str, Any]:
    records = build_historical_production_catalog()
    priors = derive_generalized_engineering_priors(records)
    payload = {
        "schemaVersion": "phase08.reverse_engineering.v1",
        "priors": priors,
        "records": [r.to_dict() for r in records],
    }
    if out_path is not None:
        p = Path(out_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return payload

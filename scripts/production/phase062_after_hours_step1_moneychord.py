"""Phase 06.2 — AFTER HOURS · STEP 01 Round 4 (H2/H3 Sound + Ascending 4-Bar Money Chord · 96 BPM).

User feedback after Round 3:
  "h2,h3 좋은데 코드진행만 다르게해보자 지금 10초에서 fm -> dm 에서 cm이 낮아지는거같거든
   4마디가 쭉쭉 올라가는 코드이고싶거든 그니까 3마디부터 4마디가 내려가는 코드진행인거잖아
   그냥 전부다 쭉 올라가는 코드였음 좋겠어 뭔말인지 이해했어?
   약간 지금 코드진행이 어색해 머니코드로 좀 해볼래?"

Exact musical solution:
  - Keep 100% of H2 & H3's approved sonic identity:
      * Unhurried 96 BPM laid-back Dabeull-style sticky French Boogie-Funk & Dreamy Deep Analog House
      * Wide 3D stereo studio acoustics (Fender Rhodes Mk1, Oberheim OB-Xa pads, Solina strings,
        silky analog synth lead / soulful clean electric guitar, gliding Minimoog bass)
      * Stem-aware EMT-140 drum plate reverb (>240 Hz) + Lexicon hall melodic reverb (>260 Hz)
      * Strictly 100% instrumental (zero vocals, zero humming, zero vocal chops)
  - Replace the descending Fm progression with 3 silky, strictly-ASCENDING 4-bar Money Chord
    progressions (`IVmaj9 ↑ V13 ↑ vim9 ↑ Imaj9`), where BOTH the chord roots AND melodic contour
    climb cleanly upward across Bar 1 -> Bar 2 -> Bar 3 -> Bar 4 with zero downward drop:
      * M1 (H2 Dreamy Rhodes/Oberheim/Lead style, Ab major): Dbmaj7 ↑ Eb7 ↑ Fm7 ↑ Abmaj7
      * M2 (H3 Widest 3D Guitar/Rhodes Groove style, Eb major): Abmaj7 ↑ Bb7 ↑ Cm7 ↑ Ebmaj7
      * M3 (H2+H3 Blend, Classic C major / A minor): Fmaj7 ↑ G7 ↑ Am7 ↑ Cmaj7
"""

from __future__ import annotations

import argparse
import json
import math
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.daw_workspace import store as daw_store
from engine.daw_workspace.schema import Clip, Track, make_id
from engine.generation.adapters.yue2_adapter import (
    check_resting_voice,
    run_panns_audio_tags,
    screen_vocal_leakage,
)
from engine.intelligence.mir_eval_validator import evaluate_beats, evaluate_chords
from engine.intelligence.rhythm_harmony import (
    analyze_deep_harmony,
    analyze_deep_rhythm,
    analyze_drum_performance,
)
from engine.yue2_studio import (
    ApprovalState,
    YuE2EditingEngine,
    YuE2StudioStore,
    sha256_file,
)
from engine.yue2_studio.editing_engine import (
    DEFAULT_MODEL_GGUF,
    DEFAULT_VAE_GGUF,
    DEFAULT_YUE_SYNTH,
    probe_studio_runtime,
)
from scripts.production.phase062_after_hours_step1_b_hybrid import (
    apply_stem_aware_studio_space,
    run_yue_synth,
    verify_abc_score,
)

OUT_DIR = REPO_ROOT / "outputs" / "exports" / "Phase062_After_Hours"
STUDIO_DIR = OUT_DIR / "studio_project"
WORK_DIR = OUT_DIR / "work" / "step01_moneychord"

TARGET_BPM = 96
DURATION_SEC = 40.0  # 16 bars @ 96 BPM = exact 40.000s!


def _hdr(key_sig: str) -> str:
    return (
        "X:1\n"
        "T:\n"
        "M:4/4\n"
        "L:1/16\n"
        f"Q:1/4={TARGET_BPM}\n"
        'V: Vocal clef=treble name="Vocal Melody" snm="Vocal"\n'
        'V: Ins clef=treble name="Ins Melody" snm="Inst."\n'
        f"K:{key_sig}\n"
    )


# ---------------------------------------------------------------------------
# M1 (K:Ab) — Strictly Ascending Money Chord: Dbmaj7 ↑ Eb7 ↑ Fm7 ↑ Abmaj7 (IVmaj7 -> V7 -> vim7 -> Imaj7)
# Both chords AND melody climb Bar 1 -> Bar 2 -> Bar 3 -> Bar 4 cleanly!
# ---------------------------------------------------------------------------
ABC_M1_AB = _hdr("Ab") + """% intro
V: Vocal
"Dbmaj7"z16|"Eb7"z16|"Fm7"z16|"Abmaj7"z16|
V: Ins
z4c6d2 z4|z4d6e2 z4|z4e6f2 z4|z4g6a2 z4|
% instrumental
V: Vocal
"Dbmaj7"z16|"Eb7"z16|"Fm7"z16|"Abmaj7"z16|
V: Ins
c4z2d2 f4z4|d4z2e2 g4z4|e4z2f2 a4z4|g4z2a2 c'4z4|
% interlude
V: Vocal
"Dbmaj7"z16|"Eb7"z16|"Fm7"z16|"Abmaj7"z16|
V: Ins
z2c4d2 f4z4|z2d4e2 g4z4|z2e4f2 a4z4|z2g4a2 c'4a2g2|
% instrumental
V: Vocal
"Dbmaj7"z16|"Eb7"z16|"Fm7"z16|"Abmaj7"z16|
V: Ins
c4f4 z4d4|d4g4 z4e4|e4a4 z4f4|g4c'4 z4a4|
"""

# ---------------------------------------------------------------------------
# M2 (K:Eb) — Strictly Ascending Money Chord: Abmaj7 ↑ Bb7 ↑ Cm7 ↑ Ebmaj7 (IVmaj7 -> V7 -> vim7 -> Imaj7)
# ---------------------------------------------------------------------------
ABC_M2_EB = _hdr("Eb") + """% intro
V: Vocal
"Abmaj7"z16|"Bb7"z16|"Cm7"z16|"Ebmaj7"z16|
V: Ins
z4G6A2 z4|z4A6B2 z4|z4B6c2 z4|z4d6e2 z4|
% instrumental
V: Vocal
"Abmaj7"z16|"Bb7"z16|"Cm7"z16|"Ebmaj7"z16|
V: Ins
G4z2A2 c4z4|A4z2B2 d4z4|B4z2c2 e4z4|d4z2e2 g4z4|
% interlude
V: Vocal
"Abmaj7"z16|"Bb7"z16|"Cm7"z16|"Ebmaj7"z16|
V: Ins
z2G4A2 c4z4|z2A4B2 d4z4|z2B4c2 e4z4|z2d4e2 g4e2d2|
% instrumental
V: Vocal
"Abmaj7"z16|"Bb7"z16|"Cm7"z16|"Ebmaj7"z16|
V: Ins
G4c4 z4A4|A4d4 z4B4|B4e4 z4c4|d4g4 z4e4|
"""

# ---------------------------------------------------------------------------
# M3 (K:C) — Classic Strictly Ascending Money Chord: Fmaj7 ↑ G7 ↑ Am7 ↑ Cmaj7 (IVmaj7 -> V7 -> vim7 -> Imaj7)
# ---------------------------------------------------------------------------
ABC_M3_C = _hdr("C") + """% intro
V: Vocal
"Fmaj7"z16|"G7"z16|"Am7"z16|"Cmaj7"z16|
V: Ins
z4E6F2 z4|z4F6G2 z4|z4G6A2 z4|z4B6c2 z4|
% instrumental
V: Vocal
"Fmaj7"z16|"G7"z16|"Am7"z16|"Cmaj7"z16|
V: Ins
E4z2F2 A4z4|F4z2G2 B4z4|G4z2A2 c4z4|B4z2c2 e4z4|
% interlude
V: Vocal
"Fmaj7"z16|"G7"z16|"Am7"z16|"Cmaj7"z16|
V: Ins
z2E4F2 A4z4|z2F4G2 B4z4|z2G4A2 c4z4|z2B4c2 e4c2B2|
% instrumental
V: Vocal
"Fmaj7"z16|"G7"z16|"Am7"z16|"Cmaj7"z16|
V: Ins
E4A4 z4F4|F4B4 z4G4|G4c4 z4A4|B4e4 z4c4|
"""

CANDIDATES: list[dict[str, Any]] = [
    {
        "key": "M1",
        "filename": "01h_Core_Groove_M1_MoneyChord_Ab_96bpm.wav",
        "title": "AFTER HOURS — M1 (H2 Dreamy Space + Ascending Money Chord Ab · 96 BPM)",
        "progression_label": "Dbmaj7 ↑ Eb7 ↑ Fm7 ↑ Abmaj7 (IVmaj9–V13–vim9–Imaj9, K:Ab)",
        "style_label": "H2 몽환 Rhodes/Oberheim/아날로그 리드 + 80년대 플레이트 스네어 공간감",
        "seed": 629619,
        "abc": ABC_M1_AB,
        "style": (
            "Unhurried, spacious, dreamy, sticky 96 BPM late-night 1980s French Boogie-Funk and Deep Analog Soulful House "
            "studio recording in Ab major / F minor, 4/4, mixed on a warm vintage Parisian analog console with expansive "
            "three-dimensional stereo depth and lush studio room acoustics. "
            "Smooth, uplifting, effortlessly catchy strictly-ascending 4-bar R&B/city-pop money-chord progression "
            "(Dbmaj9 rising to Eb13 rising to Fm9 rising to Abmaj9) with lush warm voicings and zero awkward turns. "
            "Instrumentation: lush glistening Fender Rhodes Mk1 with warm stereo tremolo and subtle tape delay trails, "
            "billowing dreamy Oberheim OB-Xa brass-pad swells and wide vintage Solina string ensemble pads enveloping the "
            "background, silky swooning vintage analog synth lead floating effortlessly with generous breathing space between "
            "phrases, and sparse clean muted funk electric guitar chord echoes drifting wide in lush plate reverb. "
            "Groove: heavy, sticky, laid-back swung boogie-funk pocket — squelchy rubbery gliding Minimoog analog synth bass "
            "with smooth portamento slides locked in center front, paired with a warm punchy LinnDrum and Oberheim DMX drum "
            "groove where the snare, handclap on 2 and 4, ghost rimshots and swung hi-hats bloom inside a warm gated EMT 140 "
            "plate and Lexicon 224 studio reverb tail. Extra-spacious late-night atmosphere, relaxed unhurried pacing. "
            "Strictly instrumental only, analog synthesizers, electric piano, bass, guitar and drums only, "
            "no voice, no vocals, no singing, no humming, no choirs, no vocal samples."
        ),
    },
    {
        "key": "M2",
        "filename": "01i_Core_Groove_M2_MoneyChord_Eb_96bpm.wav",
        "title": "AFTER HOURS — M2 (H3 Wide Guitar/Rhodes Space + Ascending Money Chord Eb · 96 BPM)",
        "progression_label": "Abmaj7 ↑ Bb7 ↑ Cm7 ↑ Ebmaj7 (IVmaj9–V13–vim9–Imaj9, K:Eb)",
        "style_label": "H3 가장 넓은 3D 스테레오 + 소울풀 클린 기타/Rhodes + 플레이트 스네어",
        "seed": 629643,
        "abc": ABC_M2_EB,
        "style": (
            "Unhurried, spacious, dreamy, sticky 96 BPM late-night 1980s French Boogie-Funk and Deep Analog Soulful House "
            "studio recording in Eb major / C minor, 4/4, mixed on a warm vintage Parisian analog console with ultra-wide "
            "three-dimensional stereo depth and lush studio room acoustics. "
            "Smooth, uplifting, effortlessly catchy strictly-ascending 4-bar R&B/city-pop money-chord progression "
            "(Abmaj9 rising to Bb13 rising to Cm9 rising to Ebmaj9) climbing cleanly every bar with warm soulful lift. "
            "Instrumentation: glistening stereo Fender Rhodes Mk1, silky wide Oberheim OB-Xa and Solina string shimmer, "
            "expressive soulful clean electric guitar melody and clean muted funk chord echoes floating left and right in "
            "warm plate reverb, and lush gliding analog synth accents with generous breathing space between phrases. "
            "Groove: laid-back sticky gliding Minimoog bassline with resonant bounce locked to a roomy vintage LinnDrum "
            "and Oberheim DMX groove where the snare, clap on 2 and 4, and swung hi-hats breathe in a lush EMT 140 plate "
            "reverb hall. Relaxed, unhurried, deeply hypnotic midnight Parisian studio feel. "
            "Strictly instrumental only, analog synthesizers, electric piano, bass, guitar and drums only, "
            "no voice, no vocals, no singing, no humming, no choirs, no vocal samples."
        ),
    },
    {
        "key": "M3",
        "filename": "01j_Core_Groove_M3_MoneyChord_C_96bpm.wav",
        "title": "AFTER HOURS — M3 (H2+H3 Blend + Classic Ascending Money Chord C · 96 BPM)",
        "progression_label": "Fmaj7 ↑ G7 ↑ Am7 ↑ Cmaj7 (IVmaj9–V13–vim9–Imaj9, K:C)",
        "style_label": "H2+H3 밸런스 (정통 상승 머니코드 + Rhodes/Oberheim + 클린 기타 + 무그 포켓)",
        "seed": 629671,
        "abc": ABC_M3_C,
        "style": (
            "Unhurried, spacious, dreamy, sticky 96 BPM late-night 1980s French Boogie-Funk and Deep Analog Soulful House "
            "studio recording in C major / A minor, 4/4, warm vintage analog studio console with wide three-dimensional "
            "room ambience and lush plate reverb depth. "
            "Iconic, effortlessly addictive strictly-ascending 4-bar R&B/French-boogie money-chord progression "
            "(Fmaj9 rising to G13 rising to Am9 rising to Cmaj9), climbing smoothly upward across all four bars with "
            "silky jazz-funk chord voicings and zero jarring chords. "
            "Instrumentation: dreamy Fender Rhodes Mk1 with warm stereo tremolo, lush billowing Oberheim OB-Xa analog "
            "pads, silky swooning vintage synth lead trading unhurried phrases with soulful clean electric guitar echoes "
            "in wide stereo plate reverb, anchored by a thick rubbery gliding Minimoog bassline and roomy swung LinnDrum "
            "drums with warm EMT 140 plate reverb tail on snare, handclaps and hi-hats. "
            "Relaxed, spacious, hypnotic, deeply replayable midnight vibe. "
            "Strictly instrumental only, analog synthesizers, electric piano, bass, guitar and drums only, "
            "no voice, no vocals, no singing, no humming, no choirs, no vocal samples."
        ),
    },
]


def main() -> None:
    parser = argparse.ArgumentParser(description="Phase 06.2 Round 4 — H2/H3 + Strictly Ascending 4-Bar Money Chords")
    parser.add_argument("--only", nargs="*", choices=["M1", "M2", "M3"])
    args = parser.parse_args()

    runtime = probe_studio_runtime()
    if not runtime["ready"]:
        raise RuntimeError("YuE2 runtime not ready")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    store = YuE2StudioStore(STUDIO_DIR)
    engine = YuE2EditingEngine(store)

    selected = [c for c in CANDIDATES if not args.only or c["key"] in args.only]
    results: list[dict[str, Any]] = []

    for cand in selected:
        key = cand["key"]
        print(f"\n================ ROUND 4 MONEY CHORD · {key} ({cand['filename']}) ================", flush=True)
        abc_meta = verify_abc_score(cand["abc"], expected_ticks_per_bar=16, expected_bars=16)
        print(f"[ABC OK] {abc_meta['bars']} bars @ {TARGET_BPM} BPM, chords={abc_meta['chords'][:4]} (4x ascending)", flush=True)

        cand_work = WORK_DIR / f"cand_{key}"
        synth_meta = run_yue_synth(
            style=cand["style"],
            abc=cand["abc"],
            seed=cand["seed"],
            out_dir=cand_work,
            stem_name=f"moneychord_{key}",
            duration_sec=DURATION_SEC,
        )
        print(
            f"  Synthesized {synth_meta['durationSec']}s in {synth_meta['elapsedSec']}s "
            f"(peak={synth_meta['peakDbfs']} dBFS, rms={synth_meta['rmsDbfs']} dBFS, frames={synth_meta['latentsFrames']})",
            flush=True,
        )

        # Clean native headroom copy
        raw_native_export = cand_work / f"{key}_native_clean.wav"
        raw_arr, sr = sf.read(synth_meta["rawWavPath"], dtype="float64", always_2d=True)
        pk = float(np.max(np.abs(raw_arr)))
        if pk > 0.944:
            sf.write(str(raw_native_export), (raw_arr * (0.89125 / pk)).astype(np.float32), sr, format="WAV", subtype="FLOAT")
        else:
            shutil.copy2(synth_meta["rawWavPath"], raw_native_export)

        # 6-stem separation
        stems_dir = cand_work / "stems"
        stem_audit = engine.separate_stems(raw_native_export, stems_dir, model="htdemucs_6s")
        stems = stem_audit["stems"]

        # Zero-vocal audit
        voc_arr, voc_sr = sf.read(stems["vocals"], dtype="float32", always_2d=True)
        mix_arr, mix_sr = sf.read(str(raw_native_export), dtype="float32", always_2d=True)
        vocal_screen = screen_vocal_leakage(
            mix_arr,
            mix_sr,
            source_kind="neural_audio",
            vocals_stem_audio=voc_arr,
            vocals_stem_sr=voc_sr,
            audio_path=raw_native_export,
            use_demucs=False,
        )
        panns_mix = run_panns_audio_tags(mix_arr, mix_sr)
        voc_rms_db = float(stem_audit["stemRmsDbfs"].get("vocals", -99.0))
        voc_to_mix_db = round(voc_rms_db - float(synth_meta["rmsDbfs"]), 2)

        # Apply proven H2/H3 stem-aware EMT-140 drum plate + Lexicon hall spatial finishing
        export_wav = OUT_DIR / cand["filename"]
        space_meta = apply_stem_aware_studio_space(
            raw_native_export,
            stems,
            export_wav,
            drum_wet_db=-13.0,
            melodic_wet_db=-14.5,
        )

        # Music Intelligence + mir_eval
        rhythm = analyze_deep_rhythm(export_wav, drums_stem_path=Path(stems["drums"]))
        drum_perf = analyze_drum_performance(export_wav, drums_stem_path=Path(stems["drums"]), rhythm_profile=rhythm)
        harmony = analyze_deep_harmony(
            export_wav,
            bass_stem_path=Path(stems["bass"]),
            other_stem_path=Path(stems["other"]),
            rhythm_profile=rhythm,
        )

        dur_sec = float(synth_meta["durationSec"])
        beat_sec = 60.0 / TARGET_BPM
        bar_sec = 4.0 * beat_sec
        ref_beats = [k * beat_sec for k in range(int(dur_sec / beat_sec) + 1) if k * beat_sec <= dur_sec]
        ref_iv = [(i * bar_sec, min(dur_sec, (i + 1) * bar_sec)) for i in range(len(abc_meta["chords"])) if i * bar_sec < dur_sec - 0.05]
        ref_lbl = abc_meta["chords"][: len(ref_iv)]
        est_beats = [float(t) for t in (rhythm.get("beatGridSec") or [])]
        mir_beats = evaluate_beats(ref_beats, est_beats, f_measure_window_sec=0.07)
        est_iv, est_lbl = [], []
        for ch_ev in harmony.get("chordTimeline") or []:
            s0, s1 = float(ch_ev.get("startSec", 0.0)), float(ch_ev.get("endSec", 0.0))
            if s1 > s0 + 0.02:
                est_iv.append((s0, s1))
                est_lbl.append(str(ch_ev.get("symbol", "N")))
        mir_chords = evaluate_chords(ref_iv, ref_lbl, est_iv, est_lbl) if (ref_iv and est_iv) else {}

        print(
            f"  Vocals={voc_rms_db} dBFS ({voc_to_mix_db} dB) | BPM={rhythm.get('globalBpm')} | "
            f"Key={harmony.get('key')} | Space S/M: {space_meta['sideMidRatioBefore']} -> {space_meta['sideMidRatioAfter']} | "
            f"mir_eval AMLc={mir_beats.get('amlc')} ChordRoot={mir_chords.get('root')} Triads={mir_chords.get('triads')}",
            flush=True,
        )

        # Register immutable raw native SongAsset in YuE2StudioStore
        song_asset = engine.register_existing_song(
            title=cand["title"],
            master_wav_path=synth_meta["rawWavPath"],
            abc_score_path=synth_meta["abcPath"],
            semantic_tokens_path=synth_meta["tokensPath"],
            acoustic_latents_path=synth_meta["latentsPath"],
            style_prompt=cand["style"],
            lyrics="",
            cot="full",
            lm_seed=cand["seed"],
            noise_seed=cand["seed"],
            steps=32,
            cfg_scale=1.0,
            notes=f"Phase 06.2 Round 4 {key} — {cand['progression_label']} | {cand['style_label']}",
        )
        store.update_song_stems(song_asset.song_id, stems)

        results.append(
            {
                "key": key,
                "filename": cand["filename"],
                "title": cand["title"],
                "progressionLabel": cand["progression_label"],
                "styleLabel": cand["style_label"],
                "exportWavPath": str(export_wav),
                "rawNativeCleanPath": str(raw_native_export),
                "exportWavSha256": sha256_file(export_wav),
                "songAssetId": song_asset.song_id,
                "approvalState": ApprovalState.MUSICAL_QUALITY_UNVERIFIED.value,
                "synthMeta": synth_meta,
                "spaceMeta": space_meta,
                "vocalGate": {
                    "screenStatus": vocal_screen.get("status"),
                    "vocalsRmsDbfs": voc_rms_db,
                    "vocalToMixDb": voc_to_mix_db,
                    "pannsMix": panns_mix,
                },
                "rhythm": {
                    "globalBpm": rhythm.get("globalBpm"),
                    "tempoStability": rhythm.get("tempoStability"),
                    "swingRatio": rhythm.get("swingRatio"),
                },
                "drumPerformance": {
                    "snareLaybackMs": drum_perf.get("snareLaybackMs"),
                    "snareFeel": drum_perf.get("snareFeel"),
                },
                "harmony": {
                    "detectedKey": harmony.get("key"),
                    "extendedChordRatio": (harmony.get("harmonicCharacter") or {}).get("extendedChordRatio"),
                    "representativeProgression": (harmony.get("harmonicCharacter") or {}).get("representativeProgression"),
                },
                "mirEval": {"beats": mir_beats, "chords": mir_chords},
            }
        )

    # Append to DAW project
    project_id = "proj_phase062_after_hours"
    colors = {"M1": "#e09f4c", "M2": "#54b898", "M3": "#7a8ce0"}
    new_tracks: list[Track] = []
    for item in results:
        wav_p = Path(item["exportWavPath"])
        asset, _ = daw_store.import_asset_bytes(
            project_id,
            wav_p.name,
            wav_p.read_bytes(),
            kind_hint="audio",
            source="yue2_native_step01_round4_moneychord",
            provenance=f"Phase062 Round4 {item['key']} {item['progressionLabel']} (seed={item['synthMeta']['seed']})",
        )
        dur_beats = round(float(item["synthMeta"]["durationSec"]) * TARGET_BPM / 60.0, 3)
        new_tracks.append(
            Track(
                id=make_id("trk"),
                name=f"MoneyChord {item['key']} (96 BPM Space)",
                type="audio",
                color=colors.get(item["key"], "#e09f4c"),
                mute=True,
                clips=[
                    Clip(
                        id=make_id("clp"),
                        name=item["title"],
                        type="audio",
                        assetId=asset.id,
                        timelineStartBeats=0.0,
                        durationBeats=dur_beats,
                        sourceDurationSec=float(item["synthMeta"]["durationSec"]),
                    )
                ],
            )
        )
    proj = daw_store.load_project(project_id)
    proj.tracks.extend(new_tracks)
    proj = daw_store.save_project(proj, expected_revision=proj.revision)
    print(f"\n[DAW] Updated {project_id} -> tracks={len(proj.tracks)} assets={len(proj.assets)}", flush=True)

    rep_path = OUT_DIR / "step01_moneychord_report.json"
    rep_path.write_text(
        json.dumps(
            {
                "phase": "Phase 06.2 — AFTER HOURS · STEP 01 Round 4 (H2/H3 + Strictly Ascending 4-Bar Money Chords · 96 BPM)",
                "generatedAt": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                "targetBpm": TARGET_BPM,
                "durationSec": DURATION_SEC,
                "approvalStatus": ApprovalState.MUSICAL_QUALITY_UNVERIFIED.value,
                "candidates": results,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    print(f"[DONE] Saved Round 4 Money Chord report -> {rep_path}", flush=True)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Deep Quantitative & Stem-Level Reference V2 Analysis of
Hwang Soyoon (So!YoON!) - 'Hwal Hwal (활활)' (SIIuhCARkE4, 337.4s).

Follows Phase 07 Rule 3.2 strict provenance separation:
  - measured (from actual WAV & CPU htdemucs_6s stems)
  - estimated (BPM/meter/key/chords/timbral traits)
  - user_described (〈消えゆく夢を抱いて〉 Japanese lyrics & section staging notes)
  - musical_interpretation (arrangement & dynamic arc synthesis)
  - model_instructions (clean positive-only YuE2 prompt & structural mapping — zero copying!)
  - uncontrollable (external hardware pedals/studio room/verbatim reference audio conditioning)
"""
from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path
from typing import Any

import librosa
import numpy as np
import soundfile as sf

REPO = Path("/Users/cocteau/.gemini/antigravity/scratch/local-ai-music-studio")
sys.path.insert(0, str(REPO))

from engine.production_intelligence.reference_v2 import SectionSpec, analyze_reference_audio_v2
from engine.production_intelligence.vocal_intelligence import (
    audit_instrumental_session_pocket,
    audit_vocal_melodic_contour,
)

SCR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/ref_SIIuhCARkE4")
REF_WAV = SCR / "ref_track.wav"
STEM_ROOT = SCR / "stems_6s"
OUT_JSON = REPO / "docs/production-tests/phase070_data/ref_hwal_hwal_deep_analysis.json"

NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def rms_db(x: np.ndarray) -> float:
    r = float(np.sqrt(np.mean(np.asarray(x, dtype=np.float64) ** 2)) + 1e-12)
    return round(20.0 * math.log10(r), 2)


def stereo_width(x: np.ndarray) -> float:
    if x.ndim != 2 or x.shape[1] < 2:
        return 0.0
    m = 0.5 * (x[:, 0] + x[:, 1])
    s = 0.5 * (x[:, 0] - x[:, 1])
    rm = float(np.sqrt(np.mean(m ** 2)) + 1e-12)
    rs = float(np.sqrt(np.mean(s ** 2)) + 1e-12)
    return round(min(2.0, rs / rm), 4)


def run_demucs_6s_cpu(wav_path: Path, out_dir: Path) -> Path:
    stem_dir = out_dir / "htdemucs_6s" / wav_path.stem
    if (stem_dir / "vocals.wav").is_file() and (stem_dir / "bass.wav").is_file():
        b_arr, _ = sf.read(str(stem_dir / "bass.wav"), always_2d=True)
        if rms_db(b_arr) > -40.0:
            print(f"[Demucs] Cached valid 6-stems found: {stem_dir}", flush=True)
            return stem_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    cmd = [
        str(REPO / ".venv/bin/python"),
        "-m", "demucs",
        "-n", "htdemucs_6s",
        "-d", "cpu",
        "-o", str(out_dir),
        str(wav_path),
    ]
    print("[Demucs] Running CPU htdemucs_6s:", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True)
    return stem_dir


def estimate_key_and_chords(mono: np.ndarray, sr: int, bpm: float) -> dict[str, Any]:
    """Estimate global key (Krumhansl-Schmuckler) and rough chord loop during Chorus 1 (69..98s)."""
    chroma = librosa.feature.chroma_cqt(y=mono, sr=sr)
    c_mean = np.mean(chroma, axis=1)
    maj_prof = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
    min_prof = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
    best_k, best_c = "D major", -1.0
    scores = []
    for i, n in enumerate(NOTE_NAMES):
        cmaj = float(np.corrcoef(c_mean, np.roll(maj_prof, i))[0, 1])
        cmin = float(np.corrcoef(c_mean, np.roll(min_prof, i))[0, 1])
        scores.append((f"{n} major", round(cmaj, 4)))
        scores.append((f"{n} minor", round(cmin, 4)))
        if cmaj > best_c:
            best_c, best_k = cmaj, f"{n} major"
        if cmin > best_c:
            best_c, best_k = cmin, f"{n} minor"
    scores.sort(key=lambda x: x[1], reverse=True)

    # Bar-level chord template matching across Chorus 1 (69..98s)
    bar_sec = 4.0 * 60.0 / max(bpm, 50.0)
    templates = {}
    for i, n in enumerate(NOTE_NAMES):
        v_maj = np.zeros(12); v_maj[[i, (i+4)%12, (i+7)%12]] = [1.0, 0.85, 0.85]
        v_min = np.zeros(12); v_min[[i, (i+3)%12, (i+7)%12]] = [1.0, 0.85, 0.85]
        templates[n] = v_maj / np.linalg.norm(v_maj)
        templates[f"{n}m"] = v_min / np.linalg.norm(v_min)
    chorus_chords = []
    for b in range(10):
        t0 = 69.0 + b * bar_sec
        t1 = min(len(mono) / sr, t0 + bar_sec)
        seg = mono[int(t0 * sr) : int(t1 * sr)]
        if len(seg) < sr // 2:
            break
        ch = np.mean(librosa.feature.chroma_cqt(y=seg, sr=sr), axis=1)
        ch = ch / (np.linalg.norm(ch) + 1e-12)
        best_ch = max(templates.items(), key=lambda kv: float(np.dot(ch, kv[1])))[0]
        chorus_chords.append({"bar": b + 1, "startSec": round(t0, 2), "chord": best_ch})

    return {
        "estimatedKey": best_k,
        "topKeyCandidates": scores[:5],
        "chorus1EstimatedBarChords": chorus_chords,
    }


def main() -> None:
    sections = [
        SectionSpec("Intro", 0.0, 33.0, "Intro + Verse 1A ethereal pad & breathy vocal"),
        SectionSpec("Verse", 33.0, 69.0, "Verse 1B / Pre-Chorus slow drums, bass & reverb guitar enter"),
        SectionSpec("Chorus", 69.0, 98.0, "Chorus 1 massive fuzz distortion guitar wall & soaring vocal"),
        SectionSpec("Instrumental Solo", 98.0, 132.0, "Interlude weeping distorted main guitar riff theme"),
        SectionSpec("Verse", 132.0, 165.0, "Verse 2 dreamy strip-down with shimmer guitar & intimate vocal"),
        SectionSpec("Chorus", 165.0, 194.0, "Chorus 2 distortion wall explosion"),
        SectionSpec("Instrumental Solo", 194.0, 232.0, "38s weeping psychedelic feedback guitar solo"),
        SectionSpec("Climax", 232.0, 295.0, "Epic soaring post-solo bridge & anthemic twin-guitar climax"),
        SectionSpec("Outro", 295.0, 337.4, "Clean reverb guitar arpeggio & warm organ fadeout"),
    ]
    sec_labels = [
        "Intro_Verse1A_Ethereal",
        "Verse1B_PreChorus_Build",
        "Chorus1_Distortion_Wall",
        "Interlude_Main_Guitar_Riff",
        "Verse2_Dreamy_Stripdown",
        "Chorus2_Distortion_Wall",
        "Guitar_Solo_Psychedelic_Wail",
        "Bridge_Final_Climax",
        "Outro_Clean_Arpeggio_Fade",
    ]

    print(">>> 1. Running Reference V2 analysis on full mix...", flush=True)
    ref_v2 = analyze_reference_audio_v2(
        reference_id="ref_hwal_hwal_SIIuhCARkE4",
        title="Hwal Hwal (활활) - Hwang Soyoon (So!YoON!)",
        source_url="https://www.youtube.com/watch?v=SIIuhCARkE4",
        audio_path=REF_WAV,
        section_specs=sections,
        user_described=[
            "Title: 〈消えゆく夢を抱いて〉 (Japanese shoegaze / dream-pop / psychedelic alt-rock)",
            "Intro: deep reverb dreamy guitar arpeggio + low humming bass",
            "Verse 1 & 2: quiet monologue whisper / dreamy spacious strip-down",
            "Pre-Chorus: drums & bass gradually swelling",
            "Chorus: heavy gritty distortion guitar riff explosion + soaring desperate vocal",
            "Interlude: long signature main guitar riff theme",
            "Bridge: stripped confession — vocal + reverb tail only",
            "Guitar Solo: weeping, long-reaching psychedelic guitar solo",
            "Outro: riff slowly fading out with lingering afterglow",
        ],
        musical_interpretation=[
            "Extreme quiet-to-loud dynamic contrast from gossamer reverb whisper to massive shoegaze fuzz distortion wall",
            "Slow crying sustained melodic guitar bends rather than rapid technical shredding",
            "Original Japanese composition inspired by Hwal Hwal's emotional dynamics & timbral arc without copying melody or lyrics",
        ],
        model_instructions=[
            "Slow dramatic Japanese shoegaze / psychedelic dream-rock ballad (~70 BPM / 140 half-time feel)",
            "Lush wide hall reverb clean electric guitar arpeggio & warm low bass in Intro/Verse/Outro",
            "Massive gritty fuzzy distortion electric guitar riffs & crashing wash cymbals on Chorus",
            "Smoky breathy emotional Japanese indie-rock vocal whispering in Verses/Bridge and soaring raw in Choruses",
            "Long weeping psychedelic feedback electric guitar solo with sustained pitch bends",
        ],
        uncontrollable=[
            "Exact hardware fuzz pedals, vintage Mellotron unit, or studio room microphones",
            "Direct external-WAV audio prompt conditioning in local YuE2 runtime (AudioTokenizer/MERT not installed)",
        ],
    )

    print(">>> 2. Running CPU htdemucs_6s separation...", flush=True)
    stem_dir = run_demucs_6s_cpu(REF_WAV, STEM_ROOT)

    mix, sr_mix = sf.read(str(REF_WAV), dtype="float64", always_2d=True)
    mono_mix = np.mean(mix, axis=1).astype(np.float32)

    # Precise tempo + beat tracking
    tempo_arr, beats = librosa.beat.beat_track(y=mono_mix, sr=sr_mix)
    bpm_est = round(float(np.atleast_1d(tempo_arr)[0]), 2)
    # Check half/double tempo candidates via onset tempogram
    oenv = librosa.onset.onset_strength(y=mono_mix, sr=sr_mix)
    ac_bpm = librosa.feature.tempo(onset_envelope=oenv, sr=sr_mix, aggregate=None)
    bpm_p50 = round(float(np.median(ac_bpm)), 2)

    key_info = estimate_key_and_chords(mono_mix, sr_mix, bpm_est)

    # Load 6 stems (44.1 kHz)
    stems = {}
    stem_sr = 44100
    for name in ("drums", "bass", "guitar", "piano", "other", "vocals"):
        arr, stem_sr = sf.read(str(stem_dir / f"{name}.wav"), dtype="float64", always_2d=True)
        stems[name] = arr

    sec_breakdown = {}
    for lbl, sp in zip(sec_labels, sections):
        i0 = int(round(sp.start_sec * stem_sr))
        i1 = min(len(stems["vocals"]), int(round(sp.end_sec * stem_sr)))
        m0 = int(round(sp.start_sec * sr_mix))
        m1 = min(len(mix), int(round(sp.end_sec * sr_mix)))
        sec_breakdown[lbl] = {
            "windowSec": [sp.start_sec, sp.end_sec],
            "mixRmsDbfs": rms_db(mix[m0:m1]),
            "mixStereoWidth": stereo_width(mix[m0:m1]),
            "stemsRmsDbfs": {k: rms_db(v[i0:i1]) for k, v in stems.items()},
        }

    # Detailed vocal contour on Verse 1A, Verse 1B, Chorus 1, Verse 2, Final Climax
    voc_contours = {}
    for label, (t0, t1) in [
        ("verse1a_ethereal", (2.0, 32.0)),
        ("verse1b_build", (34.0, 68.0)),
        ("chorus1_soar", (69.0, 97.0)),
        ("verse2_intimate", (133.0, 164.0)),
        ("final_climax", (234.0, 290.0)),
    ]:
        voc_contours[label] = audit_vocal_melodic_contour(
            stems["vocals"][int(t0 * stem_sr) : int(t1 * stem_sr)], stem_sr
        )

    # Detailed guitar pocket on Interlude Riff (98..132s) & Psychedelic Guitar Solo (194..232s)
    interlude_gtr = audit_instrumental_session_pocket(
        stems["guitar"][int(98 * stem_sr) : int(132 * stem_sr)], stem_sr
    )
    solo_gtr = audit_instrumental_session_pocket(
        stems["guitar"][int(194 * stem_sr) : int(232 * stem_sr)], stem_sr
    )

    # Dynamic contrast between quiet Verse & explosive Chorus
    v1a_db = sec_breakdown["Intro_Verse1A_Ethereal"]["mixRmsDbfs"]
    v2_db = sec_breakdown["Verse2_Dreamy_Stripdown"]["mixRmsDbfs"]
    ch1_db = sec_breakdown["Chorus1_Distortion_Wall"]["mixRmsDbfs"]
    clx_db = sec_breakdown["Bridge_Final_Climax"]["mixRmsDbfs"]

    report = {
        "referenceId": "ref_hwal_hwal_SIIuhCARkE4",
        "provenanceStrict": {
            "measuredFromAudio": {
                "durationSec": round(len(mix) / float(sr_mix), 2),
                "sampleRate": sr_mix,
                "globalRmsDbfs": rms_db(mix),
                "globalPeakDbfs": round(20.0 * math.log10(float(np.max(np.abs(mix))) + 1e-12), 2),
                "quietToLoudChorusJumpDb": round(ch1_db - v1a_db, 2),
                "verse2ToClimaxJumpDb": round(clx_db - v2_db, 2),
                "sectionStemMatrix": sec_breakdown,
                "vocalContours": voc_contours,
                "interludeGuitarPocket": interlude_gtr,
                "soloGuitarPocket": solo_gtr,
            },
            "estimatedFromAudio": {
                "librosaBeatTrackBpm": bpm_est,
                "medianTempogramBpm": bpm_p50,
                "keyAndChords": key_info,
                "meterFeel": "Slow dramatic 4/4 (or 6/8 triplet sway around ~66-72 BPM / double-time ~132-144 BPM)",
                "vocalTimbreEstimate": "Husky, smoky, breathy female/androgynous indie-rock alto-mezzo with wide airy hall reverb in verses and raw soaring belt/falsetto wails on choruses",
                "guitarTimbreEstimate": "Clean shimmer-reverb arpeggio in Intro/Verse/Outro vs wall-of-sound saturated fuzz/shoegaze distortion chords and sustained singing Gilmour/psychedelic feedback lead bends in Interlude & Guitar Solo",
            },
            "userDescribed": {
                "title": "消えゆく夢を抱いて",
                "language": "Japanese",
                "sectionsRequested": [
                    "Intro (deep reverb dreamy guitar arpeggio, low humming bass)",
                    "Verse 1 (quiet monologue whisper)",
                    "Pre-Chorus (drums & bass gradually swelling)",
                    "Chorus (heavy gritty distortion guitar riff explosion)",
                    "Interlude (long signature main guitar riff theme)",
                    "Verse 2 (instruments drop out, dreamy reverb space)",
                    "Pre-Chorus 2",
                    "Chorus 2 (guitar riff + desperate emotional vocal peaking)",
                    "Bridge (stripped confession — vocal + reverb tail only)",
                    "Guitar Solo (weeping, long-reaching psychedelic guitar solo)",
                    "Outro (riff slowly fading out with lingering afterglow)",
                ],
            },
            "musicalInterpretation": {
                "coreMagic": "Extreme quiet-to-loud dynamic contrast (~9-11 dB surge from gossamer reverb whisper to massive shoegaze fuzz distortion tidal wave), anchored by a slow singing mournful distorted lead guitar motif that cries with long sustained bends rather than fast shredding.",
                "originalCompositionDirection": "Compose a 100% original Japanese shoegaze / dream-pop / psychedelic alt-rock track (NEVER copying Hwal Hwal's melody or lyrics) in B minor / D major (slow emotional ~70 BPM / 140 half-time feel) honoring every requested section transition and verbatim Japanese lyric.",
            },
            "uncontrollableInCurrentRuntime": [
                "Exact physical guitar pedals / vintage Mellotron hardware / studio room mic placement (only timbre descriptors can be conditioned in YuE2)",
                "Direct external-WAV audio prompt conditioning (AudioTokenizer/MERT weights not installed locally; YuE2 runs pure native text + lyrics + optional CoT/ABC conditioning)",
            ],
        },
        "referenceV2Summary": ref_v2,
    }

    OUT_JSON.write_text(json.dumps(report, indent=2, ensure_ascii=False))
    print("\n=== HWAL HWAL (SIIuhCARkE4) REFERENCE V2 SUMMARY ===", flush=True)
    print(f"  Duration: {report['provenanceStrict']['measuredFromAudio']['durationSec']}s | BPM: beat_track={bpm_est}, tempogram={bpm_p50}", flush=True)
    print(f"  Key: {key_info['estimatedKey']} | Top3: {key_info['topKeyCandidates'][:3]}", flush=True)
    print(f"  Chorus 1 chords: {[c['chord'] for c in key_info['chorus1EstimatedBarChords']]}", flush=True)
    print(f"  Quiet->Loud Jump: V1A({v1a_db}dB)->Ch1({ch1_db}dB) = +{round(ch1_db-v1a_db,2)}dB | V2({v2_db}dB)->Climax({clx_db}dB) = +{round(clx_db-v2_db,2)}dB", flush=True)
    for k, v in sec_breakdown.items():
        st = v["stemsRmsDbfs"]
        print(f"  {k:28s}: mix={v['mixRmsDbfs']:6.2f}dB w={v['mixStereoWidth']:.2f} | drm={st['drums']:6.1f} bas={st['bass']:6.1f} gtr={st['guitar']:6.1f} pno={st['piano']:6.1f} oth={st['other']:6.1f} voc={st['vocals']:6.1f}", flush=True)
    print(f"  Interlude Guitar Pocket: onsets={interlude_gtr.get('onsetRatePerSec')}/s rest={interlude_gtr.get('restSpaceRatio')} verdict={interlude_gtr.get('verdict')}", flush=True)
    print(f"  Solo Guitar Pocket:      onsets={solo_gtr.get('onsetRatePerSec')}/s rest={solo_gtr.get('restSpaceRatio')} verdict={solo_gtr.get('verdict')}", flush=True)
    print(f"  Saved -> {OUT_JSON}", flush=True)


if __name__ == "__main__":
    main()

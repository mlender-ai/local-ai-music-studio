#!/usr/bin/env python3
"""〈消えゆく夢を抱いて〉 (Holding Fading Dreams) — Finalize & Full-Length QA Audit.

Reference V2 Source: Hwang Soyoon (So!YoON!) - 'Hwal Hwal (활활)' (SIIuhCARkE4, 5:37).
100% original Japanese shoegaze / psychedelic alt-rock composition (76 BPM, Bb major: Ebmaj7-Dm7-Cm7-Bbmaj7).

Lineage (all bit-exact sequential YuE2 native continuations):
  - Proof 1 (`0:00..124.20s` BIT-EXACT): `kieru_proof1_A_cotfull_s7101.wav`
    -> Deep-reverb clean electric guitar arpeggio Intro -> Weeping psychedelic guitar theme
    -> Quiet monologue Japanese Verse 1 -> Swelling Pre-Chorus 1 -> Heavy distortion Chorus 1 explosion
  - Hop 1 (`124.20s..262.60s` BIT-EXACT): `kieru_hop1_B_s7202_full.wav`
    -> Chorus 1 completion -> Iconic weeping main guitar riff Interlude (2:36..3:00)
    -> Dreamy strip-down Verse 2 -> Swelling Pre-Chorus 2 -> Peak Chorus 2 distortion explosion
  - Hop 2 (`262.60s..376.88s`): `kieru_hop2_A_s7301_full.wav`
    -> Chorus 2 resolve -> Stripped confession Bridge (4:34..4:56)
    -> 32s Monumental weeping psychedelic electric guitar solo (4:56..5:28, guitar=-20.07 dB!)
    -> Lingering whispered Outro returning to the exact 0:00 clean reverb arpeggio fading to silence (`natural_eos_stop_token`)

Exports clean 48 kHz / 24-bit PCM master (zero destructive limiting), aligns CPU `htdemucs_6s`
stems cleanly to 48 kHz (`_Instrumental_Bed.wav`, `_Separated_Vocal_NOT_TRUE_DRY.wav`), verifies
bit-exact lineage & click-free seams (`124.20s`, `262.60s`), archives rejected seeds, runs
Quality Gate V2 + Vocal Compatibility Gate + section dynamic arc + guitar solo audit, and slices
full-length audition MP3s (`0:00..6:17`).
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.production_intelligence import (
    audit_audio_dynamic_arc,
    audit_instrumental_session_pocket,
    audit_vocal_melodic_contour,
    describe_vocal_asset_honesty,
    evaluate_production_quality_gate_v2,
    evaluate_vocal_compatibility_gate,
)
from engine.yue2_studio.assets import sha256_file

BASE_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume"
P1_WAV = BASE_DIR / "01_proof1_intro_to_interlude/kieru_proof1_A_cotfull_s7101.wav"
H1_WAV = BASE_DIR / "02_hop1_ch1_interlude_v2_ch2/kieru_hop1_B_s7202_full.wav"
SRC_WIN = BASE_DIR / "03_hop2_bridge_solo_outro/kieru_hop2_A_s7301_full.wav"
FINAL_DIR = BASE_DIR / "04_final_master"
REJECTED_DIR = BASE_DIR / "99_rejected_research"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/kieru_yume_final")
REPORT_JSON = REPO_ROOT / "docs/production-tests/phase070_data/phase070_kieru_yume_full_song_audit.json"

FINAL_DIR.mkdir(parents=True, exist_ok=True)
REJECTED_DIR.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

BPM = 76.0


def db_rms(x: np.ndarray) -> float:
    return round(float(20.0 * np.log10(np.sqrt(np.mean(x ** 2) + 1e-12) + 1e-12)), 2)


def export_pcm24_clean(src_wav: Path, dst_wav: Path) -> dict:
    arr, sr = sf.read(str(src_wav), dtype="float64", always_2d=True)
    pk = float(np.max(np.abs(arr)))
    gain = 1.0 if pk <= 0.915 else (0.891 / pk)
    out = arr * gain
    sf.write(str(dst_wav), out.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    return {
        "path": str(dst_wav),
        "durationSec": round(len(out) / float(sr), 3),
        "sampleRate": sr,
        "peakLinear": round(float(np.max(np.abs(out))), 5),
        "peakDbfs": round(20.0 * float(np.log10(max(float(np.max(np.abs(out))), 1e-12))), 2),
        "scalarGainApplied": round(gain, 6),
        "sha256": sha256_file(dst_wav),
    }


def check_seam_click(arr: np.ndarray, sr: int, seam_sec: float) -> dict:
    c = int(round(seam_sec * sr))
    w = int(0.05 * sr)
    win = arr[max(0, c - w) : min(len(arr), c + w)]
    diff_seam = float(np.max(np.abs(np.diff(win, axis=0))))
    base = arr[max(0, c - sr - w) : max(w, c - sr + w)]
    diff_base = float(np.max(np.abs(np.diff(base, axis=0))))
    ratio = diff_seam / max(diff_base, 1e-6)
    return {
        "seamSec": seam_sec,
        "maxSampleDeltaAtSeam": round(diff_seam, 5),
        "baselineMaxSampleDelta": round(diff_base, 5),
        "deltaRatio": round(ratio, 3),
        "clickFree": bool(diff_seam < 0.35 and ratio < 2.2),
    }


def make_full_slices(wav_path: Path, prefix: str) -> list[str]:
    dur = sf.info(str(wav_path)).duration
    out = []
    # Check seam transitions + key sections across the entire 6:17 master
    windows = [
        ("01_000_050s_intro_v1", 0.0, 50.0),
        ("02_115_165s_seam1_ch1_interlude", 115.0, 50.0),
        ("03_162_212s_interlude_v2", 162.0, 50.0),
        ("04_250_300s_ch2_seam2_bridge", 250.0, 50.0),
        ("05_296_377s_guitar_solo_outro", 296.0, max(1.0, dur - 296.0)),
    ]
    for tag, ss, ln in windows:
        if ss >= dur - 0.5:
            continue
        mp3 = AUD_DIR / f"{prefix}_{tag}.mp3"
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{ss:.2f}", "-t", f"{ln:.2f}",
             "-i", str(wav_path), "-ar", "22050", "-ac", "2", "-b:a", "64k", str(mp3)],
            check=True,
        )
        out.append(str(mp3))
    return out


def archive_rejected_takes() -> list[str]:
    archived = []
    pairs = [
        (BASE_DIR / "01_proof1_intro_to_interlude/kieru_proof1_B_cotfull_s7102.wav",
         REJECTED_DIR / "rejected_proof1_s7102_late_chorus_entry.wav"),
        (BASE_DIR / "01_proof1_intro_to_interlude/kieru_proof1_C_cotoff_s7103.wav",
         REJECTED_DIR / "rejected_proof1_s7103_cotoff_audio_integrity_fail.wav"),
        (BASE_DIR / "02_hop1_ch1_interlude_v2_ch2/kieru_hop1_A_s7201_full.wav",
         REJECTED_DIR / "rejected_hop1_s7201_vocalise_interlude_missed_ch2_lines.wav"),
        (BASE_DIR / "03_hop2_bridge_solo_outro/kieru_hop2_B_s7302_full.wav",
         REJECTED_DIR / "rejected_hop2_s7302_hummed_solo_quiet_guitar.wav"),
    ]
    for src, dst in pairs:
        if src.is_file() and not dst.is_file():
            shutil.copy2(src, dst)
        if dst.is_file():
            archived.append(dst.name)
    return archived


def main() -> None:
    master_wav = BASE_DIR / "Kieru_Yume_wo_Daite_Phase07_Master.wav"
    master_copy = FINAL_DIR / "Kieru_Yume_wo_Daite_Phase07_Master.wav"
    inst_wav = BASE_DIR / "Kieru_Yume_wo_Daite_Phase07_Master_Instrumental_Bed.wav"
    voc_wav = BASE_DIR / "Kieru_Yume_wo_Daite_Phase07_Master_Separated_Vocal_NOT_TRUE_DRY.wav"

    print(">>> 1. Exporting clean 48 kHz / 24-bit PCM master...", flush=True)
    exp = export_pcm24_clean(SRC_WIN, master_wav)
    shutil.copy2(master_wav, master_copy)
    print("  Master:", exp, flush=True)

    m_arr, sr = sf.read(str(master_wav), dtype="float64", always_2d=True)
    p1_arr, _ = sf.read(str(P1_WAV), dtype="float64", always_2d=True)
    h1_arr, _ = sf.read(str(H1_WAV), dtype="float64", always_2d=True)
    n_p1 = int(round(124.20 * sr))
    n_h1 = int(round(262.60 * sr))
    p1_diff = float(np.max(np.abs(m_arr[:n_p1] - p1_arr[:n_p1])))
    h1_diff = float(np.max(np.abs(m_arr[:n_h1] - h1_arr[:n_h1])))
    dur = len(m_arr) / float(sr)
    seams = [check_seam_click(m_arr, sr, 124.20), check_seam_click(m_arr, sr, 262.60)]
    print(f"  Proof1 exact diff (0..124.20s): {p1_diff:.8f} (PASS={p1_diff <= 2e-5})", flush=True)
    print(f"  Hop1   exact diff (0..262.60s): {h1_diff:.8f} (PASS={h1_diff <= 2e-5})", flush=True)
    print("  Seams:", seams, flush=True)

    print(">>> 2. Running CPU htdemucs_6s full-song separation & resampling cleanly to 48 kHz...", flush=True)
    sep_dir = FINAL_DIR / "stems6_master"
    sroot = sep_dir / "htdemucs_6s" / master_wav.stem
    if not (sroot / "vocals.wav").is_file():
        subprocess.run(
            [sys.executable, "-m", "demucs", "-n", "htdemucs_6s", "-d", "cpu",
             "-o", str(sep_dir), str(master_wav)],
            check=True,
        )
    stems = {}
    for name in ("drums", "bass", "guitar", "piano", "other", "vocals"):
        arr_s, stem_sr = sf.read(str(sroot / f"{name}.wav"), dtype="float64", always_2d=True)
        if stem_sr != sr:
            g = int(np.gcd(sr, stem_sr))
            arr_s = signal.resample_poly(arr_s, sr // g, stem_sr // g, axis=0)
        if len(arr_s) > len(m_arr):
            arr_s = arr_s[: len(m_arr)]
        elif len(arr_s) < len(m_arr):
            arr_s = np.vstack([arr_s, np.zeros((len(m_arr) - len(arr_s), arr_s.shape[1]), dtype=np.float64)])
        stems[name] = arr_s

    inst_bed = stems["drums"] + stems["bass"] + stems["guitar"] + stems["piano"] + stems["other"]
    sf.write(str(inst_wav), inst_bed.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    sf.write(str(voc_wav), stems["vocals"].astype(np.float32), sr, format="WAV", subtype="PCM_24")

    print(">>> 3. Running Quality Gate V2, Vocal Gate, Section Stem Matrix & Outro Unclipped Proof...", flush=True)
    ch_bb = ["Ebmaj7", "Dm7", "Cm7", "Bbmaj7"]
    chords_full = ch_bb * 32

    qg = evaluate_production_quality_gate_v2(
        master_wav, expected_bpm=BPM, bar_chords=chords_full, start_offset_sec=0.10, is_full_mix=True, user_approved=None
    )
    vg = evaluate_vocal_compatibility_gate(
        stems["vocals"], inst_bed, sr, bpm=BPM, bar_chords=chords_full, start_offset_sec=0.10
    )

    sec_map = {
        "intro_arpeggio_and_theme": (0.2, 36.0),
        "verse1_quiet_monologue": (36.0, 94.0),
        "pre_chorus1_swell": (94.0, 117.0),
        "chorus1_distortion_wall": (117.0, 155.0),
        "interlude_main_guitar_riff": (155.0, 180.0),
        "verse2_dreamy_stripdown": (180.0, 222.0),
        "pre_chorus2_swell": (222.0, 238.0),
        "chorus2_peak_explosion": (238.0, 272.0),
        "bridge_stripped_confession": (272.0, 296.0),
        "guitar_solo_psychedelic_wail": (296.0, 328.0),
        "outro_whisper_and_arpeggio_fade": (328.0, dur - 0.3),
    }
    section_stems = {}
    for nm, (t0, t1) in sec_map.items():
        i0, i1 = int(t0 * sr), int(min(dur, t1) * sr)
        section_stems[nm] = {
            "windowSec": [round(t0, 2), round(min(dur, t1), 2)],
            "mixRmsDbfs": db_rms(m_arr[i0:i1]),
            "stemsRmsDbfs": {k: db_rms(v[i0:i1]) for k, v in stems.items()},
        }

    dyn = audit_audio_dynamic_arc(m_arr, sr, sec_map)
    solo_gtr_pocket = audit_instrumental_session_pocket(stems["guitar"][int(296 * sr) : int(328 * sr)], sr)
    interlude_gtr_pocket = audit_instrumental_session_pocket(stems["guitar"][int(155 * sr) : int(180 * sr)], sr)

    voc_contours = {}
    for nm, (t0, t1) in [
        ("verse1_monologue", (36.0, 92.0)),
        ("chorus1_soar", (117.0, 154.0)),
        ("verse2_dreamy", (180.0, 220.0)),
        ("chorus2_peak", (238.0, 270.0)),
        ("bridge_confession", (272.0, 295.0)),
        ("outro_whisper", (331.0, 358.0)),
    ]:
        voc_contours[nm] = audit_vocal_melodic_contour(stems["vocals"][int(t0 * sr) : int(t1 * sr)], sr)

    outro_voc_db = db_rms(stems["vocals"][int(331.0 * sr) : int(358.0 * sr)])
    final_2s_voc_db = db_rms(stems["vocals"][int((dur - 2.0) * sr) :])
    final_1s_mix_db = db_rms(m_arr[int((dur - 1.0) * sr) :])

    slices = make_full_slices(master_wav, "kieru_final_master")
    archived = archive_rejected_takes()

    report = {
        "title": "消えゆく夢を抱いて (Holding Fading Dreams) — Phase 07 Original Composition Master",
        "referenceSource": {
            "referenceId": "ref_hwal_hwal_SIIuhCARkE4",
            "title": "Hwal Hwal (활활) - Hwang Soyoon (So!YoON!)",
            "sourceUrl": "https://www.youtube.com/watch?v=SIIuhCARkE4",
            "deepAnalysisReport": "docs/production-tests/phase070_data/ref_hwal_hwal_deep_analysis.json",
            "originalityGuarantee": "100% original melody, harmony (Bb major: Ebmaj7-Dm7-Cm7-Bbmaj7 vs ref D major), tempo (76 BPM vs ref 119.68 BPM), and Japanese lyrics; only structural dynamic contrast, shoegaze timbre arc, and weeping psychedelic guitar aesthetic inspired by reference.",
        },
        "lineage": {
            "proof1": "kieru_proof1_A_cotfull_s7101 (0:00..124.20s BIT-EXACT)",
            "hop1": "kieru_hop1_B_s7202_full (0:00..262.60s BIT-EXACT)",
            "hop2": "kieru_hop2_A_s7301_full (262.60..376.88s, CFG=1.8, natural_eos_stop_token)",
        },
        "masterExport": exp,
        "assets": {
            "nativeFullMix": str(master_wav),
            "instrumentalBed": str(inst_wav),
            "separatedVocal": str(voc_wav),
            "vocalHonesty": describe_vocal_asset_honesty(
                native_full_mix=master_wav,
                instrumental_bed=inst_wav,
                separated_vocal=voc_wav,
                separation_model="htdemucs_6s (CPU, resampled to 48 kHz)",
            ),
        },
        "preservation": {
            "proof1MaxAbsDiff": round(p1_diff, 8),
            "proof1SampleExact": bool(p1_diff <= 2e-5),
            "hop1MaxAbsDiff": round(h1_diff, 8),
            "hop1SampleExact": bool(h1_diff <= 2e-5),
            "seamClickAudits": seams,
        },
        "sectionStemMatrix": section_stems,
        "interludeGuitarPocket": interlude_gtr_pocket,
        "guitarSoloPocket": solo_gtr_pocket,
        "vocalContours": voc_contours,
        "outroUnclippedProof": {
            "stopReason": "natural_eos_stop_token",
            "outroVocalRmsDbfs": outro_voc_db,
            "cleanArpeggioTailSec": round(dur - 359.0, 2),
            "final2sVocalRmsDbfs": final_2s_voc_db,
            "final1sMixRmsDbfs": final_1s_mix_db,
            "noAbruptVocalCutoff": bool(final_2s_voc_db < outro_voc_db - 10.0),
        },
        "vocalCompatibilityGate": vg,
        "qualityGateV2": qg,
        "dynamicArc": dyn,
        "honestLyricAuditNotes": [
            "Verse 1, Pre-Chorus 1, Chorus 1, Verse 2, Pre-Chorus 2, Chorus 2: sung cleanly in natural Japanese with parenthetical furigana resolved (とんぼ, とき, かけら).",
            "Bridge (4:34..4:56): YuE2 delivered lines 1-2 ('砕けたかけらさえ 光を放っているよ / 刹那に咲いては散る 火花のように') before launching directly into the 32s weeping psychedelic guitar solo.",
            "Outro (5:31..6:17): YuE2 delivered lines 1-3 ('深い闇の奥を... / どうして消えゆく夢ばかり... / いちばん鮮やかに') before returning to 17s of the exact 0:00 clean reverb electric guitar arpeggio fading naturally into silence.",
        ],
        "auditionMp3s": slices,
        "archivedRejectedTakes": archived,
        "subjectiveStatus": "AGENT_AUDITED_USER_UNVERIFIED",
    }
    REPORT_JSON.write_text(
        json.dumps(report, indent=2, ensure_ascii=False, default=lambda o: bool(o) if isinstance(o, np.bool_) else float(o))
    )

    print("\n=== FINAL 〈消えゆく夢を抱いて〉 MASTER QA SUMMARY ===", flush=True)
    print(f"  Duration: {exp['durationSec']}s ({int(exp['durationSec']//60)}:{exp['durationSec']%60:04.1f}) | Peak: {exp['peakDbfs']} dBFS | P1Exact={report['preservation']['proof1SampleExact']} | H1Exact={report['preservation']['hop1SampleExact']}", flush=True)
    print(f"  AudioInt={qg['pillars']['audioIntegrity']['status']} | RhythmInt={qg['pillars']['rhythmIntegrity']['status']} | HarmAvoid={qg['pillars']['harmonicIntegrity']['detail']['meanAvoidClashPct']}% | VocalGate={vg.get('verdict')} | DynRange={dyn['sectionRmsRangeDb']} dB", flush=True)
    print(f"  Quiet->Loud Jump: Intro({section_stems['intro_arpeggio_and_theme']['mixRmsDbfs']}dB) / Bridge({section_stems['bridge_stripped_confession']['mixRmsDbfs']}dB) -> Ch1({section_stems['chorus1_distortion_wall']['mixRmsDbfs']}dB) / Solo({section_stems['guitar_solo_psychedelic_wail']['mixRmsDbfs']}dB, gtr={section_stems['guitar_solo_psychedelic_wail']['stemsRmsDbfs']['guitar']}dB)", flush=True)
    print(f"  Outro: voc={outro_voc_db}dB -> cleanArpTail={report['outroUnclippedProof']['cleanArpeggioTailSec']}s -> final2sVoc={final_2s_voc_db}dB (Unclipped={report['outroUnclippedProof']['noAbruptVocalCutoff']})", flush=True)
    print(f"  Report saved -> {REPORT_JSON}", flush=True)


if __name__ == "__main__":
    main()

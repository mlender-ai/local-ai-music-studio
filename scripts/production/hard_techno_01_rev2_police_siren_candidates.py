#!/usr/bin/env python3
"""HardTechno_01 Rev2 — Real Police Car Siren Hard Techno Stage 1 Candidates (A / B / C).

Addresses direct user feedback on Rev1:
  > "아니 그 경찰차 사이렌소리가 후보세곡에 하나도없잖아"

Diagnosis (Phase 08 Section 07 — Model Control Limitation):
  - Across 10 raw YuE2 takes, stock text-to-music could not synthesize an authentic real-world police car
    siren (producing soprano vocal wails for "wailing police siren" and rave synth/foghorns for "alarm").
  - Solution: Pair our 3 best, ear-audited, zero-lyric / single-word-only YuE2 Hard Techno foundations
    (`R2` 137.2 BPM "Danger", `R3` 140.6 BPM "Warning", `R4` 140.6 BPM earthquake sub-bass) with our
    physical-acoustics 100W roof-bullhorn Police Car Siren Engine (`engine/dsp/police_siren.py`),
    strictly locked to each track's exact BPM beat grid & musical tonic, bathed in shared Berlin
    concrete warehouse reverb + tempo-synced dub delay, kick-envelope sidechain pumped (-5.5 dB on
    35-135 Hz kick hits), and mastered together through the unified club bus limiter (-12 LUFS-I, -1.2 dBTP).

3 Distinct Real Police Car Siren Hard Techno Candidates:
  - Rev2 Candidate A (Night Patrol Danger 137, 137.2 BPM, E minor):
      US Police Cruiser WAIL + Doppler Pass-By + Urgent YELP riser over Brodinski-style street-techno
      industrial riff & crisp dry single word "Danger."
  - Rev2 Candidate B (Pursuit Warning 141, 140.6 BPM, D# minor):
      High-adrenaline Police Pursuit WAIL -> frantic YELP chase siren woven around cold echoing single
      word "Warning." and Berlin warehouse acid-stutter drop (sim4=0.959).
  - Rev2 Candidate C (Hi-Lo Sub Riot 141, 140.6 BPM, D# minor):
      Unmistakable European/Korean Two-Tone Police HI-LO (삐뽀삐뽀, key-locked A#5/F5) + WAIL hybrid
      siren pumping over earthquake (+11 dB) sub-bass & bouncing dark hard techno stomp (pure instrumental).
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.dsp.police_siren import SirenEvent, render_police_siren_layer
from scripts.production.go_loco_01_export_stage1_candidates import master_club_candidate

RAW_DIR = REPO_ROOT / "outputs/exports/HardTechno_01_Siren/Stage1_Candidates/raw_takes"
OUT_ROOT = REPO_ROOT / "outputs/exports/HardTechno_01_Siren/Stage1_Rev2_PoliceSiren"
MIX_RAW_DIR = OUT_ROOT / "premaster_mixes"
DATA_DIR = REPO_ROOT / "docs/production-tests/ref_hard_techno_01_data"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/hard_techno_01_rev2_police_siren"
)
for d in (OUT_ROOT, MIX_RAW_DIR, DATA_DIR, AUD_DIR):
    d.mkdir(parents=True, exist_ok=True)


def band_rms_db(y: np.ndarray, sr: int, lo: float, hi: float) -> float:
    sos = signal.butter(4, [lo, hi], btype="bandpass", fs=sr, output="sos")
    f = signal.sosfiltfilt(sos, y, axis=0)
    return round(20.0 * np.log10(float(np.sqrt(np.mean(f ** 2) + 1e-12))), 2)


def fuse_siren_into_backing(
    backing: np.ndarray,
    siren: np.ndarray,
    sr: int,
    carve_db: float = 2.0,
) -> np.ndarray:
    """Dynamically carve 900-2500 Hz mid-pocket in backing when siren plays so both fuse cleanly."""
    # Smooth siren activity envelope (200 Hz control rate)
    s_mono = np.mean(np.abs(siren), axis=1)
    ds = max(1, int(round(sr / 200.0)))
    n_ds = len(s_mono) // ds
    env_raw = np.max(s_mono[: n_ds * ds].reshape(n_ds, ds), axis=1)
    b, a = signal.butter(2, 6.0, fs=sr / float(ds))
    env_sm = np.clip(signal.filtfilt(b, a, env_raw), 0.0, None)
    p95 = float(np.percentile(env_sm, 95))
    act_ds = np.clip(env_sm / max(p95, 1e-4), 0.0, 1.0)
    act = np.interp(np.arange(len(s_mono)), np.linspace(0.0, len(s_mono) - 1, n_ds), act_ds)

    # Extract backing 900-2500 Hz band and duck only that band slightly when siren peaks (zero sub/kick loss!)
    sos_mid = signal.butter(2, [900.0, 2500.0], btype="bandpass", fs=sr, output="sos")
    mid_band = signal.sosfiltfilt(sos_mid, backing, axis=0)
    duck_lin = 10.0 ** (-(carve_db * act) / 20.0)
    backing_carved = backing - mid_band * (1.0 - duck_lin[:, None])
    return backing_carved + siren


def build_candidate(spec: dict) -> dict:
    src_wav = RAW_DIR / f"{spec['runId']}.wav"
    backing, sr = sf.read(str(src_wav), dtype="float64", always_2d=True)
    # Normalize backing gently to consistent -12 dBFS RMS before siren level matching so event gains are apples-to-apples
    rms_b = float(np.sqrt(np.mean(backing ** 2) + 1e-12))
    backing_n = backing * (10.0 ** (-12.0 / 20.0) / rms_b)

    siren = render_police_siren_layer(
        n_samples=len(backing_n),
        sr=sr,
        bpm=spec["bpm"],
        events=spec["events"],
        backing=backing_n,
        wet_reverb=spec["wetReverb"],
        wet_delay=spec["wetDelay"],
        sidechain_duck_db=spec["sidechainDuckDb"],
    )

    fused = fuse_siren_into_backing(backing_n, siren, sr, carve_db=spec["carveDb"])
    peak = float(np.max(np.abs(fused)))
    if peak > 0.92:
        fused *= 0.90 / peak

    premaster = MIX_RAW_DIR / f"{spec['slot']}_{spec['runId']}_police_siren_premaster.wav"
    sf.write(str(premaster), fused.astype(np.float32), sr, format="WAV", subtype="PCM_24")

    dst = OUT_ROOT / spec["outName"]
    stats = master_club_candidate(premaster, dst, low_shelf_db=spec["lowShelfDb"])

    # Measure final mastered spectral balance (sub vs mid & siren 700-2500 Hz band)
    m_arr, m_sr = sf.read(str(dst), dtype="float64", always_2d=True)
    m_rms = float(np.sqrt(np.mean(m_arr ** 2) + 1e-12))
    m_norm = m_arr * (10.0 ** (-12.0 / 20.0) / m_rms)
    sub_db = band_rms_db(m_norm, m_sr, 30, 80)
    mid_db = band_rms_db(m_norm, m_sr, 500, 2000)
    sir_db = band_rms_db(m_norm, m_sr, 650, 2200)
    sub_vs_mid = round(sub_db - mid_db, 2)

    aud = AUD_DIR / f"{dst.stem}.mp3"
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(dst), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(aud)],
        check=True,
    )

    out = {
        "slot": spec["slot"],
        "title": spec["title"],
        "outName": spec["outName"],
        "path": str(dst),
        "sourceRunId": spec["runId"],
        "sourceRawPath": str(src_wav),
        "sourceTokensPath": str(RAW_DIR / f"{spec['runId']}_tokens.csv"),
        "sourceLatentsPath": str(RAW_DIR / f"{spec['runId']}_latents.vae"),
        "bpm": spec["bpm"],
        "key": spec["key"],
        "policeSirenStyle": spec["sirenStyle"],
        "vocalCue": spec["vocalCue"],
        "subVsMidDb": sub_vs_mid,
        "sirenBand650_2200HzDb": sir_db,
        "description": spec["description"],
        "auditionClip": str(aud),
        **stats,
    }
    print(
        f"  EXPORTED [Rev2 {spec['slot']}] {dst.name}: BPM={spec['bpm']} | subVsMid={sub_vs_mid:+.2f}dB | "
        f"sirBand={sir_db}dB | EBU={stats['ebuR128']} | TP={stats['truePeakDbtp']} dBTP | AI={stats['audioIntegrity']}",
        flush=True,
    )
    return out


def main() -> None:
    # Exact tempo-locked bar/beat periods measured directly from R2, R3, R4:
    # R2: 137.20 BPM -> beat=0.4373s, bar=1.7493s, tonic E (659.25 Hz)
    b2, bar2 = 0.4373, 1.7493
    # R3 & R4: 140.62 BPM -> beat=0.4267s, bar=1.7067s, tonic D# (622.25 Hz), A#5 (932.33 Hz), F5 (698.46 Hz)
    b3, bar3 = 0.4267, 1.7067

    specs = [
        {
            "slot": "A",
            "title": "Night Patrol Danger 137",
            "outName": "HardTechno_01_Rev2_Candidate_A.wav",
            "runId": "ht01_r2_street_alarm_danger_138_Am_s17102",
            "bpm": 137.20,
            "key": "E minor",
            "sirenStyle": "US Police Cruiser WAIL + Stereo Doppler Pass-By + Pre-Drop YELP Riser",
            "vocalCue": "Single icy dry word 'Danger.' (0:12) — zero lyrics",
            "wetReverb": 0.48,
            "wetDelay": 0.24,
            "sidechainDuckDb": 5.5,
            "carveDb": 2.2,
            "lowShelfDb": 1.0,
            "events": [
                # Intro: Unmistakable police cruiser WAIL sweeping L->R right over the dark opening riff, clearing cleanly before "Danger." @ 0:11.8
                SirenEvent(0.65, 11.15, mode="passby_wail", f_lo_hz=659.3, f_hi_hz=1480.0, cycle_sec=2.0 * bar2, gain_db=-10.0, pan_start=-0.55, pan_end=0.50, fade_in_sec=0.35, fade_out_sec=0.45, horn_drive=2.3, doppler_drop_pct=0.055),
                # Pre-drop build (0:20.6 - 0:27.4): Urgent police WAIL accelerating into frantic pursuit YELP -> hard stop before 0:27.7 stomp drop!
                SirenEvent(20.60, 27.45, mode="wail_to_yelp", f_lo_hz=659.3, f_hi_hz=1510.0, cycle_sec=1.5 * bar2, gain_db=-9.5, pan_start=0.28, pan_end=-0.22, fade_in_sec=0.30, fade_out_sec=0.14, horn_drive=2.5),
                # Mid-drop groove (0:34.7 - 0:41.7, 4 bars): Kick-sidechained cruiser WAIL pumping inside the 137.2 BPM stomp
                SirenEvent(34.70, 41.70, mode="wail", f_lo_hz=659.3, f_hi_hz=1480.0, cycle_sec=2.0 * bar2, gain_db=-10.3, pan_start=-0.30, pan_end=0.30, fade_in_sec=0.25, fade_out_sec=0.35, horn_drive=2.4),
                # Final climax (0:48.7 - 0:55.7 WAIL + 0:55.7 - 0:59.2 urgent YELP chase finish)
                SirenEvent(48.70, 55.70, mode="passby_wail", f_lo_hz=659.3, f_hi_hz=1500.0, cycle_sec=2.0 * bar2, gain_db=-9.8, pan_start=0.45, pan_end=-0.45, fade_in_sec=0.25, fade_out_sec=0.20, horn_drive=2.4, doppler_drop_pct=0.045),
                SirenEvent(55.70, 59.30, mode="yelp", f_lo_hz=720.0, f_hi_hz=1540.0, cycle_sec=1.0 * b2, gain_db=-10.5, pan_start=-0.20, pan_end=0.20, fade_in_sec=0.10, fade_out_sec=0.30, horn_drive=2.5),
            ],
            "description": (
                "Direct dark French-electro / Berlin street-techno evolution of Nobody Rules The Streets (137.2 BPM, E minor): "
                "unmistakable US police cruiser WAIL + stereo Doppler pass-by sweeping through the filthy opening riff -> "
                "ice-cold single word 'Danger.' (0:12) -> frantic WAIL-to-YELP pursuit buildup slamming into the 0:28 stomp drop "
                "with kick-sidechained police sirens weaving cleanly through the climax."
            ),
        },
        {
            "slot": "B",
            "title": "Pursuit Warning 141",
            "outName": "HardTechno_01_Rev2_Candidate_B.wav",
            "runId": "ht01_r3_bunker_klaxon_warning_146_Fm_s17103",
            "bpm": 140.62,
            "key": "D# minor",
            "sirenStyle": "Berlin Warehouse Police Cruiser WAIL -> Frantic Pursuit YELP Chase",
            "vocalCue": "Cold echoing robotic single word 'Warning.' (0:03, 0:10) — zero lyrics",
            "wetReverb": 0.50,
            "wetDelay": 0.25,
            "sidechainDuckDb": 5.5,
            "carveDb": 2.0,
            "lowShelfDb": 1.0,
            "events": [
                # Intro (0:00.8 - 0:09.2): Distant dark street police cruiser WAIL echoing around first "WARNING..." (0:03), clears slightly for second "WARNING" (0:10)
                SirenEvent(0.80, 9.20, mode="wail", f_lo_hz=622.3, f_hi_hz=1396.9, cycle_sec=2.0 * bar3, gain_db=-10.6, pan_start=-0.45, pan_end=0.35, fade_in_sec=0.40, fade_out_sec=0.40, horn_drive=2.3),
                # Intro->Build transition (0:11.8 - 0:16.2): Urgent short cruiser pass-by launching into acid-stutter buildup
                SirenEvent(11.80, 16.20, mode="passby_wail", f_lo_hz=622.3, f_hi_hz=1440.0, cycle_sec=1.25 * bar3, gain_db=-10.0, pan_start=0.50, pan_end=-0.40, fade_in_sec=0.25, fade_out_sec=0.30, horn_drive=2.4, doppler_drop_pct=0.05),
                # Pre-drop chase riser (0:29.5 - 0:39.6): High-adrenaline WAIL accelerating into frantic YELP pursuit -> crisp cut before 0:40.0 Berlin drop!
                SirenEvent(29.50, 39.65, mode="wail_to_yelp", f_lo_hz=622.3, f_hi_hz=1480.0, cycle_sec=1.5 * bar3, gain_db=-9.4, pan_start=-0.25, pan_end=0.25, fade_in_sec=0.35, fade_out_sec=0.12, horn_drive=2.6),
                # Drop 1 hook (0:43.4 - 0:50.2): Kick-sidechained YELP pursuit burst (2 bars) -> sweeping wide WAIL (2 bars)
                SirenEvent(43.40, 46.81, mode="yelp", f_lo_hz=680.0, f_hi_hz=1480.0, cycle_sec=1.0 * b3, gain_db=-10.2, pan_start=-0.30, pan_end=0.30, fade_in_sec=0.10, fade_out_sec=0.15, horn_drive=2.5),
                SirenEvent(46.81, 50.23, mode="wail", f_lo_hz=622.3, f_hi_hz=1440.0, cycle_sec=2.0 * bar3, gain_db=-9.8, pan_start=0.30, pan_end=-0.30, fade_in_sec=0.12, fade_out_sec=0.30, horn_drive=2.4),
                # Final climax (0:53.6 - 0:59.3): Police cruiser WAIL soaring over bunker klaxon & crushing warehouse drop
                SirenEvent(53.60, 59.30, mode="wail", f_lo_hz=622.3, f_hi_hz=1480.0, cycle_sec=2.0 * bar3, gain_db=-9.6, pan_start=-0.35, pan_end=0.35, fade_in_sec=0.20, fade_out_sec=0.35, horn_drive=2.4),
            ],
            "description": (
                "Relentless Berlin warehouse bunker hard techno (140.6 BPM, D# minor, sim4=0.959): haunting police cruiser WAIL "
                "intertwined with echoing cold single-word 'WARNING...' calls (0:03, 0:10) -> frantic acid-stutter + screaming "
                "WAIL-to-YELP police chase escalation slamming straight into a crushing warehouse drop with sidechained pursuit sirens."
            ),
        },
        {
            "slot": "C",
            "title": "Hi-Lo Sub Riot 141",
            "outName": "HardTechno_01_Rev2_Candidate_C.wav",
            "runId": "ht01_r4_dub_alarm_alert_144_Gm_s17104",
            "bpm": 140.62,
            "key": "D# minor / G minor",
            "sirenStyle": "European/Korean Two-Tone Police HI-LO (삐뽀삐뽀, key-locked A#5/F5) + Cruiser WAIL Hybrid",
            "vocalCue": "None (100% pure instrumental hard techno + iconic two-tone police siren)",
            "wetReverb": 0.46,
            "wetDelay": 0.24,
            "sidechainDuckDb": 6.0,
            "carveDb": 2.0,
            "lowShelfDb": 0.5,
            "events": [
                # Intro (0:00.7 - 0:09.2): Unmistakable European/Korean HI-LO (삐뽀삐뽀) echoing down a dark tunnel, tempo-locked 2 beats per cycle (0.853s)
                SirenEvent(0.70, 9.23, mode="hilo", f_lo_hz=698.46, f_hi_hz=932.33, cycle_sec=2.0 * b3, gain_db=-10.2, pan_start=-0.45, pan_end=0.35, fade_in_sec=0.30, fade_out_sec=0.35, horn_drive=2.3, doppler_drop_pct=0.025),
                # First sub-bass lock (0:18.6 - 0:25.4, 4 bars): Kick-sidechained HI-LO (삐뽀삐뽀) grooving on beat over earthquake sub-bass
                SirenEvent(18.60, 25.43, mode="hilo", f_lo_hz=698.46, f_hi_hz=932.33, cycle_sec=2.0 * b3, gain_db=-9.8, pan_start=0.30, pan_end=-0.30, fade_in_sec=0.18, fade_out_sec=0.18, horn_drive=2.4),
                # Pre-drop tension lift (0:25.5 - 0:27.3): Rising cruiser WAIL launch right into 0:27.5 stomp drop!
                SirenEvent(25.50, 27.35, mode="wail", f_lo_hz=698.46, f_hi_hz=1480.0, cycle_sec=1.5 * bar3, gain_db=-9.6, pan_start=-0.20, pan_end=0.20, fade_in_sec=0.12, fade_out_sec=0.12, horn_drive=2.5),
                # Mid-drop hypnotic hook (0:34.3 - 0:41.1, 4 bars): Punchy sidechained HI-LO (삐뽀삐뽀) pumping hard with the 140.6 BPM kick
                SirenEvent(34.30, 41.13, mode="hilo", f_lo_hz=698.46, f_hi_hz=932.33, cycle_sec=2.0 * b3, gain_db=-9.6, pan_start=-0.35, pan_end=0.35, fade_in_sec=0.15, fade_out_sec=0.25, horn_drive=2.4),
                # Climax escalation (0:47.9 - 0:51.3 sweeping WAIL -> 0:51.3 - 0:59.0 double-energy HI-LO riot finish)
                SirenEvent(47.90, 51.31, mode="passby_wail", f_lo_hz=698.46, f_hi_hz=1480.0, cycle_sec=2.0 * bar3, gain_db=-9.8, pan_start=0.50, pan_end=-0.45, fade_in_sec=0.20, fade_out_sec=0.15, horn_drive=2.4, doppler_drop_pct=0.045),
                SirenEvent(51.35, 59.00, mode="hilo", f_lo_hz=698.46, f_hi_hz=932.33, cycle_sec=2.0 * b3, gain_db=-9.4, pan_start=-0.25, pan_end=0.25, fade_in_sec=0.12, fade_out_sec=0.35, horn_drive=2.5),
            ],
            "description": (
                "Subwoofer-earthquake dark industrial hard techno (140.6 BPM, D# minor, pure instrumental): iconic European/Korean "
                "two-tone police cruiser HI-LO (삐뽀삐뽀, key-locked F5/A#5, exact beat-grid synced) & cruiser WAIL pass-by sirens "
                "pumping with kick-triggered sidechain over a monstrous sub-bass stomp and hypnotic bouncing dark acid riff."
            ),
        },
    ]

    manifest = {
        "project": "HardTechno_01_Siren Rev2 — Real Police Car Siren Hard Techno Stage 1 Candidates",
        "userFeedbackAddressed": "아니 그 경찰차 사이렌소리가 후보세곡에 하나도없잖아",
        "failureDiagnosis": {
            "category": "MODEL_CONTROL_LIMITATION",
            "detail": (
                "Stock YuE2 text-to-music failed across 10 raw takes to generate a realistic police car siren "
                "(producing choral vocalise or generic rave horns/foghorns). Switched to hybrid architecture: "
                "YuE2 heavy-sub hard techno foundation + physical-acoustics 100W roof-bullhorn Police Car Siren "
                "DSP (engine/dsp/police_siren.py) locked to exact beat grid, musical key, warehouse reverb, and "
                "35-135 Hz kick-triggered sidechain compression."
            ),
        },
        "rev1Status": "USER_REJECTED_MISSING_REAL_POLICE_SIREN",
        "candidates": [],
        "subjectiveStatus": "AGENT_AUDITED_USER_UNVERIFIED",
    }

    for spec in specs:
        manifest["candidates"].append(build_candidate(spec))

    out_json = DATA_DIR / "stage1_rev2_police_siren_final3_manifest.json"
    out_json.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()

"""Phase 06.2 Step 9A — Prep & Signalsmith-Stretch Real Studio Logic Pro Loops to Exact 108.0000 BPM + E minor.

Creates a clean, sample-exact 48 kHz / 24-bit asset cache in:
  outputs/exports/Phase062_After_Hours/work/step09_stretched_108/
and builds a 24-second live pocket & drum-fill audition clip against F2's locked drums & sub-bass.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.dsp.signalsmith_stretch import DEFAULT_STRETCH_BIN

OUT_DIR = REPO_ROOT / "outputs" / "exports" / "Phase062_After_Hours"
STRETCH_DIR = OUT_DIR / "work" / "step09_stretched_108"
STRETCH_DIR.mkdir(parents=True, exist_ok=True)
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition")
AUD_DIR.mkdir(parents=True, exist_ok=True)

SR = 48000
BPM = 108.0
BEAT_SEC = 60.0 / BPM
BAR_SEC = 4.0 * BEAT_SEC       # 2.22222222s
BAR_N = int(round(BAR_SEC * SR))  # 106,667
BEAT_N = int(round(BEAT_SEC * SR))  # 26,667

DF = Path("/Library/Audio/Apple Loops/Apple/09 Disco Funk")
VB = Path("/Library/Audio/Apple Loops/Apple/10 Vintage Breaks")


def stretch_caf_to_exact_bars(
    caf_path: Path,
    out_name: str,
    src_beats: int,
    semitones: float = 0.0,
    max_dst_bars: int | None = None,
) -> Path:
    """Decode CAF -> 48k WAV, Signalsmith-Stretch to exact 108.0000 BPM (+ optional semitones), trim/pad to exact sample grid."""
    out_wav = STRETCH_DIR / f"{out_name}.wav"
    tmp_in = Path(f"/tmp/s9_in_{out_name}.wav")
    tmp_st = Path(f"/tmp/s9_st_{out_name}.wav")

    subprocess.run(
        ["afconvert", "-f", "WAVE", "-d", "LEI24@48000", str(caf_path), str(tmp_in)],
        check=True,
    )
    y_in, sr = sf.read(str(tmp_in), dtype="float64", always_2d=True)
    assert sr == SR
    if y_in.shape[1] == 1:
        y_in = np.repeat(y_in, 2, axis=1)
        sf.write(str(tmp_in), y_in, SR, subtype="PCM_24")

    # Trim source to exact first `max_dst_bars` bars if requested (saves stretch time on 32-beat loops)
    src_bars = src_beats / 4.0
    if max_dst_bars is not None and src_bars > max_dst_bars:
        keep_n = int(round(len(y_in) * (max_dst_bars / src_bars)))
        y_in = y_in[:keep_n]
        sf.write(str(tmp_in), y_in, SR, subtype="PCM_24")
        target_beats = max_dst_bars * 4
    else:
        target_beats = src_beats

    target_n = int(round(target_beats * BEAT_SEC * SR))
    time_factor = target_n / float(len(y_in))

    # Signalsmith Stretch CLI: stretch <input> <output> -time <factor> [-semitones <st>]
    cmd = [str(DEFAULT_STRETCH_BIN), str(tmp_in), str(tmp_st), "-time", f"{time_factor:.8f}"]
    if abs(semitones) > 1e-4:
        cmd += ["-semitones", f"{semitones:.4f}"]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"Signalsmith Stretch failed for {out_name}: {res.stderr}\n{res.stdout}")

    y_out, _ = sf.read(str(tmp_st), dtype="float64", always_2d=True)
    if len(y_out) > target_n:
        y_out = y_out[:target_n]
    elif len(y_out) < target_n:
        y_out = np.pad(y_out, ((0, target_n - len(y_out)), (0, 0)))

    # Micro 2ms edge fade to prevent loop boundary clicks
    f = min(96, len(y_out) // 16)
    if f > 0:
        y_out[:f] *= np.linspace(0.0, 1.0, f)[:, None]
        y_out[-f:] *= np.linspace(1.0, 0.0, f)[:, None]

    sf.write(str(out_wav), y_out, SR, subtype="PCM_24")
    tmp_in.unlink(missing_ok=True)
    tmp_st.unlink(missing_ok=True)
    print(f"  [OK] {out_name:36s} | tf={time_factor:.4f} | st={semitones:+4.1f} | {len(y_out)/SR:.3f}s ({target_beats}b)")
    return out_wav


def main() -> None:
    print(f"[PREP] Signalsmith binary: {DEFAULT_STRETCH_BIN} (exists={DEFAULT_STRETCH_BIN.is_file()})")

    jobs = [
        # --- Sticky / Greasy Wah & Funk Guitars (ALL in E minor!) ---
        (DF / "Sky Lounge Wah Guitar.caf",             "gtr_skylounge_wah_Em",      8,   0.0, None),
        (DF / "Sky Lounge Wah Guitar.caf",             "gtr_skylounge_wah_B",       8,  -5.0, None),
        (DF / "Boogie Right Funk Guitar 01.caf",       "gtr_boogie_01_Em",          4,   0.0, None),
        (DF / "Boogie Right Funk Guitar 01.caf",       "gtr_boogie_01_B",           4,  -5.0, None),
        (DF / "Boogie Right Funk Guitar 02.caf",       "gtr_boogie_02_Em",          8,   0.0, None),
        (DF / "Boogie Right Funk Guitar 02.caf",       "gtr_boogie_02_B",           8,  -5.0, None),
        (DF / "Down With It Funk Guitar 02.caf",       "gtr_downwithit_02_Em",      8,   0.0, None),
        (DF / "Down With It Funk Guitar 03.caf",       "gtr_downwithit_03_Em",      8,   0.0, None),
        (DF / "Disco Wah Breakdown Rhythm Guitar.caf", "gtr_wah_rhythm_Em",         8,   0.0, None),
        (DF / "Disco Wah Breakdown Lead Guitar.caf",   "gtr_wah_lead_Em",           8,   0.0, None),
        (DF / "Lyrical Wah Guitar.caf",                "gtr_lyrical_wah_Em",        8,   0.0, None),
        (DF / "Neon Light Guitar 05.caf",              "gtr_neon_05_Em",            4,   0.0, None),
        # --- Real Studio Brass Stabs & Talkbox Vox Synth (in E!) ---
        (DF / "Boogie Right Brass 01.caf",             "brass_boogie_01_Em",        8,   0.0, None),
        (DF / "Boogie Right Brass 02.caf",             "brass_boogie_02_fill_Em",   8,   0.0, None),
        (DF / "Boogie Right Vox Synth.caf",            "vox_boogie_talkbox_Em",     8,   0.0, None),
        (DF / "Down With It Synth Clav.caf",           "clav_downwithit_Em",       16,   0.0, None),
        # --- Real Studio Percussion Toppers & Breaks ---
        (VB / "Shakers Delight Break.caf",             "perc_shakers_delight",      8,   0.0, None),
        (VB / "Bongo Classic Break.caf",               "perc_bongo_classic",       32,   0.0, 4),
        (VB / "Thick Conga Topper.caf",                "perc_thick_conga",         16,   0.0, None),
        (VB / "Simple Snap Topper.caf",                "perc_simple_snap",         32,   0.0, 4),
        (VB / "Funky Bell Break.caf",                  "perc_funky_bell",          16,   0.0, 4),
        (DF / "Mysterious Funk Percussion.caf",        "perc_mysterious_cowbell",   4,   0.0, None),
        (DF / "Neon Light Percussion Topper.caf",      "perc_neon_toms",           16,   0.0, None),
        # --- Real Punchy Studio Drum Fills (ZERO fake Python sine waves!) ---
        (VB / "Snare Drum Fill 01.caf",                "fill_snare_01",             4,   0.0, None),
        (VB / "Snare Drum Fill 02.caf",                "fill_snare_02",             4,   0.0, None),
        (VB / "Snare Drum Fill 03.caf",                "fill_snare_03",             4,   0.0, None),
        (VB / "Snare Drum Fill 04.caf",                "fill_snare_04",             4,   0.0, None),
        (VB / "Big Tom Break.caf",                     "fill_big_tom",             32,   0.0, 4),
        (VB / "Boomy Tom Break.caf",                   "fill_boomy_tom",           16,   0.0, None),
    ]

    for caf, name, beats, st, max_b in jobs:
        stretch_caf_to_exact_bars(caf, name, beats, semitones=st, max_dst_bars=max_b)

    # --- Quick 20-second Pocket Lock Audition Test against F2 Drums & Sub-Bass! ---
    # 8 bars + 2-beat real studio drum fill pickup = 18.89s
    drm_full, _ = sf.read(str(OUT_DIR / "stems_final_F2" / "01_F2_Drums_LinnDrum_Plate.wav"), dtype="float64", always_2d=True)
    bas_full, _ = sf.read(str(OUT_DIR / "stems_final_F2" / "02_F2_Minimoog_SubBass.wav"), dtype="float64", always_2d=True)
    PICKUP_N = 2 * BEAT_N
    # Extract clean 4-bar cycle (Bars 0-3 of F2, 0.0ms aligned!)
    drm_4b = drm_full[PICKUP_N : PICKUP_N + 4 * BAR_N]
    bas_4b = bas_full[PICKUP_N : PICKUP_N + 4 * BAR_N]

    gtr_sky_E, _ = sf.read(str(STRETCH_DIR / "gtr_skylounge_wah_Em.wav"), dtype="float64", always_2d=True)
    gtr_sky_B, _ = sf.read(str(STRETCH_DIR / "gtr_skylounge_wah_B.wav"), dtype="float64", always_2d=True)
    gtr_bg2_E, _ = sf.read(str(STRETCH_DIR / "gtr_boogie_02_Em.wav"), dtype="float64", always_2d=True)
    gtr_bg2_B, _ = sf.read(str(STRETCH_DIR / "gtr_boogie_02_B.wav"), dtype="float64", always_2d=True)
    conga, _     = sf.read(str(STRETCH_DIR / "perc_thick_conga.wav"), dtype="float64", always_2d=True)
    shaker, _    = sf.read(str(STRETCH_DIR / "perc_shakers_delight.wav"), dtype="float64", always_2d=True)
    bongo, _     = sf.read(str(STRETCH_DIR / "perc_bongo_classic.wav"), dtype="float64", always_2d=True)
    fill2, _     = sf.read(str(STRETCH_DIR / "fill_snare_02.wav"), dtype="float64", always_2d=True)
    fill_tom, _  = sf.read(str(STRETCH_DIR / "fill_big_tom.wav"), dtype="float64", always_2d=True)

    # Highpass percussion loops cleanly so they never muddy F2's kick/sub-bass!
    hp260 = signal.butter(3, 260.0, btype="highpass", fs=SR, output="sos")
    hp180 = signal.butter(3, 180.0, btype="highpass", fs=SR, output="sos")
    hp700 = signal.butter(3, 700.0, btype="highpass", fs=SR, output="sos")
    conga_hp  = signal.sosfilt(hp260, conga, axis=0)
    bongo_hp  = signal.sosfilt(hp260, bongo, axis=0)
    shaker_hp = signal.sosfilt(hp700, shaker, axis=0)

    def _norm(x, target_rms):
        r = float(np.sqrt(np.mean(x**2))) + 1e-12
        return x * (target_rms / r)

    # 8 bars + 2-beat pickup
    total = PICKUP_N + 8 * BAR_N
    mix = np.zeros((total, 2), dtype=np.float64)

    # 1. REAL PUNCHY PICKUP FILL (last 2 beats of Snare Drum Fill 02, FULL POWER!)
    drm_rms = float(np.sqrt(np.mean(drm_4b**2)))
    pu = fill2[-PICKUP_N:].copy()
    pu = _norm(pu, drm_rms * 1.15)  # +1.2 dB bolder than groove!
    pu[:96] *= np.linspace(0, 1, 96)[:, None]
    mix[:PICKUP_N] += pu

    # 2. 8 bars of F2 Drums + Bass
    for cyc in range(2):
        s0 = PICKUP_N + cyc * 4 * BAR_N
        mix[s0 : s0 + 4 * BAR_N] += drm_4b + bas_4b

    # 3. Replace ONLY beats 3-4 of Bar 3 (end of first 4-bar cycle) on DRUM BUS with REAL FULL-POWER Snare/Tom Fill (ZERO bass/guitar ducking!)
    f0 = PICKUP_N + 3 * BAR_N + 2 * BEAT_N
    f1 = PICKUP_N + 4 * BAR_N
    Lf = f1 - f0
    # Remove only F2 drums during those 2 beats (keep F2 bass 100% alive!) and drop punchy Big Tom + Snare Fill!
    mix[f0:f1] -= drm_4b[3 * BAR_N + 2 * BEAT_N : 3 * BAR_N + 2 * BEAT_N + Lf]
    tfill = _norm(fill_tom[-Lf:], drm_rms * 1.25)
    tfill[:96] *= np.linspace(0, 1, 96)[:, None]
    mix[f0:f1] += tfill

    # 4. Sticky Wah Guitar (Bar 0-2 Em9/A13/Cmaj9 = 0st, Bar 3 B7 = -5st!)
    #    Bars 0-3: Sky Lounge Wah (Left-leaning), Bars 4-7: Sky Lounge Wah (L) + Boogie Right Funk 02 (R)!
    def _fit(arr, n):
        return arr[:n] if len(arr) >= n else np.pad(arr, ((0, n - len(arr)), (0, 0)))

    def build_4bar_gtr(loop_E, loop_B, rms_tgt, pan=0.0):
        b0 = _fit(loop_E[:BAR_N], BAR_N)
        b1 = _fit(loop_E[BAR_N:2*BAR_N], BAR_N)
        b2 = _fit(loop_E[:BAR_N], BAR_N)
        b3 = _fit(loop_B[BAR_N:2*BAR_N], BAR_N)
        out = np.concatenate([b0, b1, b2, b3], axis=0)
        out = signal.sosfilt(hp180, out, axis=0)
        out = _norm(out, rms_tgt)
        gL = np.cos((pan + 1) * np.pi / 4)
        gR = np.sin((pan + 1) * np.pi / 4)
        out[:, 0] *= gL * 1.414
        out[:, 1] *= gR * 1.414
        return out

    sky_4b = build_4bar_gtr(gtr_sky_E, gtr_sky_B, drm_rms * 0.55, pan=-0.30)
    bg2_4b = build_4bar_gtr(gtr_bg2_E, gtr_bg2_B, drm_rms * 0.45, pan=+0.32)
    mix[PICKUP_N : PICKUP_N + 4 * BAR_N] += sky_4b
    mix[PICKUP_N + 4 * BAR_N : PICKUP_N + 8 * BAR_N] += sky_4b * 0.85 + bg2_4b

    # 5. Live Percussion (Congas + Shakers in Bars 0-3, + Bongos in Bars 4-7!)
    conga_n  = _norm(_fit(conga_hp, 4*BAR_N), drm_rms * 0.34)
    shaker_n = _norm(_fit(np.tile(shaker_hp, (2, 1)), 4*BAR_N), drm_rms * 0.24)
    bongo_n  = _norm(_fit(bongo_hp, 4*BAR_N), drm_rms * 0.30)
    mix[PICKUP_N : PICKUP_N + 4 * BAR_N] += conga_n + shaker_n
    mix[PICKUP_N + 4 * BAR_N : PICKUP_N + 8 * BAR_N] += conga_n * 0.85 + shaker_n + bongo_n

    pk = float(np.max(np.abs(mix))) + 1e-9
    mix = mix / pk * 0.88
    wav = AUD_DIR / "pocket_test_step9.wav"
    mp3 = AUD_DIR / "pocket_test_step9.mp3"
    sf.write(str(wav), mix, SR, subtype="PCM_24")
    subprocess.run(["ffmpeg", "-y", "-i", str(wav), "-ar", "22050", "-b:a", "64k", str(mp3), "-loglevel", "error"], check=True)
    wav.unlink(missing_ok=True)
    print(f"[DONE] Pocket lock test saved: {mp3}")


if __name__ == "__main__":
    main()

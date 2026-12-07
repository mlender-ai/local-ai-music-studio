"""Phase 06.2 STEP 11 — AFTER HOURS (v8 Release-Grade Commercial Single Master).

Directly fixes ALL 3 user critiques on v7 (`08d`) while keeping 100% of v7's beloved silky 1985 analog
studio sound, exact singer, and separable stems:
  1. DRUM FILL MUFFLING BUG 100% FIXED:
     - Tracks `drm_tl` (drums) and `mus_tl` (bass + guitar + piano + other) SEPARATELY across all 80 bars!
     - Deletes v7's `-12 dB` (`* 0.25`) band ducking and hollow Python sine-wave fills completely.
     - Replaces ONLY the drum stem's last 2 beats on key transitions (Pickup 0:00, Bar 31->32, Bar 59->60,
       Bar 67->68) with bright, crisp, real studio Logic Pro fills (`fill_snare_02/03`) matched to s2's
       exact snare punch & brightness while bass/Rhodes/chords stay 100% full-volume & un-muffled!
  2. WEIRD CHORUS-HIGHLIGHT SOLO SESSION 100% FIXED:
     - Throws away the awkward 4-bar pasted `pa`/`pb` synth-pluck loops completely!
     - Keeps `s2`'s OWN 100% unbroken, silky 4-bar Post-Chorus (`Bars 28-31`) right out of Chorus 1.
     - Uses our brand-new 100% pure-instrumental (`PANNs 0.0`) Velvet Analog Solos (`v8_f2_velvet_solo_s2`
       -> `v8_f2_velvet_solo_s1`) cleanly placed between the Bridge and Final Chorus!
  3. ZERO LOOP FEEL — TRUE NON-LOOPING COMMERCIAL SINGLE STRUCTURE (80 Bars = 3:02):
     - Bars  0-11 (0:01-0:28): Crisp Studio Fill -> Drums+Bass -> Warm Session Build (`s2`)
     - Bars 12-19 (0:28-0:46): Verse 1 ("Late at night / Just you and me / Feel the groove / So endlessly") (`s2`)
     - Bars 20-27 (0:46-1:03): Chorus 1 ("After hours, show me the way / Stay with me, night and day...") (`s2`)
     - Bars 28-31 (1:03-1:12): Seamless Post-Chorus Breather ("Ooh baby, feel that groove~") (`s2` own unbroken!)
     - Bars 32-43 (1:12-1:39): EVOLVED Verse 2 ("City lights / ooh shining bright / Take my hand / right here baby / Don't let me go") (`v8_evolved_v2ch2_s1`)
     - Bars 44-51 (1:39-1:57): LIFTED Chorus 2 ("After hours, and day to day / Stay with me night and day...") (`v8_bridge_climax_s1`)
     - Bars 52-59 (1:57-2:14): NEW-CHORD DREAMY BRIDGE (Am9->D13->Gmaj9->Cmaj9->Am9->F#m7->B7: "Time stands still when you're next to me...") (`v8_f2_bridge_s1`)
     - Bars 60-67 (2:14-2:32): SOULFUL VELVET ANALOG SOLO (100% Pure Instrumental: silky Rhodes/synth -> singing Minimoog lead!) (`v8_f2_velvet_solo_s2` + `s1`)
     - Bars 68-75 (2:32-2:50): EXPLOSIVE FINAL CHORUS CLIMAX ("AFTER HOURS!! All the time / All through the night yeah!") (`v8_bridge_climax_s2`)
     - Bars 76-79 (2:50-3:02): HALF-TIME STACKED-HARMONY STUDIO CODA ("After hours... Show me the way... Take me home...") + warm Em9 reverb tail (`v8_bridge_climax_s2`)!
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
import pedalboard
import soundfile as sf
from scipy import signal

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.daw_workspace import store as daw_store
from engine.daw_workspace.schema import Clip, Track, make_id
from engine.yue2_studio import sha256_file
from scripts.production.phase062_after_hours_step1_dabeull_disco_house import (
    _apply_raised_cosine,
    _load_stereo_48k,
    _rms,
)
from scripts.production.phase062_after_hours_step8_dreamy_vocals import (
    BAR_N,
    BAR_SEC,
    BEAT_SEC,
    BLOCK4_N,
    BPM,
    INST_MASTER_PATH,
    OUT_DIR,
    PICKUP_N,
    SR,
    _detect_all_4bar_walls,
    apply_analog_love_master,
    build_1985_dreamy_fx,
    polish_1985_male_vocal,
    sculpt_analog_lowend_bed,
)

WORK_V7 = OUT_DIR / "work" / "step08_v7_relaxed_pluck"
WORK_V8 = OUT_DIR / "work" / "step11_v8_release"
STRETCH_DIR = OUT_DIR / "work" / "step09_stretched_108"
EXS_PERC_DIR = OUT_DIR / "work" / "step09_studio_samples"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/v8_release_master")
AUD_DIR.mkdir(parents=True, exist_ok=True)


def _load_take_stems(take_dir: Path) -> dict[str, Any]:
    sdir = take_dir / "stems" / "aligned_48k"
    drm = _load_stereo_48k(sdir / "drums.wav")
    bas = _load_stereo_48k(sdir / "bass.wav")
    gtr = _load_stereo_48k(sdir / "guitar.wav")
    pno = _load_stereo_48k(sdir / "piano.wav")
    oth = _load_stereo_48k(sdir / "other.wav")
    voc = _load_stereo_48k(sdir / "vocals.wav")
    n = min(len(drm), len(bas), len(gtr), len(pno), len(oth), len(voc))
    drm, bas, gtr, pno, oth, voc = drm[:n], bas[:n], gtr[:n], pno[:n], oth[:n], voc[:n]
    walls = _detect_all_4bar_walls(drm)
    return {
        "drm": drm,
        "bas": bas,
        "mus": bas + gtr + pno + oth,
        "oth_only": gtr + pno + oth,
        "voc": voc,
        "walls": walls,
    }


def _conform_range(
    audio_48k: np.ndarray,
    walls_4bar: list[int],
    start_bar: float,
    num_bars: float,
) -> np.ndarray:
    """Sample-accurate piecewise-linear beat-grid conform supporting fractional pre-roll/tail!"""
    n_src = len(audio_48k)
    src_pts = [float(w) for w in walls_4bar]
    dst_pts = [float(i * BLOCK4_N) for i in range(len(walls_4bar))]
    step_last = src_pts[-1] - src_pts[-2]
    src_pts.append(src_pts[-1] + step_last)
    dst_pts.append(dst_pts[-1] + float(BLOCK4_N))
    # Extrapolate backward if needed
    step_first = src_pts[1] - src_pts[0]
    src_pts = [src_pts[0] - step_first] + src_pts
    dst_pts = [dst_pts[0] - float(BLOCK4_N)] + dst_pts

    d0 = int(round(start_bar * BAR_N))
    out_len = int(round(num_bars * BAR_N))
    dst_grid = np.arange(d0, d0 + out_len, dtype=np.float64)
    src_grid = np.interp(dst_grid, dst_pts, src_pts)

    valid = (src_grid >= 0.0) & (src_grid <= float(n_src - 2))
    src_c = np.clip(src_grid, 0.0, float(n_src - 2))
    i0 = np.floor(src_c).astype(np.int64)
    fr = (src_c - i0)[:, None]
    out = audio_48k[i0] * (1.0 - fr) + audio_48k[i0 + 1] * fr
    out[~valid] = 0.0
    return out


def _fit(arr: np.ndarray, n: int) -> np.ndarray:
    return arr[:n].copy() if len(arr) >= n else np.pad(arr, ((0, n - len(arr)), (0, 0)))


def _make_crisp_studio_fill(src_wav_path: Path, target_n: int, target_drm_rms: float, boost: float = 1.12) -> np.ndarray:
    """Warm, punchy, ZERO-muffle real studio Logic Pro snare/tom fill tone-matched to s2's 1985 analog LinnDrum!"""
    y, sr = sf.read(str(src_wav_path), dtype="float64", always_2d=True)
    assert sr == SR
    seg = _fit(y[-target_n:], target_n)
    # Tone-match s2's warm punchy 1985 analog drum kit (zero hollow muffling, zero harsh acoustic brightness!)
    fill_board = pedalboard.Pedalboard([
        pedalboard.HighpassFilter(55.0),
        pedalboard.LowShelfFilter(cutoff_frequency_hz=180.0, gain_db=1.8),
        pedalboard.HighShelfFilter(cutoff_frequency_hz=5000.0, gain_db=-1.5),
        pedalboard.LowpassFilter(8200.0),
        pedalboard.Compressor(threshold_db=-14.0, ratio=2.8, attack_ms=5.0, release_ms=75.0),
        pedalboard.Reverb(room_size=0.44, damping=0.58, wet_level=0.18, dry_level=0.92, width=0.86),
    ])
    seg = fill_board(seg.T.astype(np.float32), SR).T.astype(np.float64)
    # Natural subtle crescendo into Beat 1!
    seg *= np.linspace(0.95, 1.12, len(seg))[:, None]
    seg *= (target_drm_rms * boost) / max(_rms(seg), 1e-9)
    # Micro 3ms edge smoothing
    f = min(144, len(seg) // 8)
    seg[:f] *= np.linspace(0.0, 1.0, f)[:, None]
    seg[-f:] *= np.linspace(1.0, 0.0, f)[:, None]
    return seg


def main() -> None:
    t_start = time.time()
    print("=" * 80)
    print("PHASE 06.2 STEP 11 — AFTER HOURS (v8 Release-Grade Commercial Single Master)")
    print("=" * 80, flush=True)

    inst_orig, sr = sf.read(str(INST_MASTER_PATH), dtype="float64", always_2d=True)
    assert sr == SR
    total_n = len(inst_orig)
    inst_sha = sha256_file(INST_MASTER_PATH)
    print(f"[GUARD] Untouched v6 Pure Instrumental: {INST_MASTER_PATH.name} (sha={inst_sha[:12]}...)", flush=True)

    # Load ALL 6 ear-verified cohesive 1985 studio takes!
    s2     = _load_take_stems(WORK_V7 / "v7_pluck_solo_s2")       # Intro, V1, Ch1, Own seamless Post-Ch (Bars 0..31!)
    v2_evo = _load_take_stems(WORK_V8 / "v8_evolved_v2ch2_s1")    # Evolved V2 w/ backing harmonies (Bars 12..23!)
    clx_s1 = _load_take_stems(WORK_V8 / "v8_bridge_climax_s1")    # Lifted Ch2 (Bars 28..35!)
    brg_s1 = _load_take_stems(WORK_V8 / "v8_f2_bridge_s1")        # Brand-New Chord Bridge Am9->D13->G->C->Am->B7 (Bars 8..15!)
    sol_s2 = _load_take_stems(WORK_V8 / "v8_f2_velvet_solo_s2")   # Pure Instrumental Velvet Rhodes/Synth Solo (Bars 8..11!)
    sol_s1 = _load_take_stems(WORK_V8 / "v8_f2_velvet_solo_s1")   # Pure Instrumental Singing Minimoog Solo (Bars 8..11!)
    clx_s2 = _load_take_stems(WORK_V8 / "v8_bridge_climax_s2")    # Explosive Final Chorus (Bars 28..35) + Half-Time Coda (Bars 40..43!)

    # Reference RMS levels from s2's main Verse1+Chorus1 groove (Bars 12..28) so EVERY section stitches invisibly!
    s2_drm_ref = _rms(_conform_range(s2["drm"], s2["walls"], 12, 16))
    s2_mus_ref = _rms(_conform_range(s2["mus"], s2["walls"], 12, 16))
    s2_voc_ref = _rms(_conform_range(s2["voc"], s2["walls"], 12, 16))
    print(f"[REF] s2 Drums={20*math.log10(s2_drm_ref):.1f} dB | Music={20*math.log10(s2_mus_ref):.1f} dB | Voc={20*math.log10(s2_voc_ref):.1f} dB", flush=True)

    # Separate master timelines for Drums (`drm_tl`), Music (`mus_tl`), and Vocals (`voc_tl`)!
    drm_tl = np.zeros((total_n, 2), dtype=np.float64)
    mus_tl = np.zeros((total_n, 2), dtype=np.float64)
    voc_tl = np.zeros((total_n, 2), dtype=np.float64)
    extra_fx_send = np.zeros((total_n, 2), dtype=np.float64)

    # 1. CRISP, BRIGHT, ZERO-MUFFLE INTRO PICKUP FILL (0:00.0 - 0:01.11) on drm_tl!
    pu_fill = _make_crisp_studio_fill(STRETCH_DIR / "fill_snare_02.wav", PICKUP_N, s2_drm_ref, boost=1.14)
    drm_tl[:PICKUP_N] = pu_fill

    def place_section(
        take: dict[str, Any],
        src_bar: int,
        num_bars: int,
        dst_bar: int,
        has_vocal: bool = True,
        drm_gain: float = 1.0,
        mus_gain: float = 1.0,
        voc_gain: float = 1.0,
        norm_drm: bool = True,
        norm_mus: bool = True,
        norm_voc: bool = True,
        xf_ms: float = 45.0,
        voc_preroll_ms: float = 140.0,
        voc_tail_ms: float = 180.0,
        extra_fx: float = 0.0,
        strip_intro_oth: bool = False,
    ) -> dict[str, Any]:
        d_seg = _conform_range(take["drm"], take["walls"], src_bar, num_bars)
        m_seg = _conform_range(take["mus"], take["walls"], src_bar, num_bars)
        if strip_intro_oth:
            # Keep Bars 0..3 strictly pure Drums + Bass (honoring user's "드럼필인 + 베이스로 시작하고 그다음 세션시작"!)
            bas_only = _conform_range(take["bas"], take["walls"], src_bar, 4)
            f_b4 = int(0.08 * SR)
            m_seg[: 4 * BAR_N - f_b4] = bas_only[: 4 * BAR_N - f_b4]
            ramp = np.linspace(0.0, 1.0, f_b4)[:, None]
            m_seg[4 * BAR_N - f_b4 : 4 * BAR_N] = (
                bas_only[4 * BAR_N - f_b4 : 4 * BAR_N] * (1.0 - ramp)
                + m_seg[4 * BAR_N - f_b4 : 4 * BAR_N] * ramp
            )

        if norm_drm and _rms(d_seg) > 1e-4:
            d_seg = d_seg * (s2_drm_ref / _rms(d_seg))
        if norm_mus and _rms(m_seg) > 1e-4:
            m_seg = m_seg * (s2_mus_ref / _rms(m_seg))
        d_seg *= drm_gain
        m_seg *= mus_gain

        s0 = PICKUP_N + dst_bar * BAR_N
        L = min(len(d_seg), total_n - s0)
        xf = min(int(xf_ms * 1e-3 * SR), L // 6)
        if dst_bar > 0 and xf > 16:
            r = np.linspace(0.0, 1.0, xf)[:, None]
            drm_tl[s0 : s0 + xf] = drm_tl[s0 : s0 + xf] * (1.0 - r) + d_seg[:xf] * r
            drm_tl[s0 + xf : s0 + L] = d_seg[xf:L]
            mus_tl[s0 : s0 + xf] = mus_tl[s0 : s0 + xf] * (1.0 - r) + m_seg[:xf] * r
            mus_tl[s0 + xf : s0 + L] = m_seg[xf:L]
        else:
            drm_tl[s0 : s0 + L] = d_seg[:L]
            mus_tl[s0 : s0 + L] = m_seg[:L]

        if has_vocal:
            pre_bars = voc_preroll_ms / 1000.0 / BAR_SEC
            tail_bars = voc_tail_ms / 1000.0 / BAR_SEC
            v_seg = _conform_range(take["voc"], take["walls"], src_bar - pre_bars, num_bars + pre_bars + tail_bars)
            # Zero out intro vocal noise before Bar 12 on Section 1
            if dst_bar == 0:
                pre_n = int(round(pre_bars * BAR_N))
                v_seg[: pre_n + 12 * BAR_N - int(0.06 * SR)] = 0.0
            # Normalize against the active interior of v_seg
            pre_n = int(round(pre_bars * BAR_N))
            v_core = v_seg[pre_n : pre_n + int(round(num_bars * BAR_N))]
            if norm_voc and _rms(v_core) > 1e-4:
                v_seg = v_seg * (s2_voc_ref / _rms(v_core))
            v_seg = _apply_raised_cosine(v_seg, fi_ms=32.0, fo_ms=140.0) * voc_gain
            vs0 = max(0, s0 - pre_n)
            v_off = max(0, pre_n - s0)
            vL = min(len(v_seg) - v_off, total_n - vs0)
            if vL > 0:
                voc_tl[vs0 : vs0 + vL] += v_seg[v_off : v_off + vL]
                if extra_fx > 0.0:
                    extra_fx_send[vs0 : vs0 + vL] += v_seg[v_off : v_off + vL] * extra_fx

        return {
            "dstBarStart": dst_bar,
            "dstBarEnd": dst_bar + num_bars,
            "startSec": round(s0 / SR, 2),
            "endSec": round((s0 + L) / SR, 2),
        }

    # =======================================================================
    # ASSEMBLE COMPLETE 80-BAR NON-LOOPING COMMERCIAL SINGLE TIMELINE!
    # =======================================================================
    sections = [
        # 1. Bars 0..31 (0:01-1:12): UNBROKEN 32 BARS from s2 — Intro -> Verse 1 -> Chorus 1 -> s2's OWN silky Post-Chorus!
        #    (ZERO choppy pa/pb pluck clash at Chorus 1 highlight!)
        {
            "name": "01_Intro_Verse1_Chorus1_PostChorus",
            "source": "v7_pluck_solo_s2 (Bars 0-31 unbroken)",
            **place_section(s2, src_bar=0, num_bars=32, dst_bar=0, has_vocal=True,
                            drm_gain=1.00, mus_gain=1.00, voc_gain=1.12,
                            norm_drm=False, norm_mus=False, norm_voc=False,
                            xf_ms=25.0, voc_preroll_ms=0.0, voc_tail_ms=140.0, strip_intro_oth=True),
        },
        # 2. Bars 32..43 (1:12-1:39): EVOLVED VERSE 2 (12 unbroken bars w/ backing falsetto harmonies & richer funk groove!)
        {
            "name": "02_Evolved_Verse2",
            "source": "v8_evolved_v2ch2_s1 (Bars 12-23 unbroken)",
            **place_section(v2_evo, src_bar=12, num_bars=12, dst_bar=32, has_vocal=True,
                            drm_gain=1.02, mus_gain=1.04, voc_gain=1.10,
                            xf_ms=55.0, voc_preroll_ms=160.0, voc_tail_ms=160.0),
        },
        # 3. Bars 44..51 (1:39-1:57): LIFTED CHORUS 2 (Fresh chorus hook variation "After hours, and day to day"!)
        {
            "name": "03_Lifted_Chorus2",
            "source": "v8_bridge_climax_s1 (Bars 28-35)",
            **place_section(clx_s1, src_bar=28, num_bars=8, dst_bar=44, has_vocal=True,
                            drm_gain=1.04, mus_gain=1.06, voc_gain=1.06,
                            xf_ms=55.0, voc_preroll_ms=140.0, voc_tail_ms=160.0, extra_fx=0.14),
        },
        # 4. Bars 52..59 (1:57-2:14): BRAND-NEW HARMONIC BRIDGE (Am9->D13->Gmaj9->Cmaj9->Am9->F#m7->B7!)
        {
            "name": "04_NewChord_Dreamy_Bridge",
            "source": "v8_f2_bridge_s1 (Bars 8-15, Am9->D13->Gmaj9->Cmaj9->Am9->B7)",
            **place_section(brg_s1, src_bar=8, num_bars=8, dst_bar=52, has_vocal=True,
                            drm_gain=0.92, mus_gain=1.05, voc_gain=1.08,
                            xf_ms=65.0, voc_preroll_ms=180.0, voc_tail_ms=680.0, extra_fx=0.32),
        },
        # 5. Bars 60..63 (2:14-2:23): PURE INSTRUMENTAL VELVET SOLO PART A (Silky Rhodes & Analog Synth!)
        {
            "name": "05a_Velvet_Solo_PartA_RhodesSynth",
            "source": "v8_f2_velvet_solo_s2 (Bars 8-11, PANNs vocal=0.0)",
            **place_section(sol_s2, src_bar=8, num_bars=4, dst_bar=60, has_vocal=False,
                            drm_gain=1.02, mus_gain=1.10, xf_ms=55.0),
        },
        # 6. Bars 64..67 (2:23-2:32): PURE INSTRUMENTAL VELVET SOLO PART B (Catchy Singing Minimoog Lead Climax!)
        {
            "name": "05b_Velvet_Solo_PartB_MinimoogLead",
            "source": "v8_f2_velvet_solo_s1 (Bars 8-11, PANNs vocal=0.0)",
            **place_section(sol_s1, src_bar=8, num_bars=4, dst_bar=64, has_vocal=False,
                            drm_gain=1.04, mus_gain=1.12, xf_ms=55.0),
        },
        # 7. Bars 68..75 (2:32-2:50): EXPLOSIVE FINAL CHORUS CLIMAX ("AFTER HOURS!! All the time / All through the night yeah!")
        {
            "name": "06_Explosive_Final_Chorus_Climax",
            "source": "v8_bridge_climax_s2 (Bars 28-35, stacked high falsetto climax!)",
            **place_section(clx_s2, src_bar=28, num_bars=8, dst_bar=68, has_vocal=True,
                            drm_gain=1.08, mus_gain=1.10, voc_gain=1.12,
                            xf_ms=55.0, voc_preroll_ms=150.0, voc_tail_ms=180.0, extra_fx=0.22),
        },
        # 8. Bars 76..79 (2:50-3:02): BREATHTAKING HALF-TIME STACKED-HARMONY STUDIO CODA ("After hours... Show me the way... Take me home...")
        {
            "name": "07_HalfTime_Harmony_Studio_Coda",
            "source": "v8_bridge_climax_s2 (Bars 40-43 half-time breakdown coda!)",
            **place_section(clx_s2, src_bar=40, num_bars=4, dst_bar=76, has_vocal=True,
                            drm_gain=0.92, mus_gain=0.96, voc_gain=1.06,
                            norm_drm=False, norm_mus=False, norm_voc=True,
                            xf_ms=70.0, voc_preroll_ms=140.0, voc_tail_ms=300.0, extra_fx=0.52),
        },
    ]

    # =======================================================================
    # ZERO-MUFFLE REAL STUDIO DRUM FILLS (ONLY ON `drm_tl` — `mus_tl` STAYS 100% OPEN & BRIGHT!)
    # =======================================================================
    print("[FILLS] Placing crisp zero-muffle studio fills on drum bus ONLY (music bus 100% untouched!)...", flush=True)
    fill_targets = [
        (32, STRETCH_DIR / "fill_snare_02.wav", 1.18),   # Post-Chorus -> Evolved Verse 2!
        (44, STRETCH_DIR / "fill_snare_01.wav", 1.16),   # Evolved Verse 2 -> Lifted Chorus 2!
        (60, STRETCH_DIR / "fill_snare_03.wav", 1.24),   # New-Chord Bridge (B7) -> Velvet Analog Solo!
        (68, STRETCH_DIR / "fill_snare_02.wav", 1.26),   # Velvet Analog Solo -> Explosive Final Chorus Climax!!
    ]
    for tgt_bar, fill_path, boost in fill_targets:
        f_end = PICKUP_N + tgt_bar * BAR_N
        f_start = f_end - PICKUP_N  # exact 2-beat turnaround fill
        if f_start >= PICKUP_N and f_end <= total_n:
            fill_seg = _make_crisp_studio_fill(fill_path, PICKUP_N, s2_drm_ref, boost=boost)
            xf_f = int(0.018 * SR)
            # Swap ONLY drm_tl (NEVER duck mus_tl!!)
            drm_tl[f_start : f_start + xf_f] = (
                drm_tl[f_start : f_start + xf_f] * np.linspace(1.0, 0.0, xf_f)[:, None]
                + fill_seg[:xf_f] * np.linspace(0.0, 1.0, xf_f)[:, None]
            )
            drm_tl[f_start + xf_f : f_end] = fill_seg[xf_f:]

    # Subtle shimmering stereo Wind Chime lift entering the New-Chord Bridge (Bar 52) & Half-Time Coda (Bar 76)!
    chimes_paths = sorted(EXS_PERC_DIR.glob("chimes_*.wav"))
    if chimes_paths:
        ch0, _ = sf.read(str(chimes_paths[0]), dtype="float64", always_2d=True)
        ch0 = signal.sosfilt(signal.butter(2, 2200.0, btype="highpass", fs=SR, output="sos"), ch0, axis=0)
        ch0 *= (s2_mus_ref * 0.24) / max(_rms(ch0), 1e-9)
        for ch_bar, ch_gain in [(51.6, 0.72), (75.6, 0.68)]:
            idx = PICKUP_N + int(round(ch_bar * BAR_N))
            L = min(len(ch0), total_n - idx)
            if L > 2000:
                seg = ch0[:L].copy() * ch_gain
                seg[:2000] *= np.linspace(0.0, 1.0, 2000)[:, None]
                seg[-4800:] *= np.linspace(1.0, 0.0, 4800)[:, None]
                mus_tl[idx : idx + L] += seg

    # Warm final Em9 studio twilight ring-out at the very end of the Half-Time Coda (2:58-3:02)!
    ring0 = PICKUP_N + int(79.3 * BAR_N)
    if ring0 < total_n:
        tail_fade = total_n - ring0
        drm_tl[ring0:] *= np.linspace(1.0, 0.0, tail_fade)[:, None]
        mus_tl[ring0:] *= np.linspace(1.0, 0.0, tail_fade)[:, None]
        ring_seg = signal.sosfilt(signal.butter(3, 180.0, btype="highpass", fs=SR, output="sos"), inst_orig[ring0:].copy(), axis=0)
        r_in = min(int(0.35 * SR), len(ring_seg))
        r_env = np.concatenate([np.linspace(0.0, 1.0, r_in), np.linspace(1.0, 0.0, len(ring_seg) - r_in)])[:, None]
        mus_tl[ring0:] += ring_seg * r_env * (s2_mus_ref / max(_rms(inst_orig[PICKUP_N + 12 * BAR_N : PICKUP_N + 28 * BAR_N]), 1e-9)) * 0.55

    # Sum cohesive instrumental bed (Drums + Music) and apply clean 1985 analog low-end polish!
    bed_tl = drm_tl + mus_tl
    bed_polished = sculpt_analog_lowend_bed(bed_tl)
    cal_gain = (10.0 ** (-13.1 / 20.0)) / max(_rms(bed_polished[PICKUP_N + 12 * BAR_N : PICKUP_N + 28 * BAR_N]), 1e-9)
    bed_cal = bed_polished * cal_gain
    dry_cal = polish_1985_male_vocal(voc_tl) * cal_gain
    extra_fx_cal = polish_1985_male_vocal(extra_fx_send) * cal_gain

    # Separate 1985 Lexicon 224 Hall + Ducked 108 BPM Stereo Ping-Pong Tape Echo FX stem!
    print("[FX] Rendering separate 1985 Lexicon 224 Hall + Synced Tape Echo FX stem...", flush=True)
    fx_wet_stem = build_1985_dreamy_fx(dry_cal, extra_send=extra_fx_cal)
    full_vocal_stem = dry_cal + fx_wet_stem

    # Cohesive 1985 Analog Love Final Release Master
    combined_master = apply_analog_love_master(bed_cal + full_vocal_stem, target_rms_db=-11.6)

    # Export all 5 cleanly separated editable stems + release master!
    bed_out = OUT_DIR / "08e_Instrumental_VocalReady_Bed.wav"
    dry_out = OUT_DIR / "08a_Vocal_Dry_Stem.wav"
    fx_out = OUT_DIR / "08b_Vocal_FX_Reverb_Echo_Stem.wav"
    full_voc_out = OUT_DIR / "08c_Vocal_Full_Processed_Stem.wav"
    vocal_master_out = OUT_DIR / "08d_AFTER_HOURS_F2_With_Dreamy_Vocal_Master.wav"

    def _safe_write(path: Path, arr: np.ndarray) -> None:
        pk = float(np.max(np.abs(arr)))
        out = arr * (0.89125 / pk) if pk > 0.89125 else arr
        sf.write(str(path), out.astype(np.float32), SR, format="WAV", subtype="PCM_24")

    _safe_write(bed_out, bed_cal)
    _safe_write(dry_out, dry_cal)
    _safe_write(fx_out, fx_wet_stem)
    _safe_write(full_voc_out, full_vocal_stem)
    sf.write(str(vocal_master_out), combined_master.astype(np.float32), SR, format="WAV", subtype="PCM_24")

    # Audit EVERY transition drum fill for ZERO muffling / ZERO volume drop!
    fill_audit = {}
    for tgt_bar, _, _ in fill_targets:
        f_end = PICKUP_N + tgt_bar * BAR_N
        f_start = f_end - PICKUP_N
        pre_s = f_start - PICKUP_N
        pre_db = 20 * math.log10(_rms(combined_master[pre_s:f_start]))
        fill_db = 20 * math.log10(_rms(combined_master[f_start:f_end]))
        # Also verify High-Frequency brightness (2.5-10 kHz) doesn't get muffled!
        bp_hi = signal.butter(3, [2500.0, 10000.0], btype="bandpass", fs=SR, output="sos")
        pre_hi = 20 * math.log10(_rms(signal.sosfilt(bp_hi, combined_master[pre_s:f_start], axis=0)))
        fill_hi = 20 * math.log10(_rms(signal.sosfilt(bp_hi, combined_master[f_start:f_end], axis=0)))
        fill_audit[f"into_bar_{tgt_bar}"] = {
            "preDb": round(pre_db, 2),
            "fillDb": round(fill_db, 2),
            "deltaDb": round(fill_db - pre_db, 2),
            "hiFreqDeltaDb": round(fill_hi - pre_hi, 2),
        }

    # Export 6 Lightweight MP3 Audition Slices covering ALL 3:02!
    slices = [
        ("01_intro_v1_000_046.mp3",        0,  46),
        ("02_ch1_postch_044_114.mp3",     44,  30),
        ("03_evolved_v2_110_141.mp3",     70,  31),
        ("04_ch2_bridge_138_216.mp3",     98,  38),
        ("05_velvet_solo_212_235.mp3",   132,  23),
        ("06_finalch_coda_230_302.mp3",  150,  33),
    ]
    for fn, ss, dur_s in slices:
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(vocal_master_out), "-ss", str(ss), "-t", str(dur_s),
             "-ar", "22050", "-b:a", "64k", str(AUD_DIR / fn), "-loglevel", "error"],
            check=True,
        )

    # Update DAW Project `proj_phase062_after_hours` cleanly!
    project_id = "proj_phase062_after_hours"
    daw_imports = [
        (bed_out, "INSTRUMENTAL — v8 Release Band, Bridge & Velvet Solo (Editable)", "#2a9d8f", False),
        (dry_out, "VOCAL — v8 Release Male Lead, Bridge & Climax Harmonies Dry (Editable)", "#4ea8de", False),
        (fx_out, "VOCAL — 1985 Lexicon Hall & Synced Tape Echo FX (Editable)", "#c77dff", False),
        (vocal_master_out, "FINAL MASTER — v8 Commercial Release Master (Reference)", "#ffb703", True),
    ]
    new_tracks: list[Track] = []
    dur_beats = round((total_n / SR) * BPM / 60.0, 3)
    for wav_p, t_label, color, muted in daw_imports:
        asset, _ = daw_store.import_asset_bytes(
            project_id,
            wav_p.name,
            wav_p.read_bytes(),
            kind_hint="audio",
            source="phase062_step11_v8_release",
            provenance=f"AFTER HOURS v8 Release Master — {t_label}",
        )
        new_tracks.append(
            Track(
                id=make_id("trk"),
                name=t_label,
                type="audio",
                color=color,
                mute=muted,
                clips=[
                    Clip(
                        id=make_id("clp"),
                        name=wav_p.name,
                        type="audio",
                        assetId=asset.id,
                        timelineStartBeats=0.0,
                        durationBeats=dur_beats,
                        sourceDurationSec=round(total_n / SR, 3),
                    )
                ],
            )
        )
    proj = daw_store.load_project(project_id)
    proj.tracks = [
        t for t in proj.tracks
        if not (
            t.name.startswith("VOCAL —")
            or t.name.startswith("INSTRUMENTAL —")
            or t.name.startswith("FINAL MASTER —")
        )
    ]
    for t in proj.tracks:
        t.mute = True
    proj.tracks.extend(new_tracks)
    proj = daw_store.save_project(proj, expected_revision=proj.revision)

    assert sha256_file(INST_MASTER_PATH) == inst_sha
    report = {
        "phase": "Phase 06.2 STEP 11 — AFTER HOURS (v8 Release-Grade Commercial Single)",
        "durationSec": round(total_n / SR, 3),
        "rmsDbfs": round(20 * math.log10(_rms(combined_master[PICKUP_N + 12 * BAR_N : PICKUP_N + 74 * BAR_N])), 2),
        "peakDbfs": round(20 * math.log10(float(np.max(np.abs(combined_master))) + 1e-12), 2),
        "drumFillZeroMuffleAudit": fill_audit,
        "sections": sections,
        "dawTracks": len(proj.tracks),
        "v6UntouchedSha256": inst_sha,
        "elapsedSec": round(time.time() - t_start, 1),
    }
    (OUT_DIR / "step11_v8_release_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False))
    print(json.dumps(report, indent=2, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()

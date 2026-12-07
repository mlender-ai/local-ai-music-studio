"""Phase 06.2 — AFTER HOURS · STEP 01 Round 6 (Pure Deep Disco House × Dabeull French Boogie · 98 BPM).

Strict alignment to user direction:
  "아니 다시해 시티팝뭐야 아니 내가 디스코 하우스 debull 느낌으로 계속가자고했잖아"
  + "인트로를 드럼필인 + 베이스로 좀 시작하고 그다음 세션시작 그리고 위위위위 말고 위위위아래로"

Zero City-Pop, Zero K-R&B, Zero Lo-Fi Ballad, Zero Boom-Bap, Zero Vocals.
100% Nocturnal Parisian Deep Disco House × Dabeull 80s Analog French Boogie-Funk @ 98 BPM:
  - Groove: Driving, sticky, hypnotic FOUR-ON-THE-FLOOR disco-house kick (beats 1-2-3-4) + vintage
    LinnDrum / Oberheim DMX snare & handclaps on 2 & 4 with warm EMT-140 gated plate reverb + crisp
    16th-note disco hi-hats & off-beat open hats + thick squelchy rubbery gliding Minimoog analog synth bass.
  - Session Palette (exact M1/M2/H2/B1-B3 Dabeull DNA):
    Glistening Fender Rhodes Mk1, billowing Oberheim OB-Xa & Prophet-5 velvet analog synth pads,
    Yamaha DX7 shimmer, silky swooning analog synth lead, sparse muted disco-funk electric guitar chops,
    expansive 3D Parisian analog studio plate/hall reverb space.
  - Authentic Minor-Key Disco House / French Boogie Up-Up-Up-Down (`위-위-위-아래`) Money Chords:
      * D1 (Fm, M1 Dreamy Dabeull Disco-Boogie): Dbmaj7 ↑ Eb7 ↑ Fm7 ↓ Eb7 (bVImaj9 ↑ bVII13 ↑ im9 ↓ bVII13)
      * D2 (Cm, M2 Wide Parisian Disco-House):   Abmaj7 ↑ Bb7 ↑ Cm7 ↓ Bb7 (bVImaj9 ↑ bVII13 ↑ im9 ↓ bVII13)
      * D3 (Gm, B3 Sticky Dorian Disco-Boogie):  Ebmaj7 ↑ F7  ↑ Gm7 ↓ Dm7 (bVImaj9 ↑ bVII13 ↑ im9 ↓ vm9)
  - Intro Arrangement (built cleanly from native 48kHz audio + htdemucs_6s stems):
      * 0.00 - 1.224s (2 beats @ 98 BPM): Vintage 80s LinnDrum tom-and-snare Disco Drum Fill-in Pickup
      * 1.224 - 11.020s (4 bars @ 98 BPM): Solo Four-on-the-Floor Drums + Squelchy Minimoog Bass Intro
        (1 full 4-bar Up-Up-Up-Down bass cycle + crisp 2-beat turnaround drum fill)
      * 11.020 - ~40.4s (12 bars @ 98 BPM): Seamless continuous-reverb drop into the full dreamy
        Dabeull × Deep Disco House session!
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import time
from pathlib import Path
from typing import Any

import librosa
import numpy as np
import soundfile as sf
from scipy import signal

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.daw_workspace import store as daw_store
from engine.daw_workspace.schema import Clip, Track, make_id
from engine.generation.adapters.yue2_adapter import (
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
from engine.yue2_studio.editing_engine import probe_studio_runtime
from scripts.production.phase062_after_hours_step1_b_hybrid import (
    run_yue_synth,
    synthesize_vintage_plate_ir,
    verify_abc_score,
)

OUT_DIR = REPO_ROOT / "outputs" / "exports" / "Phase062_After_Hours"
STUDIO_DIR = OUT_DIR / "studio_project"
WORK_DIR = OUT_DIR / "work" / "step01_dabeull_disco_house"

TARGET_BPM = 98
TARGET_SR = 48000
BAR_SEC = 4.0 * 60.0 / TARGET_BPM  # 2.44898s
DURATION_SEC = round(16 * BAR_SEC, 2)  # 39.18s (exact 16 bars @ 98 BPM)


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
# D1 (K:Fm) — Deep Disco House × Dabeull Up-Up-Up-Down: Dbmaj7 ↑ Eb7 ↑ Fm7 ↓ Eb7
# Exact M1-style spacious ABC melody so YuE2 stays 100% locked instrumental + four-on-the-floor!
# ---------------------------------------------------------------------------
ABC_D1_FM = _hdr("Fm") + """% intro
V: Vocal
"Dbmaj7"z16|"Eb7"z16|"Fm7"z16|"Eb7"z16|
V: Ins
z4c6d2 z4|z4d6e2 z4|z4e6f2 z4|z4g6e2 z4|
% instrumental
V: Vocal
"Dbmaj7"z16|"Eb7"z16|"Fm7"z16|"Eb7"z16|
V: Ins
c4z2d2 f4z4|d4z2e2 g4z4|e4z2f2 a4z4|g4z2f2 e4z4|
% interlude
V: Vocal
"Dbmaj7"z16|"Eb7"z16|"Fm7"z16|"Eb7"z16|
V: Ins
z2c4d2 f4z4|z2d4e2 g4z4|z2e4f2 a4z4|z2g4f2 e4d2c2|
% instrumental
V: Vocal
"Dbmaj7"z16|"Eb7"z16|"Fm7"z16|"Eb7"z16|
V: Ins
c4f4 z4d4|d4g4 z4e4|e4a4 z4f4|g4e4 z4d4|
"""

# ---------------------------------------------------------------------------
# D2 (K:Cm) — Deep Disco House × Dabeull Up-Up-Up-Down: Abmaj7 ↑ Bb7 ↑ Cm7 ↓ Bb7
# ---------------------------------------------------------------------------
ABC_D2_CM = _hdr("Cm") + """% intro
V: Vocal
"Abmaj7"z16|"Bb7"z16|"Cm7"z16|"Bb7"z16|
V: Ins
z4G6A2 z4|z4A6B2 z4|z4B6c2 z4|z4d6B2 z4|
% instrumental
V: Vocal
"Abmaj7"z16|"Bb7"z16|"Cm7"z16|"Bb7"z16|
V: Ins
G4z2A2 c4z4|A4z2B2 d4z4|B4z2c2 e4z4|d4z2c2 B4z4|
% interlude
V: Vocal
"Abmaj7"z16|"Bb7"z16|"Cm7"z16|"Bb7"z16|
V: Ins
z2G4A2 c4z4|z2A4B2 d4z4|z2B4c2 e4z4|z2d4c2 B4A2G2|
% instrumental
V: Vocal
"Abmaj7"z16|"Bb7"z16|"Cm7"z16|"Bb7"z16|
V: Ins
G4c4 z4A4|A4d4 z4B4|B4e4 z4c4|d4B4 z4A4|
"""

# ---------------------------------------------------------------------------
# D3 (K:Gm) — Deep Disco House × Dabeull Minor Anthem Up-Up-Up-Down: Ebmaj7 ↑ F7 ↑ Gm7 ↓ Dm7
# ---------------------------------------------------------------------------
ABC_D3_GM = _hdr("Gm") + """% intro
V: Vocal
"Ebmaj7"z16|"F7"z16|"Gm7"z16|"Dm7"z16|
V: Ins
z4d6e2 z4|z4e6f2 z4|z4f6g2 z4|z4f6d2 z4|
% instrumental
V: Vocal
"Ebmaj7"z16|"F7"z16|"Gm7"z16|"Dm7"z16|
V: Ins
d4z2e2 g4z4|e4z2f2 a4z4|f4z2g2 b4z4|a4z2f2 d4z4|
% interlude
V: Vocal
"Ebmaj7"z16|"F7"z16|"Gm7"z16|"Dm7"z16|
V: Ins
z2d4e2 g4z4|z2e4f2 a4z4|z2f4g2 b4z4|z2a4f2 d4c2B2|
% instrumental
V: Vocal
"Ebmaj7"z16|"F7"z16|"Gm7"z16|"Dm7"z16|
V: Ins
d4g4 z4e4|e4a4 z4f4|f4b4 z4g4|a4f4 z4d4|
"""

CANDIDATES: list[dict[str, Any]] = [
    {
        "key": "D1",
        "filename": "01n_Core_Groove_D1_Dabeull_DiscoHouse_Fm_98bpm.wav",
        "title": "AFTER HOURS — D1 (Dabeull × Deep Disco House Fm · Drum+Bass Intro · Up-Up-Up-Down · 98 BPM)",
        "progression_label": "Dbmaj7 ↑ Eb7 ↑ Fm7 ↓ Eb7 (bVImaj9 ↑ bVII13 ↑ im9 ↓ bVII13, K:Fm)",
        "style_label": "Dabeull × Deep Disco House (98 BPM 4-on-the-floor 킥 + 무그 신스베이스 + 몽환 Oberheim/Rhodes/아날로그 리드)",
        "expected_roots": ["Db", "Eb", "F", "Eb"],
        "seeds": [631019, 631031],
        "abc": ABC_D1_FM,
        "style": (
            "Sticky, dreamy, nocturnal 98 BPM Deep Disco House and 1980s Parisian French Boogie-Funk (Dabeull style) "
            "analog studio recording in F minor, 4/4, mixed on a warm vintage Parisian console with expansive 3D stereo "
            "depth and lush EMT 140 plate and Lexicon 224 reverb. "
            "Drums & Groove: steady, punchy, danceable FOUR-ON-THE-FLOOR disco-house kick drum on every beat (1-2-3-4) "
            "paired with warm vintage LinnDrum and Oberheim DMX snare and layered handclaps on beats 2 and 4 blooming "
            "in gated 1980s plate reverb, crisp sparkling 16th-note disco hi-hats, off-beat open hats, subtle disco "
            "tom fills between sections, and a thick, squelchy, rubbery gliding Minimoog analog synth bassline with "
            "resonant filter bounce and funky octave jumps locked tight to the four-on-the-floor kick. "
            "Harmony: hypnotic nocturnal French Disco-House minor progression climbing up-up-up then gliding smoothly down "
            "(Dbmaj9 rising to Eb13 rising to Fm9 then stepping smoothly down to Eb13). "
            "Synths & Keys: lush glistening Fender Rhodes Mk1 with warm stereo tremolo, billowing dreamy Oberheim OB-Xa "
            "and Prophet-5 velvet analog poly-synth pads, subtle Yamaha DX7 sparkle, silky swooning vintage analog synth "
            "whistle-lead floating effortlessly in wide plate reverb, and sparse muted disco-funk clean electric guitar chops. "
            "Pure danceable midnight Parisian Deep Disco House and analog boogie-funk — NEVER ballad, NEVER lo-fi, NEVER hip-hop. "
            "Strictly 100% instrumental only, analog synthesizers, electric piano, synth bass, guitar and drums only, "
            "no voice, no vocals, no singing, no humming, no choirs, no vocal samples."
        ),
    },
    {
        "key": "D2",
        "filename": "01o_Core_Groove_D2_Dabeull_DiscoHouse_Cm_98bpm.wav",
        "title": "AFTER HOURS — D2 (Dabeull × Deep Disco House Cm · Drum+Bass Intro · Up-Up-Up-Down · 98 BPM)",
        "progression_label": "Abmaj7 ↑ Bb7 ↑ Cm7 ↓ Bb7 (bVImaj9 ↑ bVII13 ↑ im9 ↓ bVII13, K:Cm)",
        "style_label": "Dabeull × Deep Disco House (98 BPM 와이드 4-on-the-floor 디스코 부기 + 무그 베이스 + 브라스 패드/클린 기타)",
        "expected_roots": ["Ab", "Bb", "C", "Bb"],
        "seeds": [631043, 631067],
        "abc": ABC_D2_CM,
        "style": (
            "Sticky, dreamy, nocturnal 98 BPM Deep Disco House and 1980s Parisian French Boogie-Funk (Dabeull style) "
            "analog studio recording in C minor, 4/4, mixed on a warm vintage Parisian analog console with ultra-wide "
            "three-dimensional stereo space and lush EMT 140 plate and Lexicon 224 studio reverb. "
            "Drums & Groove: heavy, hypnotic, danceable FOUR-ON-THE-FLOOR deep disco-house kick drum on every beat (1-2-3-4), "
            "warm punchy LinnDrum and Oberheim DMX snare and handclaps on 2 and 4 with gated 80s plate reverb tail, "
            "crisp driving 16th-note disco hi-hats and open hats, vintage LinnDrum tom fills, anchored by a super-fat, "
            "rubbery, squelchy gliding Minimoog analog synth bassline with portamento slides and syncopated boogie bounce. "
            "Harmony: lush nocturnal Parisian French Disco-House minor loop climbing up-up-up then stepping smoothly down "
            "(Abmaj9 rising to Bb13 rising to Cm9 then gliding down to warm Bb13). "
            "Synths & Keys: glistening stereo Fender Rhodes Mk1, wide billowing Oberheim OB-Xa analog brass-pad swells "
            "and Solina vintage string shimmer, crisp muted disco-funk clean electric guitar rhythmic stabs echoing wide "
            "left and right in plate reverb, and warm retro analog synth-brass melodic accents. "
            "Pure danceable midnight Parisian Deep Disco House and analog boogie-funk — NEVER ballad, NEVER lo-fi, NEVER hip-hop. "
            "Strictly 100% instrumental only, analog synthesizers, electric piano, synth bass, guitar and drums only, "
            "no voice, no vocals, no singing, no humming, no choirs, no vocal samples."
        ),
    },
    {
        "key": "D3",
        "filename": "01p_Core_Groove_D3_Dabeull_DiscoHouse_Gm_98bpm.wav",
        "title": "AFTER HOURS — D3 (Dabeull × Deep Disco House Gm · Drum+Bass Intro · Up-Up-Up-Down · 98 BPM)",
        "progression_label": "Ebmaj7 ↑ F7 ↑ Gm7 ↓ Dm7 (bVImaj9 ↑ bVII13 ↑ im9 ↓ vm9, K:Gm)",
        "style_label": "Dabeull × Deep Disco House (98 BPM 마이너 딥 디스코 앤섬 + 끈적한 무그 베이스 + Prophet-5/DX7/클린 기타)",
        "expected_roots": ["Eb", "F", "G", "D"],
        "seeds": [631079, 631093],
        "abc": ABC_D3_GM,
        "style": (
            "Sticky, sensual, dreamy, nocturnal 98 BPM Deep Disco House and 1980s Parisian French Boogie-Funk (Dabeull style) "
            "analog studio recording in G minor, 4/4, mixed on a warm vintage analog console with wide three-dimensional "
            "stereo depth and lush EMT 140 plate and Lexicon 224 studio reverb. "
            "Drums & Groove: driving, hypnotic FOUR-ON-THE-FLOOR deep disco-house kick drum on beats 1-2-3-4 locked with "
            "warm punchy LinnDrum and Oberheim DMX snare and crisp handclaps on 2 and 4 blooming in 1980s plate reverb, "
            "silky 16th-note disco hi-hats, off-beat open hi-hat lifts, vintage tom fills, and a thick, squelchy, gliding "
            "Minimoog analog synth bassline with funky octave bounce and resonant filter envelope pluck. "
            "Harmony: iconic nocturnal Deep Disco House minor anthem progression climbing up-up-up then resolving smoothly down "
            "(Ebmaj9 rising to F13 rising to Gm9 then stepping down to velvety moody Dm9). "
            "Synths & Keys: dreamy Fender Rhodes Mk1 and glassy Yamaha DX7 electric piano chords, wide billowing Prophet-5 "
            "and Oberheim OB-Xa analog pads, silky swooning analog synth lead trading unhurried phrases with crisp muted "
            "disco-funk clean electric guitar rhythm chops in wide stereo plate reverb. "
            "Pure danceable midnight Parisian Deep Disco House and analog boogie-funk — NEVER ballad, NEVER lo-fi, NEVER hip-hop. "
            "Strictly 100% instrumental only, analog synthesizers, electric piano, synth bass, guitar and drums only, "
            "no voice, no vocals, no singing, no humming, no choirs, no vocal samples."
        ),
    },
]


def _load_stereo_48k(path: Path) -> np.ndarray:
    arr, sr = sf.read(str(path), dtype="float64", always_2d=True)
    if arr.shape[1] == 1:
        arr = np.repeat(arr, 2, axis=1)
    if sr != TARGET_SR:
        g = int(np.gcd(sr, TARGET_SR))
        arr = signal.resample_poly(arr, TARGET_SR // g, sr // g, axis=0)
    return arr


def _rms(arr: np.ndarray) -> float:
    return float(np.sqrt(np.mean(arr ** 2)) + 1e-12)


def _apply_raised_cosine(arr: np.ndarray, fi_ms: float = 5.0, fo_ms: float = 6.0) -> np.ndarray:
    out = arr.copy()
    n = len(out)
    fi = min(n // 2, int(round(fi_ms * TARGET_SR / 1000.0)))
    fo = min(n // 2, int(round(fo_ms * TARGET_SR / 1000.0)))
    if fi > 1:
        out[:fi] *= (0.5 * (1.0 - np.cos(np.pi * np.arange(fi) / fi)))[:, None]
    if fo > 1:
        out[-fo:] *= (0.5 * (1.0 + np.cos(np.pi * np.arange(fo) / fo)))[:, None]
    return out


def _synthesize_80s_linndrum_tom_fill(sr: int, bpm: int) -> np.ndarray:
    """Clean fallback 2-beat vintage 80s LinnDrum tom-and-snare pickup fill (only used if native fill is silent)."""
    beat_n = int(round((60.0 / bpm) * sr))
    total_n = 2 * beat_n
    out = np.zeros((total_n, 2), dtype=np.float64)
    rng = np.random.default_rng(1983)
    # 6 classic 16th/8th descending LinnDrum tom + snare hits across 2 beats (tu-ka-dum-dum-bap-BAP)
    hits = [
        (0.00, 175.0, 118.0, 0.55, -0.35, False),
        (0.25, 165.0, 110.0, 0.50, -0.20, False),
        (0.50, 145.0, 95.0,  0.70,  0.00, False),
        (0.75, 130.0, 84.0,  0.65,  0.20, False),
        (1.00, 112.0, 70.0,  0.80,  0.35, False),
        (1.50, 190.0, 135.0, 0.92,  0.00, True),  # punchy snare+clap accent on beat 4-and
    ]
    for b_off, f_hi, f_lo, amp, pan, is_snare in hits:
        s0 = int(round(b_off * beat_n))
        dur_n = min(total_n - s0, int(0.24 * sr))
        if dur_n <= 0:
            continue
        t = np.arange(dur_n, dtype=np.float64) / sr
        f_inst = f_lo + (f_hi - f_lo) * np.exp(-t / 0.032)
        phase = 2.0 * np.pi * np.cumsum(f_inst) / sr
        body = np.sin(phase) * np.exp(-t / (0.075 if not is_snare else 0.055))
        click = rng.standard_normal(dur_n) * np.exp(-t / (0.008 if not is_snare else 0.065))
        sos_bp = signal.butter(2, [350.0, 4800.0], btype="bandpass", fs=sr, output="sos")
        snap = signal.sosfilt(sos_bp, click) * (0.28 if not is_snare else 0.95)
        sig = (body * 0.85 + snap) * amp
        gl = np.sqrt(0.5 * (1.0 - pan))
        gr = np.sqrt(0.5 * (1.0 + pan))
        out[s0 : s0 + dur_n, 0] += sig * gl
        out[s0 : s0 + dur_n, 1] += sig * gr
    return out


def _find_exact_bar_downbeat(drums_48k: np.ndarray, nominal_sec: float) -> int:
    sr = TARGET_SR
    w0 = max(0, int((nominal_sec - 0.08) * sr))
    w1 = min(len(drums_48k), int((nominal_sec + 0.09) * sr))
    if w1 <= w0 + 16:
        return int(nominal_sec * sr)
    seg = np.abs(drums_48k[w0:w1]).mean(axis=1)
    peak_idx = int(np.argmax(seg))
    return max(0, w0 + peak_idx - int(0.008 * sr))


def analyze_bass_contour(bass_wav: Path, target_roots: list[str]) -> dict[str, Any]:
    names = ["C", "Db", "D", "Eb", "E", "F", "Gb", "G", "Ab", "A", "Bb", "B"]
    y, sr = sf.read(str(bass_wav), dtype="float32", always_2d=True)
    mono = y.mean(axis=1)
    bass_cqt = np.abs(
        librosa.cqt(
            y=mono,
            sr=sr,
            hop_length=1024,
            fmin=librosa.note_to_hz("C1"),
            n_bins=24,
            bins_per_octave=12,
        )
    )
    times = librosa.frames_to_time(np.arange(bass_cqt.shape[1]), sr=sr, hop_length=1024)
    bars: list[dict[str, Any]] = []
    for b in range(12):
        t0, t1 = b * BAR_SEC, (b + 1) * BAR_SEC
        mask = (times >= t0 + 0.12) & (times < t1 - 0.12)
        if not mask.any():
            continue
        idx = int(np.argmax(bass_cqt[:, mask].mean(axis=1)))
        bars.append(
            {
                "bar": b + 1,
                "expectedRoot": target_roots[b % 4],
                "detectedBassNote": f"{names[idx % 12]}{1 + idx // 12}",
                "pitchIdx": idx,
            }
        )
    b58 = [x["pitchIdx"] for x in bars[4:8]]
    up_up_up_down = len(b58) == 4 and (b58[0] < b58[1] < b58[2]) and (b58[2] > b58[3])
    return {"bars1_12": bars, "bars5_8Indices": b58, "upUpUpDownVerified": up_up_up_down}


def arrange_drumbass_intro_to_session(
    *,
    key: str,
    raw_native_path: Path,
    stems_dir: Path,
    out_wav: Path,
    drum_wet_db: float = -12.8,
    melodic_wet_db: float = -14.2,
) -> dict[str, Any]:
    """Arrange: [2-beat Drum Fill Pickup] -> [4-bar Drums+Minimoog Bass Intro + Turnaround Fill] -> [12-bar Full Session]."""
    sr = TARGET_SR
    beat_n = int(round((60.0 / TARGET_BPM) * sr))
    fill_n = 2 * beat_n
    bar_n = 4 * beat_n
    intro_n = 4 * bar_n

    full_mix = _load_stereo_48k(raw_native_path)
    drums = _load_stereo_48k(stems_dir / "drums.wav")
    bass = _load_stereo_48k(stems_dir / "bass.wav")
    other = _load_stereo_48k(stems_dir / "other.wav")
    piano = _load_stereo_48k(stems_dir / "piano.wav")
    guitar = _load_stereo_48k(stems_dir / "guitar.wav")

    n_orig = len(full_mix)
    def _fit(x: np.ndarray) -> np.ndarray:
        return x[:n_orig] if len(x) >= n_orig else np.pad(x, ((0, n_orig - len(x)), (0, 0)))

    drums, bass, other, piano, guitar = map(_fit, (drums, bass, other, piano, guitar))

    # Detect whether the full groove starts at Bar 1 (0s) or Bar 5 (~9.8s)
    d_b14 = _rms(drums[:intro_n])
    b_b14 = _rms(bass[:intro_n])
    d_b58 = _rms(drums[intro_n : min(n_orig, 2 * intro_n)])
    b_b58 = _rms(bass[intro_n : min(n_orig, 2 * intro_n)])

    if (d_b14 > 0.55 * d_b58) and (b_b14 > 0.55 * b_b58):
        # Groove already active from Bar 1! Use Bars 1-4 drums+bass as intro, Bars 5-16 (or Bars 1-12 if bar 5 lifts) as session
        groove_anchor = _find_exact_bar_downbeat(drums, nominal_sec=4.0 * BAR_SEC)
        intro_src_start = _find_exact_bar_downbeat(drums, nominal_sec=0.02)
        intro_src_end = min(n_orig, intro_src_start + intro_n)
    else:
        groove_anchor = _find_exact_bar_downbeat(drums, nominal_sec=4.0 * BAR_SEC)
        intro_src_start = groove_anchor
        intro_src_end = min(n_orig, groove_anchor + intro_n)

    # Extract native 2-beat drum fill right before Bar 5 or Bar 9 (pick whichever has strongest real fill energy!)
    cand_fills: list[tuple[float, np.ndarray, str]] = []
    for label, nom_sec in (("native_bar4_fill", 4.0 * BAR_SEC), ("native_bar8_fill", 8.0 * BAR_SEC)):
        end_idx = _find_exact_bar_downbeat(drums, nominal_sec=nom_sec)
        st_idx = max(0, end_idx - fill_n)
        seg = drums[st_idx:end_idx].copy()
        if len(seg) == fill_n:
            e_db = 20.0 * np.log10(_rms(seg))
            if e_db > -24.0:
                cand_fills.append((e_db, seg, label))

    target_d_rms = _rms(drums[groove_anchor : min(n_orig, groove_anchor + intro_n)])
    if cand_fills:
        # Prefer Bar-4 fill if strong (it's a true transition fill before session drop!), else Bar-8 fill
        chosen = cand_fills[0]
        fill_seg, fill_source = chosen[1].copy(), chosen[2]
        gain = min(2.0, (target_d_rms / _rms(fill_seg)) * (10.0 ** (0.6 / 20.0)))
        fill_seg = _apply_raised_cosine(fill_seg * gain, fi_ms=4.0, fo_ms=6.0)
    else:
        fill_seg = _synthesize_80s_linndrum_tom_fill(sr, TARGET_BPM)
        fill_source = "vintage_linndrum_tom_fill_98bpm"
        gain = (target_d_rms / _rms(fill_seg)) * (10.0 ** (0.8 / 20.0))
        fill_seg = _apply_raised_cosine(fill_seg * gain, fi_ms=3.0, fo_ms=6.0)

    intro_drums = drums[intro_src_start:intro_src_end].copy()
    intro_bass = bass[intro_src_start:intro_src_end].copy()
    if len(intro_drums) < intro_n:
        intro_drums = np.pad(intro_drums, ((0, intro_n - len(intro_drums)), (0, 0)))
        intro_bass = np.pad(intro_bass, ((0, intro_n - len(intro_bass)), (0, 0)))

    # Add crisp turnaround drum fill across the last 2 beats of Bar 4 leading straight into Bar 5 session drop!
    xf_n = int(0.015 * sr)
    turn_start = intro_n - fill_n
    fade_out_d = np.linspace(1.0, 0.18, xf_n)[:, None]
    intro_drums[turn_start : turn_start + xf_n] *= fade_out_d
    intro_drums[turn_start + xf_n :] *= 0.18
    intro_drums[turn_start:] += fill_seg * (10.0 ** (0.5 / 20.0))

    # Subtle warm bass presence (+1.0 dB) in solo intro tapering cleanly into full mix at Bar 5
    bass_env = np.ones((intro_n, 1), dtype=np.float64) * (10.0 ** (1.0 / 20.0))
    bass_env[-beat_n:, 0] = np.linspace(10.0 ** (1.0 / 20.0), 1.0, beat_n)
    intro_bass_shaped = _apply_raised_cosine(intro_bass * bass_env, fi_ms=5.0, fo_ms=8.0)
    intro_drums_shaped = _apply_raised_cosine(intro_drums, fi_ms=4.0, fo_ms=6.0)

    session_len = n_orig - groove_anchor
    total_n = fill_n + intro_n + session_len
    dry_mix = np.zeros((total_n, 2), dtype=np.float64)
    drum_bus = np.zeros((total_n, 2), dtype=np.float64)
    melodic_bus = np.zeros((total_n, 2), dtype=np.float64)

    # 1) 0 .. fill_n: Drum Fill-in Pickup
    dry_mix[:fill_n] = fill_seg
    drum_bus[:fill_n] = fill_seg

    # 2) fill_n .. fill_n+intro_n: 4-Bar Four-on-the-Floor Drums + Minimoog Bass Intro
    s1, s2 = fill_n, fill_n + intro_n
    dry_mix[s1:s2] = intro_drums_shaped + intro_bass_shaped
    drum_bus[s1:s2] = intro_drums_shaped

    # 3) fill_n+intro_n .. end: Full untouched Dabeull × Deep Disco House Session (Bars 5-16)
    sess_mix = full_mix[groove_anchor:].copy()
    sess_drums = drums[groove_anchor:].copy()
    sess_mel = (other[groove_anchor:] + piano[groove_anchor:] + guitar[groove_anchor:]).copy()
    fi_s = int(0.006 * sr)
    ramp_in = (0.5 * (1.0 - np.cos(np.pi * np.arange(fi_s) / fi_s)))[:, None]
    sess_mix[:fi_s] *= ramp_in
    sess_mel[:fi_s] *= ramp_in
    fo_e = int(0.045 * sr)
    ramp_out = (0.5 * (1.0 + np.cos(np.pi * np.arange(fo_e) / fo_e)))[:, None]
    sess_mix[-fo_e:] *= ramp_out

    dry_mix[s2:] = sess_mix
    drum_bus[s2:] = sess_drums
    melodic_bus[s2:] = sess_mel

    # 4) Continuous EMT-140 drum plate (>240 Hz) + Lexicon hall melodic reverb (>260 Hz)
    sos_d_hp = signal.butter(3, 240.0, btype="highpass", fs=sr, output="sos")
    drum_hp = signal.sosfilt(sos_d_hp, drum_bus, axis=0)
    ir_plate = synthesize_vintage_plate_ir(sr, rt60_sec=1.35, predelay_ms=16.0, seed=140)
    drum_wet = np.column_stack(
        [
            signal.fftconvolve(drum_hp[:, 0], ir_plate[:, 0], mode="full")[:total_n],
            signal.fftconvolve(drum_hp[:, 1], ir_plate[:, 1], mode="full")[:total_n],
        ]
    ) * (10.0 ** (drum_wet_db / 20.0))

    sos_m_hp = signal.butter(3, 260.0, btype="highpass", fs=sr, output="sos")
    mel_hp = signal.sosfilt(sos_m_hp, melodic_bus, axis=0)
    ir_hall = synthesize_vintage_plate_ir(sr, rt60_sec=2.05, predelay_ms=26.0, seed=224)
    mel_wet = np.column_stack(
        [
            signal.fftconvolve(mel_hp[:, 0], ir_hall[:, 0], mode="full")[:total_n],
            signal.fftconvolve(mel_hp[:, 1], ir_hall[:, 1], mode="full")[:total_n],
        ]
    ) * (10.0 ** (melodic_wet_db / 20.0))

    out = dry_mix + drum_wet + mel_wet
    pk = float(np.max(np.abs(out)))
    if pk > 0.89125:
        out = out * (0.89125 / pk)

    out_wav.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(out_wav), out.astype(np.float32), sr, format="WAV", subtype="PCM_24")

    mid = 0.5 * (out[s2:, 0] + out[s2:, 1])
    side = 0.5 * (out[s2:, 0] - out[s2:, 1])
    return {
        "key": key,
        "outWav": str(out_wav),
        "durationSec": round(total_n / sr, 3),
        "grooveAnchorSec": round(groove_anchor / sr, 4),
        "fillSource": fill_source,
        "introDrumsBassRmsDbfs": round(20.0 * np.log10(_rms(out[s1:s2])), 2),
        "sessionRmsDbfs": round(20.0 * np.log10(_rms(out[s2 : min(total_n, s2 + intro_n)])), 2),
        "sessionSideMidRatio": round(_rms(side) / _rms(mid), 4),
        "peakDbfs": round(20.0 * np.log10(float(np.max(np.abs(out))) + 1e-12), 2),
        "sha256": sha256_file(out_wav),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Phase 06.2 Round 6 — Pure Dabeull × Deep Disco House (98 BPM)")
    parser.add_argument("--only", nargs="*", choices=["D1", "D2", "D3"])
    parser.add_argument("--verify-abc-only", action="store_true")
    parser.add_argument("--max-attempts", type=int, default=2)
    args = parser.parse_args()

    selected = [c for c in CANDIDATES if not args.only or c["key"] in args.only]
    for cand in selected:
        meta = verify_abc_score(cand["abc"], expected_ticks_per_bar=16, expected_bars=16)
        print(f"[ABC OK] {cand['key']}: {meta['bars']} bars @ {TARGET_BPM} BPM ({DURATION_SEC}s), chords={meta['chords'][:4]}", flush=True)
    if args.verify_abc_only:
        return

    runtime = probe_studio_runtime()
    if not runtime["ready"]:
        raise RuntimeError("YuE2 runtime not ready")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    store = YuE2StudioStore(STUDIO_DIR)
    engine = YuE2EditingEngine(store)

    results: list[dict[str, Any]] = []
    for cand in selected:
        key = cand["key"]
        print(f"\n================ ROUND 6 DABEULL DEEP DISCO HOUSE · {key} ({cand['filename']}) ================", flush=True)
        abc_meta = verify_abc_score(cand["abc"], expected_ticks_per_bar=16, expected_bars=16)

        best_bundle: dict[str, Any] | None = None
        best_score = -1e9
        for attempt_idx, seed in enumerate(cand["seeds"][: args.max_attempts], start=1):
            print(f"  [Attempt {attempt_idx}/{args.max_attempts}] seed={seed}...", flush=True)
            cand_work = WORK_DIR / f"cand_{key}_try{attempt_idx}"
            synth_meta = run_yue_synth(
                style=cand["style"],
                abc=cand["abc"],
                seed=seed,
                out_dir=cand_work,
                stem_name=f"dabeull_disco_{key}_t{attempt_idx}",
                duration_sec=DURATION_SEC,
            )
            raw_native_export = cand_work / f"{key}_native_clean.wav"
            raw_arr, sr = sf.read(synth_meta["rawWavPath"], dtype="float64", always_2d=True)
            pk = float(np.max(np.abs(raw_arr)))
            if pk > 0.944:
                sf.write(str(raw_native_export), (raw_arr * (0.89125 / pk)).astype(np.float32), sr, format="WAV", subtype="FLOAT")
            else:
                shutil.copy2(synth_meta["rawWavPath"], raw_native_export)

            stems_dir = cand_work / "stems"
            stem_audit = engine.separate_stems(raw_native_export, stems_dir, model="htdemucs_6s")
            stems = stem_audit["stems"]

            voc_arr, voc_sr = sf.read(stems["vocals"], dtype="float32", always_2d=True)
            mix_arr, mix_sr = sf.read(str(raw_native_export), dtype="float32", always_2d=True)
            vocal_screen = screen_vocal_leakage(
                mix_arr, mix_sr,
                source_kind="neural_audio",
                vocals_stem_audio=voc_arr, vocals_stem_sr=voc_sr,
                audio_path=raw_native_export, use_demucs=False,
            )
            panns_mix = run_panns_audio_tags(mix_arr, mix_sr)
            voc_rms_db = float(stem_audit["stemRmsDbfs"].get("vocals", -99.0))
            voc_to_mix_db = round(voc_rms_db - float(synth_meta["rmsDbfs"]), 2)
            panns_max = float(panns_mix.get("maxVocalProb", 1.0))

            contour = analyze_bass_contour(Path(stems["bass"]), cand["expected_roots"])
            zero_voc = (voc_rms_db <= -50.0) and (panns_max <= 0.06)
            contour_ok = bool(contour["upUpUpDownVerified"])
            sc = (100.0 if zero_voc else -200.0) + (30.0 if contour_ok else 0.0)
            print(
                f"    -> voc={voc_rms_db:.2f} dBFS (panns={panns_max:.4f}) | "
                f"UpUpUpDown={contour_ok} {contour['bars5_8Indices']} | "
                f"tags={list((panns_mix.get('topInstrumentTags') or {}).keys())[:5]} | pass={zero_voc and contour_ok}",
                flush=True,
            )
            bundle = {
                "seed": seed,
                "synthMeta": synth_meta,
                "rawNativeExport": raw_native_export,
                "stemsDir": stems_dir,
                "stems": stems,
                "vocalScreen": vocal_screen,
                "pannsMix": panns_mix,
                "vocRmsDb": voc_rms_db,
                "vocToMixDb": voc_to_mix_db,
                "contour": contour,
            }
            if sc > best_score:
                best_score = sc
                best_bundle = bundle
            if zero_voc and contour_ok:
                break

        assert best_bundle is not None
        synth_meta = best_bundle["synthMeta"]
        raw_native_export = best_bundle["rawNativeExport"]
        stems_dir = best_bundle["stemsDir"]
        stems = best_bundle["stems"]
        export_wav = OUT_DIR / cand["filename"]

        # Arrange seamless Drum Fill-in + 4-bar Four-on-the-Floor Drums & Minimoog Bass Intro -> Full Session
        arranged_meta = arrange_drumbass_intro_to_session(
            key=key,
            raw_native_path=raw_native_export,
            stems_dir=stems_dir,
            out_wav=export_wav,
        )

        # Music Intelligence + mir_eval on raw native mix (aligned with 16-bar ABC)
        rhythm = analyze_deep_rhythm(raw_native_export, drums_stem_path=Path(stems["drums"]))
        drum_perf = analyze_drum_performance(raw_native_export, drums_stem_path=Path(stems["drums"]), rhythm_profile=rhythm)
        harmony = analyze_deep_harmony(
            raw_native_export,
            bass_stem_path=Path(stems["bass"]),
            other_stem_path=Path(stems["other"]),
            rhythm_profile=rhythm,
        )
        dur_sec = float(synth_meta["durationSec"])
        beat_sec = 60.0 / TARGET_BPM
        ref_beats = [k * beat_sec for k in range(int(dur_sec / beat_sec) + 1) if k * beat_sec <= dur_sec]
        ref_iv = [(i * BAR_SEC, min(dur_sec, (i + 1) * BAR_SEC)) for i in range(len(abc_meta["chords"])) if i * BAR_SEC < dur_sec - 0.05]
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
            f"  [ARRANGED {key}] {export_wav.name} | dur={arranged_meta['durationSec']}s | fill={arranged_meta['fillSource']} | "
            f"S/M={arranged_meta['sessionSideMidRatio']} | BPM={rhythm.get('globalBpm')} | "
            f"mir_eval F1={mir_beats.get('fMeasure')} ChordRoot={mir_chords.get('root')}",
            flush=True,
        )

        song_asset = engine.register_existing_song(
            title=cand["title"],
            master_wav_path=synth_meta["rawWavPath"],
            abc_score_path=synth_meta["abcPath"],
            semantic_tokens_path=synth_meta["tokensPath"],
            acoustic_latents_path=synth_meta["latentsPath"],
            style_prompt=cand["style"],
            lyrics="",
            cot="full",
            lm_seed=best_bundle["seed"],
            noise_seed=best_bundle["seed"],
            steps=32,
            cfg_scale=1.0,
            notes=f"Phase 06.2 Round 6 Dabeull Deep Disco House {key} — {cand['progression_label']}",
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
                "exportWavSha256": arranged_meta["sha256"],
                "songAssetId": song_asset.song_id,
                "approvalState": ApprovalState.MUSICAL_QUALITY_UNVERIFIED.value,
                "synthMeta": synth_meta,
                "arrangedIntroMeta": arranged_meta,
                "bassContour": best_bundle["contour"],
                "vocalGate": {
                    "screenStatus": best_bundle["vocalScreen"].get("status"),
                    "vocalsRmsDbfs": best_bundle["vocRmsDb"],
                    "vocalToMixDb": best_bundle["vocToMixDb"],
                    "pannsMix": best_bundle["pannsMix"],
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

    # Import into DAW project cleanly
    project_id = "proj_phase062_after_hours"
    colors = {"D1": "#d95d39", "D2": "#2a9d8f", "D3": "#5b5ea6"}
    new_tracks: list[Track] = []
    for item in results:
        wav_p = Path(item["exportWavPath"])
        asset, _ = daw_store.import_asset_bytes(
            project_id,
            wav_p.name,
            wav_p.read_bytes(),
            kind_hint="audio",
            source="yue2_native_step01_round6_dabeull_disco_house",
            provenance=f"Phase062 Round6 Dabeull Deep Disco House {item['key']} {item['progressionLabel']}",
        )
        dur_sec = float(item["arrangedIntroMeta"]["durationSec"])
        dur_beats = round(dur_sec * TARGET_BPM / 60.0, 3)
        new_tracks.append(
            Track(
                id=make_id("trk"),
                name=f"Dabeull DiscoHouse {item['key']} (98 BPM)",
                type="audio",
                color=colors.get(item["key"], "#d95d39"),
                mute=True,
                clips=[
                    Clip(
                        id=make_id("clp"),
                        name=item["title"],
                        type="audio",
                        assetId=asset.id,
                        timelineStartBeats=0.0,
                        durationBeats=dur_beats,
                        sourceDurationSec=dur_sec,
                    )
                ],
            )
        )
    proj = daw_store.load_project(project_id)
    proj.tracks.extend(new_tracks)
    proj = daw_store.save_project(proj, expected_revision=proj.revision)
    print(f"\n[DAW] Updated {project_id} -> tracks={len(proj.tracks)} assets={len(proj.assets)}", flush=True)

    rep_path = OUT_DIR / "step01_dabeull_disco_house_report.json"
    rep_path.write_text(
        json.dumps(
            {
                "phase": "Phase 06.2 — AFTER HOURS · STEP 01 Round 6 (Pure Dabeull × Deep Disco House · 98 BPM · Drum+Bass Intro · Up-Up-Up-Down)",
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
    print(f"[DONE] Saved Round 6 Dabeull Deep Disco House report -> {rep_path}", flush=True)


if __name__ == "__main__":
    main()

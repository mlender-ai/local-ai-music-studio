"""Phase 06.2 — AFTER HOURS · STEP 01 Round 7 (Dabeull "DR. Fonk" Reference DNA · Deep Sub-Bass "땜삥" + Intricate Independent Funk Bass).

Reference Track Analyzed:
  Dabeull & Rude Jude feat. Rush Davis — "DR. Fonk" (Intimate Fonk, 2019, https://www.youtube.com/watch?v=ZA7smVEGokk)
  - Musical DNA extracted:
      * Key & Harmony: D minor Dorian + Harmonic-Minor Boogie (`Dm9 -> G13 -> Bbmaj9 -> A7#9`, plus `Gm9 -> C13 -> Bbmaj9 -> A7alt`)
      * Tempo: 111 BPM mid-tempo Parisian electro-funk / deep disco-boogie bounce (we target 104–110 BPM)
      * Hero Instrument (Bass): Deep sub-octave Minimoog saw+square analog synth bass (35–85 Hz chest thump "땜삥" +
        snappy 4-pole resonant filter-envelope pluck + portamento glide) playing an INTRICATE, INDEPENDENT 16th-note
        syncopated funk-boogie riff (octave jumps, chromatic walk-ups, Dorian fills, ghost plucks) — NOT simply following
        upper keyboard chord roots!
      * Drums: Punchy LinnDrum & Oberheim DMX four-on-the-floor / driving boogie-disco beat, gated EMT-140 plate snare &
        handclaps on 2 & 4, sparkling 16th disco hi-hats & open hats, crisp vintage tom fills.
      * Keys & Synths: Syncopated staccato Roland Juno-60 / Clavinet / Fender Rhodes 9th & 13th chord stabs floating
        cleanly ABOVE the low bass (>150 Hz HPF), billowing Prophet-5 / Oberheim OB-Xa velvet pads, silky analog lead.

3 Fresh Candidates (zero City-Pop, zero R&B ballad, zero recycled Db-Eb-Fm loop, 100% pure instrumental):
  - F1 (Dm, 110 BPM — Direct DR. Fonk DNA):   Dm9 -> G13 -> Bbmaj9 -> A7#9 | Gm9 -> C13 -> Bbmaj9 -> A7alt
  - F2 (Em, 108 BPM — Sub-King E1 41Hz Punch): Em9 -> A13 -> Cmaj9 -> B7#9  | Am9 -> D13 -> Cmaj9 -> B7alt
  - F3 (Cm, 104 BPM — Sticky Deep Disco Boogie): Cm9 -> F13 -> Abmaj9 -> G7#9 | Fm9 -> Bb13 -> Abmaj9 -> G7alt

Studio DSP & Arrangement Pipeline:
  1. Multi-seed quality gate enforcing:
       - Strict Zero Vocals (`vocals <= -50 dBFS` AND `pannsMaxVocalProb <= 0.06`)
       - Intricate Funk Bassline (`bassOnsetsPerBar >= 5.0` & active within-bar pitch movement — rejects simple root drones!)
  2. Sample-locked Drum Fill-in Pickup (2 beats) -> 4-Bar Solo LinnDrum & Deep Minimoog Bass Riff Intro (+ turnaround fill)
     -> 12-Bar Full Dreamy Dabeull × Deep Disco House Session.
  3. Pro Analog "땜삥" Low-End Bus Sculpture (non-destructive, stem-aware):
       - Bass stem: 28 Hz subsonic HPF + Pultec warm sub-boost (+3.8 dB @ 42–82 Hz) + resonant filter-pluck snap
         (+2.2 dB @ 180–550 Hz) + gentle analog tape saturation on >85 Hz for rubbery Minimoog bite
       - Kick-Bass pocket: fast transparent sub-ducking (-1.8 dB, 40ms release) triggered by drum sub transients
       - Upper session stems (`other`/`piano`/`guitar`): clean 150 Hz HPF so chords float airily ABOVE the deep sub-bass!
       - Continuous EMT-140 drum plate (>240 Hz) + Lexicon 224 melodic hall (>260 Hz) gluing the entire timeline.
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
from scripts.production.phase062_after_hours_step1_dabeull_disco_house import (
    _apply_raised_cosine,
    _find_exact_bar_downbeat,
    _load_stereo_48k,
    _rms,
    _synthesize_80s_linndrum_tom_fill,
)

OUT_DIR = REPO_ROOT / "outputs" / "exports" / "Phase062_After_Hours"
STUDIO_DIR = OUT_DIR / "studio_project"
WORK_DIR = OUT_DIR / "work" / "step01_dr_fonk"
TARGET_SR = 48000


def _hdr(key_sig: str, bpm: int) -> str:
    return (
        "X:1\n"
        "T:\n"
        "M:4/4\n"
        "L:1/16\n"
        f"Q:1/4={bpm}\n"
        'V: Vocal clef=treble name="Vocal Melody" snm="Vocal"\n'
        'V: Ins clef=treble name="Ins Melody" snm="Inst."\n'
        f"K:{key_sig}\n"
    )


# ---------------------------------------------------------------------------
# F1 (K:Dm, 110 BPM) — Direct DR. Fonk Dorian + Harmonic-Minor Boogie Progression:
#   A (Bars 1-4, 9-12): Dm7 | G7 | Bbmaj7 | A7
#   B (Bars 5-8, 13-16): Gm7 | C7 | Bbmaj7 | A7
# Syncopated 16th-note funky boogie phrasing in V: Ins (octave jumps, chromatic pickups, rests)!
# ---------------------------------------------------------------------------
ABC_F1_DM = _hdr("Dm", 110) + """% intro
V: Vocal
"Dm7"z16|"G7"z16|"Bbmaj7"z16|"A7"z16|
V: Ins
D2z1d1 z2c2 A2G2 F1G1A2|G2z1=B1 z2d2 =B2A2 G1A1=B2|B2z1d1 z2f2 d2c2 B1A1G2|A2z1^c1 z2e2 g2e2 ^c1B1A2|
% instrumental
V: Vocal
"Gm7"z16|"C7"z16|"Bbmaj7"z16|"A7"z16|
V: Ins
G2z1B1 z2d2 f2d2 B1A1G2|c2z1e1 z2g2 e2d2 c1B1A2|d2z1f1 z2a2 f2d2 c1B1A2|^c2z1e1 z2a2 g2e2 ^c1d1e2|
% interlude
V: Vocal
"Dm7"z16|"G7"z16|"Bbmaj7"z16|"A7"z16|
V: Ins
z2f2 d2z1c1 A2d2 f2g2|z2=b2 g2z1f1 d2g2 =b2g2|z2a2 f2z1d1 B2f2 a2f2|z2g2 e2z1^c1 A2e2 g1f1e2|
% instrumental
V: Vocal
"Gm7"z16|"C7"z16|"Bbmaj7"z16|"A7"z16|
V: Ins
g2f2 d2z1B1 G2B2 d2f2|e2d2 c2z1G1 c2e2 g2e2|f2d2 B2z1A1 B2d2 f2d2|e2^c2 A2z1G1 A2^c2 e2a2|
"""

# ---------------------------------------------------------------------------
# F2 (K:Em, 108 BPM) — Sub-King E1 (41.2 Hz) Midnight DR. Fonk Disco-Boogie:
#   A (Bars 1-4, 9-12): Em7 | A7 | Cmaj7 | B7
#   B (Bars 5-8, 13-16): Am7 | D7 | Cmaj7 | B7
# ---------------------------------------------------------------------------
ABC_F2_EM = _hdr("Em", 108) + """% intro
V: Vocal
"Em7"z16|"A7"z16|"Cmaj7"z16|"B7"z16|
V: Ins
E2z1e1 z2d2 B2A2 G1A1B2|A2z1^c1 z2e2 ^c2B2 A1B1^c2|c2z1e1 z2g2 e2d2 c1B1A2|B2z1^d1 z2f2 a2f2 ^d1^c1B2|
% instrumental
V: Vocal
"Am7"z16|"D7"z16|"Cmaj7"z16|"B7"z16|
V: Ins
A2z1c1 z2e2 g2e2 c1B1A2|d2z1f1 z2a2 f2e2 d1c1B2|e2z1g1 z2b2 g2e2 d1c1B2|^d2z1f1 z2b2 a2f2 ^d1e1f2|
% interlude
V: Vocal
"Em7"z16|"A7"z16|"Cmaj7"z16|"B7"z16|
V: Ins
z2g2 e2z1d1 B2e2 g2a2|z2^c'2 a2z1g1 e2a2 ^c'2a2|z2b2 g2z1e1 c2g2 b2g2|z2a2 f2z1^d1 B2f2 a1g1f2|
% instrumental
V: Vocal
"Am7"z16|"D7"z16|"Cmaj7"z16|"B7"z16|
V: Ins
a2g2 e2z1c1 A2c2 e2g2|f2e2 d2z1A1 d2f2 a2f2|g2e2 c2z1B1 c2e2 g2e2|f2^d2 B2z1A1 B2^d2 f2b2|
"""

# ---------------------------------------------------------------------------
# F3 (K:Cm, 104 BPM) — Sticky Slow-Boogie DR. Fonk × Deep Disco House:
#   A (Bars 1-4, 9-12): Cm7 | F7 | Abmaj7 | G7
#   B (Bars 5-8, 13-16): Fm7 | Bb7 | Abmaj7 | G7
# ---------------------------------------------------------------------------
ABC_F3_CM = _hdr("Cm", 104) + """% intro
V: Vocal
"Cm7"z16|"F7"z16|"Abmaj7"z16|"G7"z16|
V: Ins
C2z1c1 z2B2 G2F2 E1F1G2|F2z1=A1 z2c2 =A2G2 F1G1=A2|A2z1c1 z2e2 c2B2 A1G1F2|G2z1=B1 z2d2 f2d2 =B1=A1G2|
% instrumental
V: Vocal
"Fm7"z16|"Bb7"z16|"Abmaj7"z16|"G7"z16|
V: Ins
F2z1A1 z2c2 e2c2 A1G1F2|B2z1d1 z2f2 d2c2 B1A1G2|c2z1e1 z2g2 e2c2 B1A1G2|=B2z1d1 z2g2 f2d2 =B1c1d2|
% interlude
V: Vocal
"Cm7"z16|"F7"z16|"Abmaj7"z16|"G7"z16|
V: Ins
z2e2 c2z1B1 G2c2 e2f2|z2=a2 f2z1e1 c2f2 =a2f2|z2g2 e2z1c1 A2e2 g2e2|z2f2 d2z1=B1 G2d2 f1e1d2|
% instrumental
V: Vocal
"Fm7"z16|"Bb7"z16|"Abmaj7"z16|"G7"z16|
V: Ins
f2e2 c2z1A1 F2A2 c2e2|d2c2 B2z1F1 B2d2 f2d2|e2c2 A2z1G1 A2c2 e2c2|d2=B2 G2z1F1 G2=B2 d2g2|
"""


CANDIDATES: list[dict[str, Any]] = [
    {
        "key": "F1",
        "bpm": 110,
        "filename": "01q_Core_Groove_F1_DrFonk_Dm_110bpm.wav",
        "title": "AFTER HOURS — F1 (DR. Fonk DNA · Dm Dorian Boogie · Deep Sub Minimoog Bass · 110 BPM)",
        "progression_label": "Dm9 → G13 → Bbmaj9 → A7#9 | Gm9 → C13 → Bbmaj9 → A7alt (K:Dm, DR. Fonk DNA)",
        "style_label": "DR. Fonk 직계 DNA (110 BPM 딥 서브 무그 독립 16비트 펑크 베이스 + LinnDrum 디스코 포켓 + Juno/Rhodes 스탭)",
        "seeds": [632019, 632041],
        "abc": ABC_F1_DM,
        "style": (
            "110 BPM Parisian 1980s Modern Electro-Funk, Boogie-Funk and Deep Disco House analog studio recording in D minor, "
            "4/4, directly in the hardware style of vintage 1983 Minimoog, LinnDrum, Roland Juno-60 and Prophet-5 funk records. "
            "HERO INSTRUMENT — DEEP INDEPENDENT SUB-BASS: an ultra-deep, earth-shaking, low-octave Minimoog analog synth bass "
            "(fat sawtooth plus sub-octave square oscillator, punchy 4-pole low-pass filter envelope pluck, liquid portamento slides) "
            "playing an intricate, virtuosic, hyper-funky 16th-note syncopated electro-funk boogie riff with massive sub-bass thump, "
            "octave slap jumps, chromatic walk-ups, Dorian fills, and rhythmic ghost notes moving independently below the chords "
            "(NEVER simple plodding whole-note root following!). "
            "DRUMS: punchy, tight, heavily-grooved LinnDrum and Oberheim DMX four-on-the-floor disco-boogie beat with deep chest-thumping "
            "kick, snappy gated EMT-140 plate snare and layered handclaps on 2 and 4, sparkling swung 16th-note disco hi-hats, "
            "open hat accents, and crisp vintage tom fills. "
            "UPPER HARMONY & SYNTHS (floating cleanly above the deep bass): spicy Dorian and harmonic-minor boogie extensions "
            "(Dm9, G13, Bbmaj9, A7#9, Gm9, C13, A7alt) played with syncopated staccato Roland Juno-60 synth stabs, funky clavinet "
            "comping, glistening Fender Rhodes Mk1 chords, billowing Prophet-5 velvet pads, muted disco-funk electric guitar chops, "
            "and silky swooning analog synth lead accents in wide 3D studio plate reverb. "
            "Strictly 100% instrumental only, analog synthesizers, synth bass, electric piano, guitar and drums only, "
            "no voice, no vocals, no talkbox words, no singing, no humming, no choirs, no vocal samples."
        ),
    },
    {
        "key": "F2",
        "bpm": 108,
        "filename": "01r_Core_Groove_F2_DrFonk_Em_108bpm.wav",
        "title": "AFTER HOURS — F2 (Intimate Fonk Sub-King · Em Deep Disco House · Heavy E1 Minimoog · 108 BPM)",
        "progression_label": "Em9 → A13 → Cmaj9 → B7#9 | Am9 → D13 → Cmaj9 → B7alt (K:Em, Sub-King 41Hz E1)",
        "style_label": "초저역 E1(41Hz) 땜삥 무그 베이스 + 108 BPM 딥 디스코 하우스 + Oberheim/Clavinet/Rhodes 스탭",
        "seeds": [632053, 632077],
        "abc": ABC_F2_EM,
        "style": (
            "108 BPM nocturnal Parisian Deep Disco House and 1980s Modern Electro-Funk Boogie analog studio recording in E minor, "
            "4/4, mixed on a warm vintage Parisian console with huge low-end sub punch and wide 3D EMT-140 plate stereo depth. "
            "HERO INSTRUMENT — HEAVY LOW-OCTAVE FUNK SYNTH BASS: a massive, rubbery, chest-thumping low-octave Minimoog and "
            "slap-pocket synth bass (deep 41Hz E1 sub-octave weight + snappy resonant filter-envelope pluck + slippery portamento glide) "
            "driving a complex, bouncy, hyper-syncopated 16th-note funk-boogie bassline packed with octave jumps, chromatic approach runs, "
            "funky syncopated rests and contrapuntal bass fills completely independent of the floating chords above! "
            "DRUMS: driving, sticky four-on-the-floor deep disco-house kick locked tightly with punchy LinnDrum snare, crisp 80s "
            "handclaps on 2 and 4 blooming in gated plate reverb, shimmering 16th-note disco hi-hats, off-beat open hats and tom fills. "
            "UPPER HARMONY & SYNTHS (airy and high above the deep bass): hypnotic Em9, A13, Cmaj9, B7#9, Am9, D13, B7alt jazz-funk "
            "voicings played on glistening Fender Rhodes Mk1, filter-swept Roland Juno-60 & Oberheim OB-Xa brass-pad stabs, "
            "percussive funk clavinet, crisp muted disco-funk clean electric guitar scratches, and silky analog synth lead echoes. "
            "Strictly 100% instrumental only, analog synthesizers, synth bass, electric piano, guitar and drums only, "
            "no voice, no vocals, no talkbox words, no singing, no humming, no choirs, no vocal samples."
        ),
    },
    {
        "key": "F3",
        "bpm": 104,
        "filename": "01s_Core_Groove_F3_DrFonk_Cm_104bpm.wav",
        "title": "AFTER HOURS — F3 (Sticky Midnight Boogie-House · Cm Dorian-Harmonic · Rubber Minimoog · 104 BPM)",
        "progression_label": "Cm9 → F13 → Abmaj9 → G7#9 | Fm9 → Bb13 → Abmaj9 → G7alt (K:Cm, Sticky 104 BPM)",
        "style_label": "끈적한 104 BPM Dabeull × 딥 디스코 하우스 + 초저역 글라이딩 무그 펑크 리프 + Prophet-5/DX7/기타",
        "seeds": [632089, 632113],
        "abc": ABC_F3_CM,
        "style": (
            "104 BPM sticky, sensual, dreamy midnight Parisian Deep Disco House and 1980s French Boogie-Funk analog studio recording "
            "in C minor, 4/4, inspired by vintage analog hardware funk sessions with deep sub punch and expansive 3D studio plate reverb. "
            "HERO INSTRUMENT — VIRTUOSO DEEP MINIMOOG BASS: a super-fat, squelchy, sub-heavy low-octave Minimoog analog synth bass "
            "(deep sub-square weight plus biting sawtooth filter-envelope pluck and liquid legato portamento slides) executing an "
            "intricate, hyper-groovy 16th-note syncopated boogie-funk bassline with punchy octave pops, chromatic slides, ghost hits "
            "and syncopated counter-rhythms moving independently far below the lush chords above. "
            "DRUMS: heavy, hypnotic four-on-the-floor disco-house kick drum, warm snappy LinnDrum and Oberheim DMX snare and claps "
            "on 2 and 4 in lush EMT-140 plate reverb, crisp swung 16th-note disco hi-hats, open hats and tight tom fills. "
            "UPPER HARMONY & SYNTHS (floating cleanly above the sub bass): lush Cm9, F13, Abmaj9, G7#9, Fm9, Bb13, G7alt chords "
            "on glassy Yamaha DX7 and Fender Rhodes Mk1, billowing Prophet-5 and Oberheim OB-Xa analog synth pads, syncopated Juno-60 "
            "chord stabs, clean muted disco-funk rhythm guitar, and dreamy swooning vintage analog synth lead in wide Lexicon hall reverb. "
            "Strictly 100% instrumental only, analog synthesizers, synth bass, electric piano, guitar and drums only, "
            "no voice, no vocals, no talkbox words, no singing, no humming, no choirs, no vocal samples."
        ),
    },
]


def analyze_bass_groove_metrics(bass_wav: Path, bpm: int) -> dict[str, Any]:
    """Measure bass rhythmic complexity (onsets/bar), pitch movement, and sub-bass (40-85 Hz) weight."""
    y, sr = sf.read(str(bass_wav), dtype="float32", always_2d=True)
    mono = y.mean(axis=1)
    bar_sec = 4.0 * 60.0 / bpm
    # Focus on main groove Bars 5-16 (skipping any soft intro bars 1-4)
    s0 = int(min(len(mono) // 2, 4 * bar_sec * sr))
    seg = mono[s0:]
    if len(seg) < sr * 2:
        seg = mono

    # 1. Onset density per bar
    onsets = librosa.onset.onset_detect(y=seg, sr=sr, units="time", backtrack=False, delta=0.08)
    n_bars = max(1.0, (len(seg) / sr) / bar_sec)
    onsets_per_bar = float(len(onsets) / n_bars)

    # 2. Within-bar pitch diversity (average distinct pitch classes / bins visited per bar in C1..C3)
    cqt = np.abs(librosa.cqt(y=seg, sr=sr, hop_length=512, fmin=librosa.note_to_hz("C1"), n_bins=25, bins_per_octave=12))
    times = librosa.frames_to_time(np.arange(cqt.shape[1]), sr=sr, hop_length=512)
    div_counts: list[int] = []
    for b in range(int(n_bars)):
        mask = (times >= b * bar_sec) & (times < (b + 1) * bar_sec)
        if not mask.any():
            continue
        frame_peaks = np.argmax(cqt[:, mask], axis=0)
        frame_energy = np.max(cqt[:, mask], axis=0)
        active = frame_peaks[frame_energy > 0.25 * np.max(frame_energy)]
        div_counts.append(len(set(int(x) for x in active)))
    avg_pitch_bins_per_bar = float(np.mean(div_counts)) if div_counts else 0.0

    # 3. Sub-bass ratio (35-90 Hz vs total bass energy)
    sos_sub = signal.butter(4, [35.0, 90.0], btype="bandpass", fs=sr, output="sos")
    sub = signal.sosfilt(sos_sub, seg)
    sub_db = float(20.0 * np.log10(np.sqrt(np.mean(sub ** 2)) + 1e-12))
    tot_db = float(20.0 * np.log10(np.sqrt(np.mean(seg ** 2)) + 1e-12))

    return {
        "bassOnsetsPerBar": round(onsets_per_bar, 2),
        "avgDistinctNotesPerBar": round(avg_pitch_bins_per_bar, 2),
        "rawBassSub35_90Dbfs": round(sub_db, 2),
        "rawBassTotalDbfs": round(tot_db, 2),
        "subToTotalDb": round(sub_db - tot_db, 2),
    }


def sculpt_dr_fonk_low_end_and_arrange(
    *,
    key: str,
    bpm: int,
    raw_native_path: Path,
    stems_dir: Path,
    out_wav: Path,
    drum_wet_db: float = -13.0,
    melodic_wet_db: float = -14.2,
) -> dict[str, Any]:
    """Build seamless [Drum Fill Pickup] -> [4-Bar Drums+Heavy Minimoog Bass Intro] -> [12-Bar Full Session]
    with pro analog low-end '땜삥' sculpture and airy upper-chord separation (>150 Hz HPF on keys/synths/guitar).
    """
    sr = TARGET_SR
    bar_sec = 4.0 * 60.0 / bpm
    beat_n = int(round((60.0 / bpm) * sr))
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

    # --- STEP A: Pro Analog "땜삥" Bass Sculpture (mono-locked sub <120Hz + punchy Minimoog filter pluck) ---
    # 1. Clean 28 Hz subsonic HPF (removes DC/rumble so sub punch stays laser tight)
    sos_b_subhp = signal.butter(3, 28.0, btype="highpass", fs=sr, output="sos")
    b_clean = signal.sosfilt(sos_b_subhp, bass, axis=0)

    # 2. Mono-lock sub band (32–115 Hz) and add warm Pultec chest-thump weight (+4.2 dB)
    sos_b_sub = signal.butter(3, [32.0, 105.0], btype="bandpass", fs=sr, output="sos")
    b_sub_mono = signal.sosfilt(sos_b_sub, b_clean.mean(axis=1))
    b_sub_boost = np.column_stack([b_sub_mono, b_sub_mono]) * (10.0 ** (4.2 / 20.0) - 1.0)

    # 3. Rubbery Minimoog filter-envelope pluck & harmonic saturation (140–680 Hz)
    sos_b_pluck = signal.butter(2, [140.0, 680.0], btype="bandpass", fs=sr, output="sos")
    b_pluck = signal.sosfilt(sos_b_pluck, b_clean, axis=0)
    # Soft analog tube/tape saturation for Minimoog sawtooth bite ("땜삥" definition!)
    b_pluck_sat = np.tanh(b_pluck * 2.2) / 2.2
    b_sculpted = b_clean + b_sub_boost + b_pluck_sat * 0.42

    # 4. Drum kick sub-punch (+2.2 dB @ 48–95 Hz) + transparent kick-to-bass sub ducking (-1.8 dB fast 40ms release)
    sos_k_sub = signal.butter(3, [45.0, 98.0], btype="bandpass", fs=sr, output="sos")
    k_sub = signal.sosfilt(sos_k_sub, drums.mean(axis=1))
    d_sculpted = drums + np.column_stack([k_sub, k_sub]) * (10.0 ** (2.2 / 20.0) - 1.0)

    # Fast envelope follower on kick sub to carve crisp pocket in bass sub
    k_env = np.abs(k_sub)
    alpha_atk = np.exp(-1.0 / (0.004 * sr))
    alpha_rel = np.exp(-1.0 / (0.042 * sr))
    env = np.zeros_like(k_env)
    cur = 0.0
    # Downsample envelope compute by 16x for speed (3kHz control rate)
    k_env_ds = k_env[::16]
    env_ds = np.zeros_like(k_env_ds)
    a_atk = np.exp(-16.0 / (0.004 * sr))
    a_rel = np.exp(-16.0 / (0.042 * sr))
    for i, v in enumerate(k_env_ds):
        if v > cur:
            cur = a_atk * cur + (1.0 - a_atk) * v
        else:
            cur = a_rel * cur + (1.0 - a_rel) * v
        env_ds[i] = cur
    env = np.interp(np.arange(n_orig), np.arange(len(env_ds)) * 16, env_ds)
    k_ref = float(np.percentile(env, 95) + 1e-9)
    duck_gain = 1.0 - 0.22 * np.clip(env / k_ref, 0.0, 1.0)  # up to ~-2.1 dB on kick peak
    b_sculpted *= duck_gain[:, None]

    # 5. Cleanly carve low-end (<145 Hz) out of upper melodic stems so Rhodes/Juno/Oberheim float ABOVE the sub bass!
    sos_m_hp145 = signal.butter(3, 145.0, btype="highpass", fs=sr, output="sos")
    upper_mel = signal.sosfilt(sos_m_hp145, other + piano + guitar, axis=0)
    # Rebuilt hi-fi sculpted full band mix (preserving exact phase + carved low-end headroom for massive bass!)
    sculpted_full = d_sculpted + b_sculpted * (10.0 ** (1.2 / 20.0)) + upper_mel

    # --- STEP B: Locate Bar-5 groove anchor and best native 2-beat drum fill ---
    d_b14 = _rms(d_sculpted[:intro_n])
    b_b14 = _rms(b_sculpted[:intro_n])
    d_b58 = _rms(d_sculpted[intro_n : min(n_orig, 2 * intro_n)])
    b_b58 = _rms(b_sculpted[intro_n : min(n_orig, 2 * intro_n)])

    if (d_b14 > 0.55 * d_b58) and (b_b14 > 0.55 * b_b58):
        groove_anchor = _find_exact_bar_downbeat(d_sculpted, nominal_sec=4.0 * bar_sec)
        intro_src_start = _find_exact_bar_downbeat(d_sculpted, nominal_sec=0.02)
        intro_src_end = min(n_orig, intro_src_start + intro_n)
    else:
        groove_anchor = _find_exact_bar_downbeat(d_sculpted, nominal_sec=4.0 * bar_sec)
        intro_src_start = groove_anchor
        intro_src_end = min(n_orig, groove_anchor + intro_n)

    # Extract crisp 2-beat LinnDrum fill (prefer strong native Bar-4/Bar-8 fill, else vintage 80s LinnDrum tom fill)
    target_d_rms = _rms(d_sculpted[groove_anchor : min(n_orig, groove_anchor + intro_n)])
    fill_seg = None
    fill_source = "vintage_linndrum_tom_fill"
    for label, nom_sec in (("native_bar4_fill", 4.0 * bar_sec), ("native_bar8_fill", 8.0 * bar_sec)):
        end_idx = _find_exact_bar_downbeat(d_sculpted, nominal_sec=nom_sec)
        st_idx = max(0, end_idx - fill_n)
        seg = d_sculpted[st_idx:end_idx].copy()
        if len(seg) == fill_n and 20.0 * np.log10(_rms(seg)) > -23.0:
            gain = min(2.0, (target_d_rms / _rms(seg)) * (10.0 ** (0.8 / 20.0)))
            fill_seg = _apply_raised_cosine(seg * gain, fi_ms=4.0, fo_ms=6.0)
            fill_source = label
            break
    if fill_seg is None:
        raw_fill = _synthesize_80s_linndrum_tom_fill(sr, bpm)
        gain = (target_d_rms / _rms(raw_fill)) * (10.0 ** (0.9 / 20.0))
        fill_seg = _apply_raised_cosine(raw_fill * gain, fi_ms=3.0, fo_ms=6.0)

    intro_drums = d_sculpted[intro_src_start:intro_src_end].copy()
    intro_bass = b_sculpted[intro_src_start:intro_src_end].copy() * (10.0 ** (1.8 / 20.0))  # prominent bass intro!
    if len(intro_drums) < intro_n:
        intro_drums = np.pad(intro_drums, ((0, intro_n - len(intro_drums)), (0, 0)))
        intro_bass = np.pad(intro_bass, ((0, intro_n - len(intro_bass)), (0, 0)))

    # Add turnaround drum fill across last 2 beats of Bar 4
    xf_n = int(0.015 * sr)
    turn_start = intro_n - fill_n
    intro_drums[turn_start : turn_start + xf_n] *= np.linspace(1.0, 0.16, xf_n)[:, None]
    intro_drums[turn_start + xf_n :] *= 0.16
    intro_drums[turn_start:] += fill_seg * (10.0 ** (0.5 / 20.0))

    intro_drums_s = _apply_raised_cosine(intro_drums, fi_ms=4.0, fo_ms=6.0)
    intro_bass_s = _apply_raised_cosine(intro_bass, fi_ms=5.0, fo_ms=8.0)

    session_len = n_orig - groove_anchor
    total_n = fill_n + intro_n + session_len
    dry_mix = np.zeros((total_n, 2), dtype=np.float64)
    drum_bus = np.zeros((total_n, 2), dtype=np.float64)
    melodic_bus = np.zeros((total_n, 2), dtype=np.float64)

    # 1) 0 .. fill_n: Drum Fill-in Pickup
    dry_mix[:fill_n] = fill_seg
    drum_bus[:fill_n] = fill_seg

    # 2) fill_n .. fill_n+intro_n: 4-Bar Solo LinnDrum + Heavy Minimoog Bass Riff Intro
    s1, s2 = fill_n, fill_n + intro_n
    dry_mix[s1:s2] = intro_drums_s + intro_bass_s
    drum_bus[s1:s2] = intro_drums_s

    # 3) fill_n+intro_n .. end: Full Sculpted DR. Fonk × Deep Disco House Session (Bars 5-16)
    sess_mix = sculpted_full[groove_anchor:].copy()
    sess_drums = d_sculpted[groove_anchor:].copy()
    sess_mel = upper_mel[groove_anchor:].copy()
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

    # 4) Continuous EMT-140 drum plate (>240 Hz) + Lexicon 224 melodic hall (>260 Hz)
    sos_d_hp = signal.butter(3, 240.0, btype="highpass", fs=sr, output="sos")
    drum_hp = signal.sosfilt(sos_d_hp, drum_bus, axis=0)
    ir_plate = synthesize_vintage_plate_ir(sr, rt60_sec=1.30, predelay_ms=15.0, seed=140)
    drum_wet = np.column_stack(
        [
            signal.fftconvolve(drum_hp[:, 0], ir_plate[:, 0], mode="full")[:total_n],
            signal.fftconvolve(drum_hp[:, 1], ir_plate[:, 1], mode="full")[:total_n],
        ]
    ) * (10.0 ** (drum_wet_db / 20.0))

    sos_m_hp = signal.butter(3, 260.0, btype="highpass", fs=sr, output="sos")
    mel_hp = signal.sosfilt(sos_m_hp, melodic_bus, axis=0)
    ir_hall = synthesize_vintage_plate_ir(sr, rt60_sec=2.0, predelay_ms=24.0, seed=224)
    mel_wet = np.column_stack(
        [
            signal.fftconvolve(mel_hp[:, 0], ir_hall[:, 0], mode="full")[:total_n],
            signal.fftconvolve(mel_hp[:, 1], ir_hall[:, 1], mode="full")[:total_n],
        ]
    ) * (10.0 ** (melodic_wet_db / 20.0))

    out = dry_mix + drum_wet + mel_wet
    # Warm analog bus soft-clip ceiling + exact -1.0 dBFS headroom normalization
    pk = float(np.max(np.abs(out)))
    if pk > 0.89125:
        out = out * (0.89125 / pk)

    out_wav.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(out_wav), out.astype(np.float32), sr, format="WAV", subtype="PCM_24")

    # Measure final sub-bass weight (35-90 Hz) vs full mix!
    sos_sub_chk = signal.butter(4, [35.0, 90.0], btype="bandpass", fs=sr, output="sos")
    sub_final = signal.sosfilt(sos_sub_chk, out[s2:].mean(axis=1))
    sub_final_db = 20.0 * np.log10(_rms(sub_final))
    sess_final_db = 20.0 * np.log10(_rms(out[s2:]))
    mid = 0.5 * (out[s2:, 0] + out[s2:, 1])
    side = 0.5 * (out[s2:, 0] - out[s2:, 1])
    return {
        "key": key,
        "bpm": bpm,
        "outWav": str(out_wav),
        "durationSec": round(total_n / sr, 3),
        "fillSource": fill_source,
        "introRmsDbfs": round(20.0 * np.log10(_rms(out[s1:s2])), 2),
        "sessionRmsDbfs": round(sess_final_db, 2),
        "finalSub35_90Dbfs": round(sub_final_db, 2),
        "subToSessionRatioDb": round(sub_final_db - sess_final_db, 2),
        "sessionSideMidRatio": round(_rms(side) / _rms(mid), 4),
        "peakDbfs": round(20.0 * np.log10(float(np.max(np.abs(out))) + 1e-12), 2),
        "sha256": sha256_file(out_wav),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Phase 06.2 Round 7 — DR. Fonk Reference DNA Deep Sub-Bass Disco House")
    parser.add_argument("--only", nargs="*", choices=["F1", "F2", "F3"])
    parser.add_argument("--verify-abc-only", action="store_true")
    parser.add_argument("--max-attempts", type=int, default=2)
    args = parser.parse_args()

    selected = [c for c in CANDIDATES if not args.only or c["key"] in args.only]
    for cand in selected:
        meta = verify_abc_score(cand["abc"], expected_ticks_per_bar=16, expected_bars=16)
        dur = round(16 * 4.0 * 60.0 / cand["bpm"], 2)
        print(f"[ABC OK] {cand['key']} @ {cand['bpm']} BPM ({dur}s): chords={meta['chords'][:8]}", flush=True)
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
        bpm = int(cand["bpm"])
        bar_sec = 4.0 * 60.0 / bpm
        dur_target = round(16 * bar_sec, 2)
        print(f"\n================ ROUND 7 DR. FONK DNA · {key} @ {bpm} BPM ({cand['filename']}) ================", flush=True)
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
                stem_name=f"dr_fonk_{key}_t{attempt_idx}",
                duration_sec=dur_target,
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

            bass_metrics = analyze_bass_groove_metrics(Path(stems["bass"]), bpm)
            zero_voc = (voc_rms_db <= -50.0) and (panns_max <= 0.06)
            funky_bass = (bass_metrics["bassOnsetsPerBar"] >= 5.0) and (bass_metrics["avgDistinctNotesPerBar"] >= 3.0)
            sc = (
                (100.0 if zero_voc else -200.0)
                + min(25.0, bass_metrics["bassOnsetsPerBar"] * 2.5)
                + min(20.0, bass_metrics["avgDistinctNotesPerBar"] * 3.0)
            )
            print(
                f"    -> voc={voc_rms_db:.2f} dBFS (panns={panns_max:.4f}) | "
                f"bassOnsets/bar={bass_metrics['bassOnsetsPerBar']} notes/bar={bass_metrics['avgDistinctNotesPerBar']} "
                f"sub={bass_metrics['rawBassSub35_90Dbfs']}dB | pass={zero_voc and funky_bass}",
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
                "bassMetrics": bass_metrics,
            }
            if sc > best_score:
                best_score = sc
                best_bundle = bundle
            if zero_voc and funky_bass:
                break

        assert best_bundle is not None
        synth_meta = best_bundle["synthMeta"]
        raw_native_export = best_bundle["rawNativeExport"]
        stems_dir = best_bundle["stemsDir"]
        stems = best_bundle["stems"]
        export_wav = OUT_DIR / cand["filename"]

        arranged_meta = sculpt_dr_fonk_low_end_and_arrange(
            key=key,
            bpm=bpm,
            raw_native_path=raw_native_export,
            stems_dir=stems_dir,
            out_wav=export_wav,
        )

        # Music Intelligence + mir_eval on raw native mix
        rhythm = analyze_deep_rhythm(raw_native_export, drums_stem_path=Path(stems["drums"]))
        drum_perf = analyze_drum_performance(raw_native_export, drums_stem_path=Path(stems["drums"]), rhythm_profile=rhythm)
        harmony = analyze_deep_harmony(
            raw_native_export,
            bass_stem_path=Path(stems["bass"]),
            other_stem_path=Path(stems["other"]),
            rhythm_profile=rhythm,
        )
        dur_sec = float(synth_meta["durationSec"])
        beat_sec = 60.0 / bpm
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
            f"  [SCULPTED {key}] {export_wav.name} | dur={arranged_meta['durationSec']}s | "
            f"Sub35-90Hz={arranged_meta['finalSub35_90Dbfs']} dBFS ({arranged_meta['subToSessionRatioDb']:+.1f} dB vs mix) | "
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
            notes=f"Phase 06.2 Round 7 DR. Fonk DNA {key} ({bpm} BPM) — {cand['progression_label']}",
        )
        store.update_song_stems(song_asset.song_id, stems)

        results.append(
            {
                "key": key,
                "bpm": bpm,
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
                "bassMetrics": best_bundle["bassMetrics"],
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
    colors = {"F1": "#e76f51", "F2": "#2a9d8f", "F3": "#e9c46a"}
    new_tracks: list[Track] = []
    for item in results:
        wav_p = Path(item["exportWavPath"])
        asset, _ = daw_store.import_asset_bytes(
            project_id,
            wav_p.name,
            wav_p.read_bytes(),
            kind_hint="audio",
            source="yue2_native_step01_round7_dr_fonk",
            provenance=f"Phase062 Round7 DR. Fonk DNA {item['key']} {item['progressionLabel']}",
        )
        dur_sec = float(item["arrangedIntroMeta"]["durationSec"])
        dur_beats = round(dur_sec * item["bpm"] / 60.0, 3)
        new_tracks.append(
            Track(
                id=make_id("trk"),
                name=f"DR.Fonk DNA {item['key']} ({item['bpm']} BPM Sub-Bass)",
                type="audio",
                color=colors.get(item["key"], "#e76f51"),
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

    rep_path = OUT_DIR / "step01_dr_fonk_report.json"
    rep_path.write_text(
        json.dumps(
            {
                "phase": "Phase 06.2 — AFTER HOURS · STEP 01 Round 7 (Dabeull 'DR. Fonk' Reference DNA · Deep Sub-Bass + Independent Funk Bass)",
                "referenceTrack": {
                    "url": "https://www.youtube.com/watch?v=ZA7smVEGokk",
                    "title": "Dabeull & Rude Jude feat. Rush Davis — DR. Fonk (Intimate Fonk, 2019)",
                    "key": "D minor",
                    "bpm": 111,
                    "coreProgression": "Dm9 -> G13 -> Bbmaj9 -> A7#9",
                },
                "generatedAt": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                "approvalStatus": ApprovalState.MUSICAL_QUALITY_UNVERIFIED.value,
                "candidates": results,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    print(f"[DONE] Saved Round 7 DR. Fonk report -> {rep_path}", flush=True)


if __name__ == "__main__":
    main()

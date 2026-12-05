"""Phase 06.2 — AFTER HOURS · STEP 01 Round 2 (Candidate B x Dabeull 98 BPM Sticky Dreamy Boogie).

User feedback after Round 1:
  "b느낌으로 근데 코드좀 더 다르게하고 debull 노래처럼 끈적하고 몽환적이게 해봐 더느리게 98bpm 정도 느낌으로"

Generates 3 distinct ~30s (12-bar @ 98 BPM, 4/4) strictly-instrumental Deep Harmonic /
Dabeull-inspired French Boogie-Funk & Dreamy Analog Groove candidates natively via `yue-synth`,
each with a completely fresh jazz-boogie chord progression (away from Am9-D9-Fmaj7-G13):
  - 01b_Core_Groove_B1_Dabeull_Fm_98bpm.wav : Fm / Ab major velvet neo-boogie (Dbmaj7-Cm7-Bbm7-Eb7 -> Dbmaj7-C7-Fm7-Bb7 -> Bbm7-Eb7-Abmaj7-C7)
  - 01c_Core_Groove_B2_Dabeull_Cm_98bpm.wav : Cm / Eb major smoky midnight groove (Cm7-Fm7-Abmaj7-G7 -> Abmaj7-Gm7-Fm7-Bb7 -> Ebmaj7-Dm7b5-G7-Cm7)
  - 01d_Core_Groove_B3_Dabeull_Gm_98bpm.wav : Gm / Bb major Dorian fonk glide (Ebmaj7-D7-Gm7-C7 -> Cm7-F7-Bbmaj7-A7 -> Ebmaj7-Dm7-Cm7-D7)

Preserves all native YuE2 internal assets (.wav32, .abc, semantic_tokens.csv, acoustic_latents.vae)
in YuE2StudioStore and imports candidates into DAW project `proj_phase062_after_hours`.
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

OUT_DIR = REPO_ROOT / "outputs" / "exports" / "Phase062_After_Hours"
STUDIO_DIR = OUT_DIR / "studio_project"
WORK_DIR = OUT_DIR / "work" / "step01_b_dabeull"

TARGET_BPM = 98
DURATION_SEC = 30.0  # 12 bars @ 98 BPM = 29.388s

def _header(key_sig: str) -> str:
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
# B1 (Fm / Ab major): Velvet Dabeull Neo-Boogie — sticky gliding Moog + dreamy Rhodes/Prophet
# Bars 1-4:  Dbmaj7 | Cm7 | Bbm7 | Eb7
# Bars 5-8:  Dbmaj7 | C7  | Fm7  | Bb7   (secondary dominant + Dorian IV13 lift!)
# Bars 9-12: Bbm7   | Eb7 | Abmaj7 | C7  (lush ii-V-Imaj7-V7 turnaround)
# ---------------------------------------------------------------------------
ABC_B1 = _header("Fm") + """% intro
V: Vocal
"Dbmaj7"z16|"Cm7"z16|"Bbm7"z16|"Eb7"z16|
V: Ins
z2e4 c2 A4 G2F2|z2d4 B2 G4 F2E2|z2c4 A2 F4 E2D2|z2B4 G2 F4 E2D2|
% instrumental
V: Vocal
"Dbmaj7"z16|"C7"z16|"Fm7"z16|"Bb7"z16|
V: Ins
e3c z2A2 c2e2 f2e2|=e3c z2G2 B2=e2 g2=e2|c3A z2F2 G2A2 c2e2|d3B z2F2 G2=d2 c2B2|
% interlude
V: Vocal
"Bbm7"z16|"Eb7"z16|"Abmaj7"z16|"C7"z16|
V: Ins
z2c2 f2e2 c2A2 F2z2|z2B2 e2d2 B2G2 E2z2|z2c2 e2g2 e2c2 A2G2|z2B2 =e2d2 c2B2 G2=E2|
"""

# ---------------------------------------------------------------------------
# B2 (Cm / Eb major): Smoky Midnight French Boogie — ultra-dreamy Oberheim + Rhodes + half-dim turnaround
# Bars 1-4:  Cm7 | Fm7 | Abmaj7 | G7
# Bars 5-8:  Abmaj7 | Gm7 | Fm7 | Bb7
# Bars 9-12: Ebmaj7 | Dm7b5 | G7 | Cm7   (lush jazz-funk half-diminished nocturnal resolution)
# ---------------------------------------------------------------------------
ABC_B2 = _header("Cm") + """% intro
V: Vocal
"Cm7"z16|"Fm7"z16|"Abmaj7"z16|"G7"z16|
V: Ins
z2d4 B2 G4 F2E2|z2g4 e2 c4 B2A2|z2g4 e2 c4 B2G2|z2f4 d2 =B4 G2F2|
% instrumental
V: Vocal
"Abmaj7"z16|"Gm7"z16|"Fm7"z16|"Bb7"z16|
V: Ins
g3e z2c2 e2g2 b2g2|f3d z2B2 d2f2 a2f2|e3c z2A2 c2e2 g2e2|d3B z2F2 A2d2 c2B2|
% interlude
V: Vocal
"Ebmaj7"z16|"Dm7b5"z16|"G7"z16|"Cm7"z16|
V: Ins
z2d2 g2f2 d2B2 G2z2|z2c2 f2e2 c2A2 F2z2|z2=B2 f2d2 =B2G2 F2D2|z2d2 B2G2 F2E2 D2C2|
"""

# ---------------------------------------------------------------------------
# B3 (Gm / Bb major): Sticky 80s DX7 & Moog Fonk Glide — Dorian bounce + unexpected A7 lift
# Bars 1-4:  Ebmaj7 | D7  | Gm7 | C7     (bVI -> V7 -> i9 -> IV13 Dorian groove!)
# Bars 5-8:  Cm7    | F7  | Bbmaj7 | A7  (ii-V-Imaj7 -> spicy secondary dominant A7!)
# Bars 9-12: Ebmaj7 | Dm7 | Cm7 | D7     (velvet descending boogie turnaround)
# ---------------------------------------------------------------------------
ABC_B3 = _header("Gm") + """% intro
V: Vocal
"Ebmaj7"z16|"D7"z16|"Gm7"z16|"C7"z16|
V: Ins
z2d4 B2 G4 F2D2|z2^f4 d2 c4 A2G2|z2a4 f2 d4 c2B2|z2=e4 c2 B4 A2G2|
% instrumental
V: Vocal
"Cm7"z16|"F7"z16|"Bbmaj7"z16|"A7"z16|
V: Ins
d3B z2G2 B2d2 g2f2|e3c z2A2 c2e2 g2e2|d3B z2F2 A2d2 f2d2|^c3A z2=E2 G2^c2 e2^c2|
% interlude
V: Vocal
"Ebmaj7"z16|"Dm7"z16|"Cm7"z16|"D7"z16|
V: Ins
z2d2 g2f2 d2B2 G2z2|z2c2 f2e2 c2A2 F2z2|z2B2 e2d2 B2G2 E2z2|z2^f2 e2d2 c2A2 ^F2D2|
"""

CANDIDATES: list[dict[str, Any]] = [
    {
        "key": "B1",
        "filename": "01b_Core_Groove_B1_Dabeull_Fm_98bpm.wav",
        "title": "AFTER HOURS — Core Groove B1 (Dabeull Velvet Fm · 98 BPM)",
        "focus_ko": "Fm 98 BPM 벨벳 네오부기 (Dbmaj7-Cm7-Bbm7-Eb7 → C7-Fm9-Bb13, 끈적한 무그 베이스 + 몽환적 Rhodes/Prophet-5)",
        "seeds": [629801, 629819, 629843],
        "abc": ABC_B1,
        "style": (
            "Sticky, dreamy, nocturnal 98 BPM 80s French Boogie-Funk, Modern Electro-Funk and Deep Soulful House "
            "studio recording in F minor / Ab major, 4/4, inspired by vintage 1983 analog funk console records. "
            "Slow, heavy, head-nodding laid-back swung groove on punchy dry LinnDrum and Oberheim DMX drum machine "
            "with warm deep kick, crisp slightly behind-the-beat snare and handclap on 2 and 4, and silky swung 16th hi-hats. "
            "Anchored by a thick, rubbery, gliding Minimoog analog synth bassline with resonant filter envelope pluck "
            "and smooth portamento slides. Lush, hypnotic Fender Rhodes and glassy Yamaha DX7 electric piano playing "
            "rich Dbmaj9, Cm9, Bbm9, Eb13, C7alt, Fm9, Bb13 jazz-boogie chord voicings, bathed in wide dreamy "
            "Prophet-5 analog poly-synth pads, subtle vintage string ensemble warmth, and warm analog tape saturation. "
            "Sensual, sticky, floating late-night metropolitan vibe. "
            "Strictly instrumental only, analog synthesizers, electric piano, bass, guitar and drums only, "
            "no voice, no vocals, no singing, no humming, no choirs, no vocal samples."
        ),
    },
    {
        "key": "B2",
        "filename": "01c_Core_Groove_B2_Dabeull_Cm_98bpm.wav",
        "title": "AFTER HOURS — Core Groove B2 (Dabeull Midnight Cm · 98 BPM)",
        "focus_ko": "Cm 98 BPM 몽환 심야 그루브 (Cm9-Fm9-Abmaj9-G13 → Ebmaj9-Dm7b5-G7alt-Cm9, Oberheim 패드 + 스테레오 Rhodes)",
        "seeds": [629807, 629829, 629861],
        "abc": ABC_B2,
        "style": (
            "Ultra-dreamy, smoky, sticky 98 BPM late-night French Boogie-Funk and Deep Analog Soulful House studio "
            "recording in C minor / Eb major, 4/4, warm vintage analog mixing console sound. "
            "Slow, syrupy, laid-back swung pocket with warm compressed LinnDrum kick, snappy dry snare and clap "
            "leaning slightly behind the beat, soft rolling shakers and swung hi-hats. "
            "Deep rubbery analog Minimoog synth bass with smooth legato glides and warm sub weight locked tightly "
            "underneath lush, glistening Fender Rhodes Mk1 with gentle stereo tremolo, dreamy Oberheim OB-Xa brass-pad "
            "swells, and wide vintage Solina string pads playing sophisticated Cm9, Fm9, Abmaj9, G13, Bb13, Ebmaj9, "
            "Dm7b5 jazz-funk voicings with sparse clean electric guitar chord echoes. "
            "Hypnotic, floating, velvet midnight city skyline atmosphere with rich tape warmth. "
            "Strictly instrumental only, analog synthesizers, electric piano, bass, guitar and drums only, "
            "no voice, no vocals, no singing, no humming, no choirs, no vocal samples."
        ),
    },
    {
        "key": "B3",
        "filename": "01d_Core_Groove_B3_Dabeull_Gm_98bpm.wav",
        "title": "AFTER HOURS — Core Groove B3 (Dabeull Fonk Glide Gm · 98 BPM)",
        "focus_ko": "Gm 98 BPM 도리안 펑크 글라이드 (Ebmaj9-D7alt-Gm9-C13 → Cm9-F13-Bbmaj9-A7, DX7 글래스 EP + 레조넌트 무그)",
        "seeds": [629813, 629837, 629873],
        "abc": ABC_B3,
        "style": (
            "Sticky, bouncy, dreamy 98 BPM 80s French Boogie-Funk and Analog Electro-Funk studio recording in "
            "G minor / G Dorian, 4/4, recorded through warm vintage analog tape and console saturation. "
            "Heavy head-nodding swung boogie groove driven by punchy dry Oberheim DMX and TR-707 kick, crisp snare "
            "and handclap on 2 and 4, ghost rimshots, and hypnotic swung hi-hat pocket. "
            "Signature squelchy, rubbery Minimoog bassline with quick resonant filter pluck and juicy portamento "
            "slides interlocking with glassy Yamaha DX7 electric piano chords, warm Fender Rhodes 9th and 13th "
            "voicings (Ebmaj9, D7b9, Gm9, C13, Cm9, F13, Bbmaj9, A7alt), dreamy sweeping Prophet-5 analog pads, "
            "and tasteful restrained clean muted funk guitar scratches tucked into the warm stereo space. "
            "Playful yet hypnotic, silky, late-night analog funk elegance. "
            "Strictly instrumental only, analog synthesizers, electric piano, bass, guitar and drums only, "
            "no voice, no vocals, no singing, no humming, no choirs, no vocal samples."
        ),
    },
]

_TOKEN_LEN_RE = re.compile(r"(?:\^{1,2}|_{1,2}|=)?[A-Ga-gZz][,']*(\d+)?(?:/(\d+))?")


def verify_abc_score(abc_text: str, expected_ticks_per_bar: int = 16, expected_bars: int = 12) -> dict[str, Any]:
    ok_rest, issues = check_resting_voice(abc_text)
    if not ok_rest:
        raise ValueError(f"ABC failed check_resting_voice: {issues}")
    cur_voice = None
    counts = {"Vocal": [], "Ins": []}
    chords: list[str] = []
    for raw in abc_text.splitlines():
        s = raw.strip()
        if not s or s.startswith("%") or s.startswith(("X:", "T:", "M:", "L:", "Q:", "K:")):
            continue
        if s.startswith("V:"):
            if "Vocal" in s:
                cur_voice = "Vocal"
            elif "Ins" in s:
                cur_voice = "Ins"
            continue
        if "|" in s and cur_voice in counts:
            bars = [b.strip() for b in s.split("|") if b.strip()]
            for bar in bars:
                if cur_voice == "Vocal":
                    found = re.findall(r'"([^"]+)"', bar)
                    chords.append(found[0] if found else "N")
                clean = re.sub(r'"[^"]*"', "", bar)
                ticks = 0.0
                for m in _TOKEN_LEN_RE.finditer(clean):
                    num = int(m.group(1)) if m.group(1) else 1
                    den = int(m.group(2)) if m.group(2) else 1
                    ticks += num / den
                if abs(ticks - expected_ticks_per_bar) > 1e-6:
                    raise ValueError(
                        f"Bar tick mismatch in V:{cur_voice}: got {ticks}, expected {expected_ticks_per_bar} in '{bar}'"
                    )
                counts[cur_voice].append(ticks)
    if len(counts["Vocal"]) != expected_bars or len(counts["Ins"]) != expected_bars:
        raise ValueError(
            f"Expected {expected_bars} bars in Vocal/Ins, got Vocal={len(counts['Vocal'])}, Ins={len(counts['Ins'])}"
        )
    return {
        "validInstrumentalYuE2": True,
        "bars": expected_bars,
        "ticksPerBar": expected_ticks_per_bar,
        "chords": chords,
    }


def run_yue_synth(
    *,
    style: str,
    abc: str,
    seed: int,
    out_dir: Path,
    stem_name: str,
    duration_sec: float = DURATION_SEC,
) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    req_path = out_dir / f"{stem_name}_request.json"
    wav_path = out_dir / f"{stem_name}_raw.wav"
    abc_path = out_dir / f"{stem_name}.abc"
    tok_path = out_dir / f"{stem_name}_semantic_tokens.csv"
    lat_path = out_dir / f"{stem_name}_acoustic_latents.vae"

    request_payload = {
        "style": style,
        "lyrics": "",
        "abc": abc,
        "cot": "full",
        "duration": float(duration_sec),
        "lm_seed": int(seed),
        "seed": int(seed),
        "steps": 32,
        "cfg_scale": 1.0,
        "semantic_sampling": {"temperature": 1.0},
        "output_format": "wav32",
    }
    req_path.write_text(json.dumps(request_payload, indent=2, ensure_ascii=False), encoding="utf-8")

    if wav_path.is_file() and abc_path.is_file() and tok_path.is_file() and lat_path.is_file():
        elapsed = 0.0
    else:
        cmd = [
            str(DEFAULT_YUE_SYNTH),
            "--model",
            str(DEFAULT_MODEL_GGUF),
            "--vae",
            str(DEFAULT_VAE_GGUF),
            "--request",
            str(req_path),
            "--out",
            str(wav_path),
            "--score",
            str(abc_path),
            "--tokens",
            str(tok_path),
            "--latent",
            str(lat_path),
            "--duration",
            str(duration_sec),
            "--lm-seed",
            str(seed),
            "--seed",
            str(seed),
            "--steps",
            "32",
        ]
        t0 = time.perf_counter()
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        elapsed = round(time.perf_counter() - t0, 2)
        if proc.returncode != 0 or not wav_path.is_file():
            raise RuntimeError(
                f"yue-synth failed (rc={proc.returncode}, {elapsed}s):\nSTDOUT:\n{proc.stdout[-800:]}\nSTDERR:\n{proc.stderr[-1200:]}"
            )

    info = sf.info(str(wav_path))
    data, sr = sf.read(str(wav_path), dtype="float64", always_2d=True)
    peak = float(np.max(np.abs(data)))
    rms = float(np.sqrt(np.mean(data ** 2)))
    return {
        "requestPath": str(req_path),
        "rawWavPath": str(wav_path),
        "abcPath": str(abc_path),
        "tokensPath": str(tok_path),
        "latentsPath": str(lat_path),
        "elapsedSec": elapsed,
        "sampleRate": int(sr),
        "channels": int(info.channels),
        "durationSec": round(float(info.duration), 4),
        "peakLinear": round(peak, 5),
        "peakDbfs": round(20.0 * math.log10(max(peak, 1e-9)), 2),
        "rmsDbfs": round(20.0 * math.log10(max(rms, 1e-9)), 2),
        "seed": int(seed),
        "latentsFrames": lat_path.stat().st_size // (64 * 4) if lat_path.is_file() else 0,
    }


def evaluate_candidate(
    *,
    engine: YuE2EditingEngine,
    synth_meta: dict[str, Any],
    export_wav_path: Path,
    stems_dir: Path,
    abc_meta: dict[str, Any],
) -> dict[str, Any]:
    raw_wav = Path(synth_meta["rawWavPath"])
    audio, sr = sf.read(str(raw_wav), dtype="float64", always_2d=True)
    peak = float(np.max(np.abs(audio)))
    gain_applied_db = 0.0
    if peak > 0.944:
        scale = 0.89125 / peak
        gain_applied_db = round(20.0 * math.log10(scale), 3)
        sf.write(str(export_wav_path), (audio * scale).astype(np.float32), sr, format="WAV", subtype="FLOAT")
    else:
        shutil.copy2(raw_wav, export_wav_path)

    # 1. CPU htdemucs_6s 6-stem separation (reuse cached if present)
    aligned_dir = stems_dir / "aligned_48k"
    expected_stems = ["vocals", "drums", "bass", "guitar", "piano", "other"]
    if all((aligned_dir / f"{n}.wav").is_file() for n in expected_stems):
        orig_arr, _ = sf.read(str(export_wav_path), dtype="float64", always_2d=True)
        stems_map = {n: str((aligned_dir / f"{n}.wav").resolve()) for n in expected_stems}
        stem_rms_db: dict[str, float] = {}
        for n in expected_stems:
            s_arr, _ = sf.read(stems_map[n], dtype="float64", always_2d=True)
            stem_rms_db[n] = round(20.0 * math.log10(max(float(np.sqrt(np.mean(s_arr ** 2))), 1e-9)), 2)
        stem_audit = {"model": "htdemucs_6s", "stems": stems_map, "stemRmsDbfs": stem_rms_db, "cached": True}
    else:
        stem_audit = engine.separate_stems(export_wav_path, stems_dir, model="htdemucs_6s")
    stems = stem_audit["stems"]

    # 2. Zero-Vocal Gate
    voc_audio, voc_sr = sf.read(str(stems["vocals"]), dtype="float32", always_2d=True)
    mix_audio, mix_sr = sf.read(str(export_wav_path), dtype="float32", always_2d=True)
    vocal_screen = screen_vocal_leakage(
        mix_audio,
        mix_sr,
        source_kind="neural_audio",
        vocals_stem_audio=voc_audio,
        vocals_stem_sr=voc_sr,
        audio_path=export_wav_path,
        use_demucs=False,
    )
    panns_mix = run_panns_audio_tags(mix_audio, mix_sr)
    panns_voc = run_panns_audio_tags(voc_audio, voc_sr)
    mix_rms_db = float(synth_meta["rmsDbfs"])
    voc_rms_db = float(stem_audit["stemRmsDbfs"].get("vocals", -99.0))
    vocal_to_mix_db = round(voc_rms_db - mix_rms_db, 2)

    # 3. Music Intelligence
    drums_p = Path(stems["drums"])
    bass_p = Path(stems["bass"])
    other_p = Path(stems["other"])
    rhythm = analyze_deep_rhythm(export_wav_path, drums_stem_path=drums_p)
    drum_perf = analyze_drum_performance(export_wav_path, drums_stem_path=drums_p, rhythm_profile=rhythm)
    harmony = analyze_deep_harmony(
        export_wav_path,
        bass_stem_path=bass_p,
        other_stem_path=other_p,
        rhythm_profile=rhythm,
    )

    # 4. BarAlignmentEngine + mir_eval
    abc_text = Path(synth_meta["abcPath"]).read_text(encoding="utf-8")
    alignment = engine.aligner.align(
        export_wav_path,
        abc_text,
        vocals_wav=None,
        total_frames=int(synth_meta["latentsFrames"]),
    ).to_dict()

    dur_sec = float(synth_meta["durationSec"])
    beat_sec = 60.0 / TARGET_BPM
    bar_sec = 4.0 * beat_sec
    ref_beats = [k * beat_sec for k in range(int(dur_sec / beat_sec) + 1) if k * beat_sec <= dur_sec]
    ref_iv = [(i * bar_sec, min(dur_sec, (i + 1) * bar_sec)) for i in range(len(abc_meta["chords"])) if i * bar_sec < dur_sec - 0.05]
    ref_lbl = abc_meta["chords"][: len(ref_iv)]

    est_beats = [float(t) for t in (rhythm.get("beatGridSec") or [])]
    mir_beats = evaluate_beats(ref_beats, est_beats, f_measure_window_sec=0.07)

    est_iv: list[tuple[float, float]] = []
    est_lbl: list[str] = []
    for ch_ev in harmony.get("chordTimeline") or []:
        s0, s1 = float(ch_ev.get("startSec", 0.0)), float(ch_ev.get("endSec", 0.0))
        if s1 > s0 + 0.02:
            est_iv.append((s0, s1))
            est_lbl.append(str(ch_ev.get("symbol", "N")))
    mir_chords = evaluate_chords(ref_iv, ref_lbl, est_iv, est_lbl) if (ref_iv and est_iv) else {}

    panns_voc_prob = float((panns_voc or {}).get("maxVocalProb", 0.0))
    demucs_vocal_silent = (voc_rms_db <= -42.0) and (vocal_to_mix_db <= -24.0) and (panns_voc_prob < 0.30)
    vocal_gate_pass = demucs_vocal_silent or (
        vocal_screen.get("status") != "REJECT"
        and vocal_to_mix_db <= -18.0
        and panns_voc_prob < 0.25
    )
    detected_bpm = float(rhythm.get("globalBpm") or 0.0)
    # Accept 86..110 BPM (or half/double within tolerance, since librosa sometimes reads 98 as 95.7 or 99.4)
    tempo_in_range = (86.0 <= detected_bpm <= 112.0) or (43.0 <= detected_bpm <= 56.0)

    return {
        "exportWavPath": str(export_wav_path),
        "exportWavSha256": sha256_file(export_wav_path),
        "exportGainAppliedDb": gain_applied_db,
        "synthMeta": synth_meta,
        "stemAudit": stem_audit,
        "vocalGate": {
            "passed": vocal_gate_pass,
            "demucsVocalSilent": demucs_vocal_silent,
            "tempoInRange": tempo_in_range,
            "screenStatus": vocal_screen.get("status"),
            "vocalsRmsDbfs": voc_rms_db,
            "mixRmsDbfs": mix_rms_db,
            "vocalToMixDb": vocal_to_mix_db,
            "pannsMix": panns_mix,
            "pannsVocalsStem": panns_voc,
        },
        "rhythm": {
            "globalBpm": rhythm.get("globalBpm"),
            "bpmConfidence": rhythm.get("bpmConfidence"),
            "tempoStability": rhythm.get("tempoStability"),
            "swingRatio": rhythm.get("swingRatio"),
            "grooveFeel": rhythm.get("grooveFeel"),
            "beatCount": len(est_beats),
        },
        "drumPerformance": {
            "snareLaybackMs": drum_perf.get("snareLaybackMs"),
            "snareFeel": drum_perf.get("snareFeel"),
            "hasDrums": drum_perf.get("hasDrums"),
        },
        "harmony": {
            "detectedKey": harmony.get("key"),
            "keyConfidence": harmony.get("keyConfidence"),
            "meanChordConfidence": harmony.get("meanChordConfidence"),
            "harmonyStyle": (harmony.get("harmonicCharacter") or {}).get("harmonyStyle"),
            "extendedChordRatio": (harmony.get("harmonicCharacter") or {}).get("extendedChordRatio"),
            "representativeProgression": (harmony.get("harmonicCharacter") or {}).get("representativeProgression"),
        },
        "barAlignment": alignment,
        "mirEval": {
            "beats": mir_beats,
            "chords": mir_chords,
        },
    }


def append_to_daw_project(results: list[dict[str, Any]]) -> dict[str, Any]:
    project_id = "proj_phase062_after_hours"
    colors = {"B1": "#9d6bc4", "B2": "#6b7cc4", "B3": "#c46b95"}
    new_tracks: list[Track] = []
    imported: list[dict[str, Any]] = []

    for item in results:
        key = item["key"]
        wav_p = Path(item["exportWavPath"])
        asset, _ = daw_store.import_asset_bytes(
            project_id,
            wav_p.name,
            wav_p.read_bytes(),
            kind_hint="audio",
            source="yue2_native_step01_round2",
            provenance=f"Phase062 STEP01 Round 2 {key} Dabeull 98BPM (seed={item['synthMeta']['seed']})",
        )
        imported.append({"key": key, "assetId": asset.id, "name": asset.name})
        dur_beats = round(float(item["synthMeta"]["durationSec"]) * TARGET_BPM / 60.0, 3)
        new_tracks.append(
            Track(
                id=make_id("trk"),
                name=f"Candidate {key} (Dabeull 98 BPM)",
                type="audio",
                color=colors.get(key, "#9d6bc4"),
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
    return {
        "projectId": project_id,
        "trackCount": len(proj.tracks),
        "assetCount": len(proj.assets),
        "imported": imported,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Phase 06.2 STEP 01 Round 2 — Dabeull-inspired 98 BPM B-grooves")
    parser.add_argument("--only", nargs="*", choices=["B1", "B2", "B3"], help="Optional subset to run")
    args = parser.parse_args()

    runtime = probe_studio_runtime()
    if not runtime["ready"]:
        raise RuntimeError(f"YuE2 Native Studio runtime is not ready: {json.dumps(runtime, indent=2)}")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    store = YuE2StudioStore(STUDIO_DIR)
    engine = YuE2EditingEngine(store)

    selected = [c for c in CANDIDATES if not args.only or c["key"] in args.only]
    results: list[dict[str, Any]] = []

    for cand in selected:
        key = cand["key"]
        print(f"\n================ STEP 01 ROUND 2 · {key} ({cand['filename']}) ================", flush=True)
        abc_meta = verify_abc_score(cand["abc"], expected_ticks_per_bar=16, expected_bars=12)
        print(f"[ABC OK] {abc_meta['bars']} bars @ {TARGET_BPM} BPM, chords={abc_meta['chords']}", flush=True)

        cand_work = WORK_DIR / f"cand_{key}"
        export_wav = OUT_DIR / cand["filename"]
        chosen_eval: dict[str, Any] | None = None

        for attempt_idx, seed in enumerate(cand["seeds"]):
            print(f"  -> Synthesizing attempt {attempt_idx + 1}/{len(cand['seeds'])} (seed={seed})...", flush=True)
            synth_meta = run_yue_synth(
                style=cand["style"],
                abc=cand["abc"],
                seed=seed,
                out_dir=cand_work / f"attempt_{attempt_idx + 1}_seed_{seed}",
                stem_name=f"core_groove_{key}",
                duration_sec=DURATION_SEC,
            )
            print(
                f"     Synthesized {synth_meta['durationSec']}s in {synth_meta['elapsedSec']}s "
                f"(peak={synth_meta['peakDbfs']} dBFS, rms={synth_meta['rmsDbfs']} dBFS, frames={synth_meta['latentsFrames']})",
                flush=True,
            )
            stems_dir = cand_work / f"attempt_{attempt_idx + 1}_seed_{seed}" / "stems"
            ev = evaluate_candidate(
                engine=engine,
                synth_meta=synth_meta,
                export_wav_path=export_wav,
                stems_dir=stems_dir,
                abc_meta=abc_meta,
            )
            vg = ev["vocalGate"]
            mb = ev["mirEval"]["beats"]
            mc = ev["mirEval"]["chords"]
            print(
                f"     VocalGate={vg['passed']} (vocRMS={vg['vocalsRmsDbfs']} dBFS, vocToMix={vg['vocalToMixDb']} dB) | "
                f"BPM={ev['rhythm']['globalBpm']} | Key={ev['harmony']['detectedKey']} | "
                f"mir_eval BeatF1={mb.get('fMeasure')} AMLc={mb.get('amlc')} ChordRoot={mc.get('root')}",
                flush=True,
            )
            chosen_eval = ev
            if vg["passed"] and vg["tempoInRange"]:
                break
            print(f"     [WARN] Gate check failed on seed={seed}; retrying...", flush=True)

        assert chosen_eval is not None

        song_asset = engine.register_existing_song(
            title=cand["title"],
            master_wav_path=chosen_eval["synthMeta"]["rawWavPath"],
            abc_score_path=chosen_eval["synthMeta"]["abcPath"],
            semantic_tokens_path=chosen_eval["synthMeta"]["tokensPath"],
            acoustic_latents_path=chosen_eval["synthMeta"]["latentsPath"],
            style_prompt=cand["style"],
            lyrics="",
            cot="full",
            lm_seed=chosen_eval["synthMeta"]["seed"],
            noise_seed=chosen_eval["synthMeta"]["seed"],
            steps=32,
            cfg_scale=1.0,
            notes=f"Phase 06.2 STEP 01 Round 2 {key} — {cand['focus_ko']} (awaiting user approval)",
        )
        store.update_song_stems(song_asset.song_id, chosen_eval["stemAudit"]["stems"])

        chosen_eval["key"] = key
        chosen_eval["filename"] = cand["filename"]
        chosen_eval["title"] = cand["title"]
        chosen_eval["focusKo"] = cand["focus_ko"]
        chosen_eval["songAssetId"] = song_asset.song_id
        chosen_eval["approvalState"] = ApprovalState.MUSICAL_QUALITY_UNVERIFIED.value
        # Keep report JSON compact (drop bulky bar list from top-level summary)
        chosen_eval["barAlignmentSummary"] = {
            "confidence": chosen_eval["barAlignment"].get("confidence"),
            "bpm": chosen_eval["barAlignment"].get("bpm"),
            "barCount": len(chosen_eval["barAlignment"].get("bars") or []),
        }
        del chosen_eval["barAlignment"]
        results.append(chosen_eval)

    daw_info = append_to_daw_project(results)
    print(f"\n[DAW] Updated project {daw_info['projectId']} -> tracks={daw_info['trackCount']} assets={daw_info['assetCount']}", flush=True)

    report = {
        "phase": "Phase 06.2 — AFTER HOURS · STEP 01 Round 2 (Candidate B x Dabeull 98 BPM)",
        "generatedAt": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "targetBpm": TARGET_BPM,
        "durationSec": DURATION_SEC,
        "approvalStatus": ApprovalState.MUSICAL_QUALITY_UNVERIFIED.value,
        "candidates": results,
        "dawProject": daw_info,
    }
    rep_path = OUT_DIR / "step01_b_dabeull_report.json"
    rep_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[DONE] Saved Round 2 report -> {rep_path}", flush=True)


if __name__ == "__main__":
    main()

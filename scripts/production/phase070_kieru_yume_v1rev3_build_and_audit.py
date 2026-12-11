#!/usr/bin/env python3
"""〈消えゆく夢を抱いて〉 v1-Rev3 — Pure Native Electric Guitar Lingering Outro (ZERO Piano, ZERO Fake FX).

User feedback on `v1-Rev2`:
  "아니마지막에 이상하잖아 뚝끊긴다고 그냥 뒤에 피아노없애고 여운가지게 기타로 마무리해
   길게빼가지고 천천히 줄어들게한다던지 ... 아니면 통기타로 바꾸던가 이상하다니까? 효과주면줄수록"

Strict Phase 08 Surgical Fix (preserves 100% of `v1-Rev2`'s beloved song, melody, singer, band,
1-bar V2->Pre2 breath, and uniform `1.036x` relaxed breathing; replaces ONLY the ending):
  - DROPS the pasted piano/Rhodes clip (`s7701`) and ALL artificial reverb-mist/pad FX completely!
  - Attaches the native YuE2 continuation `s7802` (`[16.28s..45.50s]`, generated directly from
    `s7604[48.64s..64.92s]`'s own semantic tokens) right onto `s7604[64.92s]` with a transparent 25ms
    phase-matched cosine stitch + exact RMS level match:
      * 16.28s..19.5s: Organic 2.5s solo guitar breakdown right out of the climax crash
      * 19.5s..33.4s : Final soaring high-octave psychedelic guitar climax with live full band
      * 33.4s..41.0s : Band organically resolves — drums & bass decay naturally to `-68 dB` on their own
      * 34.8s..45.5s : Lone clean reverberant electric guitar arpeggio (bookending the `s7101` Intro!)
                       with ZERO vocals (`-68 dB`), ZERO piano (`-68 dB`), ZERO drums (`-68 dB`),
                       tapering smoothly via a pure clean studio console fader decrescendo over the final 8.5s
                       (ZERO added reverb, ZERO added filter, ZERO artificial effects!).
  - Runs ONE uniform `Signalsmith Stretch` (`time_factor=1.036`, `semitones=0.0`) across the entire
    continuous song (`0:00..end`) + pure linear mastering (`-1.20 dBFS`, ZERO `tanh`), finishing at
    `~5:35.0` (still shorter than Hwal Hwal `5:37.4`!).
"""
from __future__ import annotations

import hashlib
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

from engine.dsp.signalsmith_stretch import stretch_wav_offline
from engine.production_intelligence import (
    audit_audio_dynamic_arc,
    describe_vocal_asset_honesty,
    evaluate_production_quality_gate_v2,
    evaluate_vocal_compatibility_gate,
)

REV_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev"
REV3_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev3"
WORK_DIR = REV3_DIR / "work"
FINAL_DIR = REV3_DIR / "final_master"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/kieru_yume_v1rev3_final")
for d in (REV3_DIR, WORK_DIR, FINAL_DIR, AUD_DIR):
    d.mkdir(parents=True, exist_ok=True)

S2_REV_FULL = REV_DIR / "02_stage2_interlude_v2_huge_ch2_bridge/kieru_v1rev_s2_A_cfg120_s7501_full.wav"
V1REV_INST_BED = REV_DIR / "Kieru_Yume_wo_Daite_Phase07_v1Rev_Master_Instrumental_Bed.wav"
S3A_SOLO_WAV = REV_DIR / "03_stage3a_explosive_guitar_solo/kieru_v1rev_s3a_puresolo_D_cfg18_s7604.wav"
S3C_OUTRO_WAV = REV3_DIR / "01_native_guitar_outro_candidates/kieru_v1rev3_outro_B_elec_linger_cfg140_s7802.wav"

SEAM_V2_PRE2_BREATH = 171.65
BREATH_BAR_START = 168.55
BREATH_BAR_END = 171.65
BRIDGE_EXIT_ORIG = 241.20
SOLO_PREFIX_DUR = 16.00
SOLO_HANDOFF_SEC = 64.92     # Exact `s7604` handoff into native `s7802` continuation
OUTRO_PREFIX_SEC = 16.28     # Matching `s7802` prefix end (48.64..64.92 = 16.28s)
OUTRO_CLEAN_END_SEC = 45.50  # 100% zero-vocal cutoff (vocal breath does not begin until 45.65s!)
TIME_RELAX_FACTOR = 1.036
BPM_RELAXED = 76.0 / TIME_RELAX_FACTOR  # ~73.36 BPM


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def check_seam_click(arr: np.ndarray, sr: int, seam_sec: float) -> dict:
    idx = int(round(seam_sec * sr))
    w = int(0.025 * sr)
    local = arr[max(1, idx - w) : min(len(arr), idx + w)]
    base = arr[max(1, idx - int(0.6 * sr)) : max(2, idx - int(0.05 * sr))]
    max_d = float(np.max(np.abs(np.diff(local, axis=0))))
    base_d = float(np.max(np.abs(np.diff(base, axis=0)))) + 1e-9
    ratio = max_d / base_d
    return {
        "seamSec": round(seam_sec, 3),
        "maxSampleDeltaAtSeam": round(max_d, 5),
        "baselineMaxSampleDelta": round(base_d, 5),
        "deltaRatio": round(ratio, 3),
        "clickFree": bool(ratio < 3.5),
    }


def build_v1rev3_master(out_wav: Path) -> dict:
    s2_full, sr = sf.read(str(S2_REV_FULL), dtype="float64", always_2d=True)
    inst_bed, sr_i = sf.read(str(V1REV_INST_BED), dtype="float64", always_2d=True)
    s3a, sr3a = sf.read(str(S3A_SOLO_WAV), dtype="float64", always_2d=True)
    s3c, sr3c = sf.read(str(S3C_OUTRO_WAV), dtype="float64", always_2d=True)
    assert sr == sr_i == sr3a == sr3c == 48000

    # --- STEP 1: Identical `v1-Rev2` 1-bar vocal-free instrumental breath at 171.65s (V2 -> Pre2) ---
    i0 = int(round(BREATH_BAR_START * sr))
    i1 = int(round(BREATH_BAR_END * sr))
    cut_n = int(round(SEAM_V2_PRE2_BREATH * sr))
    b_end_orig = int(round(BRIDGE_EXIT_ORIG * sr))
    xf_b = int(round(0.030 * sr))

    bar_inst = inst_bed[i0:i1].copy()
    ref_rms = float(np.sqrt(np.mean(s2_full[cut_n - int(0.4 * sr) : cut_n] ** 2) + 1e-12))
    bar_rms = float(np.sqrt(np.mean(bar_inst[-int(0.4 * sr) :] ** 2) + 1e-12))
    g_bar = float(np.clip(ref_rms / max(bar_rms, 1e-9), 0.75, 1.35))
    bar_inst = bar_inst * g_bar

    t_b = np.linspace(0.0, 0.5 * np.pi, xf_b)[:, None]
    body_with_breath = np.vstack([
        s2_full[: cut_n - xf_b],
        s2_full[cut_n - xf_b : cut_n] * np.cos(t_b) + bar_inst[:xf_b] * np.sin(t_b),
        bar_inst[xf_b : len(bar_inst) - xf_b],
        bar_inst[-xf_b:] * np.cos(t_b) + s2_full[cut_n : cut_n + xf_b] * np.sin(t_b),
        s2_full[cut_n + xf_b : b_end_orig],
    ])
    breath_added_sec = (len(body_with_breath) - b_end_orig) / float(sr)
    bridge_exit_new = len(body_with_breath) / float(sr)

    # --- STEP 2: Attach `s7604` Explosive Solo [16.00..64.92s] identically to `v1-Rev2` ---
    solo_s = int(round(SOLO_PREFIX_DUR * sr))
    solo_e = int(round(SOLO_HANDOFF_SEC * sr))
    xf_s = int(round(0.020 * sr))

    solo_body_rms = float(np.sqrt(np.mean(s3a[solo_s:solo_e] ** 2) + 1e-12))
    ch2_rms = float(np.sqrt(np.mean(s2_full[int(188 * sr) : int(214 * sr)] ** 2) + 1e-12))
    g_solo = float(np.clip((ch2_rms * 10.0 ** (1.2 / 20.0)) / max(solo_body_rms, 1e-9), 0.65, 0.88))

    t_s = np.linspace(0.0, 0.5 * np.pi, xf_s)[:, None]
    blend_solo = body_with_breath[-xf_s:] * np.cos(t_s) + (s3a[solo_s - xf_s : solo_s] * g_solo) * np.sin(t_s)
    through_solo = np.vstack([body_with_breath[:-xf_s], blend_solo, s3a[solo_s:solo_e] * g_solo])
    seam_solo_to_outro_unrel = len(through_solo) / float(sr)

    # --- STEP 3: Attach Native YuE2 Guitar Outro `s7802` [16.28..45.50s] (ZERO piano, ZERO added FX!) ---
    # Exact RMS match between `s7604`'s final 8s (scaled by g_solo) and `s7802`'s matching 8s prefix
    out_s = int(round(OUTRO_PREFIX_SEC * sr))
    out_e = int(round(OUTRO_CLEAN_END_SEC * sr))
    xf_o = int(round(0.025 * sr))

    ref_solo_tail_rms = float(np.sqrt(np.mean((s3a[solo_e - int(8 * sr) : solo_e] * g_solo) ** 2) + 1e-12))
    out_pref_rms = float(np.sqrt(np.mean(s3c[out_s - int(8 * sr) : out_s] ** 2) + 1e-12))
    g_outro_cont = float(np.clip(ref_solo_tail_rms / max(out_pref_rms, 1e-9), 0.70, 1.30))

    t_o = np.linspace(0.0, 0.5 * np.pi, xf_o)[:, None]
    blend_outro = (
        through_solo[-xf_o:] * np.cos(t_o)
        + (s3c[out_s - xf_o : out_s] * g_outro_cont) * np.sin(t_o)
    )
    full_unrelaxed = np.vstack([through_solo[:-xf_o], blend_outro, s3c[out_s:out_e] * g_outro_cont])

    # --- STEP 4: Gentle uniform pitch-preserving breathing relaxation (`time_factor=1.036`) over ENTIRE song ---
    pre_wav = WORK_DIR / "v1rev3_full_pre_relax.wav"
    rel_wav = WORK_DIR / "v1rev3_full_relaxed_1036.wav"
    sf.write(str(pre_wav), full_unrelaxed.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    st_res = stretch_wav_offline(pre_wav, rel_wav, time_factor=TIME_RELAX_FACTOR, semitones=0.0)
    print(
        f"  [Signalsmith Breath Relax] factor={TIME_RELAX_FACTOR} -> "
        f"dur={st_res.input_duration_sec:.2f}s->{st_res.actual_duration_sec:.2f}s "
        f"phaseCorr={st_res.stereo_phase_corr}",
        flush=True,
    )
    full, sr_r = sf.read(str(rel_wav), dtype="float64", always_2d=True)
    assert sr_r == sr

    # --- STEP 5: Pure Studio Console Fader Fade-Out ONLY (last 8.8s of lone clean electric guitar arpeggio) ---
    # ZERO reverb added, ZERO filter added, ZERO pad added — pure organic lingering guitar tapering slowly to silence!
    fade_sec = 8.8
    fade_n = int(round(fade_sec * sr))
    fade_curve = (0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, fade_n)))) ** 1.45
    full[-fade_n:] *= fade_curve[:, None]
    # Append 1.0s clean digital silence tail for graceful player stop
    full = np.vstack([full, np.zeros((int(round(1.0 * sr)), 2), dtype=np.float64)])

    # --- STEP 6: Pure Linear Clean Mastering (24 Hz DC filter + scalar headroom to -1.20 dBFS, ZERO tanh!) ---
    sos_dc = signal.butter(2, 24.0, btype="highpass", fs=sr, output="sos")
    full = signal.sosfiltfilt(sos_dc, full, axis=0)
    pk = float(np.max(np.abs(full)))
    target_pk = 10.0 ** (-1.20 / 20.0)
    lin_gain = target_pk / max(pk, 1e-9)
    full = full * lin_gain

    sf.write(str(out_wav), full.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    dur = len(full) / float(sr)
    sc = TIME_RELAX_FACTOR
    # Exact natural band-drop & lone clean guitar outro start inside s7802 (~34.5s -> 18.22s after seam)
    clean_guitar_outro_start = (seam_solo_to_outro_unrel + (34.50 - OUTRO_PREFIX_SEC)) * sc
    return {
        "path": str(out_wav),
        "durationSec": round(dur, 3),
        "sampleRate": sr,
        "peakLinear": round(float(np.max(np.abs(full))), 5),
        "peakDbfs": round(20.0 * np.log10(float(np.max(np.abs(full)))), 2),
        "timeRelaxFactor": TIME_RELAX_FACTOR,
        "relaxedEffectiveBpm": round(BPM_RELAXED, 2),
        "breathBarDurationSec": round(breath_added_sec, 3),
        "soloGainMatch": round(g_solo, 5),
        "outroContinuationGainMatch": round(g_outro_cont, 5),
        "pureConsoleFadeSec": fade_sec,
        "linearHeadroomGain": round(lin_gain, 5),
        "signalsmithPhaseCorr": st_res.stereo_phase_corr,
        "landmarksSec": {
            "seam1_intro_to_v1": round(36.12 * sc, 3),
            "seam2_ch1_to_v2": round(138.00 * sc, 3),
            "breath_bar_start": round(SEAM_V2_PRE2_BREATH * sc, 3),
            "breath_bar_end": round((SEAM_V2_PRE2_BREATH + breath_added_sec) * sc, 3),
            "seam3_bridge_to_solo": round(bridge_exit_new * sc, 3),
            "seam4_solo_to_native_outro_cont": round(seam_solo_to_outro_unrel * sc, 3),
            "clean_guitar_outro_natural_entry": round(clean_guitar_outro_start, 3),
        },
        "sha256": sha256_file(out_wav),
    }


def make_audition_slices(wav_path: Path, lm: dict) -> list[str]:
    dur = sf.info(str(wav_path)).duration
    s4 = lm["seam4_solo_to_native_outro_cont"]
    windows = [
        ("01_275_end_SOLO_CLIMAX_TO_PURE_GUITAR_OUTRO", max(0.0, s4 - 28.0), max(10.0, dur - max(0.0, s4 - 28.0))),
        ("02_310_end_CLEAN_GUITAR_LINGER_FADEOUT_ZOOM", max(0.0, dur - 26.0), 26.0),
        ("03_154_212s_V2_BREATH_PRE2_CH2_CHECK", max(0.0, lm["breath_bar_start"] - 24.0), 58.0),
    ]
    out = []
    for tag, ss, ln in windows:
        mp3 = AUD_DIR / f"kieru_v1rev3_{tag}.mp3"
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{ss:.2f}", "-t", f"{ln:.2f}",
             "-i", str(wav_path), "-ar", "22050", "-ac", "2", "-b:a", "64k", str(mp3)],
            check=True,
        )
        out.append(str(mp3))
    return out


def main() -> None:
    master_wav = REV3_DIR / "Kieru_Yume_wo_Daite_Phase07_v1Rev3_Master.wav"
    master_copy = FINAL_DIR / "Kieru_Yume_wo_Daite_Phase07_v1Rev3_Master.wav"
    inst_wav = REV3_DIR / "Kieru_Yume_wo_Daite_Phase07_v1Rev3_Master_Instrumental_Bed.wav"
    voc_wav = REV3_DIR / "Kieru_Yume_wo_Daite_Phase07_v1Rev3_Master_Separated_Vocal_NOT_TRUE_DRY.wav"

    print(">>> 1. Building 〈消えゆく夢を抱いて〉 v1-Rev3 (Pure Native Electric Guitar Outro — ZERO Piano, ZERO Fake FX)...", flush=True)
    exp = build_v1rev3_master(master_wav)
    shutil.copy2(master_wav, master_copy)
    lm = exp["landmarksSec"]
    dur = exp["durationSec"]
    print(f"  Master: dur={dur}s ({int(dur//60)}:{dur%60:04.1f}) peak={exp['peakDbfs']}dBFS linGain={exp['linearHeadroomGain']} lm={lm}", flush=True)

    m_arr, sr = sf.read(str(master_wav), dtype="float64", always_2d=True)
    seam_keys = [
        "seam1_intro_to_v1", "seam2_ch1_to_v2", "breath_bar_start",
        "breath_bar_end", "seam3_bridge_to_solo", "seam4_solo_to_native_outro_cont",
    ]
    seams = [check_seam_click(m_arr, sr, lm[k]) for k in seam_keys]
    print("  Seams:", [(s["seamSec"], s["deltaRatio"], s["clickFree"]) for s in seams], flush=True)

    print(">>> 2. Running CPU htdemucs_6s full-song separation & 48 kHz resample...", flush=True)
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

    print(">>> 3. Running Quality Gate V2, Vocal Gate, Crackle Audit & Dynamic Arc...", flush=True)
    ch_bb = ["Ebmaj7", "Dm7", "Cm7", "Bbmaj7"]
    qg = evaluate_production_quality_gate_v2(
        master_wav, expected_bpm=BPM_RELAXED, bar_chords=ch_bb * 28, start_offset_sec=0.10, is_full_mix=True, user_approved=None
    )
    vg = evaluate_vocal_compatibility_gate(
        stems["vocals"][int(lm["seam1_intro_to_v1"] * sr) : int(lm["seam3_bridge_to_solo"] * sr)],
        inst_bed[int(lm["seam1_intro_to_v1"] * sr) : int(lm["seam3_bridge_to_solo"] * sr)],
        sr,
        bpm=BPM_RELAXED,
        bar_chords=ch_bb * 18,
        start_offset_sec=0.10,
    )

    vm = np.mean(stems["vocals"], axis=1)
    sos_hf = signal.butter(4, 6000, btype="highpass", fs=sr, output="sos")
    vhf = signal.sosfiltfilt(sos_hf, vm)
    sc = TIME_RELAX_FACTOR
    br = exp["breathBarDurationSec"] * sc
    crackle_by_sec = {}
    for nm, (t0, t1) in [
        ("verse1", (36.5 * sc, 76.0 * sc)),
        ("pre_chorus1", (76.0 * sc, 102.0 * sc)),
        ("chorus1", (102.0 * sc, 136.0 * sc)),
        ("verse2", (142.0 * sc, 171.5 * sc)),
        ("pre_chorus2", (171.6 * sc + br, 188.0 * sc + br)),
        ("chorus2_huge", (188.0 * sc + br, 215.0 * sc + br)),
        ("bridge_4line", (215.0 * sc + br, 240.0 * sc + br)),
    ]:
        s0, s1 = int(t0 * sr), int(t1 * sr)
        ra = float(np.sqrt(np.mean(vm[s0:s1] ** 2) + 1e-12))
        rh = float(np.sqrt(np.mean(vhf[s0:s1] ** 2) + 1e-12))
        d2 = float(np.percentile(np.abs(np.diff(vm[s0:s1], n=2)), 99.9))
        crackle_by_sec[nm] = {
            "vocRmsDb": round(20 * np.log10(ra), 2),
            "hfToTotDb": round(20 * np.log10(rh / ra), 2),
            "d2CrackleP999": round(d2, 5),
        }

    cg = lm["clean_guitar_outro_natural_entry"]
    sec_windows = {
        "intro_s7101_arpeggio": (0.2, 12.5 * sc),
        "intro_s7101_weeping_theme": (12.5 * sc, 36.12 * sc),
        "verse1_relaxed": (36.5 * sc, 76.0 * sc),
        "pre_chorus1_relaxed": (76.0 * sc, 102.0 * sc),
        "chorus1_explosion": (102.0 * sc, 136.0 * sc),
        "verse2_with_breath": (142.0 * sc, 171.5 * sc + br),
        "pre_chorus2_relaxed": (171.6 * sc + br, 188.0 * sc + br),
        "chorus2_huge_peak": (188.0 * sc + br, 215.0 * sc + br),
        "bridge_4line": (215.0 * sc + br, lm["seam3_bridge_to_solo"] - 0.5),
        "explosive_solo_full": (lm["seam3_bridge_to_solo"] + 0.5, cg - 1.0),
        "pure_guitar_lingering_outro": (cg + 1.0, dur - 2.0),
    }
    section_stems = {}
    for nm, (t0, t1) in sec_windows.items():
        s0, s1 = int(t0 * sr), min(len(m_arr), int(t1 * sr))
        st_db = {
            k: round(20 * np.log10(float(np.sqrt(np.mean(v[s0:s1] ** 2) + 1e-12))), 2)
            for k, v in stems.items()
        }
        section_stems[nm] = {
            "windowSec": [round(t0, 2), round(t1, 2)],
            "mixRmsDbfs": round(20 * np.log10(float(np.sqrt(np.mean(m_arr[s0:s1] ** 2) + 1e-12))), 2),
            "stemsRmsDbfs": st_db,
        }

    dyn = audit_audio_dynamic_arc(m_arr, sr, sec_windows)
    vocal_manifest = describe_vocal_asset_honesty(
        native_full_mix=master_wav,
        instrumental_bed=inst_wav,
        separated_vocal=voc_wav,
        separation_model="htdemucs_6s (CPU, resampled to 48 kHz)",
    )
    aud_mp3s = make_audition_slices(master_wav, lm)

    outro_st = section_stems["pure_guitar_lingering_outro"]["stemsRmsDbfs"]
    solo_st = section_stems["explosive_solo_full"]["stemsRmsDbfs"]
    max_d2 = max(x["d2CrackleP999"] for x in crackle_by_sec.values())

    report = {
        "title": "消えゆく夢を抱いて (Holding Fading Dreams) v1-Rev3 — Pure Native Electric Guitar Lingering Outro (ZERO Piano, ZERO Artificial FX)",
        "parentTrack": str(REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev2/Kieru_Yume_wo_Daite_Phase07_v1Rev2_Master.wav"),
        "surgicalChangeOnly": (
            "Removed the pasted piano/Rhodes outro clip (s7701) and all artificial reverb/pad glue effects; "
            "continued natively out of s7604's own semantic tokens (`s7802`) so the exact same live band reaches its "
            "final soaring climax, drops drums & bass organically to silence, and leaves the lone clean reverberant "
            "electric guitar arpeggio (bookending the Intro!) tapering gracefully via a pure studio console fader fade-out."
        ),
        "v1Rev3Highlights": {
            "durationSec": round(dur, 3),
            "shorterThanHwalHwalSec": round(337.4 - dur, 2),
            "durationReducedVsV1Sec": round(376.88 - dur, 2),
            "maxVocalCrackleD2": round(max_d2, 5),
            "ch1MixDbfs": section_stems["chorus1_explosion"]["mixRmsDbfs"],
            "ch2MixDbfs": section_stems["chorus2_huge_peak"]["mixRmsDbfs"],
            "soloGuitarDbfs": solo_st["guitar"],
            "soloVocalDbfs": solo_st["vocals"],
            "outroGuitarDbfs": outro_st["guitar"],
            "outroPianoDbfs": outro_st["piano"],
            "outroVocalDbfs": outro_st["vocals"],
            "outroDrumsDbfs": outro_st["drums"],
            "allSeamsClickFree": all(s["clickFree"] for s in seams),
        },
        "masterExport": exp,
        "assets": {
            "nativeFullMix": str(master_wav),
            "instrumentalBed": str(inst_wav),
            "separatedVocal": str(voc_wav),
            "vocalHonesty": vocal_manifest,
        },
        "seamClickAudits": seams,
        "vocalCrackleBySection": crackle_by_sec,
        "sectionStemMatrix": section_stems,
        "vocalCompatibilityGate": vg,
        "qualityGateV2": qg,
        "dynamicArc": dyn,
        "auditionMp3s": aud_mp3s,
        "subjectiveStatus": "AGENT_AUDITED_USER_UNVERIFIED",
    }

    audit_json = REPO_ROOT / "docs/production-tests/phase070_data/phase070_kieru_yume_v1rev3_full_song_audit.json"
    audit_json.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    print("\n" + "=" * 78)
    print(f"FINAL v1-Rev3 MASTER: {master_wav}")
    print(f"  Duration     : {dur:.2f}s ({int(dur//60)}:{dur%60:04.1f}) [vs Hwal Hwal 5:37.4 = -{337.4-dur:.1f}s]")
    print(f"  AudioInt     : {qg['pillars']['audioIntegrity']['status']} (peak={exp['peakDbfs']}dBFS, linGain={exp['linearHeadroomGain']})")
    print(f"  RhythmInt    : {qg['pillars']['rhythmIntegrity']['status']} | VocalGate={vg['verdict']} (fit={vg['vocalHarmonyFitPct']}%)")
    print(f"  DynRange     : {dyn['sectionRmsRangeDb']} dB ({dyn['verdict']}) | Ch1={section_stems['chorus1_explosion']['mixRmsDbfs']}dB Ch2={section_stems['chorus2_huge_peak']['mixRmsDbfs']}dB")
    print(f"  VocalCrackle : max_d2={max_d2:.5f} | Ch2 hf/tot={crackle_by_sec['chorus2_huge']['hfToTotDb']}dB")
    print(f"  Solo Full    : guitar={solo_st['guitar']}dB | vocals={solo_st['vocals']}dB")
    print(f"  Guitar Outro : guitar={outro_st['guitar']}dB | piano={outro_st['piano']}dB | vocals={outro_st['vocals']}dB | drums={outro_st['drums']}dB")
    print(f"  All 6 Seams  : {[s['clickFree'] for s in seams]}")
    print(f"  Audition MP3s: {len(aud_mp3s)} slices in {AUD_DIR}")
    print("=" * 78, flush=True)


if __name__ == "__main__":
    main()

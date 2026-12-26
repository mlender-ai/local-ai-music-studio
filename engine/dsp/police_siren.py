"""Physical-Acoustics Police Car Siren Engine (Wail / Yelp / Hi-Lo + Warehouse Space + Kick Sidechain).

Engineered from forensic spectral measurements of real urban police sirens in dark techno
(`Brodinski feat. Louisahhh!!! — Nobody Rules The Streets`, 0:02-0:22 & 4:15-4:28):
  - Fundamental range: ~650-1560 Hz (Wail/Yelp) or key-tuned minor/4th interval (Hi-Lo).
  - Real 100W roof-mounted fiberglass compression-driver PA bullhorn physics:
      * Band-limited harmonic oscillator core (rich controlled H2 -8..-16 dB, H3 -10..-20 dB,
        H4/H5 -16..-28 dB via asymmetric horn-diaphragm soft saturation — NOT a sterile sine wave
        and NOT a buzzy 8-bit square wave).
      * Fiberglass horn throat formant EQ (steep 480 Hz HPF, resonant throat +1150 Hz & nasal
        bark +2350 Hz, smooth 4.5 kHz LPF so it sits cleanly above sub-bass and sounds genuinely
        projected through a cruiser roof speaker).
      * Subtle mechanical/voltage pitch micro-flutter, air-turbulence shimmer, and optional
        stereo Doppler pass-by panning & pitch shift.
      * Dark concrete night-street / Berlin warehouse early reflections + diffused stereo reverb
        + tempo-synced dub ping-pong echo.
      * Real kick-envelope sidechain compression (35-135 Hz detector from the backing mix) so
        the police siren breathes and pumps organically inside the hard techno club groove.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import numpy as np
from scipy import signal


SirenMode = Literal[
    "wail",
    "yelp",
    "hilo",
    "wail_to_yelp",
    "passby_wail",
    "beat_wail",
    "beat_yelp",
    "beat_step_riser",
    "beat_chop_wail",
    "beat_passby_wail",
    "beat_hilo",
]


@dataclass
class SirenEvent:
    start_sec: float
    end_sec: float
    mode: SirenMode = "wail"
    f_lo_hz: float = 680.0
    f_hi_hz: float = 1520.0
    cycle_sec: float = 3.53       # Free-time sweep duration (used for non-beat modes)
    period_beats: float = 4.0     # Exact musical period in beats (used for beat_* modes: 8=2bar, 4=1bar, 2=halfbar, 1=beat, 0.5=8th)
    offbeat_pump: float = 0.0     # 0..1 rhythmic 8th-note offbeat groove pump (ducks beat 1-2-3-4, pops on '&')
    gain_db: float = -10.0
    pan_start: float = -0.35      # Stereo position start (-1..+1)
    pan_end: float = 0.35         # Stereo position end (-1..+1)
    fade_in_sec: float = 0.12
    fade_out_sec: float = 0.25
    horn_drive: float = 2.4       # Compression-driver harmonic saturation
    doppler_drop_pct: float = 0.0 # Optional pass-by pitch drop (e.g. 0.06 = 6% pitch fall)
    phase_offset: float = 0.0     # Initial phase of LFO [0, 1)


def build_continuous_beat_map(n_samples: int, sr: int, beat_times: np.ndarray) -> np.ndarray:
    """Convert exact detected beat timestamps into continuous sample-accurate beat index b(t)."""
    bt = np.asarray(beat_times, dtype=np.float64)
    if len(bt) < 2:
        raise ValueError("Need at least 2 beat timestamps to build continuous beat map")
    med_dt = float(np.median(np.diff(bt)))
    # Extrapolate cleanly to 0s and past end of file using median beat interval
    t_all = np.arange(n_samples, dtype=np.float64) / float(sr)
    b_idx = np.arange(len(bt), dtype=np.float64)
    beat_pos = np.interp(t_all, bt, b_idx)
    pre = t_all < bt[0]
    if np.any(pre):
        beat_pos[pre] = (t_all[pre] - bt[0]) / med_dt
    post = t_all > bt[-1]
    if np.any(post):
        beat_pos[post] = b_idx[-1] + (t_all[post] - bt[-1]) / med_dt
    return beat_pos


def _build_beat_locked_pitch_contour(
    ev: SirenEvent,
    beat_seg: np.ndarray,
    sr: int,
) -> tuple[np.ndarray, np.ndarray]:
    """Compute sample-accurate beat-grid-locked f0(t) & rhythmic amplitude contour from real beat_pos."""
    n = len(beat_seg)
    t = np.arange(n, dtype=np.float64) / float(sr)
    b_rel = beat_seg - beat_seg[0]
    b_dur = max(float(b_rel[-1]), 1e-4)
    u_norm = np.clip(b_rel / b_dur, 0.0, 1.0)
    amp_mod = np.ones(n, dtype=np.float64)

    if ev.mode in ("beat_wail", "beat_passby_wail", "beat_chop_wail"):
        # Downbeat trough (u=0) -> peak crest exactly on half-cycle beat (u=0.5) -> downbeat trough (u=1)
        per = max(ev.period_beats, 0.5)
        p = ((b_rel / per) + ev.phase_offset) % 1.0
        rise_frac = 0.50
        shape = np.empty(n, dtype=np.float64)
        up = p < rise_frac
        pu = p[up] / rise_frac
        pd = (p[~up] - rise_frac) / (1.0 - rise_frac)
        shape[up] = np.sin(0.5 * np.pi * (pu ** 0.88)) ** 1.15
        shape[~up] = np.cos(0.5 * np.pi * (pd ** 1.08)) ** 1.22
        f0 = ev.f_lo_hz * ((ev.f_hi_hz / ev.f_lo_hz) ** shape)
        amp_mod = 0.78 + 0.22 * shape

        if ev.mode == "beat_passby_wail" or ev.doppler_drop_pct > 0.0:
            drop = ev.doppler_drop_pct if ev.doppler_drop_pct > 0.0 else 0.055
            doppler = 1.0 + 0.45 * drop - drop * _smooth_step((u_norm - 0.15) / 0.72)
            f0 *= doppler
            amp_mod *= 0.65 + 0.35 * np.sin(np.pi * u_norm) ** 0.75

        if ev.mode == "beat_chop_wail":
            # Crisp syncopated 16th-note techno gate locking the real police siren into an addictive hook!
            # Pattern per 4 beats (16 steps): hit on offbeats & syncopated 16ths (leaves kick beats crisp!)
            step16 = (np.floor(b_rel * 4.0).astype(np.int64)) % 16
            pat = np.array([0.22, 0.35, 1.00, 0.78, 0.20, 0.40, 1.00, 0.35, 0.22, 0.92, 1.00, 0.45, 0.20, 0.88, 1.00, 0.55])
            gate_raw = pat[step16]
            b_g, a_g = signal.butter(2, 42.0, fs=sr)
            gate = np.clip(signal.filtfilt(b_g, a_g, gate_raw), 0.15, 1.05)
            amp_mod *= gate

    elif ev.mode == "beat_yelp":
        per = max(ev.period_beats, 0.25)
        p = ((b_rel / per) + ev.phase_offset) % 1.0
        shape = 0.5 - 0.5 * np.cos(2.0 * np.pi * p)
        f0 = ev.f_lo_hz * ((ev.f_hi_hz / ev.f_lo_hz) ** shape)
        amp_mod = 0.76 + 0.24 * shape

    elif ev.mode == "beat_step_riser":
        # Quantized musical subdivision doubling across the buildup!
        # First 50% of beats: period=4 (1-bar wail) -> next 25%: period=2 (half-bar) ->
        # next 12.5%: period=1 (quarter-note yelp) -> final 12.5%: period=0.5 (8th-note frantic chase!)
        b_half = 0.50 * b_dur
        b_q3 = 0.75 * b_dur
        b_q7 = 0.875 * b_dur
        p = np.empty(n, dtype=np.float64)
        m1 = b_rel < b_half
        m2 = (b_rel >= b_half) & (b_rel < b_q3)
        m3 = (b_rel >= b_q3) & (b_rel < b_q7)
        m4 = b_rel >= b_q7
        p[m1] = (b_rel[m1] / 4.0) % 1.0
        p[m2] = ((b_rel[m2] - b_half) / 2.0) % 1.0
        p[m3] = ((b_rel[m3] - b_q3) / 1.0) % 1.0
        p[m4] = ((b_rel[m4] - b_q7) / 0.5) % 1.0
        shape = 0.5 - 0.5 * np.cos(2.0 * np.pi * p)
        # Gradual tension pitch lift (+8%) across the quantized riser
        f_hi_lift = ev.f_hi_hz * (1.0 + 0.08 * (u_norm ** 1.4))
        f0 = ev.f_lo_hz * ((f_hi_lift / ev.f_lo_hz) ** shape)
        amp_mod = (0.72 + 0.28 * shape) * (0.76 + 0.24 * u_norm)

    elif ev.mode == "beat_hilo":
        per = max(ev.period_beats, 0.5)
        p = ((b_rel / per) + ev.phase_offset) % 1.0
        raw_hi = (p < 0.5).astype(np.float64)
        b_s, a_s = signal.butter(2, 22.0, fs=sr)
        state = np.clip(signal.filtfilt(b_s, a_s, raw_hi), 0.0, 1.0)
        f0 = ev.f_lo_hz * ((ev.f_hi_hz / ev.f_lo_hz) ** state)
        amp_mod = (0.88 + 0.12 * state) * (1.0 - 0.14 * (4.0 * state * (1.0 - state)))

    else:
        raise ValueError(f"Unsupported beat-locked mode: {ev.mode}")

    # Rhythmic offbeat groove pump: ducks cleanly on every beat 1-2-3-4 and snaps crisp on every offbeat '&'!
    if ev.offbeat_pump > 0.0:
        frac = beat_seg % 1.0
        # Minimum right at frac=0 (kick), smooth peak at frac=0.5 (offbeat hi-hat)
        pump_wave = 0.5 - 0.5 * np.cos(2.0 * np.pi * frac)
        pump = (1.0 - ev.offbeat_pump) + ev.offbeat_pump * (0.28 + 0.72 * (pump_wave ** 0.85))
        amp_mod *= pump

    flutter = 1.0 + 0.0028 * np.sin(2.0 * np.pi * 5.7 * t + 0.4) + 0.0015 * np.sin(2.0 * np.pi * 13.1 * t)
    shimmer = 1.0 + 0.04 * np.sin(2.0 * np.pi * 14.3 * t + 1.1)
    return f0 * flutter, amp_mod * shimmer


def _smooth_step(x: np.ndarray) -> np.ndarray:
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def _build_pitch_contour(ev: SirenEvent, n: int, sr: int) -> tuple[np.ndarray, np.ndarray]:
    """Return instantaneous frequency f0(t) in Hz and subtle horn amplitude contour."""
    t = np.arange(n, dtype=np.float64) / float(sr)
    dur = max(n / float(sr), 1e-6)
    u_norm = t / dur
    amp_mod = np.ones(n, dtype=np.float64)

    if ev.mode in ("wail", "passby_wail"):
        # Real Federal Signal / Whelen WAIL: faster exponential climb (44%), slight crest hold,
        # smooth longer winding descent (56%) — unmistakable police cruiser physics!
        cyc = max(ev.cycle_sec, 0.4)
        p = ((t / cyc) + ev.phase_offset) % 1.0
        rise_frac = 0.43
        shape = np.empty(n, dtype=np.float64)
        up = p < rise_frac
        pu = p[up] / rise_frac
        pd = (p[~up] - rise_frac) / (1.0 - rise_frac)
        # Asymmetric curved inertia (motor spin-up & coast-down)
        shape[up] = np.sin(0.5 * np.pi * (pu ** 0.85)) ** 1.15
        shape[~up] = np.cos(0.5 * np.pi * (pd ** 1.12)) ** 1.25
        # Log-frequency interpolation sounds perceptually realistic for sirens
        f0 = ev.f_lo_hz * ((ev.f_hi_hz / ev.f_lo_hz) ** shape)
        # Louder acoustic radiation near the upper horn resonance crest
        amp_mod = 0.78 + 0.22 * shape
        if ev.mode == "passby_wail" or ev.doppler_drop_pct > 0.0:
            drop = ev.doppler_drop_pct if ev.doppler_drop_pct > 0.0 else 0.075
            # Classic passing car Doppler curve (high approaching -> smooth drop passing)
            doppler = 1.0 + 0.5 * drop - drop * _smooth_step((u_norm - 0.15) / 0.70)
            f0 *= doppler
            # Distance envelope peaks as car crosses center
            amp_mod *= 0.60 + 0.40 * np.sin(np.pi * np.clip(u_norm, 0.0, 1.0)) ** 0.75

    elif ev.mode == "yelp":
        # Urgent fast pursuit YELP (~2.2-3.2 Hz sweeping)
        cyc = max(ev.cycle_sec, 0.15)
        p = ((t / cyc) + ev.phase_offset) % 1.0
        rise_frac = 0.46
        shape = np.empty(n, dtype=np.float64)
        up = p < rise_frac
        shape[up] = _smooth_step(p[up] / rise_frac)
        shape[~up] = 1.0 - _smooth_step((p[~up] - rise_frac) / (1.0 - rise_frac))
        f0 = ev.f_lo_hz * ((ev.f_hi_hz / ev.f_lo_hz) ** shape)
        amp_mod = 0.82 + 0.18 * shape

    elif ev.mode == "wail_to_yelp":
        # Escalating tension riser: starts as dramatic WAIL and accelerates smoothly into frantic YELP!
        cyc_start = max(ev.cycle_sec, 0.8)
        cyc_end = max(ev.cycle_sec / 6.0, 0.24)
        inst_rate = (1.0 / cyc_start) + ((1.0 / cyc_end) - (1.0 / cyc_start)) * (u_norm ** 1.7)
        lfo_phase = (np.cumsum(inst_rate) / float(sr) + ev.phase_offset) % 1.0
        shape = 0.5 - 0.5 * np.cos(2.0 * np.pi * lfo_phase)
        f_hi_ramp = ev.f_hi_hz * (1.0 + 0.08 * (u_norm ** 1.5))
        f0 = ev.f_lo_hz * ((f_hi_ramp / ev.f_lo_hz) ** shape)
        amp_mod = (0.75 + 0.25 * shape) * (0.72 + 0.28 * u_norm)

    elif ev.mode == "hilo":
        # Authentic European / Korean Police HI-LO ("Nee-Naw" / 삐뽀삐뽀) with 22ms acoustic valve glide
        cyc = max(ev.cycle_sec, 0.35)
        p = ((t / cyc) + ev.phase_offset) % 1.0
        raw_hi = (p < 0.5).astype(np.float64)
        # Smooth ~22ms portamento glide between the two tones (real acoustic horn transition)
        tau = 0.018 * sr
        b_s, a_s = signal.butter(2, min(1.0 / (2.0 * np.pi * 0.008), 80.0), fs=sr)
        state = signal.filtfilt(b_s, a_s, raw_hi)
        state = np.clip(state, 0.0, 1.0)
        f0 = ev.f_lo_hz * ((ev.f_hi_hz / ev.f_lo_hz) ** state)
        # Slight breathing dip right at tone switch + crisp horn attack
        switch_dip = 1.0 - 0.14 * (4.0 * state * (1.0 - state))
        amp_mod = (0.88 + 0.12 * state) * switch_dip
        if ev.doppler_drop_pct > 0.0:
            doppler = 1.0 + 0.4 * ev.doppler_drop_pct - ev.doppler_drop_pct * _smooth_step(u_norm)
            f0 *= doppler

    else:
        raise ValueError(f"Unknown siren mode: {ev.mode}")

    # Subtle realistic voltage/mechanical pitch micro-flutter & outdoor air shimmer
    flutter = 1.0 + 0.0032 * np.sin(2.0 * np.pi * 5.7 * t + 0.4) + 0.0018 * np.sin(2.0 * np.pi * 13.1 * t)
    shimmer = 1.0 + 0.045 * np.sin(2.0 * np.pi * 14.3 * t + 1.1)
    return f0 * flutter, amp_mod * shimmer


def _render_bullhorn_waveform(f0: np.ndarray, amp_mod: np.ndarray, sr: int, drive: float) -> np.ndarray:
    """Synthesize a real 100W police roof compression-driver PA bullhorn wave (band-limited harmonics)."""
    phase = 2.0 * np.pi * np.cumsum(f0) / float(sr)
    nyq = 0.46 * sr

    # Additive band-limited compression-driver harmonic stack matching Brodinski reference spectrum:
    # Strong fundamental + assertive H2/H3 horn bark + controlled H4/H5/H6 metal edge
    h1 = 1.00 * np.sin(phase)
    h2 = 0.36 * np.sin(2.0 * phase + 0.25) * (2.0 * f0 < nyq)
    h3 = 0.28 * np.sin(3.0 * phase + 0.60) * (3.0 * f0 < nyq)
    h4 = 0.14 * np.sin(4.0 * phase + 1.05) * (4.0 * f0 < nyq)
    h5 = 0.11 * np.sin(5.0 * phase + 1.40) * (5.0 * f0 < nyq)
    h6 = 0.05 * np.sin(6.0 * phase + 0.20) * (6.0 * f0 < nyq)
    raw = (h1 + h2 + h3 + h4 + h5 + h6) / 1.45

    # Asymmetric PA horn diaphragm saturation (generates natural intermodulation warmth & grit)
    d = max(drive, 0.8)
    sat = np.tanh(d * raw + 0.14) - np.tanh(0.14)
    sat /= max(float(np.sqrt(np.mean(sat ** 2) + 1e-12)), 1e-6) * 3.2

    # Real fiberglass cruiser horn acoustic enclosure transfer function:
    # 1) Steep 480 Hz HPF (zero low-end mud, pure cruiser bullhorn bandwidth)
    sos_hp = signal.butter(4, 480.0, btype="highpass", fs=sr, output="sos")
    y = signal.sosfilt(sos_hp, sat)

    # 2) Low-pass 3.5 kHz (warm dark fiberglass cruiser horn rolloff — zero harsh ear-piercing fizz)
    sos_lp = signal.butter(4, 3500.0, btype="lowpass", fs=sr, output="sos")
    y = signal.sosfilt(sos_lp, y)

    # 3) Dual bullhorn formant peaks (~1080 Hz warm throat projection + ~2150 Hz cruiser PA bite)
    b1, a1 = signal.iirpeak(1080.0, Q=1.4, fs=sr)
    b2, a2 = signal.iirpeak(2150.0, Q=1.9, fs=sr)
    y = y + 0.60 * signal.lfilter(b1, a1, y) + 0.28 * signal.lfilter(b2, a2, y)

    # Apply natural siren acoustic loudness contour
    y *= amp_mod

    # Normalize dry bullhorn to consistent -12 dBFS RMS before event gain
    rms = float(np.sqrt(np.mean(y ** 2) + 1e-12))
    return y * (10.0 ** (-12.0 / 20.0) / rms)


def _apply_warehouse_space_and_delay(
    dry_st: np.ndarray,
    sr: int,
    bpm: float,
    wet_reverb: float = 0.44,
    wet_delay: float = 0.24,
) -> np.ndarray:
    """Place police siren in a dark urban street / Berlin concrete warehouse acoustic space."""
    n = dry_st.shape[0]
    beat_sec = 60.0 / max(bpm, 60.0)

    # 1) Tempo-synced stereo ping-pong dub delay (dotted-8th L, quarter R, 2 feedback taps, filtered)
    del_buf = np.zeros_like(dry_st)
    taps = [
        (0.75 * beat_sec, 0.48, 0, 1),
        (1.00 * beat_sec, 0.36, 1, 0),
        (1.50 * beat_sec, 0.24, 0, 0),
        (2.00 * beat_sec, 0.16, 1, 1),
    ]
    for dt_s, g, src_c, dst_c in taps:
        d = int(round(dt_s * sr))
        if 0 < d < n:
            del_buf[d:, dst_c] += g * dry_st[:-d, src_c]
    sos_del_bp = signal.butter(2, [550.0, 2900.0], btype="bandpass", fs=sr, output="sos")
    del_buf = signal.sosfilt(sos_del_bp, del_buf, axis=0)

    # 2) Realistic dark concrete-street / warehouse stereo convolution impulse response (~2.1s tail)
    rng = np.random.default_rng(404909)
    ir_len = int(round(2.1 * sr))
    t_ir = np.arange(ir_len, dtype=np.float64) / float(sr)
    # Early street/concrete wall reflections (18-95ms) + smooth exponential diffuse tail
    ir = np.zeros((ir_len, 2), dtype=np.float64)
    for ms, amp_l, amp_r in [
        (19, 0.55, 0.22),
        (33, 0.18, 0.52),
        (51, 0.40, 0.32),
        (74, 0.26, 0.38),
        (98, 0.30, 0.21),
    ]:
        idx = int(round(ms * 0.001 * sr))
        if idx < ir_len:
            ir[idx, 0] += amp_l
            ir[idx, 1] += amp_r
    # Diffused late concrete tail (starts fading in smoothly after 25ms)
    late_env = np.exp(-t_ir / 0.58) * (1.0 - np.exp(-t_ir / 0.025))
    noise = rng.standard_normal((ir_len, 2))
    sos_ir_lp = signal.butter(2, 2800.0, btype="lowpass", fs=sr, output="sos")
    sos_ir_hp = signal.butter(2, 320.0, btype="highpass", fs=sr, output="sos")
    diffuse = signal.sosfilt(sos_ir_hp, signal.sosfilt(sos_ir_lp, noise, axis=0), axis=0)
    ir += 0.22 * diffuse * late_env[:, None]
    ir /= max(float(np.sqrt(np.sum(ir ** 2) / 2.0)), 1e-6)

    rev = np.zeros_like(dry_st)
    for ch in range(2):
        conv = signal.fftconvolve(dry_st[:, ch] + 0.35 * del_buf[:, ch], ir[:, ch], mode="full")
        rev[:, ch] = conv[:n]

    return dry_st + wet_delay * del_buf + wet_reverb * rev


def compute_kick_sidechain_gain(
    backing: np.ndarray,
    sr: int,
    duck_db: float = 5.5,
    attack_ms: float = 4.0,
    release_ms: float = 95.0,
) -> np.ndarray:
    """Extract 35-135 Hz kick envelope from the backing mix and return smooth sidechain gain curve."""
    mono = backing.mean(axis=1)
    sos_kick = signal.butter(4, [35.0, 135.0], btype="bandpass", fs=sr, output="sos")
    kick_band = np.abs(signal.sosfiltfilt(sos_kick, mono))

    # Fast RMS/peak detector downsampled to 200 Hz for fast exact attack/release smoothing
    ds = max(1, int(round(sr / 200.0)))
    n_ds = len(kick_band) // ds
    env_raw = np.max(kick_band[: n_ds * ds].reshape(n_ds, ds), axis=1)
    fs_ds = sr / float(ds)
    a_att = np.exp(-1.0 / max(attack_ms * 0.001 * fs_ds, 0.2))
    a_rel = np.exp(-1.0 / max(release_ms * 0.001 * fs_ds, 1.0))
    env = np.zeros(n_ds, dtype=np.float64)
    cur = 0.0
    for i in range(n_ds):
        v = float(env_raw[i])
        cur = a_att * cur + (1.0 - a_att) * v if v > cur else a_rel * cur + (1.0 - a_rel) * v
        env[i] = cur

    # Normalize against active kick peaks (p92) so quiet intro sections have ZERO unwanted ducking
    p92 = float(np.percentile(env, 92))
    p25 = float(np.percentile(env, 25))
    thr = max(p25 + 0.35 * (p92 - p25), 1e-4)
    if p92 < 1e-3:
        return np.ones(len(mono), dtype=np.float64)
    over = np.clip((env - thr) / max(p92 - thr, 1e-6), 0.0, 1.0)
    gain_ds = 10.0 ** (-(duck_db * over) / 20.0)
    x_ds = np.linspace(0.0, len(mono) - 1, n_ds)
    return np.interp(np.arange(len(mono)), x_ds, gain_ds)


def render_police_siren_layer(
    n_samples: int,
    sr: int,
    bpm: float,
    events: list[SirenEvent],
    backing: np.ndarray | None = None,
    beat_times: np.ndarray | None = None,
    wet_reverb: float = 0.45,
    wet_delay: float = 0.25,
    sidechain_duck_db: float = 5.5,
) -> np.ndarray:
    """Render full stereo police car siren stem locked to exact beat grid, space, and kick sidechain."""
    beat_map = build_continuous_beat_map(n_samples, sr, beat_times) if beat_times is not None else None
    dry = np.zeros((n_samples, 2), dtype=np.float64)
    for ev in events:
        i0 = max(0, int(round(ev.start_sec * sr)))
        i1 = min(n_samples, int(round(ev.end_sec * sr)))
        n = i1 - i0
        if n <= 32:
            continue
        if ev.mode.startswith("beat_"):
            if beat_map is None:
                # Fallback uniform beat grid at exact bpm anchored at ev.start_sec
                bt_fallback = np.arange(0.0, (n_samples / float(sr)) + 2.0, 60.0 / max(bpm, 60.0))
                beat_map = build_continuous_beat_map(n_samples, sr, bt_fallback)
            f0, amp_mod = _build_beat_locked_pitch_contour(ev, beat_map[i0:i1], sr)
        else:
            f0, amp_mod = _build_pitch_contour(ev, n, sr)
        mono = _render_bullhorn_waveform(f0, amp_mod, sr, drive=ev.horn_drive)

        # Clean fade-in / fade-out envelopes
        env = np.ones(n, dtype=np.float64)
        fi = min(n // 2, int(round(ev.fade_in_sec * sr)))
        fo = min(n // 2, int(round(ev.fade_out_sec * sr)))
        if fi > 1:
            env[:fi] *= np.sin(0.5 * np.pi * np.linspace(0.0, 1.0, fi)) ** 2
        if fo > 1:
            env[-fo:] *= np.cos(0.5 * np.pi * np.linspace(0.0, 1.0, fo)) ** 2
        mono *= env * (10.0 ** (ev.gain_db / 20.0))

        # Constant-power stereo panning (supports moving cruiser pass-by!)
        pan = np.linspace(ev.pan_start, ev.pan_end, n)
        ang = 0.25 * np.pi * (pan + 1.0)
        dry[i0:i1, 0] += mono * np.cos(ang)
        dry[i0:i1, 1] += mono * np.sin(ang)

    wet = _apply_warehouse_space_and_delay(dry, sr, bpm=bpm, wet_reverb=wet_reverb, wet_delay=wet_delay)

    if backing is not None and sidechain_duck_db > 0.0:
        sc = compute_kick_sidechain_gain(backing, sr, duck_db=sidechain_duck_db)
        wet *= sc[:, None]

    return wet

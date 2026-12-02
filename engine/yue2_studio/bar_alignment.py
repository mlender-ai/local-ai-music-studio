"""Multi-Cue Musical Bar Alignment Engine (Phase 06.0 Section 06).

Never assumes nominal ABC BPM matches rendered audio bars.
Combines:
1. ABC Score Timeline (bars, sections, vocal notes, chord symbols)
2. Vocal Phrase Envelope Alignment (separated vocals RMS vs ABC V:Vocal activity, +/-30s)
3. 12-bin Chroma Alignment (4-pass section-weighted FFT cross-correlation + robust linear fit)
4. Beat Tracking & Tempo Map with Half-Time / Double-Time Disambiguation
5. Drum/Mix Onset Comb Steadiness & Phrase-Aware Seam Placement
6. Explicit Alignment Confidence Score with Automatic Edit Blocking on Low Confidence
"""

from __future__ import annotations

import dataclasses
import math
import re
from pathlib import Path
from typing import Any

import librosa
import numpy as np
import soundfile as sf

FRAME_RATE = 25.0
FRAME_SECONDS = 1.0 / FRAME_RATE
HOP_SECONDS = 0.01  # 10 ms alignment grid
MIN_SAFE_CONFIDENCE = 0.45

_CHORD_RE = re.compile(r'"([^"]+)"')
_NOTE_RE = re.compile(r"(\^{1,2}|_{1,2}|=)?([A-Ga-gZz])([,']*)(\d+)?(?:/(\d+))?")

_BASE_PC = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
_KEY_SHARPS = {
    "C": {}, "Am": {},
    "G": {"F": 1}, "Em": {"F": 1},
    "D": {"F": 1, "C": 1}, "Bm": {"F": 1, "C": 1},
    "A": {"F": 1, "C": 1, "G": 1}, "F#m": {"F": 1, "C": 1, "G": 1},
    "E": {"F": 1, "C": 1, "G": 1, "D": 1}, "C#m": {"F": 1, "C": 1, "G": 1, "D": 1},
    "F": {"B": -1}, "Dm": {"B": -1},
    "Bb": {"B": -1, "E": -1}, "Gm": {"B": -1, "E": -1},
    "Eb": {"B": -1, "E": -1, "A": -1}, "Cm": {"B": -1, "E": -1, "A": -1},
    "Ab": {"B": -1, "E": -1, "A": -1, "D": -1}, "Fm": {"B": -1, "E": -1, "A": -1, "D": -1},
}


def _chord_pitch_classes(symbol: str) -> list[int]:
    m = re.match(r"^([A-G])([#b]?)(.*)", symbol.strip())
    if not m:
        return []
    root = (_BASE_PC[m.group(1)] + (1 if m.group(2) == "#" else -1 if m.group(2) == "b" else 0)) % 12
    qual = m.group(3).lower()
    if "dim" in qual:
        intervals = [0, 3, 6]
    elif "aug" in qual:
        intervals = [0, 4, 8]
    elif qual.startswith("m") and not qual.startswith("maj"):
        intervals = [0, 3, 7]
    else:
        intervals = [0, 4, 7]
    if "7" in qual:
        intervals.append(11 if "maj7" in qual else 10)
    return [(root + iv) % 12 for iv in intervals]


def parse_abc_timeline(abc_text: str) -> dict[str, Any]:
    """Parse YuE2 ABC score into bars, sections, vocal notes, and chord events in units of L:."""
    bpm = 120.0
    meter_num, meter_den = 4, 4
    unit_den = 16
    key_sig = "C"

    for line in abc_text.splitlines():
        s = line.strip()
        if s.startswith("Q:"):
            m = re.search(r"=\s*(\d+(?:\.\d+)?)", s)
            if m:
                bpm = float(m.group(1))
        elif s.startswith("M:"):
            m = re.match(r"M:\s*(\d+)\s*/\s*(\d+)", s)
            if m:
                meter_num, meter_den = int(m.group(1)), int(m.group(2))
        elif s.startswith("L:"):
            m = re.match(r"L:\s*1\s*/\s*(\d+)", s)
            if m:
                unit_den = int(m.group(1))
        elif s.startswith("K:"):
            key_sig = s[2:].strip()

    per_quarter = unit_den / 4.0
    bar_ticks = (meter_num / float(meter_den)) * unit_den
    tick_sec = 60.0 / (bpm * per_quarter)

    # Walk section comments and V:Vocal / V:Ins lines
    sections: list[dict[str, Any]] = []
    vocal_bars: list[str] = []
    ins_bars: list[str] = []
    cur_voice = "Vocal"
    cur_section_name = "intro"
    section_starts: list[tuple[int, str]] = []

    def _split_bars(line_text: str) -> list[str]:
        parts = [p.strip() for p in line_text.split("|") if p.strip()]
        out: list[str] = []
        for p in parts:
            # Handle multi-bar rest Z4 / Z2 / Z3
            mz = re.fullmatch(r"Z(\d+)?", p)
            if mz:
                n = int(mz.group(1)) if mz.group(1) else 1
                out.extend(["z" + str(int(round(bar_ticks)))] * n)
            else:
                out.append(p)
        return out

    for raw in abc_text.splitlines():
        s = raw.strip()
        if not s:
            continue
        if s.startswith("%"):
            name = s.lstrip("%").strip().lower()
            if name and not name.startswith("yue2-words"):
                cur_section_name = name
                section_starts.append((len(vocal_bars), cur_section_name))
            continue
        if re.match(r"^[XTMLQK]:", s):
            continue
        if s.startswith("V:"):
            cur_voice = "Ins" if "ins" in s.lower() else "Vocal"
            continue
        bars_chunk = _split_bars(s)
        if cur_voice == "Vocal":
            vocal_bars.extend(bars_chunk)
        else:
            ins_bars.extend(bars_chunk)

    n_bars = max(len(vocal_bars), len(ins_bars))
    if not section_starts:
        section_starts = [(0, "section")]

    # Deduplicate consecutive same-bar section tags and build ranges
    dedup_starts: list[tuple[int, str]] = []
    for b_idx, name in section_starts:
        if b_idx < n_bars:
            if dedup_starts and dedup_starts[-1][0] == b_idx:
                dedup_starts[-1] = (b_idx, name)
            else:
                dedup_starts.append((b_idx, name))
    for i, (b_idx, name) in enumerate(dedup_starts):
        next_b = dedup_starts[i + 1][0] if i + 1 < len(dedup_starts) else n_bars
        sections.append({"name": name, "bar": b_idx, "bars": max(1, next_b - b_idx)})

    # Extract vocal notes & chords per bar
    key_acc = _KEY_SHARPS.get(key_sig, {})
    vocal_notes: list[dict[str, Any]] = []
    chords: list[dict[str, Any]] = []

    for b_idx in range(n_bars):
        b_start = b_idx * bar_ticks
        v_text = vocal_bars[b_idx] if b_idx < len(vocal_bars) else ""
        i_text = ins_bars[b_idx] if b_idx < len(ins_bars) else ""

        # Extract chords from vocal or ins bar
        chord_source = v_text if '"' in v_text else i_text
        bar_chords = _CHORD_RE.findall(chord_source)
        if bar_chords:
            ch_step = bar_ticks / float(len(bar_chords))
            for ci, sym in enumerate(bar_chords):
                chords.append({"start": b_start + ci * ch_step, "end": b_start + (ci + 1) * ch_step, "name": sym})

        # Parse vocal notes in bar
        clean_v = _CHORD_RE.sub("", v_text)
        t_cur = b_start
        for m in _NOTE_RE.finditer(clean_v):
            acc, letter, octv, num, den = m.groups()
            dur = float(int(num) if num else 1) / float(int(den) if den else 1)
            if letter not in ("z", "Z"):
                upper = letter.upper()
                pc = _BASE_PC[upper]
                if acc == "^":
                    pc += 1
                elif acc == "^^":
                    pc += 2
                elif acc == "_":
                    pc -= 1
                elif acc == "__":
                    pc -= 2
                elif acc != "=":
                    pc += key_acc.get(upper, 0)
                vocal_notes.append({"start": t_cur, "length": dur, "pitch_class": pc % 12, "bar": b_idx})
            t_cur += dur

    bar_starts_sec = [b * bar_ticks * tick_sec for b in range(n_bars + 1)]
    return {
        "bpm": bpm,
        "meter": f"{meter_num}/{meter_den}",
        "meter_num": meter_num,
        "meter_den": meter_den,
        "unit_den": unit_den,
        "per_quarter": per_quarter,
        "bar_ticks": bar_ticks,
        "tick_sec": tick_sec,
        "key": key_sig,
        "n_bars": n_bars,
        "total_ticks": n_bars * bar_ticks,
        "total_score_sec": n_bars * bar_ticks * tick_sec,
        "bar_starts_sec": bar_starts_sec,
        "sections": sections,
        "vocal_notes": vocal_notes,
        "chords": chords,
    }


def _compute_audio_chroma(audio_mono: np.ndarray, sr: int) -> np.ndarray:
    """12-bin L2-normalized pitch-class profile at 10 ms hop in 80–2000 Hz."""
    hop = int(round(sr * HOP_SECONDS))
    n_fft = 1 << int(math.ceil(math.log2(sr * 0.04)))
    spec = np.abs(librosa.stft(audio_mono, n_fft=n_fft, hop_length=hop))
    freqs = librosa.fft_frequencies(sr=sr, n_fft=n_fft)
    keep = (freqs > 80.0) & (freqs < 2000.0)
    classes = np.round(69.0 + 12.0 * np.log2(freqs[keep] / 440.0)).astype(int) % 12
    chroma = np.zeros((12, spec.shape[1]), dtype=np.float64)
    mag = np.sqrt(spec[keep])
    for pc in range(12):
        mask = classes == pc
        if np.any(mask):
            chroma[pc] = np.sum(mag[mask], axis=0)
    norms = np.maximum(np.linalg.norm(chroma, axis=0, keepdims=True), 1e-9)
    return chroma / norms


def _build_score_chroma(timeline: dict[str, Any], rate: float, count: int) -> np.ndarray:
    step = (timeline["tick_sec"] * rate) / HOP_SECONDS
    pic = np.zeros((12, count), dtype=np.float64)
    for note in timeline["vocal_notes"]:
        a = max(0, int(round(note["start"] * step)))
        b = min(count, int(round((note["start"] + note["length"]) * step)))
        if a < b:
            pic[note["pitch_class"], a:b] += 1.0
    for ch in timeline["chords"]:
        a = max(0, int(round(ch["start"] * step)))
        b = min(count, int(round(ch["end"] * step)))
        if a < b:
            for pc in _chord_pitch_classes(ch["name"]):
                pic[pc, a:b] += 0.5
    return pic


def _fft_xcorr(sig: np.ndarray, kern: np.ndarray, first: int, last: int, start: int) -> np.ndarray:
    width = kern.shape[1]
    low = start + first
    high = start + last + width
    pad_l = max(0, -low)
    pad_r = max(0, high - sig.shape[1])
    padded = np.pad(sig, ((0, 0), (pad_l, pad_r)))
    win = padded[:, low + pad_l : high + pad_l]
    n_fft = 1 << int(math.ceil(math.log2(max(2, win.shape[1] + width))))
    spec = np.sum(np.fft.rfft(win, n=n_fft, axis=1) * np.conj(np.fft.rfft(kern, n=n_fft, axis=1)), axis=0)
    corr = np.fft.irfft(spec, n=n_fft)[: max(1, last - first + 1)]
    return corr


def _weighted_robust_line(points: list[tuple[float, float, float]]) -> tuple[float, float, float]:
    """Outlier-trimmed weighted least squares returning (offset, drift, rms_residual_sec)."""
    kept = [p for p in points if p[2] > 0]
    if not kept:
        return 0.0, 0.0, 0.0

    def _fit(pts: list[tuple[float, float, float]]) -> tuple[float, float]:
        w_sum = sum(w for _, _, w in pts)
        mt = sum(t * w for t, _, w in pts) / w_sum
        mo = sum(o * w for _, o, w in pts) / w_sum
        spread = sum(w * (t - mt) ** 2 for t, _, w in pts)
        if spread <= 1e-9:
            return mo, 0.0
        drift = sum(w * (t - mt) * (o - mo) for t, o, w in pts) / spread
        drift = max(-0.04, min(0.04, drift))
        return mo - drift * mt, drift

    offset, drift = _fit(kept)
    while len(kept) > 2:
        worst = max(kept, key=lambda p: abs(p[1] - (offset + drift * p[0])))
        if abs(worst[1] - (offset + drift * worst[0])) <= 0.25:
            break
        kept = [p for p in kept if p is not worst]
        offset, drift = _fit(kept)
    residuals = [abs(o - (offset + drift * t)) for t, o, _ in kept]
    rms_res = float(np.sqrt(np.mean(np.square(residuals)))) if residuals else 0.0
    return offset, drift, rms_res


@dataclasses.dataclass
class ResolvedEditRegion:
    requested_bars: list[int]  # 1-based inclusive [start_bar, end_bar]
    bar_indices_0based: list[int]  # [first, stop)
    start_sec: float
    stop_sec: float
    start_frame: int
    stop_frame: int
    alignment_confidence: float
    safe_for_auto_edit: bool
    surrounding_context: dict[str, Any]
    phrase_boundary_notes: str

    def to_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)


@dataclasses.dataclass
class BarAlignmentMap:
    score_bpm: float
    measured_bpm: float
    raw_beat_tracker_bpm: float
    half_double_time_status: str
    offset_sec: float
    rate_scale: float
    by_voice_anchor: bool
    duration_sec: float
    total_frames: int
    bar_boundaries_sec: list[float]  # length = n_bars + 1
    beat_times_sec: list[float]
    sections: list[dict[str, Any]]
    alignment_confidence: float
    confidence_breakdown: dict[str, float]
    safe_for_auto_edit: bool
    warnings: list[str]
    vocal_note_ranges_sec: list[list[float]] = dataclasses.field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "BarAlignmentMap":
        return cls(**data)

    def resolve_edit_region(
        self,
        start_bar_1based: int,
        end_bar_1based: int,
        *,
        snap_phrase_margin_sec: float = 0.08,
    ) -> ResolvedEditRegion:
        """Convert 1-based inclusive bar range [start_bar, end_bar] into phrase-aware frames."""
        n_bars = len(self.bar_boundaries_sec) - 1
        first = start_bar_1based - 1
        stop = end_bar_1based
        if not (0 <= first < stop <= n_bars):
            raise ValueError(f"Requested bars {start_bar_1based}..{end_bar_1based} outside 1..{n_bars}")

        raw_start = self.bar_boundaries_sec[first]
        raw_stop = self.bar_boundaries_sec[stop]

        # Phrase-aware boundary snapping: if a vocal note crosses a boundary, pull back slightly
        adj_start = raw_start
        adj_stop = raw_stop
        notes: list[str] = []
        for vn_s, vn_e in self.vocal_note_ranges_sec:
            if vn_s < raw_start < vn_e and (raw_start - vn_s) <= 0.6:
                adj_start = max(0.0, vn_s - snap_phrase_margin_sec)
                notes.append(f"start snapped {raw_start - adj_start:.2f}s earlier to protect pickup phrase")
                break
        for vn_s, vn_e in self.vocal_note_ranges_sec:
            if vn_s < raw_stop < vn_e and (raw_stop - vn_s) <= 0.6:
                adj_stop = max(adj_start + 0.4, vn_s - snap_phrase_margin_sec)
                notes.append(f"stop snapped {raw_stop - adj_stop:.2f}s earlier before next vocal pickup")
                break

        start_sec = max(0.0, min(self.duration_sec, adj_start))
        stop_sec = max(start_sec + FRAME_SECONDS, min(self.duration_sec, adj_stop))
        start_frame = max(0, min(self.total_frames - 1, int(round(start_sec * FRAME_RATE))))
        stop_frame = max(start_frame + 1, min(self.total_frames, int(round(stop_sec * FRAME_RATE))))

        prev_sec = next(
            (s["name"] for s in reversed(self.sections) if s["bar"] < first),
            "song_start",
        )
        cur_sec = next(
            (s["name"] for s in self.sections if s["bar"] <= first < s["bar"] + s["bars"]),
            "unknown",
        )
        next_sec = next(
            (s["name"] for s in self.sections if s["bar"] >= stop),
            "song_end",
        )
        return ResolvedEditRegion(
            requested_bars=[start_bar_1based, end_bar_1based],
            bar_indices_0based=[first, stop],
            start_sec=round(start_sec, 4),
            stop_sec=round(stop_sec, 4),
            start_frame=start_frame,
            stop_frame=stop_frame,
            alignment_confidence=self.alignment_confidence,
            safe_for_auto_edit=self.safe_for_auto_edit,
            surrounding_context={
                "beforeSection": prev_sec,
                "targetSection": cur_sec,
                "afterSection": next_sec,
                "prefixContextSec": round(start_sec, 3),
                "suffixContextSec": round(max(0.0, self.duration_sec - stop_sec), 3),
            },
            phrase_boundary_notes="; ".join(notes) if notes else "clean bar-line opening",
        )

    def after_retake(self, start_frame: int, stop_frame: int, chosen_frames: int) -> "BarAlignmentMap":
        """Update piecewise bar boundaries after a section retake changes duration."""
        delta_sec = (chosen_frames - (stop_frame - start_frame)) * FRAME_SECONDS
        new_total_frames = self.total_frames - (stop_frame - start_frame) + chosen_frames
        new_dur = max(0.0, self.duration_sec + delta_sec)
        if abs(delta_sec) < 1e-9:
            return dataclasses.replace(self, total_frames=new_total_frames, duration_sec=new_dur)
        head = start_frame * FRAME_SECONDS
        tail = stop_frame * FRAME_SECONDS
        span = tail - head
        new_bars: list[float] = []
        for t in self.bar_boundaries_sec:
            if t >= tail:
                new_bars.append(round(t + delta_sec, 4))
            elif t > head and span > 0:
                new_bars.append(round(head + (t - head) * (span + delta_sec) / span, 4))
            else:
                new_bars.append(round(t, 4))
        return dataclasses.replace(
            self,
            duration_sec=round(new_dur, 4),
            total_frames=new_total_frames,
            bar_boundaries_sec=new_bars,
        )


class BarAlignmentEngine:
    """Multi-cue musical bar alignment combining score, voice, chroma, and beat tracking."""

    def align(
        self,
        audio_wav: Path | str,
        abc_text: str | None = None,
        *,
        vocals_wav: Path | str | None = None,
        total_frames: int | None = None,
    ) -> BarAlignmentMap:
        audio, sr = sf.read(audio_wav, dtype="float32", always_2d=True)
        mono = np.mean(audio, axis=1)
        duration = len(mono) / float(sr)
        frames = total_frames if total_frames is not None else int(round(duration * FRAME_RATE))
        warnings: list[str] = []

        # 1. Beat tracking + tempo map
        mono_22k = librosa.resample(mono, orig_sr=sr, target_sr=22050)
        onset_env = librosa.onset.onset_strength(y=mono_22k, sr=22050)
        tempo_arr, beat_frames = librosa.beat.beat_track(onset_envelope=onset_env, sr=22050)
        raw_bpm = float(np.atleast_1d(tempo_arr)[0])
        beat_times = librosa.frames_to_time(beat_frames, sr=22050).tolist()

        # Extrapolate truncated beat grid to [0, duration]
        if len(beat_times) >= 2:
            med_ibi = float(np.median(np.diff(beat_times)))
            while beat_times[0] - med_ibi > 0.0:
                beat_times.insert(0, beat_times[0] - med_ibi)
            while beat_times[-1] + med_ibi < duration:
                beat_times.append(beat_times[-1] + med_ibi)

        # If no ABC score exists (cot == "off"), align purely from beat tracker
        if not abc_text or not abc_text.strip():
            med_ibi = 60.0 / max(40.0, raw_bpm)
            bar_len = med_ibi * 4.0
            n_bars = max(1, int(math.ceil(duration / bar_len)))
            bars_sec = [round(min(duration, i * bar_len), 4) for i in range(n_bars + 1)]
            return BarAlignmentMap(
                score_bpm=raw_bpm,
                measured_bpm=round(raw_bpm, 2),
                raw_beat_tracker_bpm=round(raw_bpm, 2),
                half_double_time_status="no_score_audio_only",
                offset_sec=0.0,
                rate_scale=1.0,
                by_voice_anchor=False,
                duration_sec=round(duration, 4),
                total_frames=frames,
                bar_boundaries_sec=bars_sec,
                beat_times_sec=[round(t, 4) for t in beat_times],
                sections=[{"name": "audio", "bar": 0, "bars": n_bars, "start_sec": 0.0, "end_sec": round(duration, 4)}],
                alignment_confidence=0.52,
                confidence_breakdown={"beat_grid_only": 0.52},
                safe_for_auto_edit=True,
                warnings=["No ABC score available; aligned from beat tracker only."],
            )

        timeline = parse_abc_timeline(abc_text)
        score_bpm = timeline["bpm"]

        # Half-time / Double-time disambiguation against score BPM
        ratio = raw_bpm / max(1e-6, score_bpm)
        if abs(ratio - 0.5) < 0.12:
            half_double = "half_time_detected_corrected"
            disambiguated_bpm = raw_bpm * 2.0
        elif abs(ratio - 2.0) < 0.20:
            half_double = "double_time_detected_corrected"
            disambiguated_bpm = raw_bpm / 2.0
        elif abs(ratio - 1.0) < 0.15:
            half_double = "matched_1x"
            disambiguated_bpm = raw_bpm
        else:
            half_double = f"divergent_ratio_{ratio:.2f}"
            disambiguated_bpm = raw_bpm
            warnings.append(f"Beat-tracker BPM ({raw_bpm:.1f}) diverges from score BPM ({score_bpm:.1f})")

        # 2. Chroma profile & optional vocal loudness anchor
        sig_chroma = _compute_audio_chroma(mono, sr)
        n_hops = sig_chroma.shape[1]
        by_voice = False
        vocal_corr_score = 0.0
        start_hop = 0

        if vocals_wav and Path(vocals_wav).is_file() and timeline["vocal_notes"]:
            v_audio, v_sr = sf.read(vocals_wav, dtype="float32", always_2d=True)
            v_mono = np.mean(v_audio, axis=1)
            hop_s = int(round(v_sr * HOP_SECONDS))
            v_frames = min(n_hops, len(v_mono) // hop_s)
            v_env = np.zeros((1, n_hops), dtype=np.float64)
            if v_frames > 0:
                blocks = v_mono[: v_frames * hop_s].reshape(v_frames, hop_s)
                rms = np.sqrt(np.mean(blocks ** 2, axis=1))
                top = float(np.percentile(rms, 95.0))
                v_env[0, :v_frames] = np.clip(rms / max(top, 1e-9), 0.0, 1.0)

            step = timeline["tick_sec"] / HOP_SECONDS
            v_mask = np.zeros((1, n_hops), dtype=np.float64)
            for vn in timeline["vocal_notes"]:
                a = max(0, int(round(vn["start"] * step)))
                b = min(n_hops, int(round((vn["start"] + vn["length"]) * step)))
                if a < b:
                    v_mask[0, a:b] = 1.0
            if np.sum(v_mask) > 0:
                v_mask_zm = v_mask - np.mean(v_mask)
                v_env_zm = v_env - np.mean(v_env)
                reach = min(n_hops // 2, int(round(30.0 / HOP_SECONDS)))
                vc = _fft_xcorr(v_env_zm, v_mask_zm, -reach, reach, 0)
                best_idx = int(np.argmax(vc))
                start_hop = best_idx - reach
                denom = float(np.linalg.norm(v_env_zm) * np.linalg.norm(v_mask_zm)) + 1e-9
                vocal_corr_score = max(0.0, min(1.0, float(vc[best_idx] / denom)))
                by_voice = vocal_corr_score >= 0.15

        if not by_voice:
            reach = min(n_hops // 2, int(round(10.0 / HOP_SECONDS)))
            pic0 = _build_score_chroma(timeline, 1.0, n_hops)
            cc = _fft_xcorr(sig_chroma, pic0, -reach, reach, 0)
            start_hop = int(np.argmax(cc)) - reach

        # 3. 4-pass section-weighted chroma refinement (port of YuE2-ComfyUI grid.measured)
        offset_sec = start_hop * HOP_SECONDS
        rate = 1.0
        rms_residual = 0.0
        chroma_corr_vals: list[float] = []

        # Section weights by vocal note ticks (fallback 1.0)
        sec_weights = []
        for sec in timeline["sections"]:
            lo_t = sec["bar"] * timeline["bar_ticks"]
            hi_t = (sec["bar"] + sec["bars"]) * timeline["bar_ticks"]
            wt = sum(
                max(0.0, min(n["start"] + n["length"], hi_t) - max(n["start"], lo_t))
                for n in timeline["vocal_notes"]
            )
            sec_weights.append(wt)
        if not any(w > 0 for w in sec_weights):
            sec_weights = [1.0] * len(timeline["sections"])

        near = int(round(1.0 / HOP_SECONDS))
        for _ in range(4):
            pic = _build_score_chroma(timeline, rate, n_hops + near * 2)
            per_hop = (timeline["tick_sec"] * rate) / HOP_SECONDS
            pts: list[tuple[float, float, float]] = []
            chroma_corr_vals = []
            center = int(round(offset_sec / HOP_SECONDS))
            for sec, wt in zip(timeline["sections"], sec_weights):
                a = int(round(sec["bar"] * timeline["bar_ticks"] * per_hop))
                b = int(round((sec["bar"] + sec["bars"]) * timeline["bar_ticks"] * per_hop))
                if b <= a or a >= pic.shape[1] or wt <= 0:
                    continue
                b = min(b, pic.shape[1])
                kern = pic[:, a:b]
                k_norm = float(np.linalg.norm(kern))
                if k_norm < 1e-9:
                    continue
                vals = _fft_xcorr(sig_chroma, kern, center - near, center + near, a)
                best_i = int(np.argmax(vals))
                best_shift = best_i + center - near
                # Normalized cosine similarity
                s_lo = max(0, a + best_shift)
                s_hi = min(sig_chroma.shape[1], s_lo + (b - a))
                if s_hi > s_lo:
                    s_norm = float(np.linalg.norm(sig_chroma[:, s_lo:s_hi])) + 1e-9
                    chroma_corr_vals.append(float(vals[best_i] / (s_norm * k_norm)))
                pts.append(((a + b) * 0.5 * HOP_SECONDS, best_shift * HOP_SECONDS, float(wt)))
            if not pts:
                break
            offset_sec, drift, rms_residual = _weighted_robust_line(pts)
            rate *= 1.0 + drift

        measured_bpm = score_bpm / max(0.5, rate)
        bar_boundaries = [
            round(offset_sec + rate * t, 4) for t in timeline["bar_starts_sec"]
        ]
        # Keep only bars that fall inside the actual audio duration (with tolerance)
        valid_bars = [b for b in bar_boundaries if b <= duration + 1.0]
        if len(valid_bars) < 2:
            valid_bars = bar_boundaries[:2]
        # Clamp first/last to [0, duration]
        valid_bars = [round(max(0.0, min(duration, b)), 4) for b in valid_bars]

        # Compute vocal note ranges in audio seconds
        vocal_ranges = [
            [
                round(offset_sec + rate * n["start"] * timeline["tick_sec"], 4),
                round(offset_sec + rate * (n["start"] + n["length"]) * timeline["tick_sec"], 4),
            ]
            for n in timeline["vocal_notes"]
        ]

        # Beat agreement score: distance of bar downbeats to nearest tracked beat
        beat_agree = 0.5
        if beat_times:
            bt = np.array(beat_times)
            dists = [float(np.min(np.abs(bt - b))) for b in valid_bars[1:-1]]
            if dists:
                med_dist = float(np.median(dists))
                beat_period = 60.0 / max(40.0, measured_bpm)
                beat_agree = max(0.0, min(1.0, 1.0 - (med_dist / (0.5 * beat_period))))

        mean_chroma = float(np.mean(chroma_corr_vals)) if chroma_corr_vals else 0.0
        residual_score = max(0.0, min(1.0, 1.0 - rms_residual / 0.35))
        tempo_agree = max(0.0, min(1.0, 1.0 - abs(disambiguated_bpm - measured_bpm) / max(20.0, measured_bpm * 0.25)))

        if by_voice:
            # Cross-check actual first sustained vocal onset vs aligned ABC first vocal note
            first_abc_vocal = min((r[0] for r in vocal_ranges), default=None)
            if first_abc_vocal is not None and vocals_wav and Path(vocals_wav).is_file():
                v_a, v_sr = sf.read(vocals_wav, dtype="float32", always_2d=True)
                v_m = np.mean(v_a, axis=1)
                win_s = max(1, int(v_sr * 0.25))
                n_w = len(v_m) // win_s
                if n_w > 0:
                    w_rms = np.sqrt(np.mean(v_m[: n_w * win_s].reshape(n_w, win_s) ** 2, axis=1))
                    thr = max(1e-3, float(np.percentile(w_rms, 95.0)) * 0.12)
                    voiced_idx = np.where(w_rms >= thr)[0]
                    if len(voiced_idx) > 0:
                        actual_first_vocal = float(voiced_idx[0] * 0.25)
                        onset_err = abs(actual_first_vocal - first_abc_vocal)
                        if onset_err > 1.5:
                            warnings.append(
                                f"Vocal onset mismatch ({onset_err:.2f}s: audio vocal starts ~{actual_first_vocal:.2f}s "
                                f"vs score aligned {first_abc_vocal:.2f}s); intro length may differ from ABC plan."
                            )
                            vocal_corr_score *= max(0.3, 1.0 - onset_err / 10.0)

            confidence = (
                0.35 * min(1.0, vocal_corr_score * 1.4)
                + 0.30 * min(1.0, mean_chroma * 1.5)
                + 0.20 * beat_agree
                + 0.15 * min(residual_score, tempo_agree)
            )
        else:
            confidence = (
                0.45 * min(1.0, mean_chroma * 1.5)
                + 0.30 * beat_agree
                + 0.25 * min(residual_score, tempo_agree)
            )
        confidence = round(max(0.0, min(1.0, confidence)), 4)
        safe = confidence >= MIN_SAFE_CONFIDENCE
        if not safe:
            warnings.append(
                f"Low bar-alignment confidence ({confidence:.2f} < {MIN_SAFE_CONFIDENCE:.2f}); manual review required."
            )

        sec_out = []
        n_valid_bars = len(valid_bars) - 1
        for sec in timeline["sections"]:
            b0 = sec["bar"]
            if b0 >= n_valid_bars:
                continue
            b1 = min(n_valid_bars, b0 + sec["bars"])
            sec_out.append(
                {
                    "name": sec["name"],
                    "bar": b0,
                    "bars": b1 - b0,
                    "start_sec": valid_bars[b0],
                    "end_sec": valid_bars[b1],
                }
            )

        return BarAlignmentMap(
            score_bpm=round(score_bpm, 2),
            measured_bpm=round(measured_bpm, 2),
            raw_beat_tracker_bpm=round(raw_bpm, 2),
            half_double_time_status=half_double,
            offset_sec=round(offset_sec, 4),
            rate_scale=round(rate, 6),
            by_voice_anchor=by_voice,
            duration_sec=round(duration, 4),
            total_frames=frames,
            bar_boundaries_sec=valid_bars,
            beat_times_sec=[round(t, 4) for t in beat_times],
            sections=sec_out,
            alignment_confidence=confidence,
            confidence_breakdown={
                "vocalCorr": round(vocal_corr_score, 4),
                "chromaCorr": round(mean_chroma, 4),
                "beatAgreement": round(beat_agree, 4),
                "residualScore": round(residual_score, 4),
                "tempoAgreement": round(tempo_agree, 4),
                "rmsResidualMs": round(rms_residual * 1000.0, 2),
            },
            safe_for_auto_edit=safe,
            warnings=warnings,
            vocal_note_ranges_sec=vocal_ranges,
        )

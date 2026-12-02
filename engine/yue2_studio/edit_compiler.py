"""Phase 06.1 — Expressive Natural-Language-to-ABC & Multi-Lever Edit Compiler.

Solves the key limitation discovered in Phase 06.0: prompt-only style tweaks over
short 4-8 bar edit windows have subtle effect because YuE2 is strongly anchored by
prior acoustic/semantic context, whereas ABC score + chord + instrumental density +
CFG/temperature + section-tag changes produce unmistakable, musical edits inside
the exact target bars while keeping the same singer, band, and mix.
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

_CHORD_RE = re.compile(r'"([^"]+)"')
_NOTE_RE = re.compile(r"(\^{1,2}|_{1,2}|=)?([A-Ga-gZz])([,']*)(\d+)?(?:/(\d+))?")

# Diatonic scale tables (letter spellings in ABC treble clef)
# Octave 4 (middle C..B) = uppercase C D E F G A B
# Octave 5 (high c..b)   = lowercase c d e f g a b
# Octave 3 (low C,..B,)  = uppercase + ","
_MAJOR_SCALE_SEMITONES = [0, 2, 4, 5, 7, 9, 11]
_MINOR_SCALE_SEMITONES = [0, 2, 3, 5, 7, 8, 10]

_PC_TO_FLAT = ["C", "_D", "D", "_E", "E", "F", "_G", "G", "_A", "A", "_B", "B"]
_PC_TO_SHARP = ["C", "^C", "D", "^D", "E", "F", "^F", "G", "^G", "A", "^A", "B"]
_FLAT_KEYS = {"F", "Bb", "Eb", "Ab", "Db", "Dm", "Gm", "Cm", "Fm", "Bbm"}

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

EXPRESSIVE_PRESETS: dict[str, dict[str, Any]] = {
    "strip_vocal_drums": {
        "label": "기타 빼고 보컬+드럼만 (브레이크다운)",
        "description": "대상 마디의 악기(V: Ins) 파트를 전면 쉼표 처리하고 보컬에 숨표·여백을 넣어 밀도를 확 줄입니다.",
        "cfgScale": 1.65,
        "temperature": 1.05,
        "styleAppend": "STRIPPED-BACK MINIMAL BREAKDOWN SECTION, SOLO RAW VOCAL AND DRY PUNCHY DRUMS ONLY, NO ELECTRIC GUITAR, NO CHORD WALL, OPEN INTIMATE BREATHING SPACE",
        "insMode": "mute",
        "melodyShiftSemitones": 0,
        "addVocalSpace": True,
        "reharmonize": None,
        "sectionTag": "[Breakdown]",
    },
    "lift_explosive": {
        "label": "더 높고 격하게 (클라이맥스 폭발)",
        "description": "보컬 멜로디를 상향(+3~5반음) 도약시키고 상승 코드 진행 + 고밀도 드라이빙 리프로 폭발력을 끌어올립니다.",
        "cfgScale": 1.55,
        "temperature": 1.05,
        "styleAppend": "EXPLOSIVE HIGH-ENERGY CLIMAX LIFT, SOARING EMOTIONAL HIGH VOCAL BELT, HEAVY OVERDRIVEN DISTORTED GUITAR POWER CHORDS, DRIVING CRASHING LIVE DRUMS",
        "insMode": "power_drive",
        "melodyShiftSemitones": 4,
        "addVocalSpace": False,
        "reharmonize": "climax_lift",
        "sectionTag": "[Pre-Chorus]",
    },
    "riff_variation": {
        "label": "기타 리프 변주 (싱코페이션·리드)",
        "description": "대상 마디의 악기(V: Ins)에 키·코드 기반 싱코페이션 리드 리프와 옥타브 도약을 주입합니다.",
        "cfgScale": 1.50,
        "temperature": 1.05,
        "styleAppend": "PROMINENT EXPRESSIVE OVERDRIVEN LEAD ELECTRIC GUITAR RIFF VARIATION, SYNCOPATED MELODIC PHRASING, BITING CRUNCH GUITAR TONE, TIGHT RHYTHM SECTION",
        "insMode": "lead_riff",
        "melodyShiftSemitones": 0,
        "addVocalSpace": False,
        "reharmonize": None,
        "sectionTag": None,
    },
    "reharmonize_lift": {
        "label": "코드·화성 전환 (분위기 반전)",
        "description": "원곡 조성 안에서 대리 화성(예: Dm→F–C–Bb–A7)으로 코드 진행을 바꾸고 보컬·악기 라인을 새 화성에 맞춥니다.",
        "cfgScale": 1.48,
        "temperature": 1.02,
        "styleAppend": "DRAMATIC HARMONIC REHARMONIZATION AND CHORD LIFT, EXPRESSIVE MELODIC CONTOUR, RICH DYNAMIC BAND SWELL",
        "insMode": "chord_arpeggio",
        "melodyShiftSemitones": 2,
        "addVocalSpace": False,
        "reharmonize": "bright_turn",
        "sectionTag": None,
    },
    "stop_and_drop": {
        "label": "쉬었다가 터뜨리기 (스톱 & 드롭)",
        "description": "구간 전반부에 과감한 쉼표·정지 브레이크를 걸고 후반 마디에 풀 밴드 타격감으로 재진입합니다.",
        "cfgScale": 1.60,
        "temperature": 1.05,
        "styleAppend": "DRAMATIC FULL-BAND STOP BREAK AND TENSE SILENT PAUSE FOLLOWED BY EXPLOSIVE HEAVY BAND RE-ENTRY HIT",
        "insMode": "stop_drop",
        "melodyShiftSemitones": 2,
        "addVocalSpace": True,
        "reharmonize": "tension_dominant",
        "sectionTag": "[Bridge]",
    },
    "custom_score": {
        "label": "직접 악보/코드 지정 편집",
        "description": "사용자가 지정한 코드·멜로디 이동·악기 밀도를 정확히 ABC 악보에 반영합니다.",
        "cfgScale": 1.45,
        "temperature": 1.02,
        "styleAppend": "EXPRESSIVE SCORE-CONDITIONED MUSICAL PERFORMANCE VARIATION",
        "insMode": "keep",
        "melodyShiftSemitones": 0,
        "addVocalSpace": False,
        "reharmonize": None,
        "sectionTag": None,
    },
}


@dataclasses.dataclass
class CompiledBarDiff:
    bar_number: int
    before_vocal: str
    after_vocal: str
    before_ins: str
    after_ins: str

    def to_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)


@dataclasses.dataclass
class CompiledEditPlan:
    mode: str
    mode_label: str
    prompt: str
    target_bars: list[int]
    key_sig: str
    bar_ticks: int
    abc_override: str
    style_override: str
    lyrics_override: str | None
    cfg_scale: float
    temperature: float
    op_name: str
    edit_scope_label: str
    bar_diffs: list[CompiledBarDiff]
    expected_change_summary: str
    applied_levers: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        d = dataclasses.asdict(self)
        d["bar_diffs"] = [b.to_dict() for b in self.bar_diffs]
        return d


def _parse_key(key_sig: str) -> tuple[int, bool, bool]:
    """Return (tonic_pc, is_minor, prefer_flats)."""
    s = (key_sig or "C").strip()
    m = re.match(r"^([A-G])([#b]?)(m?)", s)
    if not m:
        return 0, False, False
    pc = (_BASE_PC[m.group(1)] + (1 if m.group(2) == "#" else -1 if m.group(2) == "b" else 0)) % 12
    is_minor = bool(m.group(3)) or ("min" in s.lower())
    prefer_flats = s in _FLAT_KEYS or m.group(2) == "b"
    return pc, is_minor, prefer_flats


def _pc_name(pc: int, prefer_flats: bool) -> str:
    pc = pc % 12
    if prefer_flats:
        return ["C", "Db", "D", "Eb", "E", "F", "Gb", "G", "Ab", "A", "Bb", "B"][pc]
    return ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"][pc]


def _midi_to_abc_note(midi: int, key_sig: str, prefer_flats: bool) -> str:
    """Convert MIDI pitch (e.g. 60=C4, 72=C5) into valid ABC pitch token respecting key signature."""
    midi = max(43, min(84, int(round(midi))))
    pc = midi % 12
    octave = (midi // 12) - 1  # C4 = 60 -> octave 4
    key_acc = _KEY_SHARPS.get(key_sig, {})

    # Try matching a natural letter in the key signature first (avoids redundant accidentals)
    for letter, base in _BASE_PC.items():
        key_pc = (base + key_acc.get(letter, 0)) % 12
        if key_pc == pc:
            acc = ""
            base_letter = letter
            break
    else:
        raw = (_PC_TO_FLAT if prefer_flats else _PC_TO_SHARP)[pc]
        if raw.startswith(("^", "_")):
            acc, base_letter = raw[0], raw[1]
        else:
            # Natural note that is altered in the key signature needs "="
            acc = "=" if key_acc.get(raw, 0) != 0 else ""
            base_letter = raw

    if octave <= 4:
        return f"{acc}{base_letter}{',' * (4 - octave)}"
    if octave == 5:
        return f"{acc}{base_letter.lower()}"
    return f"{acc}{base_letter.lower()}{'\'' * (octave - 5)}"


def _abc_note_to_midi(acc: str | None, letter: str, octv: str, key_sig: str) -> int:
    key_acc = _KEY_SHARPS.get(key_sig, {})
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
    octave = 4 if letter.isupper() else 5
    octave -= octv.count(",")
    octave += octv.count("'")
    return (octave + 1) * 12 + pc


def _snap_to_scale(midi: int, tonic_pc: int, is_minor: bool) -> int:
    scale = _MINOR_SCALE_SEMITONES if is_minor else _MAJOR_SCALE_SEMITONES
    rel = (midi - tonic_pc) % 12
    if rel in scale:
        return midi
    best = min(scale, key=lambda s: min(abs(s - rel), 12 - abs(s - rel)))
    diff = best - rel
    if diff > 6:
        diff -= 12
    elif diff < -6:
        diff += 12
    return midi + diff


def _chord_root_and_triad(symbol: str) -> tuple[int, list[int]]:
    m = re.match(r"^([A-G])([#b]?)(.*)", symbol.strip())
    if not m:
        return 0, [0, 4, 7]
    root = (_BASE_PC[m.group(1)] + (1 if m.group(2) == "#" else -1 if m.group(2) == "b" else 0)) % 12
    qual = m.group(3).lower()
    if "dim" in qual:
        ivs = [0, 3, 6]
    elif qual.startswith("m") and not qual.startswith("maj"):
        ivs = [0, 3, 7]
    else:
        ivs = [0, 4, 7]
    if "7" in qual:
        ivs.append(11 if "maj7" in qual else 10)
    return root, ivs


def _build_reharm_chords(key_sig: str, n_bars: int, pattern: str) -> list[str]:
    tonic, is_minor, pref_flat = _parse_key(key_sig)
    if is_minor:
        if pattern == "climax_lift":
            # Dramatic minor lift: III -> VII -> VI -> V7 (e.g. in Dm: F -> C -> Bb -> A7)
            degs = [(3, ""), (10, ""), (8, ""), (7, "7")]
        elif pattern == "tension_dominant":
            # Tension hold into dominant: VI -> iv -> V -> V7
            degs = [(8, ""), (5, "m"), (7, ""), (7, "7")]
        else:
            # bright_turn: VI -> VII -> III -> V7
            degs = [(8, ""), (10, ""), (3, ""), (7, "7")]
    else:
        if pattern == "climax_lift":
            # Major lift: IV -> V -> vi -> V7
            degs = [(5, ""), (7, ""), (9, "m"), (7, "7")]
        elif pattern == "tension_dominant":
            degs = [(9, "m"), (5, ""), (7, ""), (7, "7")]
        else:
            degs = [(9, "m"), (5, ""), (0, ""), (7, "")]
    out: list[str] = []
    for i in range(n_bars):
        semi, qual = degs[i % len(degs)]
        out.append(f"{_pc_name((tonic + semi) % 12, pref_flat)}{qual}")
    return out


def _format_dur(ticks: int) -> str:
    return "" if ticks == 1 else str(int(ticks))


def _rewrite_vocal_bar(
    bar_text: str,
    *,
    key_sig: str,
    bar_ticks: int,
    new_chord: str | None = None,
    shift_semitones: int = 0,
    add_space: bool = False,
    clear_vocals: bool = False,
    bar_pos_in_region: int = 0,
    region_len: int = 4,
) -> str:
    tonic, is_minor, pref_flat = _parse_key(key_sig)
    existing_chords = _CHORD_RE.findall(bar_text)
    chord_sym = new_chord or (existing_chords[0] if existing_chords else None)
    chord_prefix = f'"{chord_sym}"' if chord_sym else ""

    if clear_vocals:
        return f"{chord_prefix}z{bar_ticks}"

    clean = _CHORD_RE.sub("", bar_text).strip()
    tokens: list[tuple[str, int]] = []  # (pitch_or_z, dur_ticks)
    total = 0
    for m in _NOTE_RE.finditer(clean):
        acc, letter, octv, num, den = m.groups()
        dur = float(int(num) if num else 1) / float(int(den) if den else 1)
        dur_int = max(1, int(round(dur)))
        if letter in ("z", "Z"):
            tokens.append(("z", dur_int))
        else:
            midi = _abc_note_to_midi(acc, letter, octv, key_sig)
            if shift_semitones != 0:
                midi = _snap_to_scale(midi + shift_semitones, tonic, is_minor)
                # Keep inside expressive rock vocal range (E4=64 .. A5=81)
                midi = max(60, min(81, midi))
            if new_chord and len(tokens) == 0:
                # Anchor opening note toward chord tone for strong harmonic lock
                root, ivs = _chord_root_and_triad(new_chord)
                chord_pcs = {(root + iv) % 12 for iv in ivs}
                if (midi % 12) not in chord_pcs:
                    for delta in (1, -1, 2, -2, 3, -3):
                        if ((midi + delta) % 12) in chord_pcs:
                            midi += delta
                            break
            tokens.append((_midi_to_abc_note(midi, key_sig, pref_flat), dur_int))
        total += dur_int

    if not tokens:
        return f"{chord_prefix}z{bar_ticks}"

    # Optional breathing space (for breakdown or stop-and-drop): open the tail of the bar with a clean rest
    if add_space and total >= 8:
        # Keep first ~60% of ticks and rest the remainder for clear rhythmic breathing room
        target_active = max(4, (bar_ticks * 5) // 8)
        trimmed: list[tuple[str, int]] = []
        acc_t = 0
        for tok, d in tokens:
            if acc_t >= target_active:
                break
            take = min(d, target_active - acc_t)
            trimmed.append((tok, take))
            acc_t += take
        rem = bar_ticks - acc_t
        if rem > 0:
            trimmed.append(("z", rem))
        tokens = trimmed
        total = bar_ticks
    elif shift_semitones > 0 and bar_pos_in_region == region_len - 1 and total >= 8:
        # On the final bar of a climax lift, hold the last vocal note longer into the next section!
        if tokens[-1][0] == "z" and len(tokens) >= 2:
            last_note, d_note = tokens[-2]
            _, d_rest = tokens[-1]
            # Extend climax note and leave a brief 2-tick breath before the next section
            breath = min(2, d_rest)
            tokens[-2] = (last_note, d_note + (d_rest - breath))
            if breath > 0:
                tokens[-1] = ("z", breath)
            else:
                tokens.pop()

    # Guarantee exact bar_ticks sum
    cur_sum = sum(d for _, d in tokens)
    if cur_sum < bar_ticks:
        tokens.append(("z", bar_ticks - cur_sum))
    elif cur_sum > bar_ticks:
        fixed: list[tuple[str, int]] = []
        rem = bar_ticks
        for tok, d in tokens:
            if rem <= 0:
                break
            take = min(d, rem)
            fixed.append((tok, take))
            rem -= take
        tokens = fixed

    body = "".join(f"{tok}{_format_dur(d)}" for tok, d in tokens)
    return f"{chord_prefix}{body}"


def _build_ins_bar(
    orig_ins: str,
    *,
    mode: str,
    chord_sym: str,
    key_sig: str,
    bar_ticks: int,
    bar_pos_in_region: int,
    region_len: int,
) -> str:
    if mode == "keep":
        return orig_ins
    if mode == "mute":
        return f"z{bar_ticks}"

    tonic, is_minor, pref_flat = _parse_key(key_sig)
    root, ivs = _chord_root_and_triad(chord_sym)
    # Build chord tones around guitar range (D3=50 .. A4=69)
    base_mid = 48 + root  # C3..B3
    if base_mid > 57:
        base_mid -= 12
    t_root = base_mid
    t_third = base_mid + ivs[1]
    t_fifth = base_mid + ivs[2]
    t_oct = base_mid + 12
    t_ninth = _snap_to_scale(t_oct + 2, tonic, is_minor)
    t_tenth = _snap_to_scale(t_oct + ivs[1], tonic, is_minor)

    def n(m: int, d: int) -> str:
        return f"{_midi_to_abc_note(m, key_sig, pref_flat)}{_format_dur(d)}"

    if mode == "power_drive":
        # Aggressive driving 8th-note power-chord / octave chug (8 x 2 ticks = 16)
        if bar_ticks == 16:
            if bar_pos_in_region == region_len - 1:
                # Rising turnaround push into next section
                seq = [t_root, t_fifth, t_oct, t_fifth, t_ninth, t_oct, t_tenth, t_oct]
            else:
                seq = [t_root, t_root, t_fifth, t_oct, t_root, t_fifth, t_oct, t_ninth]
            return "".join(n(m, 2) for m in seq)

    if mode == "lead_riff":
        # Syncopated expressive rock guitar lead riff with chromatic passing bite
        if bar_ticks == 16:
            passing = t_fifth - 1  # b5 blue/chromatic rock tension note
            if bar_pos_in_region % 2 == 0:
                # 3+3+2+2+2+4 = 16 (syncopated lead hook!)
                return (
                    n(t_oct, 3)
                    + n(t_tenth, 3)
                    + n(t_ninth, 2)
                    + n(t_oct, 2)
                    + n(passing, 2)
                    + n(t_fifth, 4)
                )
            # Answer phrase: 2+2+2+2+2+2+4 = 16
            return (
                n(t_fifth, 2)
                + n(t_oct, 2)
                + n(t_ninth, 2)
                + n(t_tenth, 2)
                + n(t_oct + 7, 2)
                + n(t_tenth, 2)
                + n(t_oct, 4)
            )

    if mode == "chord_arpeggio":
        # Clean wide chord arpeggio emphasizing the new harmony
        if bar_ticks == 16:
            seq = [t_root, t_fifth, t_oct, t_third + 12, t_oct, t_fifth, t_third + 12, t_oct]
            return "".join(n(m, 2) for m in seq)

    if mode == "stop_drop":
        # First half of region: hit on beat 1 then dead stop! Second half: slamming re-entry!
        if bar_ticks == 16:
            if bar_pos_in_region < max(1, region_len // 2):
                return f"{n(t_root, 2)}z14"
            if bar_pos_in_region == max(1, region_len // 2):
                # Pickup drum/guitar stab on beat 4
                return f"z10{n(t_root, 2)}{n(t_fifth, 2)}{n(t_oct, 2)}"
            seq = [t_root, t_fifth, t_oct, t_fifth, t_root, t_fifth, t_oct, t_tenth]
            return "".join(n(m, 2) for m in seq)

    # Generic bar_ticks fallback (non-4/4 meters)
    step = max(1, bar_ticks // 4)
    chunks: list[str] = []
    rem = bar_ticks
    tones = [t_root, t_fifth, t_oct, t_third + 12]
    idx = 0
    while rem > 0:
        d = min(step, rem)
        chunks.append(n(tones[idx % len(tones)], d))
        rem -= d
        idx += 1
    return "".join(chunks)


def _split_abc_structure(abc_text: str) -> dict[str, Any]:
    """Parse ABC into header lines, ordered bar list for Vocal and Ins, and section markers."""
    header: list[str] = []
    vocal_bars: list[str] = []
    ins_bars: list[str] = []
    section_at_bar: dict[int, str] = {}
    key_sig = "C"
    meter_num, meter_den, unit_den = 4, 4, 16
    cur_voice = "Vocal"
    in_body = False

    def _expand(line_text: str, bar_ticks: int) -> list[str]:
        parts = [p.strip() for p in line_text.split("|") if p.strip()]
        out: list[str] = []
        for p in parts:
            mz = re.fullmatch(r"Z(\d+)?", p)
            if mz:
                cnt = int(mz.group(1)) if mz.group(1) else 1
                out.extend([f"z{bar_ticks}"] * cnt)
            else:
                out.append(p)
        return out

    for raw in abc_text.splitlines():
        s = raw.strip()
        if not s:
            continue
        if not in_body and (re.match(r"^[XTMLQK]:", s) or (s.startswith("V:") and ("clef=" in s or "name=" in s))):
            header.append(s)
            if s.startswith("K:"):
                key_sig = s[2:].strip()
            elif s.startswith("M:"):
                m = re.match(r"M:\s*(\d+)\s*/\s*(\d+)", s)
                if m:
                    meter_num, meter_den = int(m.group(1)), int(m.group(2))
            elif s.startswith("L:"):
                m = re.match(r"L:\s*1\s*/\s*(\d+)", s)
                if m:
                    unit_den = int(m.group(1))
            continue

        in_body = True
        bar_ticks = int(round((meter_num / float(meter_den)) * unit_den))
        if s.startswith("%"):
            tag = s.lstrip("%").strip()
            if tag and not tag.lower().startswith("yue2-words"):
                section_at_bar[len(vocal_bars)] = tag
            continue
        if s.startswith("V:"):
            cur_voice = "Ins" if "ins" in s.lower() else "Vocal"
            continue
        bars_chunk = _expand(s, bar_ticks)
        if cur_voice == "Vocal":
            vocal_bars.extend(bars_chunk)
        else:
            ins_bars.extend(bars_chunk)

    bar_ticks = int(round((meter_num / float(meter_den)) * unit_den))
    n_bars = max(len(vocal_bars), len(ins_bars))
    while len(vocal_bars) < n_bars:
        vocal_bars.append(f"z{bar_ticks}")
    while len(ins_bars) < n_bars:
        ins_bars.append(f"z{bar_ticks}")

    return {
        "header": header,
        "key_sig": key_sig,
        "bar_ticks": bar_ticks,
        "vocal_bars": vocal_bars,
        "ins_bars": ins_bars,
        "section_at_bar": section_at_bar,
        "n_bars": n_bars,
    }


def _render_abc_structure(struct: dict[str, Any]) -> str:
    lines: list[str] = list(struct["header"])
    vocal_bars: list[str] = struct["vocal_bars"]
    ins_bars: list[str] = struct["ins_bars"]
    section_at_bar: dict[int, str] = struct["section_at_bar"]
    n_bars = len(vocal_bars)

    # Emit in clean 4-bar phrase blocks (matching YuE2's native ABC layout)
    idx = 0
    while idx < n_bars:
        if idx in section_at_bar:
            lines.append(f"% {section_at_bar[idx]}")
        # Stop block early if a new section starts within 4 bars
        end = min(n_bars, idx + 4)
        for j in range(idx + 1, end):
            if j in section_at_bar:
                end = j
                break
        lines.append("V: Vocal")
        lines.append("|".join(vocal_bars[idx:end]) + "|")
        lines.append("V: Ins")
        lines.append("|".join(ins_bars[idx:end]) + "|")
        idx = end
    return "\n".join(lines) + "\n"


def classify_expressive_intent(prompt: str, preset: str | None = None) -> str:
    """Classify Korean/English producer prompt into one of the verified expressive edit modes."""
    if preset and preset in EXPRESSIVE_PRESETS:
        return preset
    low = (prompt or "").strip().lower()
    if any(k in low for k in ("빼고", "보컬+드럼", "보컬이랑 드럼", "드럼만", "미니멀", "브레이크다운", "strip", "no guitar", "sparse", "breakdown", "minimal", "비워", "여백")):
        return "strip_vocal_drums"
    if any(k in low for k in ("쉬었다", "멈췄다", "스톱", "쉼표", "드롭", "stop", "pause", "drop", "break")):
        return "stop_and_drop"
    if any(k in low for k in ("리프", "솔로", "기타 변주", "기타 화려", "riff", "solo", "lead guitar", "arpeggio")):
        return "riff_variation"
    if any(k in low for k in ("높고", "격하게", "폭발", "클라이맥스", "세게", "강렬", "터뜨려", "텐션", "explosive", "climax", "higher", "intense", "heavy", "aggressive")):
        return "lift_explosive"
    if any(k in low for k in ("코드", "화성", "전조", "분위기", "하모니", "reharm", "chord", "harmony", "brighter", "darker")):
        return "reharmonize_lift"
    return "custom_score"


def compile_expressive_edit(
    *,
    prompt: str,
    abc_text: str,
    style_prompt: str,
    lyrics: str,
    start_bar: int,
    end_bar: int,
    preset: str | None = None,
    chords_override: list[str] | None = None,
    melody_shift_semitones: int | None = None,
    ins_mode_override: str | None = None,
    cfg_scale_override: float | None = None,
    lyrics_override: str | None = None,
) -> CompiledEditPlan:
    """Compile natural-language instruction + target bars into a multi-lever YuE2 native edit plan."""
    struct = _split_abc_structure(abc_text)
    n_bars = struct["n_bars"]
    if n_bars == 0:
        raise ValueError("Cannot compile expressive edit: parent ABC score has 0 bars.")

    b1 = max(1, min(n_bars, int(start_bar)))
    b2 = max(b1, min(n_bars, int(end_bar)))
    region_len = b2 - b1 + 1

    mode = classify_expressive_intent(prompt, preset=preset)
    spec = EXPRESSIVE_PRESETS[mode]
    key_sig = struct["key_sig"]
    bar_ticks = struct["bar_ticks"]

    ins_mode = ins_mode_override or spec["insMode"]
    shift_semi = int(spec["melodyShiftSemitones"] if melody_shift_semitones is None else melody_shift_semitones)
    add_space = bool(spec["addVocalSpace"])
    clear_vocals = any(k in (prompt or "").lower() for k in ("보컬 빼고", "기타 솔로만", "no vocal", "instrumental solo"))

    # Determine target chord progression for the region
    new_chords: list[str] | None = None
    if chords_override and len(chords_override) > 0:
        new_chords = [chords_override[i % len(chords_override)].strip() for i in range(region_len)]
    elif spec["reharmonize"]:
        new_chords = _build_reharm_chords(key_sig, region_len, spec["reharmonize"])

    orig_vocal = list(struct["vocal_bars"])
    orig_ins = list(struct["ins_bars"])
    new_vocal = list(orig_vocal)
    new_ins = list(orig_ins)
    diffs: list[CompiledBarDiff] = []

    for offset, bar_num in enumerate(range(b1, b2 + 1)):
        idx = bar_num - 1
        old_v = orig_vocal[idx]
        old_i = orig_ins[idx]
        existing_ch = _CHORD_RE.findall(old_v)
        active_chord = new_chords[offset] if new_chords else (existing_ch[0] if existing_ch else key_sig)

        updated_v = _rewrite_vocal_bar(
            old_v,
            key_sig=key_sig,
            bar_ticks=bar_ticks,
            new_chord=(new_chords[offset] if new_chords else None),
            shift_semitones=shift_semi,
            add_space=add_space,
            clear_vocals=clear_vocals,
            bar_pos_in_region=offset,
            region_len=region_len,
        )
        updated_i = _build_ins_bar(
            old_i,
            mode=ins_mode,
            chord_sym=active_chord,
            key_sig=key_sig,
            bar_ticks=bar_ticks,
            bar_pos_in_region=offset,
            region_len=region_len,
        )
        new_vocal[idx] = updated_v
        new_ins[idx] = updated_i
        diffs.append(
            CompiledBarDiff(
                bar_number=bar_num,
                before_vocal=old_v,
                after_vocal=updated_v,
                before_ins=old_i,
                after_ins=updated_i,
            )
        )

    out_struct = {
        **struct,
        "vocal_bars": new_vocal,
        "ins_bars": new_ins,
    }
    abc_override = _render_abc_structure(out_struct)

    # Combine original style identity with focused expressive cue (never discard band/singer identity!)
    base_style = (style_prompt or "").strip().rstrip(",")
    style_append = spec["styleAppend"]
    style_override = f"{base_style}, {style_append}" if base_style else style_append

    cfg_scale = float(cfg_scale_override if cfg_scale_override is not None else spec["cfgScale"])
    temperature = float(spec["temperature"])

    summary_parts = [
        f"Mode={mode} ({spec['label']})",
        f"Bars {b1}–{b2} (Key {key_sig})",
        f"V:Ins={ins_mode}",
    ]
    if new_chords:
        summary_parts.append(f"Chords={'-'.join(new_chords)}")
    if shift_semi != 0:
        summary_parts.append(f"VocalShift={shift_semi:+d}st")
    if add_space:
        summary_parts.append("VocalSpace=ON")
    summary_parts.append(f"CFG={cfg_scale:.2f}")

    return CompiledEditPlan(
        mode=mode,
        mode_label=spec["label"],
        prompt=prompt,
        target_bars=[b1, b2],
        key_sig=key_sig,
        bar_ticks=bar_ticks,
        abc_override=abc_override,
        style_override=style_override,
        lyrics_override=lyrics_override if lyrics_override is not None else None,
        cfg_scale=cfg_scale,
        temperature=temperature,
        op_name=f"expressive_{mode}",
        edit_scope_label=f"expressive_abc_compiled_{mode}",
        bar_diffs=diffs,
        expected_change_summary=" | ".join(summary_parts),
        applied_levers={
            "insMode": ins_mode,
            "melodyShiftSemitones": shift_semi,
            "addVocalSpace": add_space,
            "clearVocals": clear_vocals,
            "chords": new_chords,
            "cfgScale": cfg_scale,
            "temperature": temperature,
        },
    )


def compute_edit_delta_metrics(
    orig_wav_path: str | Path,
    edited_wav_path: str | Path,
    *,
    start_sec: float,
    stop_sec: float,
) -> dict[str, Any]:
    """Quantify how audibly distinct the edited bar range is vs original inside [start_sec, stop_sec]."""
    orig, sr = sf.read(str(orig_wav_path), dtype="float64", always_2d=True)
    edited, sr2 = sf.read(str(edited_wav_path), dtype="float64", always_2d=True)
    if sr != sr2:
        raise ValueError(f"Sample rate mismatch: {sr} vs {sr2}")

    s0 = max(0, int(round(start_sec * sr)))
    s1 = min(len(orig), len(edited), int(round(stop_sec * sr)))
    if s1 <= s0 + 480:
        return {"audibilityVerdict": "INVALID_RANGE", "targetDurationSec": 0.0}

    seg_a = orig[s0:s1]
    seg_b = edited[s0:s1]
    mono_a = seg_a.mean(axis=1).astype(np.float32)
    mono_b = seg_b.mean(axis=1).astype(np.float32)

    rms_a = float(np.sqrt(np.mean(seg_a ** 2))) + 1e-9
    rms_b = float(np.sqrt(np.mean(seg_b ** 2))) + 1e-9
    delta_rms_db = round(float(20.0 * math.log10(rms_b / rms_a)), 2)

    # Waveform novelty ratio inside target region
    waveform_novelty = round(float(np.sqrt(np.mean((seg_b - seg_a) ** 2)) / rms_a), 4)

    # Harmonic/melodic chroma distance (1 - mean frame cosine similarity)
    ch_a = librosa.feature.chroma_stft(y=mono_a, sr=sr, n_fft=4096, hop_length=1024)
    ch_b = librosa.feature.chroma_stft(y=mono_b, sr=sr, n_fft=4096, hop_length=1024)
    m_f = min(ch_a.shape[1], ch_b.shape[1])
    na = np.linalg.norm(ch_a[:, :m_f], axis=0) + 1e-9
    nb = np.linalg.norm(ch_b[:, :m_f], axis=0) + 1e-9
    frame_cos = np.sum(ch_a[:, :m_f] * ch_b[:, :m_f], axis=0) / (na * nb)
    chroma_distance = round(float(1.0 - np.mean(frame_cos)), 4)

    # Spectral centroid shift (timbral brightness / instrument density change)
    cent_a = float(np.mean(librosa.feature.spectral_centroid(y=mono_a, sr=sr)))
    cent_b = float(np.mean(librosa.feature.spectral_centroid(y=mono_b, sr=sr)))
    centroid_shift_hz = round(cent_b - cent_a, 1)

    # Envelope correlation (lower = more distinct rhythmic phrasing/density)
    env_a = librosa.feature.rms(y=mono_a, frame_length=2048, hop_length=512)[0]
    env_b = librosa.feature.rms(y=mono_b, frame_length=2048, hop_length=512)[0]
    m_e = min(len(env_a), len(env_b))
    ea = env_a[:m_e] - np.mean(env_a[:m_e])
    eb = env_b[:m_e] - np.mean(env_b[:m_e])
    env_corr = round(float(np.dot(ea, eb) / (np.linalg.norm(ea) * np.linalg.norm(eb) + 1e-12)), 4)

    # Honest audibility classification
    clearly_audible = (
        chroma_distance >= 0.22
        or abs(delta_rms_db) >= 1.8
        or abs(centroid_shift_hz) >= 180.0
        or env_corr <= 0.65
    )
    moderate = (
        chroma_distance >= 0.14
        or abs(delta_rms_db) >= 0.9
        or abs(centroid_shift_hz) >= 90.0
        or env_corr <= 0.80
    )
    verdict = "CLEARLY_AUDIBLE" if clearly_audible else ("MODERATE" if moderate else "SUBTLE_WARNING")

    return {
        "targetRangeSec": [round(s0 / float(sr), 3), round(s1 / float(sr), 3)],
        "targetDurationSec": round((s1 - s0) / float(sr), 3),
        "origRmsDbfs": round(float(20.0 * math.log10(rms_a)), 2),
        "editedRmsDbfs": round(float(20.0 * math.log10(rms_b)), 2),
        "deltaRmsDb": delta_rms_db,
        "chromaDistance": chroma_distance,
        "spectralCentroidOrigHz": round(cent_a, 1),
        "spectralCentroidEditedHz": round(cent_b, 1),
        "spectralCentroidShiftHz": centroid_shift_hz,
        "envelopeCorr": env_corr,
        "waveformNovelty": waveform_novelty,
        "audibilityVerdict": verdict,
    }

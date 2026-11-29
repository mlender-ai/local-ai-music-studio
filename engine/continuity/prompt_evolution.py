"""Prompt Versioning, Structured Prompt Diff Engine, Drift Guard & Continuity Prompt Compiler (Sections 11-13, 19-20, 25).

Key invariants:
- NEVER resets genre, mood, BPM, key, chords, vocal policy, or unchanged instruments on follow-up edits.
- NEVER concatenates raw chat logs; resolves and deduplicates structured Music DNA changes cleanly.
- Blocks unintended genre / vocal / identity drift BEFORE generation (`validate_prompt_diff`).
- Prevents unrelated `Native Performance Style Templates` from overwriting an existing project's Music DNA.
- Avoids YuE2 negative-prompt token poisoning (omits excluded instrument words rather than writing "no violin").
"""

from __future__ import annotations

import re
from copy import deepcopy
from typing import Any

from .schema import (
    EditIntentType,
    InstrumentDNAItem,
    MusicDNA,
    PromptDiffChange,
    PromptVersion,
    make_id,
)

GENRE_CANONICAL_DESCRIPTORS: dict[str, str] = {
    "alternative_rock": "experimental melancholic British alternative rock, art-rock harmonic tension, organic studio band",
    "indie_rock": "atmospheric indie alternative rock band, expressive guitars and organic live drums",
    "slowcore": "intimate hushed melancholic slowcore indie alternative ballad, sparse atmospheric tension",
    "rnb_neosoul": "sophisticated late-night alternative R&B, neo-soul, jazzy pocket",
    "hiphop": "warm jazzy instrumental hip-hop, laid-back boom-bap pocket",
    "house": "hypnotic late-night progressive deep house",
    "lofi": "warm jazzy lo-fi with dusty analog texture",
    "synthwave": "atmospheric analog synthwave",
    "ambient": "spacious cinematic atmospheric ambient",
    "pop": "modern refined pop",
}

EXPLICIT_GENRE_CHANGE_MAP: list[tuple[str, tuple[str, ...]]] = [
    ("alternative_rock", ("얼터너티브 록", "alternative rock", "radiohead", "라디오헤드", "아트록", "art-rock", "포스트록", "post-rock")),
    ("indie_rock", ("인디 록", "인디록", "indie rock", "shoegaze")),
    ("rnb_neosoul", ("네오소울", "neo-soul", "neo soul", "알앤비", "r&b", "rnb")),
    ("house", ("딥하우스", "deep house", "하우스 장르", "house genre")),
    ("hiphop", ("힙합 장르", "hip-hop genre", "붐뱁", "boom bap")),
    ("lofi", ("로파이 장르", "lo-fi genre", "lofi genre")),
    ("synthwave", ("신스웨이브", "synthwave")),
    ("ambient", ("앰비언트 장르", "ambient genre")),
    ("pop", ("팝 록으로", "팝으로 바꿔", "change genre to pop")),
]


def _detect_explicit_genre_override(instruction: str) -> str | None:
    low = instruction.lower()
    # Only treat as explicit genre override if user explicitly asks to change genre!
    wants_genre_change = any(
        k in low for k in ("장르를", "장르로", "스타일을 바꿔", "change genre", "switch genre", "make it into")
    )
    if not wants_genre_change:
        return None
    for g, kws in EXPLICIT_GENRE_CHANGE_MAP:
        if any(k in low for k in kws):
            return g
    return None


def _upsert_instrument(
    items: list[InstrumentDNAItem],
    role: str,
    *,
    name: str | None = None,
    prominence: str | None = None,
    playing_style: str | None = None,
    timbre_notes: str | None = None,
) -> tuple[InstrumentDNAItem | None, InstrumentDNAItem]:
    existing = next((i for i in items if i.role == role), None)
    before = existing.model_copy(deep=True) if existing else None
    if existing is None:
        existing = InstrumentDNAItem(
            role=role,
            name=name or role.replace("_", " ").title(),
            prominence=(prominence or "featured"),  # type: ignore[arg-type]
            playingStyle=playing_style,
            timbreNotes=timbre_notes,
        )
        items.append(existing)
    else:
        if prominence is not None:
            existing.prominence = prominence  # type: ignore[arg-type]
        if playing_style is not None:
            existing.playingStyle = playing_style
        if timbre_notes is not None:
            existing.timbreNotes = timbre_notes
    return before, existing


def compute_prompt_diff(
    dna: MusicDNA,
    instruction: str,
    *,
    intent: EditIntentType,
    parent_prompt_version: PromptVersion | None = None,
    target_instruments: list[str] | None = None,
    proposed_genre_override: str | None = None,
) -> dict[str, Any]:
    """Convert a follow-up user instruction into a structured PromptDiff + updated MusicDNA copy.

    Strictly preserves unrequested identity/structure/vocal/instrument fields and blocks silent genre drift.
    """
    text = instruction.strip()
    low = text.lower()
    updated_dna = dna.model_copy(deep=True)
    changes: list[PromptDiffChange] = []
    preserved_fields: list[str] = []
    updated_fields: list[str] = []
    blocked_drift_fields: list[str] = []

    base_genre = dna.identity.genre or dna.plannedIdentity.genre
    explicit_genre = _detect_explicit_genre_override(text)

    # 1. Genre protection (Diff Guard — Section 12 & 31)
    if proposed_genre_override and proposed_genre_override != base_genre and explicit_genre != proposed_genre_override:
        blocked_drift_fields.append("identity.genre")
        changes.append(
            PromptDiffChange(
                field="identity.genre",
                operation="blocked_drift",
                before=base_genre,
                after=proposed_genre_override,
                reason="Blocked silent genre reset/drift not requested by user (allowSilentGenreReset=false).",
                requestedByUser=False,
            )
        )
        preserved_fields.append("genre")
    elif explicit_genre and explicit_genre != base_genre:
        updated_dna.identity.genre = explicit_genre
        updated_dna.plannedIdentity.genre = explicit_genre
        updated_fields.append("genre")
        changes.append(
            PromptDiffChange(
                field="identity.genre",
                operation="modify",
                before=base_genre,
                after=explicit_genre,
                reason="Explicit user-requested genre change.",
                requestedByUser=True,
            )
        )
    else:
        preserved_fields.append("genre")

    # 2. BPM & Key preservation unless explicitly requested
    bpm_m = re.search(r"(\d{2,3}(?:\.\d+)?)\s*bpm", low)
    if bpm_m:
        new_bpm = round(float(bpm_m.group(1)), 1)
        if 45.0 <= new_bpm <= 220.0 and new_bpm != updated_dna.musicalStructure.bpm:
            changes.append(
                PromptDiffChange(
                    field="musicalStructure.bpm",
                    operation="modify",
                    before=updated_dna.musicalStructure.bpm,
                    after=new_bpm,
                    reason="Explicit BPM requested by user.",
                )
            )
            updated_dna.musicalStructure.bpm = new_bpm
            updated_fields.append("bpm")
        else:
            preserved_fields.append("bpm")
    else:
        preserved_fields.append("bpm")

    key_m = re.search(r"\b([A-G][#b]?)\s*(minor|major|min|maj)\b", text, re.IGNORECASE)
    if key_m:
        root = key_m.group(1).upper()
        if len(root) == 2 and root[1] == "B":
            root = root[0] + "b"
        mode = "minor" if key_m.group(2).lower().startswith("min") else "major"
        new_key = f"{root} {mode}"
        if new_key != updated_dna.musicalStructure.key:
            changes.append(
                PromptDiffChange(
                    field="musicalStructure.key",
                    operation="modify",
                    before=updated_dna.musicalStructure.key,
                    after=new_key,
                    reason="Explicit key requested by user.",
                )
            )
            updated_dna.musicalStructure.key = new_key
            updated_fields.append("key")
        else:
            preserved_fields.append("key")
    else:
        preserved_fields.append("key")

    preserved_fields.extend(["chords", "motif"])

    # 3. Mood / Atmosphere delta (additive, never replacing core melancholic/experimental identity!)
    mood_additions: list[str] = []
    if any(k in low for k in ("몽환", "dreamy", "ethereal", "hazy", "atmospheric")):
        mood_additions.append("dreamy atmospheric haze")
    if any(k in low for k in ("어둡", "허무", "다크", "dark", "melancholic", "bleak")):
        mood_additions.append("dark melancholic tension")
    if any(k in low for k in ("따뜻", "warm")):
        mood_additions.append("warm intimate tone")
    if any(k in low for k in ("강렬", "터지", "intense", "explosive", "climax")):
        mood_additions.append("building emotional intensity")
    if any(k in low for k in ("잔잔", "차분", "hushed", "intimate", "restrained")):
        mood_additions.append("hushed restrained intimacy")

    if mood_additions:
        before_mood = list(updated_dna.identity.mood)
        for m_item in mood_additions:
            if m_item not in updated_dna.identity.mood:
                updated_dna.identity.mood.append(m_item)
                updated_dna.plannedIdentity.mood = list(updated_dna.identity.mood)
        if updated_dna.identity.mood != before_mood:
            changes.append(
                PromptDiffChange(
                    field="identity.mood",
                    operation="enhance",
                    before=before_mood,
                    after=list(updated_dna.identity.mood),
                    reason="User-requested atmospheric nuance added while preserving core mood.",
                )
            )
            updated_fields.append("mood")
        else:
            preserved_fields.append("mood")
    else:
        preserved_fields.append("mood")

    # 4. Vocal Policy Preservation (Section 25 & TEST 07!)
    explicit_no_vocal = any(k in low for k in ("보컬 빼", "보컬 없", "무보컬", "인스트루멘탈", "instrumental only", "remove vocal"))
    explicit_add_vocal = any(k in low for k in ("보컬 추가", "보컬 넣어", "가사 넣", "add vocal", "with lyrics"))
    if explicit_no_vocal and updated_dna.vocalProfile.hasVocals:
        before_v = updated_dna.vocalProfile.model_dump()
        updated_dna.vocalProfile.hasVocals = False
        updated_dna.vocalProfile.instrumentalPolicy = "instrumental_strict"
        changes.append(
            PromptDiffChange(
                field="vocalProfile",
                operation="remove",
                before=before_v,
                after=updated_dna.vocalProfile.model_dump(),
                reason="Explicit user request to remove vocals.",
            )
        )
        updated_fields.append("vocalProfile")
    elif explicit_add_vocal and not updated_dna.vocalProfile.hasVocals:
        before_v = updated_dna.vocalProfile.model_dump()
        updated_dna.vocalProfile.hasVocals = True
        updated_dna.vocalProfile.instrumentalPolicy = "vocal_enabled"
        changes.append(
            PromptDiffChange(
                field="vocalProfile",
                operation="add",
                before=before_v,
                after=updated_dna.vocalProfile.model_dump(),
                reason="Explicit user request to enable vocals.",
            )
        )
        updated_fields.append("vocalProfile")
    else:
        preserved_fields.append("vocalProfile")

    # 5. Instrument Role Diffs (preserving all previously added/modified instruments!)
    inst_targets = list(target_instruments or [])
    # Split clauses so "기타를 조금 줄이고 피아노를 넣어줘" handles BOTH guitar=reduce AND piano=add accurately!
    clauses = re.split(r"(?:하고|이고|고|,|and|while|but)", low)
    handled_roles: set[str] = set()

    def _apply_inst_clause(role: str, clause: str) -> None:
        handled_roles.add(role)
        if any(k in clause for k in ("빼", "제거", "없애", "remove", "omit")):
            before, after = _upsert_instrument(updated_dna.instrumentation, role, prominence="removed")
            changes.append(
                PromptDiffChange(
                    field=f"instrumentation.{role}",
                    operation="remove",
                    before=before.model_dump() if before else None,
                    after=after.model_dump(),
                    reason=f"User requested removing/omitting {role}.",
                )
            )
            updated_fields.append(f"instrument:{role}")
            return
        if any(k in clause for k in ("줄여", "줄이", "낮춰", "약하게", "덜", "reduce", "less", "subtl", "softer")):
            before, after = _upsert_instrument(
                updated_dna.instrumentation,
                role,
                prominence="supporting",
                playing_style="restrained supporting texture",
            )
            changes.append(
                PromptDiffChange(
                    field=f"instrumentation.{role}",
                    operation="reduce",
                    before=before.model_dump() if before else None,
                    after=after.model_dump(),
                    reason=f"User requested reducing {role} prominence to supporting texture.",
                )
            )
            updated_fields.append(f"instrument:{role}")
            return
        if any(k in clause for k in ("추가", "넣어", "얹어", "더해", "add", "introduce")):
            style_note = (
                "expressive melodic phrasing integrated into existing harmony"
                if any(k in clause for k in ("멜로디", "melody", "솔로", "solo"))
                else "tasteful arrangement layer matching existing genre DNA"
            )
            before, after = _upsert_instrument(
                updated_dna.instrumentation,
                role,
                prominence="featured",
                playing_style=style_note,
            )
            changes.append(
                PromptDiffChange(
                    field=f"instrumentation.{role}",
                    operation="add",
                    before=before.model_dump() if before else None,
                    after=after.model_dump(),
                    reason=f"User requested adding {role} while preserving existing genre & harmony.",
                )
            )
            updated_fields.append(f"instrument:{role}")
            return
        if any(k in clause for k in ("실험적", "불규칙", "독특", "변칙", "experimental", "irregular", "syncopat")):
            style_note = "experimental syncopated rhythmic phrasing, unconventional accents and organic fills"
            before, after = _upsert_instrument(
                updated_dna.instrumentation,
                role,
                prominence="featured",
                playing_style=style_note,
            )
            changes.append(
                PromptDiffChange(
                    field=f"instrumentation.{role}",
                    operation="enhance",
                    before=before.model_dump() if before else None,
                    after=after.model_dump(),
                    reason=f"User requested more experimental/expressive {role}.",
                )
            )
            updated_fields.append(f"instrument:{role}")
            return
        # General refinement of target instrument
        style_note = "developed, more expressive phrasing preserving original motif and tone"
        before, after = _upsert_instrument(
            updated_dna.instrumentation,
            role,
            playing_style=style_note,
        )
        changes.append(
            PromptDiffChange(
                field=f"instrumentation.{role}",
                operation="modify",
                before=before.model_dump() if before else None,
                after=after.model_dump(),
                reason=f"User requested refining {role} performance.",
            )
        )
        updated_fields.append(f"instrument:{role}")

    role_kw_map = {
        "guitar": ("기타", "guitar", "일렉", "통기타", "리프"),
        "piano": ("피아노", "건반", "로즈", "piano", "rhodes", "keys"),
        "drums": ("드럼", "비트", "퍼커션", "drum", "percussion"),
        "bass": ("베이스", "bass"),
        "strings": ("바이올린", "스트링", "violin", "strings"),
        "synth": ("신스", "패드", "synth", "pad"),
    }
    for clause in clauses:
        for role, kws in role_kw_map.items():
            if role in inst_targets and role not in handled_roles and any(k in clause for k in kws):
                _apply_inst_clause(role, clause)
    for role in inst_targets:
        if role not in handled_roles and role != "vocals":
            _apply_inst_clause(role, low)

    # 6. Arrangement / Bridge / Lead Instrument Development (when no specific instrument named)
    if intent == "EXTEND_MUSIC" or any(k in low for k in ("브릿지", "브리지", "bridge")):
        bars_m = re.search(r"(\d+)\s*(?:마디|bars?)", low)
        br_bars = int(bars_m.group(1)) if bars_m else 8
        sec_entry = {
            "name": "BRIDGE",
            "bars": br_bars,
            "note": "Contrasting yet harmonically connected bridge preserving core DNA",
        }
        if not any(str(s.get("name", "")).upper() == "BRIDGE" for s in updated_dna.musicalStructure.arrangement):
            updated_dna.musicalStructure.arrangement.append(sec_entry)
        changes.append(
            PromptDiffChange(
                field="musicalStructure.arrangement",
                operation="add",
                before=len(dna.musicalStructure.arrangement),
                after=sec_entry,
                reason=f"User requested extending arrangement with a {br_bars}-bar bridge.",
            )
        )
        updated_fields.append("arrangement:bridge")
    elif not updated_fields and intent in ("REFINE_EXISTING", "ALTERNATIVE_TAKE"):
        # Lead performance development without breaking identity!
        if any(k in low for k in ("중심 악기", "연주를 조금 더 발전", "발전시켜", "develop", "expressive", "감각적")):
            if updated_dna.instrumentation:
                lead = updated_dna.instrumentation[0]
                before = lead.model_copy(deep=True)
                lead.playingStyle = (
                    f"{lead.playingStyle}; richer harmonic phrasing, nuanced dynamics and melodic development"
                    if lead.playingStyle
                    else "richer harmonic phrasing, nuanced dynamics and melodic development"
                )
                changes.append(
                    PromptDiffChange(
                        field=f"instrumentation.{lead.role}",
                        operation="enhance",
                        before=before.model_dump(),
                        after=lead.model_dump(),
                        reason="User requested developing the central instrument's performance while preserving identity.",
                    )
                )
                updated_fields.append(f"instrument:{lead.role}")
            else:
                changes.append(
                    PromptDiffChange(
                        field="musicalStructure.signatureMotif",
                        operation="enhance",
                        before=dna.musicalStructure.signatureMotif,
                        after="developed central performance phrasing preserving core motif",
                        reason="User requested musical refinement preserving existing identity.",
                    )
                )
                updated_fields.append("performance_development")
        elif intent == "SOUND_DESIGN":
            updated_dna.soundProfile["latestSoundDesignRequest"] = text
            changes.append(
                PromptDiffChange(
                    field="soundProfile",
                    operation="enhance",
                    before=dna.soundProfile,
                    after=updated_dna.soundProfile,
                    reason="Non-destructive Studio FX sound design refinement.",
                )
            )
            updated_fields.append("soundProfile")

    # Deduplicate preserved vs updated cleanly
    preserved_clean = [f for f in dict.fromkeys(preserved_fields) if f not in updated_fields]
    updated_clean = list(dict.fromkeys(updated_fields))

    # Compile deduplicated effective prompt strictly from updated MusicDNA (never concatenating raw chat!)
    effective_prompt = compile_style_prompt_from_dna(updated_dna, intent=intent, user_instruction=text)
    updated_dna.generation.effectiveStylePrompt = effective_prompt

    prompt_ver = PromptVersion(
        versionId=make_id("pv"),
        parentVersionId=parent_prompt_version.versionId if parent_prompt_version else None,
        rootVersionId=(
            parent_prompt_version.rootVersionId or parent_prompt_version.versionId
            if parent_prompt_version
            else None
        ),
        userInstruction=text,
        editIntent=intent,
        previousPrompt=(
            parent_prompt_version.effectivePrompt
            if parent_prompt_version
            else dna.generation.effectiveStylePrompt
        ),
        structuredChanges=changes,
        preservedFields=preserved_clean,
        updatedFields=updated_clean,
        blockedDriftFields=blocked_drift_fields,
        effectivePrompt=effective_prompt,
        generationParameters=dict(updated_dna.generation.parameters),
    )
    if prompt_ver.rootVersionId is None:
        prompt_ver.rootVersionId = prompt_ver.versionId

    return {
        "updatedDna": updated_dna,
        "promptVersion": prompt_ver,
        "diffGuardPassed": len(blocked_drift_fields) == 0,
        "blockedDriftFields": blocked_drift_fields,
        "preservedFields": preserved_clean,
        "updatedFields": updated_clean,
    }


def validate_prompt_diff(
    parent_dna: MusicDNA,
    candidate_dna: MusicDNA,
    prompt_version: PromptVersion,
    *,
    allow_genre_change: bool = False,
) -> dict[str, Any]:
    """Pre-generation Gate B Prompt Continuity validator. Blocks unintended genre/vocal/BPM/key drift."""
    issues: list[str] = []
    warnings: list[str] = []

    parent_genre = parent_dna.identity.genre or parent_dna.plannedIdentity.genre
    cand_genre = candidate_dna.identity.genre or candidate_dna.plannedIdentity.genre
    if parent_genre and cand_genre and parent_genre != cand_genre and not allow_genre_change:
        if "genre" not in prompt_version.updatedFields:
            issues.append(f"Unintended genre drift blocked: '{parent_genre}' -> '{cand_genre}'.")

    # Check vocal policy didn't silently flip
    if parent_dna.vocalProfile.hasVocals != candidate_dna.vocalProfile.hasVocals:
        if "vocalProfile" not in prompt_version.updatedFields:
            issues.append(
                f"Unintended vocal policy drift blocked: hasVocals {parent_dna.vocalProfile.hasVocals} -> {candidate_dna.vocalProfile.hasVocals}."
            )

    # Check BPM didn't reset wildly unless requested
    p_bpm = parent_dna.musicalStructure.bpm
    c_bpm = candidate_dna.musicalStructure.bpm
    if p_bpm and c_bpm and abs(float(p_bpm) - float(c_bpm)) > 2.0 and "bpm" not in prompt_version.updatedFields:
        issues.append(f"Unintended BPM reset blocked: {p_bpm} -> {c_bpm}.")

    # Check key didn't reset unless requested
    if (
        parent_dna.musicalStructure.key
        and candidate_dna.musicalStructure.key
        and parent_dna.musicalStructure.key != candidate_dna.musicalStructure.key
        and "key" not in prompt_version.updatedFields
    ):
        issues.append(
            f"Unintended key reset blocked: '{parent_dna.musicalStructure.key}' -> '{candidate_dna.musicalStructure.key}'."
        )

    # Check for conflicting descriptors inside effective prompt (e.g. bright pop injected into dark alt-rock)
    eff_low = prompt_version.effectivePrompt.lower()
    if parent_genre in ("alternative_rock", "indie_rock", "slowcore") and any(
        k in eff_low for k in ("fender rhodes", "neo-soul", "boom-bap", "commercial pop rock")
    ):
        if "genre" not in prompt_version.updatedFields:
            issues.append("Unrelated Native Performance / genre template leaked into existing rock Music DNA prompt.")

    if prompt_version.blockedDriftFields:
        warnings.append(f"Diff guard neutralized unrequested drift on: {', '.join(prompt_version.blockedDriftFields)}")

    return {
        "passed": len(issues) == 0,
        "status": "PASS" if len(issues) == 0 else "FAIL",
        "promptDriftDetected": len(issues) > 0,
        "issues": issues,
        "warnings": warnings,
    }


def compile_style_prompt_from_dna(
    dna: MusicDNA,
    *,
    intent: EditIntentType = "REFINE_EXISTING",
    user_instruction: str = "",
) -> str:
    """Compile a clean, deduplicated, YuE2-safe effective style prompt strictly from Music DNA.

    - Preserves original genre, mood, BPM, key, harmony, instrumentation roles, and vocal policy.
    - Omits instruments marked `removed` completely (NEVER writes negative tokens like 'no violin' which poison YuE2 attention!).
    - Keeps prompt concise and within YuE2 style tag limits (~450 chars).
    """
    parts: list[str] = []
    instrumental = not dna.vocalProfile.hasVocals

    genre = dna.identity.genre or dna.plannedIdentity.genre or "alternative_rock"
    genre_desc = GENRE_CANONICAL_DESCRIPTORS.get(genre, genre.replace("_", " "))
    subgenres = [s for s in dna.identity.subgenres if s and s.lower() not in genre_desc.lower()]
    if subgenres:
        genre_desc = f"{genre_desc}, {', '.join(subgenres[:3])}"

    bpm = dna.musicalStructure.bpm
    key = dna.musicalStructure.key
    ts = dna.musicalStructure.timeSignature or "4/4"

    header_bits: list[str] = []
    if instrumental:
        header_bits.append("Strictly instrumental")
    header_bits.append(genre_desc)
    if bpm:
        header_bits.append(f"{int(round(float(bpm)))} BPM")
    if key:
        header_bits.append(key)
    header_bits.append(ts)
    parts.append(", ".join(header_bits))

    # Mood & style descriptors
    mood_bits = list(dict.fromkeys([*dna.identity.mood, *dna.identity.styleDescriptors]))
    if mood_bits:
        parts.append("Mood and texture: " + ", ".join(mood_bits[:5]))

    # Active instrumentation (strictly OMIT removed instruments — never negate them!)
    active_insts = [i for i in dna.instrumentation if i.prominence != "removed"]
    if active_insts:
        inst_strs: list[str] = []
        for item in active_insts[:6]:
            desc = item.name
            if item.prominence == "lead":
                desc = f"lead {desc}"
            elif item.prominence == "featured":
                desc = f"featured {desc}"
            elif item.prominence == "supporting":
                desc = f"subtle supporting {desc}"
            elif item.prominence == "subtle":
                desc = f"restrained background {desc}"
            if item.playingStyle:
                desc = f"{desc} ({item.playingStyle})"
            inst_strs.append(desc)
        parts.append("Instrumentation: " + "; ".join(inst_strs))

    # Harmony & groove
    chords = [c for c in dna.musicalStructure.chordProgression if c and c not in ("N/C", "uncertain")]
    if chords:
        parts.append("Harmonic movement: " + " - ".join(chords[:6]))
    if dna.musicalStructure.grooveProfile and dna.musicalStructure.grooveProfile.get("feel"):
        parts.append(f"Groove: {str(dna.musicalStructure.grooveProfile['feel']).replace('_', ' ')}")

    # Arrangement / bridge cue for EXTEND_MUSIC
    if intent == "EXTEND_MUSIC":
        parts.append("Seamless musical continuation into a contrasting yet harmonically connected bridge section")

    # Vocal profile preservation (Section 25)
    if dna.vocalProfile.hasVocals:
        v_bits = [x for x in (dna.vocalProfile.vocalTone, dna.vocalProfile.vocalPhrasing) if x]
        if v_bits:
            parts.append("Vocal character: " + ", ".join(v_bits))
    else:
        parts.append("Organic studio recording, acoustic and electric instruments only, instrumental only")

    # Deduplicate and bound length cleanly
    compiled = ". ".join(p.strip().rstrip(".") for p in parts if p and p.strip()) + "."
    if len(compiled) > 680:
        compiled = compiled[:676].rsplit(" ", 1)[0].rstrip(".,; ") + "."
    return compiled

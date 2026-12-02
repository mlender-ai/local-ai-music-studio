import React, { useCallback, useEffect, useState } from "react";
import {
  ArrowLeftRight,
  Eye,
  GitBranch,
  Play,
  RefreshCw,
  Repeat,
  RotateCcw,
  Scissors,
  ShieldCheck,
  Square,
  Wand2,
} from "lucide-react";
import { audioEngine } from "../audio/audioEngine";
import { useDaw } from "../commands/store";
import { dawApi } from "../project/api";

interface YuE2SongSummary {
  song_id: string;
  parent_version_id?: string | null;
  version_number: number;
  title: string;
  duration_sec: number;
  approval_state: string;
  notes?: string;
}

interface YuE2EditDelta {
  targetRangeSec?: [number, number];
  deltaRmsDb?: number;
  chromaDistance?: number;
  spectralCentroidShiftHz?: number;
  envelopeCorr?: number;
  waveformNovelty?: number;
  audibilityVerdict?: string;
}

interface YuE2EditSummary {
  edit_id: string;
  parent_song_id: string;
  result_song_id: string;
  op: string;
  edit_scope_label: string;
  target_bars: [number, number] | null;
  target_time_range_sec?: [number, number] | null;
  take_version: string;
  listening_status: string;
  protected_regions?: { protectedPcmExact?: boolean };
  metrics?: { editDelta?: YuE2EditDelta; wallSec?: number };
}

interface YuE2PresetSpec {
  label: string;
  description: string;
  cfgScale: number;
  insMode: string;
  melodyShiftSemitones: number;
}

interface YuE2CompiledBarDiff {
  bar_number: number;
  before_vocal: string;
  after_vocal: string;
  before_ins: string;
  after_ins: string;
}

interface YuE2CompiledPlan {
  mode: string;
  mode_label: string;
  target_bars: [number, number];
  key_sig: string;
  cfg_scale: number;
  temperature: number;
  expected_change_summary: string;
  bar_diffs: YuE2CompiledBarDiff[];
}

interface YuE2StudioState {
  initialized: boolean;
  projectId: string;
  rootSongId?: string | null;
  activeSongId?: string | null;
  capabilities?: { ready?: boolean; supportedActions?: string[]; unsupportedActions?: string[] };
  presets?: Record<string, YuE2PresetSpec>;
  integrity?: { allValid?: boolean; immutableOriginalMasterValid?: boolean };
  songs: YuE2SongSummary[];
  edits: YuE2EditSummary[];
}

const QUICK_PRESET_PROMPTS: Array<{ id: string; label: string; prompt: string }> = [
  { id: "strip_vocal_drums", label: "기타 빼고 보컬+드럼만", prompt: "기타 빼고 보컬이랑 드럼만 남겨줘." },
  { id: "lift_explosive", label: "더 높고 격하게", prompt: "보컬 더 높고 격하게 폭발시켜줘." },
  { id: "riff_variation", label: "리프 변주", prompt: "기타 리프 화려하게 변주해줘." },
  { id: "reharmonize_lift", label: "코드·화성 전환", prompt: "코드 진행 바꾸고 분위기 전환해줘." },
  { id: "stop_and_drop", label: "쉬었다가 터뜨리기", prompt: "한 마디 쉬었다가 폭발적으로 터뜨려줘." },
];

export function YuE2NativeEditPanel() {
  const { project, dispatch, showToast } = useDaw();
  const [state, setState] = useState<YuE2StudioState | null>(null);
  const [startBar, setStartBar] = useState(9);
  const [endBar, setEndBar] = useState(12);
  const [selectedPreset, setSelectedPreset] = useState<string>("strip_vocal_drums");
  const [editPrompt, setEditPrompt] = useState("기타 빼고 보컬이랑 드럼만 남겨줘.");
  const [chordsInput, setChordsInput] = useState("");
  const [melodyShift, setMelodyShift] = useState<string>("");
  const [compiledPlan, setCompiledPlan] = useState<YuE2CompiledPlan | null>(null);
  const [targetScope, setTargetScope] = useState<"expressive" | "guitar">("expressive");
  const [busy, setBusy] = useState(false);

  // Instant A/B Loop Comparison state
  const [abEditId, setAbEditId] = useState<string>("");
  const [abLooping, setAbLooping] = useState(false);
  const [abSide, setAbSide] = useState<"A" | "B">("A");
  const [abPosSec, setAbPosSec] = useState(0);
  const [abRangeSec, setAbRangeSec] = useState<[number, number]>([14.5, 24.5]);
  const [preRollSec, setPreRollSec] = useState(1.0);

  const refresh = useCallback(async () => {
    if (!project?.id) return;
    try {
      const res = (await dawApi.getYuE2StudioState(project.id)) as unknown as YuE2StudioState;
      setState(res);
      if (res.edits?.length && !abEditId) {
        const latest = res.edits[res.edits.length - 1];
        setAbEditId(latest.edit_id);
      }
    } catch {
      // Non-fatal in projects without YuE2 Native Studio state
    }
  }, [project?.id, abEditId]);

  useEffect(() => {
    void refresh();
  }, [refresh, project?.revision]);

  // Live playhead polling for A/B loop audition
  useEffect(() => {
    if (!abLooping) return;
    const timer = window.setInterval(() => {
      const st = audioEngine.getABLoopState();
      if (!st.active) {
        setAbLooping(false);
      } else {
        setAbPosSec(st.positionSec);
        setAbSide(st.side);
      }
    }, 60);
    return () => window.clearInterval(timer);
  }, [abLooping]);

  useEffect(() => {
    return () => {
      audioEngine.stopABLoop();
    };
  }, []);

  if (!project) return null;

  const beatsPerBar = Math.max(1, project.timeSignature?.numerator ?? 4);

  const handlePullFromTimelineLoop = () => {
    const lr = project.loopRegion;
    const b1 = Math.max(1, Math.floor(lr.startBeats / beatsPerBar) + 1);
    const b2 = Math.max(b1, Math.ceil(lr.endBeats / beatsPerBar));
    setStartBar(b1);
    setEndBar(b2);
    showToast(`타임라인 루프 구간 적용: Bars ${b1}–${b2}`, "info");
  };

  const handlePushToTimelineLoop = (b1: number, b2: number) => {
    const startBeats = Math.max(0, (b1 - 1) * beatsPerBar);
    const endBeats = Math.max(startBeats + beatsPerBar, b2 * beatsPerBar);
    dispatch({
      type: "transport.setLoop",
      payload: { enabled: true, startBeats, endBeats },
    });
    showToast(`타임라인에 Bars ${b1}–${b2} 루프 하이라이트 적용`, "info");
  };

  const parseCustomChords = (): string[] | null => {
    const parts = chordsInput
      .split(/[,\s|]+/)
      .map((s) => s.trim())
      .filter(Boolean);
    return parts.length > 0 ? parts : null;
  };

  const parseMelodyShift = (): number | null => {
    const t = melodyShift.trim();
    if (!t) return null;
    const n = Number(t);
    return Number.isFinite(n) ? Math.max(-12, Math.min(12, Math.round(n))) : null;
  };

  const handleCompilePreview = async () => {
    if (!state?.initialized) {
      showToast("YuE2 SongAsset이 초기화된 프로젝트에서 사용할 수 있습니다.", "error");
      return;
    }
    setBusy(true);
    try {
      const plan = (await dawApi.compileYuE2ExpressiveEdit(project.id, {
        prompt: editPrompt,
        parentSongId: state.activeSongId ?? null,
        startBar,
        endBar,
        preset: selectedPreset || null,
        chordsOverride: parseCustomChords(),
        melodyShiftSemitones: parseMelodyShift(),
      })) as unknown as YuE2CompiledPlan;
      setCompiledPlan(plan);
    } catch (err) {
      showToast(err instanceof Error ? err.message : "ABC 컴파일 미리보기 실패", "error");
    } finally {
      setBusy(false);
    }
  };

  const handleRunEdit = async () => {
    if (!state?.initialized) {
      showToast("YuE2 SongAsset이 먼저 초기화되어야 합니다.", "error");
      return;
    }
    setBusy(true);
    try {
      if (targetScope === "expressive") {
        const res = (await dawApi.runYuE2ExpressiveEdit(project.id, {
          prompt: editPrompt,
          parentSongId: state.activeSongId ?? null,
          startBar,
          endBar,
          preset: selectedPreset || null,
          chordsOverride: parseCustomChords(),
          melodyShiftSemitones: parseMelodyShift(),
          setActive: false,
        })) as { edit?: YuE2EditSummary; editDelta?: YuE2EditDelta };
        if (res.edit?.edit_id) setAbEditId(res.edit.edit_id);
        const verdict = res.editDelta?.audibilityVerdict ?? "DONE";
        showToast(`표현력 강화 편집 완료 (Bars ${startBar}–${endBar} · ${verdict})`, "info");
      } else {
        await dawApi.replaceYuE2Stem(project.id, {
          parentSongId: state.activeSongId ?? null,
          targetStem: "guitar",
          startBar,
          endBar,
          styleOverride: editPrompt.trim() || null,
          takeVersion: `StemReplace_guitar_${startBar}_${endBar}`,
        });
        showToast(`기타 스템 교체 완료 (Bars ${startBar}–${endBar})`, "info");
      }
      await refresh();
    } catch (err) {
      showToast(err instanceof Error ? err.message : "YuE2 네이티브 편집 실패", "error");
    } finally {
      setBusy(false);
    }
  };

  const selectedEdit = (state?.edits ?? []).find((e) => e.edit_id === abEditId) ?? state?.edits?.[state.edits.length - 1];

  const handleStartABLoop = async (side: "A" | "B" = "A") => {
    if (!selectedEdit) {
      showToast("비교할 편집 테이크가 아직 없습니다.", "error");
      return;
    }
    const tr = selectedEdit.target_time_range_sec ?? [0, 8];
    const startSec = Math.max(0, tr[0] - preRollSec);
    const endSec = tr[1] + preRollSec;
    setAbRangeSec([startSec, endSec]);
    if (selectedEdit.target_bars) {
      handlePushToTimelineLoop(selectedEdit.target_bars[0], selectedEdit.target_bars[1]);
    }
    try {
      const urlA = dawApi.yue2SongAudioUrl(project.id, selectedEdit.parent_song_id);
      const urlB = dawApi.yue2SongAudioUrl(project.id, selectedEdit.result_song_id);
      await audioEngine.startABLoop(urlA, urlB, startSec, endSec, side);
      setAbSide(side);
      setAbLooping(true);
    } catch (err) {
      showToast(err instanceof Error ? err.message : "A/B 루프 재생 실패", "error");
    }
  };

  const handleToggleAB = (nextSide: "A" | "B") => {
    setAbSide(nextSide);
    if (abLooping) {
      audioEngine.switchABChannel(nextSide);
    } else {
      void handleStartABLoop(nextSide);
    }
  };

  const handleStopAB = () => {
    audioEngine.stopABLoop();
    setAbLooping(false);
  };

  const handleRestore = async (songId: string) => {
    setBusy(true);
    try {
      await dawApi.restoreYuE2Version(project.id, songId);
      await refresh();
      showToast(`버전 복원 완료: ${songId} (원본 SHA-256 무결성 확인)`, "info");
    } catch (err) {
      showToast(err instanceof Error ? err.message : "복원 실패", "error");
    } finally {
      setBusy(false);
    }
  };

  const abProgressPct =
    abRangeSec[1] > abRangeSec[0]
      ? Math.max(0, Math.min(100, ((abPosSec - abRangeSec[0]) / (abRangeSec[1] - abRangeSec[0])) * 100))
      : 0;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 8 }} data-testid="yue2-native-edit-panel">
      {/* Header & Runtime Guard */}
      <div className="producer-card" style={{ padding: "8px 10px", gap: 6 }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
          <span style={{ fontSize: 11, fontWeight: 700, display: "flex", alignItems: "center", gap: 5 }}>
            <Scissors size={12} /> YuE2 Expressive Studio (Metal)
          </span>
          <button className="icon-btn" onClick={() => void refresh()} title="상태 새로고침">
            <RefreshCw size={11} />
          </button>
        </div>
        <div className="mono" style={{ fontSize: 9.5, color: "var(--text-muted)", display: "flex", gap: 8, flexWrap: "wrap" }}>
          <span>Runtime: {state?.capabilities?.ready ? "READY (MTL0)" : "UNAVAILABLE"}</span>
          <span>
            PCM Guard: {state?.integrity?.immutableOriginalMasterValid ? "SHA-256 EXACT" : state?.initialized ? "CHECK" : "NO SONG ASSET"}
          </span>
        </div>
      </div>

      {/* Expressive Intent -> ABC Compiler */}
      <div className="producer-card" style={{ padding: "8px 10px", gap: 6 }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
          <span style={{ fontSize: 10.5, fontWeight: 600 }}>표현력 강화 편집 (자연어 → ABC 악보 자동 컴파일)</span>
          <button
            onClick={handlePullFromTimelineLoop}
            style={{ height: 20, padding: "0 6px", fontSize: 9 }}
            title="DAW 타임라인 루프 구간을 시작/끝 마디로 불러옵니다"
          >
            타임라인 구간 적용
          </button>
        </div>

        {/* Bar Range & Scope */}
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1.5fr", gap: 6 }}>
          <label style={{ fontSize: 9.5 }}>
            Start Bar
            <input
              type="number"
              min={1}
              value={startBar}
              onChange={(e) => setStartBar(Math.max(1, Number(e.target.value) || 1))}
              style={{ width: "100%", marginTop: 2 }}
            />
          </label>
          <label style={{ fontSize: 9.5 }}>
            End Bar
            <input
              type="number"
              min={1}
              value={endBar}
              onChange={(e) => setEndBar(Math.max(startBar, Number(e.target.value) || startBar))}
              style={{ width: "100%", marginTop: 2 }}
            />
          </label>
          <label style={{ fontSize: 9.5 }}>
            Mode
            <select
              value={targetScope}
              onChange={(e) => setTargetScope(e.target.value as "expressive" | "guitar")}
              style={{ width: "100%", marginTop: 2 }}
            >
              <option value="expressive">ABC 악보+밀도 통합 편집</option>
              <option value="guitar">기타 스템 교체 (htdemucs_6s)</option>
            </select>
          </label>
        </div>

        {/* Quick 1-click Korean Producer Presets */}
        <div style={{ display: "flex", flexWrap: "wrap", gap: 4 }}>
          {QUICK_PRESET_PROMPTS.map((p) => (
            <button
              key={p.id}
              className={`pill-toggle ${selectedPreset === p.id ? "active" : ""}`}
              style={{ height: 21, padding: "0 7px", fontSize: 9.5 }}
              onClick={() => {
                setSelectedPreset(p.id);
                setEditPrompt(p.prompt);
              }}
            >
              {p.label}
            </button>
          ))}
        </div>

        <input
          type="text"
          placeholder="자연어 편곡 지시 (예: 기타 빼고 보컬+드럼만, 더 높고 격하게)..."
          value={editPrompt}
          onChange={(e) => {
            setEditPrompt(e.target.value);
            setSelectedPreset("");
          }}
          style={{ width: "100%", fontSize: 10.5 }}
        />

        {/* Optional direct musical overrides */}
        <div style={{ display: "grid", gridTemplateColumns: "1.6fr 1fr", gap: 6 }}>
          <input
            type="text"
            placeholder="코드 직접 지정 (옵션, 예: F, C, Bb, A7)"
            value={chordsInput}
            onChange={(e) => setChordsInput(e.target.value)}
            style={{ fontSize: 9.5 }}
          />
          <input
            type="text"
            placeholder="보컬 음정 이동 (예: +4)"
            value={melodyShift}
            onChange={(e) => setMelodyShift(e.target.value)}
            style={{ fontSize: 9.5 }}
          />
        </div>

        <div style={{ display: "grid", gridTemplateColumns: "1fr 1.6fr", gap: 6 }}>
          <button
            disabled={busy || !state?.initialized}
            onClick={() => void handleCompilePreview()}
            style={{ height: 26, fontSize: 10, justifyContent: "center", display: "flex", alignItems: "center", gap: 4 }}
          >
            <Eye size={11} /> ABC 변환 미리보기
          </button>
          <button
            className="pill-toggle active"
            disabled={busy || !state?.initialized || !state?.capabilities?.ready}
            onClick={() => void handleRunEdit()}
            style={{ height: 26, fontSize: 10.5, justifyContent: "center" }}
          >
            <Wand2 size={11} />
            {busy ? "Metal yue-edit 실행 중..." : "편집 실행 (원본 보호)"}
          </button>
        </div>

        {/* Live Before/After ABC Bar Diff Preview */}
        {compiledPlan && (
          <div
            style={{
              background: "rgba(0,0,0,0.28)",
              border: "1px solid var(--border-subtle)",
              borderRadius: 4,
              padding: "6px 8px",
              fontSize: 9.2,
            }}
          >
            <div style={{ fontWeight: 700, color: "#a9e1ba", marginBottom: 4 }}>
              {compiledPlan.expected_change_summary}
            </div>
            {compiledPlan.bar_diffs.map((d) => (
              <div key={d.bar_number} className="mono" style={{ marginBottom: 3, lineHeight: 1.35 }}>
                <span style={{ color: "#ffd580" }}>Bar {d.bar_number}:</span>{" "}
                <span style={{ color: "var(--text-muted)" }}>Ins {d.before_ins}</span>{" "}
                <span>→</span> <span style={{ color: "#9ce5ff" }}>{d.after_ins}</span>
                {d.before_vocal !== d.after_vocal && (
                  <div style={{ paddingLeft: 10, color: "#c8f5c8" }}>
                    Voc: {d.before_vocal} → {d.after_vocal}
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Instant Sample-Synchronized A/B Loop Audition */}
      <div className="producer-card" style={{ padding: "8px 10px", gap: 6 }} data-testid="yue2-ab-loop-box">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
          <span style={{ fontSize: 10.5, fontWeight: 600, display: "flex", alignItems: "center", gap: 5 }}>
            <ArrowLeftRight size={11} /> 편집 구간 즉시 A/B 반복 비교
          </span>
          <label className="mono" style={{ fontSize: 9, color: "var(--text-muted)", display: "flex", alignItems: "center", gap: 4 }}>
            앞뒤 여유
            <select
              value={preRollSec}
              onChange={(e) => setPreRollSec(Number(e.target.value))}
              style={{ fontSize: 9, height: 18 }}
            >
              <option value={0}>0초 (정확히 편집마디만)</option>
              <option value={1}>±1초 (이음새 포함)</option>
              <option value={2}>±2초</option>
            </select>
          </label>
        </div>

        {(state?.edits?.length ?? 0) === 0 ? (
          <div style={{ fontSize: 9.5, color: "var(--text-muted)" }}>
            편집 테이크가 생성되면 여기서 편집 마디만 원곡(A)↔편집본(B)으로 끊김 없이 즉시 전환하며 비교할 수 있습니다.
          </div>
        ) : (
          <>
            <select
              value={selectedEdit?.edit_id ?? ""}
              onChange={(e) => {
                setAbEditId(e.target.value);
                handleStopAB();
              }}
              style={{ width: "100%", fontSize: 10 }}
            >
              {(state?.edits ?? []).map((ed) => (
                <option key={ed.edit_id} value={ed.edit_id}>
                  {ed.take_version} · Bars {ed.target_bars ? `${ed.target_bars[0]}–${ed.target_bars[1]}` : "?"} (
                  {ed.metrics?.editDelta?.audibilityVerdict ?? ed.op})
                </option>
              ))}
            </select>

            {/* Giant 1-Click Synchronized A/B Controls */}
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr auto", gap: 5 }}>
              <button
                className={`pill-toggle ${abLooping && abSide === "A" ? "active" : ""}`}
                onClick={() => handleToggleAB("A")}
                style={{ height: 28, fontSize: 10.5, justifyContent: "center", fontWeight: 700 }}
              >
                <Play size={10} /> A · 원곡 (Original)
              </button>
              <button
                className={`pill-toggle ${abLooping && abSide === "B" ? "active" : ""}`}
                onClick={() => handleToggleAB("B")}
                style={{ height: 28, fontSize: 10.5, justifyContent: "center", fontWeight: 700 }}
              >
                <Repeat size={10} /> B · 편집본 (Take)
              </button>
              <button onClick={handleStopAB} disabled={!abLooping} style={{ height: 28, padding: "0 8px" }} title="정지">
                <Square size={10} />
              </button>
            </div>

            {/* Live Loop Progress Bar */}
            <div style={{ display: "flex", flexDirection: "column", gap: 3 }}>
              <div
                style={{
                  height: 5,
                  borderRadius: 3,
                  background: "rgba(255,255,255,0.08)",
                  overflow: "hidden",
                }}
              >
                <div
                  style={{
                    width: `${abLooping ? abProgressPct : 0}%`,
                    height: "100%",
                    background: abSide === "A" ? "#7fb8ff" : "#7ee69e",
                    transition: "width 60ms linear",
                  }}
                />
              </div>
              <div className="mono" style={{ fontSize: 9, color: "var(--text-muted)", display: "flex", justifyContent: "space-between" }}>
                <span>
                  {abLooping
                    ? `재생 중 [${abSide === "A" ? "원곡" : "편집본"}] ${abPosSec.toFixed(1)}s`
                    : `루프 범위: ${selectedEdit?.target_time_range_sec ? `${Math.max(0, selectedEdit.target_time_range_sec[0] - preRollSec).toFixed(1)}s – ${(selectedEdit.target_time_range_sec[1] + preRollSec).toFixed(1)}s` : "-"}`}
                </span>
                <span>{selectedEdit?.protected_regions?.protectedPcmExact ? "미편집 PCM 100% 동일" : ""}</span>
              </div>
            </div>

            {/* Audibility Delta Telemetry */}
            {selectedEdit?.metrics?.editDelta && (
              <div
                className="mono"
                style={{
                  fontSize: 9,
                  display: "flex",
                  flexWrap: "wrap",
                  gap: 6,
                  padding: "4px 6px",
                  borderRadius: 4,
                  background: "rgba(255,255,255,0.04)",
                }}
              >
                <span
                  style={{
                    fontWeight: 700,
                    color:
                      selectedEdit.metrics.editDelta.audibilityVerdict === "CLEARLY_AUDIBLE"
                        ? "#7ee69e"
                        : selectedEdit.metrics.editDelta.audibilityVerdict === "MODERATE"
                          ? "#ffd580"
                          : "#ff9b85",
                  }}
                >
                  {selectedEdit.metrics.editDelta.audibilityVerdict}
                </span>
                <span>Chroma Δ {selectedEdit.metrics.editDelta.chromaDistance}</span>
                <span>RMS Δ {selectedEdit.metrics.editDelta.deltaRmsDb} dB</span>
                <span>밝기 Δ {selectedEdit.metrics.editDelta.spectralCentroidShiftHz} Hz</span>
              </div>
            )}
          </>
        )}
      </div>

      {/* Version Tree & Non-Destructive Restore */}
      <div className="producer-card" style={{ padding: "8px 10px", gap: 5 }}>
        <div style={{ fontSize: 10.5, fontWeight: 600, display: "flex", alignItems: "center", gap: 4 }}>
          <GitBranch size={11} /> Version Tree ({state?.songs?.length ?? 0}) &amp; Takes ({state?.edits?.length ?? 0})
        </div>
        {(state?.songs ?? []).map((song) => {
          const isActive = song.song_id === state?.activeSongId;
          return (
            <div
              key={song.song_id}
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                padding: "4px 6px",
                borderRadius: 4,
                background: isActive ? "rgba(99, 180, 124, 0.14)" : "var(--bg-panel)",
                border: "1px solid var(--border-subtle)",
                fontSize: 10,
              }}
            >
              <div>
                <div style={{ fontWeight: 600 }}>
                  v{song.version_number} · {song.title}
                </div>
                <div className="mono" style={{ fontSize: 8.5, color: "var(--text-muted)" }}>
                  {song.duration_sec.toFixed(1)}s · {song.approval_state}
                </div>
              </div>
              {!isActive && (
                <button
                  disabled={busy}
                  onClick={() => void handleRestore(song.song_id)}
                  style={{ height: 20, padding: "0 6px", fontSize: 9.5 }}
                >
                  <RotateCcw size={10} /> Restore
                </button>
              )}
              {isActive && (
                <span className="mono" style={{ fontSize: 9, color: "#a9e1ba", display: "flex", alignItems: "center", gap: 3 }}>
                  <ShieldCheck size={10} /> Active
                </span>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}

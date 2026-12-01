import React, { useCallback, useEffect, useState } from "react";
import { Check, Lock, Play, Plus, RefreshCw, Shield, Square, Unlock } from "lucide-react";
import { audioEngine } from "../audio/audioEngine";
import { useDaw } from "../commands/store";
import { dawApi } from "../project/api";

interface SessionItem {
  sessionId: string;
  trackId: string;
  instrumentRole: string;
  takeLabel: string;
  takeVersion: number;
  sourceEngine: string;
  sourceType: string;
  bars: [number, number];
  approvalState: string;
  lockState: string;
  isActiveOnTimeline: boolean;
  audioAssetId: string;
  qualityGate?: {
    technicalStatus?: string;
    audioIntegrityStatus?: string;
    harmonicCompatibilityStatus?: string;
    musicalQualityStatus?: string;
  };
}

interface LayerFirstStateView {
  projectId: string;
  revision: number;
  bpm: number;
  musicalIdentity?: Record<string, unknown>;
  approvedSessions: SessionItem[];
  candidateSessions: SessionItem[];
  lockedSessions: SessionItem[];
  snapshots: Array<{ snapshotId: string; label: string; revision: number }>;
}

const ROLE_OPTIONS = [
  { id: "drums", label: "Drums (Virtuosity CC0)", defaultStyle: "driving_alt_rock" },
  { id: "bass", label: "Bass (Fashionbass CC0)", defaultStyle: "picked_rock" },
  { id: "rhythm_guitar", label: "Rhythm Guitar (Emilyguitar + Amp)", defaultStyle: "aggressive_riff" },
  { id: "lead_guitar", label: "Lead Guitar (Expressive Space)", defaultStyle: "expressive_space_lead" },
  { id: "keys", label: "Keys (Wurlitzer/CP80 Space)", defaultStyle: "space_comping_wurlitzer" },
];

export function LayerFirstPanel() {
  const { project, openProjectById, showToast } = useDaw();
  const [state, setState] = useState<LayerFirstStateView | null>(null);
  const [contextInfo, setContextInfo] = useState<Record<string, unknown> | null>(null);
  const [role, setRole] = useState("rhythm_guitar");
  const [style, setStyle] = useState("aggressive_riff");
  const [startBar, setStartBar] = useState(1);
  const [endBar, setEndBar] = useState(8);
  const [busy, setBusy] = useState(false);
  const [playingId, setPlayingId] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    if (!project?.id) return;
    try {
      const [st, ctx] = await Promise.all([
        dawApi.getLayerFirstState(project.id),
        dawApi.getLayerFirstContext(project.id),
      ]);
      setState(st as unknown as LayerFirstStateView);
      setContextInfo(ctx);
    } catch {
      // Non-fatal in unit tests / projects without layer-first state
    }
  }, [project?.id]);

  useEffect(() => {
    void refresh();
  }, [refresh, project?.revision]);

  if (!project) return null;

  const allSessions: SessionItem[] = [
    ...(state?.approvedSessions ?? []),
    ...(state?.candidateSessions ?? []),
  ];

  const handleGenerate = async () => {
    setBusy(true);
    try {
      await dawApi.createLayerFirstSession(project.id, {
        role,
        style,
        engineId: "real_sampled_session",
        startBar,
        endBar,
        takeLabel: `Take ${allSessions.filter((s) => s.instrumentRole === role).length + 1}`,
        applyToTimeline: true,
      });
      await openProjectById(project.id, { force: true });
      await refresh();
      showToast(`Independent ${role} session generated (${style})`, "info");
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Failed to generate independent session", "error");
    } finally {
      setBusy(false);
    }
  };

  const handleToggleLock = async (s: SessionItem) => {
    setBusy(true);
    try {
      const nextLock = s.lockState === "track_locked" ? "unlocked" : "track_locked";
      const nextApproval = nextLock === "track_locked" ? "Locked" : "Approved";
      await dawApi.setLayerFirstApproval(project.id, s.sessionId, {
        approvalState: nextApproval,
        lockState: nextLock,
      });
      await openProjectById(project.id, { force: true });
      await refresh();
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Lock toggle failed", "error");
    } finally {
      setBusy(false);
    }
  };

  const handleActivate = async (s: SessionItem) => {
    setBusy(true);
    try {
      await dawApi.activateLayerFirstSession(project.id, s.sessionId);
      await openProjectById(project.id, { force: true });
      await refresh();
      showToast(`Activated ${s.instrumentRole} · ${s.takeLabel}`, "info");
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Take activation failed", "error");
    } finally {
      setBusy(false);
    }
  };

  const handleSoloPlay = async (s: SessionItem) => {
    if (playingId === s.sessionId) {
      audioEngine.stopReferencePreview();
      setPlayingId(null);
      return;
    }
    audioEngine.stopReferencePreview();
    await audioEngine.playReferencePreview(dawApi.assetFileUrl(project.id, s.audioAssetId), 0);
    setPlayingId(s.sessionId);
  };

  const spaceCount = Array.isArray(contextInfo?.availableSpaceWindows)
    ? (contextInfo?.availableSpaceWindows as unknown[]).length
    : 0;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 8 }} data-testid="layer-first-panel">
      {/* Shared Music Context Summary */}
      <div className="producer-card" style={{ padding: "7px 8px", gap: 4 }} data-testid="layer-first-context-card">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
          <span className="producer-label" style={{ display: "flex", alignItems: "center", gap: 4 }}>
            <Shield size={10} /> Layer-First Music Context
          </span>
          <button style={{ height: 18, padding: "0 5px", fontSize: 9 }} onClick={() => void refresh()}>
            <RefreshCw size={9} />
          </button>
        </div>
        <div style={{ fontSize: 10, color: "var(--text-secondary)", display: "flex", gap: 6, flexWrap: "wrap" }}>
          <span className="tag-badge">{project.bpm.toFixed(0)} BPM</span>
          <span className="tag-badge">{String(state?.musicalIdentity?.key ?? "E minor")}</span>
          <span className="tag-badge">Chords: {project.chordTrack?.length ?? 0}</span>
          <span className="tag-badge">Space Gaps: {spaceCount}</span>
          <span className="tag-badge" style={{ color: "#a9e1ba" }}>
            Locked: {state?.lockedSessions?.length ?? 0}
          </span>
        </div>
      </div>

      {/* Independent Session Generator */}
      <div className="producer-card" style={{ padding: "7px 8px", gap: 5 }} data-testid="layer-first-generator-card">
        <div className="producer-label">Add Independent Session</div>
        <select
          value={role}
          onChange={(e) => {
            const nextRole = e.target.value;
            setRole(nextRole);
            const found = ROLE_OPTIONS.find((r) => r.id === nextRole);
            if (found) setStyle(found.defaultStyle);
          }}
          style={{ height: 24, fontSize: 10 }}
          data-testid="lf-role-select"
        >
          {ROLE_OPTIONS.map((opt) => (
            <option key={opt.id} value={opt.id}>
              {opt.label}
            </option>
          ))}
        </select>
        <div style={{ display: "flex", gap: 4 }}>
          <input
            value={style}
            onChange={(e) => setStyle(e.target.value)}
            placeholder="Style preset"
            style={{ flex: 1, height: 22, fontSize: 10 }}
          />
          <input
            type="number"
            min={1}
            max={32}
            value={startBar}
            onChange={(e) => setStartBar(Math.max(1, Number(e.target.value) || 1))}
            style={{ width: 40, height: 22, fontSize: 10 }}
            title="Start Bar"
          />
          <input
            type="number"
            min={1}
            max={32}
            value={endBar}
            onChange={(e) => setEndBar(Math.max(startBar, Number(e.target.value) || 8))}
            style={{ width: 40, height: 22, fontSize: 10 }}
            title="End Bar"
          />
        </div>
        <button
          className="pill-toggle active"
          disabled={busy}
          onClick={() => void handleGenerate()}
          style={{ height: 24, fontSize: 10.5, justifyContent: "center" }}
          data-testid="btn-lf-generate-session"
        >
          <Plus size={11} /> {busy ? "Rendering..." : "Generate Independent Layer"}
        </button>
      </div>

      {/* Independent Sessions List */}
      <div className="producer-card" style={{ padding: "7px 8px", gap: 5 }} data-testid="layer-first-sessions-list">
        <div className="producer-label">Independent Sessions ({allSessions.length})</div>
        {allSessions.length === 0 ? (
          <div style={{ fontSize: 10, color: "var(--text-muted)" }}>
            No independent Audio-First sessions yet. Start with Drums, Bass, or Guitar above.
          </div>
        ) : (
          allSessions.map((s) => (
            <div
              key={s.sessionId}
              style={{
                padding: "5px 6px",
                borderRadius: 4,
                border: `1px solid ${s.isActiveOnTimeline ? "var(--accent-play)" : "var(--border-subtle)"}`,
                background: s.isActiveOnTimeline ? "rgba(99, 180, 124, 0.08)" : "#15171b",
                display: "flex",
                flexDirection: "column",
                gap: 4,
              }}
              data-testid={`lf-session-${s.sessionId}`}
            >
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 4 }}>
                <strong style={{ fontSize: 10.5 }}>
                  {s.instrumentRole} · {s.takeLabel}
                </strong>
                <div style={{ display: "flex", gap: 3 }}>
                  <button
                    style={{ height: 18, padding: "0 5px", fontSize: 9 }}
                    title="Solo Preview"
                    onClick={() => void handleSoloPlay(s)}
                  >
                    {playingId === s.sessionId ? <Square size={8} /> : <Play size={8} />}
                  </button>
                  <button
                    style={{ height: 18, padding: "0 5px", fontSize: 9 }}
                    title="Toggle Lock"
                    onClick={() => void handleToggleLock(s)}
                  >
                    {s.lockState === "track_locked" ? <Lock size={8} /> : <Unlock size={8} />}
                  </button>
                  {!s.isActiveOnTimeline && (
                    <button
                      style={{ height: 18, padding: "0 5px", fontSize: 9 }}
                      title="Activate / Restore Take"
                      onClick={() => void handleActivate(s)}
                    >
                      <Check size={8} /> Use
                    </button>
                  )}
                </div>
              </div>
              <div style={{ display: "flex", gap: 4, flexWrap: "wrap", fontSize: 8.5 }}>
                <span className="tag-badge">B{s.bars[0]}-{s.bars[1]}</span>
                <span className="tag-badge">{s.sourceType}</span>
                <span className="tag-badge" style={{ color: s.approvalState === "Locked" ? "#a9e1ba" : "#d9b468" }}>
                  {s.approvalState}
                </span>
                <span className="tag-badge" style={{ color: "#9bc2d9" }}>
                  {s.qualityGate?.audioIntegrityStatus ?? "PENDING"}
                </span>
                <span className="tag-badge" style={{ color: "#e5c37a" }}>
                  {s.qualityGate?.musicalQualityStatus ?? "MUSICAL_QUALITY_UNVERIFIED"}
                </span>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}

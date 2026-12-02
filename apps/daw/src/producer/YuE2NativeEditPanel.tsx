import React, { useCallback, useEffect, useState } from "react";
import { GitBranch, RefreshCw, RotateCcw, Scissors, ShieldCheck, Wand2 } from "lucide-react";
import { useDaw } from "../commands/store";
import { dawApi } from "../project/api";

interface YuE2SongSummary {
  song_id: string;
  version_number: number;
  title: string;
  duration_sec: number;
  approval_state: string;
  notes?: string;
}

interface YuE2EditSummary {
  edit_id: string;
  op: string;
  edit_scope_label: string;
  target_bars: [number, number] | null;
  take_version: string;
  listening_status: string;
  protected_regions?: { protectedPcmExact?: boolean };
}

interface YuE2StudioState {
  initialized: boolean;
  projectId: string;
  rootSongId?: string | null;
  activeSongId?: string | null;
  capabilities?: { ready?: boolean; supportedActions?: string[]; unsupportedActions?: string[] };
  integrity?: { allValid?: boolean; immutableOriginalMasterValid?: boolean };
  songs: YuE2SongSummary[];
  edits: YuE2EditSummary[];
}

export function YuE2NativeEditPanel() {
  const { project, showToast } = useDaw();
  const [state, setState] = useState<YuE2StudioState | null>(null);
  const [startBar, setStartBar] = useState(9);
  const [endBar, setEndBar] = useState(12);
  const [targetScope, setTargetScope] = useState<"full_mix" | "guitar">("full_mix");
  const [styleHint, setStyleHint] = useState("");
  const [producerPrompt, setProducerPrompt] = useState("9~12마디만 다시 연주해줘.");
  const [contract, setContract] = useState<Record<string, unknown> | null>(null);
  const [busy, setBusy] = useState(false);

  const refresh = useCallback(async () => {
    if (!project?.id) return;
    try {
      const res = await dawApi.getYuE2StudioState(project.id);
      setState(res as unknown as YuE2StudioState);
    } catch {
      // Non-fatal in projects without YuE2 Native Studio state
    }
  }, [project?.id]);

  useEffect(() => {
    void refresh();
  }, [refresh, project?.revision]);

  if (!project) return null;

  const handleParseContract = async () => {
    try {
      const res = await dawApi.parseYuE2EditContract(project.id, {
        prompt: producerPrompt,
        parentSongId: state?.activeSongId ?? null,
      });
      setContract(res);
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Failed to parse Edit Contract", "error");
    }
  };

  const handleRunEdit = async () => {
    if (!state?.initialized) {
      showToast("Initialize a YuE2 SongAsset with internal tokens/latents first.", "error");
      return;
    }
    setBusy(true);
    try {
      if (targetScope === "full_mix") {
        await dawApi.retakeYuE2Section(project.id, {
          parentSongId: state.activeSongId ?? null,
          startBar,
          endBar,
          styleOverride: styleHint.trim() || null,
          takeVersion: `Retake_${startBar}_${endBar}`,
          setActive: false,
        });
        showToast(`Full-Mix Section Retake queued for Bars ${startBar}-${endBar}`, "info");
      } else {
        await dawApi.replaceYuE2Stem(project.id, {
          parentSongId: state.activeSongId ?? null,
          targetStem: targetScope,
          startBar,
          endBar,
          styleOverride: styleHint.trim() || null,
          takeVersion: `StemReplace_${targetScope}_${startBar}_${endBar}`,
        });
        showToast(`Stem-extracted ${targetScope} replacement created for Bars ${startBar}-${endBar}`, "info");
      }
      await refresh();
    } catch (err) {
      showToast(err instanceof Error ? err.message : "YuE2 native edit failed", "error");
    } finally {
      setBusy(false);
    }
  };

  const handleRestore = async (songId: string) => {
    setBusy(true);
    try {
      await dawApi.restoreYuE2Version(project.id, songId);
      await refresh();
      showToast(`Restored version ${songId} (original SHA-256 verified)`, "info");
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Restore failed", "error");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 8 }} data-testid="yue2-native-edit-panel">
      <div className="producer-card" style={{ padding: "8px 10px", gap: 6 }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
          <span style={{ fontSize: 11, fontWeight: 700, display: "flex", alignItems: "center", gap: 5 }}>
            <Scissors size={12} /> YuE2 Native Editing (Metal)
          </span>
          <button className="icon-btn" onClick={() => void refresh()} title="Refresh YuE2 Studio State">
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

      {/* Region Selection & Verified Action Trigger */}
      <div className="producer-card" style={{ padding: "8px 10px", gap: 6 }}>
        <div style={{ fontSize: 10.5, fontWeight: 600 }}>Target Bars &amp; Verified Scope</div>
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1.4fr", gap: 6 }}>
          <label style={{ fontSize: 9.5 }}>
            Start Bar
            <input
              type="number"
              min={1}
              value={startBar}
              onChange={(e) => setStartBar(Number(e.target.value) || 1)}
              style={{ width: "100%", marginTop: 2 }}
            />
          </label>
          <label style={{ fontSize: 9.5 }}>
            End Bar
            <input
              type="number"
              min={1}
              value={endBar}
              onChange={(e) => setEndBar(Number(e.target.value) || startBar)}
              style={{ width: "100%", marginTop: 2 }}
            />
          </label>
          <label style={{ fontSize: 9.5 }}>
            Scope
            <select
              value={targetScope}
              onChange={(e) => setTargetScope(e.target.value as "full_mix" | "guitar")}
              style={{ width: "100%", marginTop: 2 }}
            >
              <option value="full_mix">Full-Mix Section Retake</option>
              <option value="guitar">Guitar Only (htdemucs_6s Extracted)</option>
            </select>
          </label>
        </div>
        <input
          type="text"
          placeholder="Optional style/expression hint..."
          value={styleHint}
          onChange={(e) => setStyleHint(e.target.value)}
          style={{ width: "100%", fontSize: 10.5 }}
        />
        <button
          className="pill-toggle active"
          disabled={busy || !state?.initialized || !state?.capabilities?.ready}
          onClick={() => void handleRunEdit()}
          style={{ height: 26, fontSize: 10.5, justifyContent: "center" }}
        >
          <Wand2 size={11} />
          {busy ? "Running Metal yue-edit..." : targetScope === "full_mix" ? "Retake Section (Sample-Exact)" : "Replace Guitar Take"}
        </button>
      </div>

      {/* AI Producer Explicit Edit Contract */}
      <div className="producer-card" style={{ padding: "8px 10px", gap: 6 }}>
        <div style={{ fontSize: 10.5, fontWeight: 600 }}>AI Producer Edit Contract</div>
        <div style={{ display: "flex", gap: 5 }}>
          <input
            type="text"
            value={producerPrompt}
            onChange={(e) => setProducerPrompt(e.target.value)}
            style={{ flex: 1, fontSize: 10.5 }}
          />
          <button onClick={() => void handleParseContract()} style={{ height: 24, padding: "0 8px", fontSize: 10 }}>
            Preview
          </button>
        </div>
        {contract && (
          <pre className="mono" style={{ fontSize: 9, margin: 0, whiteSpace: "pre-wrap", color: "#a9e1ba" }}>
            {JSON.stringify(contract, null, 2)}
          </pre>
        )}
      </div>

      {/* Version Tree & Take Lanes */}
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

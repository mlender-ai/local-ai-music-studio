import type {
  AnalysisJobStatus,
  ArrangementEditPlan,
  Asset,
  ChangeProposal,
  ChordEvent,
  CompositionPlan,
  GenerationEngineInfo,
  GenerationJobStatus,
  HealthInfo,
  LibraryItem,
  MidiNote,
  ProducerInstructResponse,
  Project,
  ProjectSummary,
  ProviderSummary,
  ReferenceComparisonResult,
  ReferenceItem,
  RuntimeRegistryInfo,
  SelectionContext,
  Take,
  WaveformData,
} from "./types";

export class RevisionConflictError extends Error {
  serverRevision: number;
  serverProject: Project;

  constructor(message: string, serverRevision: number, serverProject: Project) {
    super(message);
    this.name = "RevisionConflictError";
    this.serverRevision = serverRevision;
    this.serverProject = serverProject;
  }
}

async function apiFetch<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, init);
  if (!res.ok) {
    let msg = `HTTP ${res.status}`;
    let payload: Record<string, unknown> | null = null;
    try {
      payload = (await res.json()) as Record<string, unknown>;
      if (typeof payload?.error === "string") msg = payload.error;
      else if (payload?.detail) msg = String(payload.detail);
    } catch {
      // ignore non-json error body
    }
    if (res.status === 409 && payload?.code === "REVISION_CONFLICT" && payload.serverProject) {
      throw new RevisionConflictError(
        msg,
        Number(payload.serverRevision ?? 0),
        payload.serverProject as Project
      );
    }
    throw new Error(msg);
  }
  return (await res.json()) as T;
}

export const dawApi = {
  health(): Promise<HealthInfo> {
    return apiFetch("/api/health");
  },

  listProjects(): Promise<{ projects: ProjectSummary[] }> {
    return apiFetch("/api/projects");
  },

  createProject(params: {
    name: string;
    bpm?: number;
    numerator?: number;
    denominator?: number;
    lengthBeats?: number;
  }): Promise<Project> {
    return apiFetch("/api/projects", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(params),
    });
  },

  openProject(projectId: string): Promise<Project> {
    return apiFetch(`/api/projects/${encodeURIComponent(projectId)}`);
  },

  saveProject(project: Project, expectedRevision?: number): Promise<Project> {
    const q = expectedRevision !== undefined ? `?expectedRevision=${expectedRevision}` : "";
    return apiFetch(`/api/projects/${encodeURIComponent(project.id)}${q}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(project),
    });
  },

  autosaveProject(
    project: Project,
    expectedRevision?: number
  ): Promise<{ saved: boolean; revision: number; updatedAt: string }> {
    const q = expectedRevision !== undefined ? `?expectedRevision=${expectedRevision}` : "";
    return apiFetch(`/api/projects/${encodeURIComponent(project.id)}/autosave${q}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(project),
    });
  },

  saveAsProject(projectId: string, name: string, project: Project): Promise<Project> {
    return apiFetch(`/api/projects/${encodeURIComponent(projectId)}/save-as`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name, project }),
    });
  },

  renameProject(projectId: string, name: string): Promise<Project> {
    return apiFetch(`/api/projects/${encodeURIComponent(projectId)}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name }),
    });
  },

  deleteProject(projectId: string): Promise<{ deleted: string }> {
    return apiFetch(`/api/projects/${encodeURIComponent(projectId)}`, {
      method: "DELETE",
    });
  },

  async importAsset(
    projectId: string,
    file: File,
    kind?: "audio" | "midi" | "reference"
  ): Promise<{
    asset: Asset;
    projectRevision?: number;
    midi?: { notes: MidiNote[]; bpm: number | null; durationBeats: number };
  }> {
    const form = new FormData();
    form.append("file", file);
    if (kind) form.append("kind", kind);
    return apiFetch(`/api/projects/${encodeURIComponent(projectId)}/assets/import`, {
      method: "POST",
      body: form,
    });
  },

  async relinkAsset(
    projectId: string,
    assetId: string,
    file: File
  ): Promise<{ asset: Asset; projectRevision: number }> {
    const form = new FormData();
    form.append("file", file);
    return apiFetch(
      `/api/projects/${encodeURIComponent(projectId)}/assets/${encodeURIComponent(assetId)}/relink`,
      {
        method: "POST",
        body: form,
      }
    );
  },

  assetFileUrl(projectId: string, assetId: string): string {
    return `/api/projects/${encodeURIComponent(projectId)}/assets/${encodeURIComponent(assetId)}/file`;
  },

  getWaveform(projectId: string, assetId: string, bins = 1024): Promise<WaveformData> {
    return apiFetch(
      `/api/projects/${encodeURIComponent(projectId)}/assets/${encodeURIComponent(assetId)}/waveform?bins=${bins}`
    );
  },

  listLibrary(): Promise<{ items: LibraryItem[] }> {
    return apiFetch("/api/library/assets");
  },

  importFromLibrary(
    projectId: string,
    libraryId: string,
    kind?: "audio" | "reference"
  ): Promise<{
    asset: Asset;
    projectRevision?: number;
    midi?: { notes: MidiNote[]; bpm: number | null; durationBeats: number };
  }> {
    return apiFetch(`/api/projects/${encodeURIComponent(projectId)}/assets/import-library`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ libraryId, kind }),
    });
  },

  async uploadExportWav(
    projectId: string,
    filename: string,
    wavBlob: Blob
  ): Promise<{ filename: string; relativePath: string; bytes: number; sha256: string }> {
    const form = new FormData();
    form.append("file", wavBlob, filename);
    return apiFetch(`/api/projects/${encodeURIComponent(projectId)}/exports`, {
      method: "POST",
      body: form,
    });
  },

  async importReferenceFile(
    projectId: string,
    file: File,
    attachToRefId?: string
  ): Promise<{ reference: ReferenceItem; projectRevision: number }> {
    const form = new FormData();
    form.append("file", file);
    if (attachToRefId) form.append("attachToRefId", attachToRefId);
    return apiFetch(`/api/projects/${encodeURIComponent(projectId)}/references/import`, {
      method: "POST",
      body: form,
    });
  },

  addReferenceUrl(
    projectId: string,
    url: string
  ): Promise<{ reference: ReferenceItem; projectRevision: number }> {
    return apiFetch(`/api/projects/${encodeURIComponent(projectId)}/references/url`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url }),
    });
  },

  deleteReference(projectId: string, refId: string): Promise<{ deleted: string; projectRevision: number }> {
    return apiFetch(
      `/api/projects/${encodeURIComponent(projectId)}/references/${encodeURIComponent(refId)}`,
      { method: "DELETE" }
    );
  },

  referenceAudioUrl(projectId: string, refId: string): string {
    return `/api/projects/${encodeURIComponent(projectId)}/references/${encodeURIComponent(refId)}/audio`;
  },

  startReferenceAnalysis(
    projectId: string,
    refId: string,
    sync = false
  ): Promise<{ job?: AnalysisJobStatus; reference?: ReferenceItem; projectRevision?: number }> {
    return apiFetch(
      `/api/projects/${encodeURIComponent(projectId)}/references/${encodeURIComponent(refId)}/analyze?sync=${sync}`,
      { method: "POST" }
    );
  },

  getAnalysisJob(jobId: string): Promise<AnalysisJobStatus> {
    return apiFetch(`/api/analysis/jobs/${encodeURIComponent(jobId)}`);
  },

  cancelAnalysisJob(jobId: string): Promise<AnalysisJobStatus> {
    return apiFetch(`/api/analysis/jobs/${encodeURIComponent(jobId)}/cancel`, { method: "POST" });
  },

  updateReferenceBlueprint(
    projectId: string,
    refId: string,
    body: { selectedInfluences?: string[]; sectionRenames?: Record<string, string> }
  ): Promise<{ reference: ReferenceItem; projectRevision: number }> {
    return apiFetch(
      `/api/projects/${encodeURIComponent(projectId)}/references/${encodeURIComponent(refId)}/blueprint`,
      {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      }
    );
  },

  compareReference(
    projectId: string,
    refId: string,
    targetKind: "project_mix" | "asset",
    targetId?: string
  ): Promise<ReferenceComparisonResult> {
    return apiFetch(
      `/api/projects/${encodeURIComponent(projectId)}/references/${encodeURIComponent(refId)}/compare`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ targetKind, targetId }),
      }
    );
  },

  startReferenceTranscription(
    projectId: string,
    refId: string,
    opts?: { sync?: boolean; useDemucs?: boolean }
  ): Promise<{ job?: AnalysisJobStatus; reference?: ReferenceItem; projectRevision?: number }> {
    const sync = opts?.sync ? "true" : "false";
    const useDemucs = opts?.useDemucs === false ? "false" : "true";
    return apiFetch(
      `/api/projects/${encodeURIComponent(projectId)}/references/${encodeURIComponent(refId)}/transcribe?sync=${sync}&useDemucs=${useDemucs}`,
      { method: "POST" }
    );
  },

  referenceStemAudioUrl(projectId: string, refId: string, role: string): string {
    return `/api/projects/${encodeURIComponent(projectId)}/references/${encodeURIComponent(refId)}/stems/${encodeURIComponent(role)}/audio`;
  },

  // Phase 05.5-05.6 Deep Music Intelligence APIs
  getModelCapabilityRegistry(): Promise<Record<string, any>> {
    return apiFetch("/api/intelligence/models");
  },

  analyzeReferenceDeep(
    projectId: string,
    refId: string,
    opts?: { useDemucs?: boolean; demucsModel?: string; useBasicPitch?: boolean; forceRecompute?: boolean }
  ): Promise<{ projectId: string; referenceId: string; revision: number; fromCache: boolean; accessStatus: string; referenceDna: Record<string, any> }> {
    return apiFetch(
      `/api/projects/${encodeURIComponent(projectId)}/references/${encodeURIComponent(refId)}/analyze-deep`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(opts ?? {}),
      }
    );
  },

  analyzeReferenceRange(
    projectId: string,
    refId: string,
    startSec: number,
    endSec: number,
    opts?: { useDemucs?: boolean; useBasicPitch?: boolean }
  ): Promise<{ projectId: string; referenceId: string; revision: number; referenceDna: Record<string, any> }> {
    return apiFetch(
      `/api/projects/${encodeURIComponent(projectId)}/references/${encodeURIComponent(refId)}/analyze-range`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ startSec, endSec, ...(opts ?? {}) }),
      }
    );
  },

  compareGeneratedToReference(
    projectId: string,
    refId: string,
    body?: { targetKind?: string; targetId?: string; similarityMode?: string }
  ): Promise<Record<string, any>> {
    return apiFetch(
      `/api/projects/${encodeURIComponent(projectId)}/references/${encodeURIComponent(refId)}/compare-generated`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body ?? {}),
      }
    );
  },

  updateReferenceLocks(
    projectId: string,
    refId: string,
    body: {
      featureLocks?: Record<string, string>;
      chordCorrections?: ChordEvent[];
      sectionRenames?: Record<string, string>;
    }
  ): Promise<{ reference: ReferenceItem; projectRevision: number }> {
    return apiFetch(
      `/api/projects/${encodeURIComponent(projectId)}/references/${encodeURIComponent(refId)}/locks`,
      {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      }
    );
  },

  reconstructReference(
    projectId: string,
    refId: string,
    body: {
      importChords?: boolean;
      importDrumsMidi?: boolean;
      importBassMidi?: boolean;
      importMelodyMidi?: boolean;
      importStems?: boolean;
      importSections?: boolean;
      useQuantizedDrums?: boolean;
      applyBpm?: boolean;
    }
  ): Promise<{
    reconstructed: boolean;
    importedItems: string[];
    createdTrackIds: string[];
    limitationsKo: string[];
    project: Project;
    revision: number;
  }> {
    return apiFetch(
      `/api/projects/${encodeURIComponent(projectId)}/references/${encodeURIComponent(refId)}/reconstruct`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      }
    );
  },

  getReferenceAbc(
    projectId: string,
    refId: string,
    mode = "reference_compose"
  ): Promise<{ abcScore: { abc: string; validInstrumentalYuE2: boolean; issues: string[] } }> {
    return apiFetch(
      `/api/projects/${encodeURIComponent(projectId)}/references/${encodeURIComponent(refId)}/abc?mode=${encodeURIComponent(mode)}`
    );
  },

  setProjectChords(
    projectId: string,
    chords: ChordEvent[],
    locked?: boolean
  ): Promise<{ project: Project; revision: number }> {
    return apiFetch(`/api/projects/${encodeURIComponent(projectId)}/chords`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ chords, locked }),
    });
  },

  syncSessionState(body: {
    sessionId: string;
    projectId: string | null;
    revision: number | null;
    selection: SelectionContext;
    activeReferenceId: string | null;
    locale: string;
    claimActive?: boolean;
  }): Promise<Record<string, unknown>> {
    return apiFetch("/api/session/state", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  },

  listProposals(projectId: string, status = "pending"): Promise<{ proposals: ChangeProposal[] }> {
    return apiFetch(
      `/api/projects/${encodeURIComponent(projectId)}/proposals?status=${encodeURIComponent(status)}`
    );
  },

  applyProposal(
    projectId: string,
    proposalId: string
  ): Promise<{ proposal: ChangeProposal; project: Project }> {
    return apiFetch(
      `/api/projects/${encodeURIComponent(projectId)}/proposals/${encodeURIComponent(proposalId)}/apply`,
      { method: "POST" }
    );
  },

  rejectProposal(projectId: string, proposalId: string): Promise<{ proposal: ChangeProposal }> {
    return apiFetch(
      `/api/projects/${encodeURIComponent(projectId)}/proposals/${encodeURIComponent(proposalId)}/reject`,
      { method: "POST" }
    );
  },

  sendProducerInstruction(
    projectId: string,
    body: {
      instruction: string;
      selection: SelectionContext;
      activeReferenceId: string | null;
      baseRevision: number;
    }
  ): Promise<ProducerInstructResponse> {
    return apiFetch(`/api/projects/${encodeURIComponent(projectId)}/producer/instruct`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  },

  // --- Phase 03: Providers, Composition Plans, Generation Jobs & Takes ---

  getProviders(): Promise<ProviderSummary> {
    return apiFetch("/api/providers");
  },

  selectProvider(providerId: string, model?: string): Promise<ProviderSummary> {
    return apiFetch("/api/providers/select", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ providerId, model }),
    });
  },

  getGenerationEngines(): Promise<{ engines: GenerationEngineInfo[] }> {
    return apiFetch("/api/generation/engines");
  },

  getRuntimeRegistry(): Promise<RuntimeRegistryInfo> {
    return apiFetch("/api/runtime");
  },

  createCompositionPlan(
    projectId: string,
    body: {
      instruction: string;
      mode?: string;
      targetInstrument?: string;
      referenceIds?: string[];
      selectedInfluences?: string[];
      featureLocks?: Record<string, string>;
      referenceMode?: "reconstruct" | "reference_compose" | "reinterpret";
      useProjectChordTrack?: boolean;
      selection?: SelectionContext;
      providerId?: string;
      enginePreference?: string;
    }
  ): Promise<{ plan: CompositionPlan; projectRevision: number }> {
    return apiFetch(`/api/projects/${encodeURIComponent(projectId)}/composition/plan`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  },

  startGenerationJob(
    projectId: string,
    body: {
      planId?: string;
      instruction?: string;
      mode?: string;
      targetInstrument?: string;
      referenceIds?: string[];
      selectedInfluences?: string[];
      featureLocks?: Record<string, string>;
      referenceMode?: "reconstruct" | "reference_compose" | "reinterpret";
      useProjectChordTrack?: boolean;
      selection?: SelectionContext;
      engine?: string;
      seed?: number;
      sync?: boolean;
    }
  ): Promise<{
    job?: GenerationJobStatus;
    take?: Take;
    engineUnavailable?: boolean;
    requestedEngine?: string;
    errorKo?: string;
    errorEn?: string;
  }> {
    return apiFetch(`/api/projects/${encodeURIComponent(projectId)}/generation/jobs`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  },

  getGenerationJob(jobId: string): Promise<GenerationJobStatus> {
    return apiFetch(`/api/generation/jobs/${encodeURIComponent(jobId)}`);
  },

  cancelGenerationJob(jobId: string): Promise<GenerationJobStatus> {
    return apiFetch(`/api/generation/jobs/${encodeURIComponent(jobId)}/cancel`, { method: "POST" });
  },

  retryGenerationJob(jobId: string): Promise<{ job: GenerationJobStatus }> {
    return apiFetch(`/api/generation/jobs/${encodeURIComponent(jobId)}/retry`, { method: "POST" });
  },

  listTakes(projectId: string): Promise<{ takes: Take[] }> {
    return apiFetch(`/api/projects/${encodeURIComponent(projectId)}/takes`);
  },

  takeAudioUrl(
    projectId: string,
    takeId: string,
    variant: "solo" | "in_context" | "original_context" = "solo"
  ): string {
    const q = variant !== "solo" ? `?variant=${encodeURIComponent(variant)}` : "";
    return `/api/projects/${encodeURIComponent(projectId)}/takes/${encodeURIComponent(takeId)}/audio${q}`;
  },

  applyTake(
    projectId: string,
    takeId: string,
    body: {
      applyMode:
        | "add"
        | "new_tracks"
        | "replace_range"
        | "selected_range"
        | "alternative_take"
        | "extend"
        | "new_project"
        | "keep_take";
      targetTrackId?: string | null;
      startBeats?: number;
      addSectionMarkers?: boolean;
      replaceSections?: boolean;
      expectedRevision?: number;
      forceReapply?: boolean;
    }
  ): Promise<{
    applied: boolean;
    applyMode?: string;
    take: Take;
    project: Project;
    revision?: number;
    createdNewProject?: boolean;
  }> {
    return apiFetch(
      `/api/projects/${encodeURIComponent(projectId)}/takes/${encodeURIComponent(takeId)}/apply`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      }
    );
  },

  rejectTake(projectId: string, takeId: string): Promise<{ take: Take; projectRevision: number }> {
    return apiFetch(
      `/api/projects/${encodeURIComponent(projectId)}/takes/${encodeURIComponent(takeId)}/reject`,
      { method: "POST" }
    );
  },

  // --- Phase 04: Selective Arrangement, Variations, Take Lanes, Audio Reverse & Music Memory ---

  createArrangementPlan(
    projectId: string,
    body: {
      instruction: string;
      selection?: SelectionContext;
      intensity?: "subtle" | "moderate" | "creative";
      targetTrackId?: string | null;
      startBeats?: number;
      endBeats?: number;
      providerId?: string;
    }
  ): Promise<{ plan: ArrangementEditPlan; projectRevision: number }> {
    return apiFetch(`/api/projects/${encodeURIComponent(projectId)}/arrangement/plan`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  },

  executeArrangementPlan(
    projectId: string,
    body: {
      plan?: ArrangementEditPlan;
      instruction?: string;
      selection?: SelectionContext;
      intensity?: "subtle" | "moderate" | "creative";
      targetTrackId?: string | null;
      startBeats?: number;
      endBeats?: number;
      seed?: number;
    }
  ): Promise<{
    applied?: boolean;
    operation?: string;
    messageKo?: string;
    plan?: ArrangementEditPlan;
    take?: Take;
    contextualPreview?: Record<string, unknown>;
    project?: Project;
    revision?: number;
  }> {
    return apiFetch(`/api/projects/${encodeURIComponent(projectId)}/arrangement/execute`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  },

  promoteTakeLane(
    projectId: string,
    trackId: string,
    laneId: string,
    body?: { startBeats?: number; endBeats?: number }
  ): Promise<{ promoted: boolean; laneId: string; insertedClipIds: string[]; project: Project; revision: number }> {
    return apiFetch(
      `/api/projects/${encodeURIComponent(projectId)}/tracks/${encodeURIComponent(trackId)}/take-lanes/${encodeURIComponent(laneId)}/promote`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body ?? {}),
      }
    );
  },

  restoreOriginalTakeLane(
    projectId: string,
    trackId: string,
    laneId?: string
  ): Promise<{ promoted: boolean; project: Project; revision: number }> {
    return apiFetch(
      `/api/projects/${encodeURIComponent(projectId)}/tracks/${encodeURIComponent(trackId)}/take-lanes/restore-original`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ laneId }),
      }
    );
  },

  renameTakeLane(
    projectId: string,
    trackId: string,
    laneId: string,
    name: string
  ): Promise<{ renamed: boolean; project: Project; revision: number }> {
    return apiFetch(
      `/api/projects/${encodeURIComponent(projectId)}/tracks/${encodeURIComponent(trackId)}/take-lanes/${encodeURIComponent(laneId)}`,
      {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name }),
      }
    );
  },

  reverseAudioClip(
    projectId: string,
    clipId: string,
    expectedRevision?: number
  ): Promise<{ reversed: boolean; newAsset: Asset; project: Project; revision: number }> {
    return apiFetch(
      `/api/projects/${encodeURIComponent(projectId)}/clips/${encodeURIComponent(clipId)}/reverse`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ expectedRevision }),
      }
    );
  },

  getMusicMemory(projectId: string): Promise<{ projectId: string; musicMemory: Record<string, unknown> }> {
    return apiFetch(`/api/projects/${encodeURIComponent(projectId)}/memory`);
  },

  // --- Phase 05: Pro Instruments, FX Catalog, EQ Curve, Track Freeze, Plugin Scan & Sound Diagnosis ---

  getInstrumentCatalog(): Promise<{
    instruments: import("./types").InstrumentCatalogEntry[];
    fluidsynth: Record<string, unknown>;
  }> {
    return apiFetch("/api/instruments/catalog");
  },

  async previewInstrumentBlob(body: {
    instrumentRef: string;
    presetId?: string | null;
    parameters?: Record<string, unknown>;
  }): Promise<Blob> {
    const res = await fetch("/api/instruments/preview", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    if (!res.ok) throw new Error(`HTTP ${res.status} previewing instrument`);
    return res.blob();
  },

  getFxCatalog(): Promise<{ effects: import("./types").FxCatalogEntry[] }> {
    return apiFetch("/api/fx/catalog");
  },

  computeEqCurve(
    bands: Array<Record<string, unknown>>,
    outputGainDb = 0
  ): Promise<{ frequenciesHz: number[]; magnitudeDb: number[] }> {
    return apiFetch("/api/fx/eq-curve", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ bands, outputGainDb }),
    });
  },

  scanHostPlugins(probeExternal = false): Promise<Record<string, unknown>> {
    return apiFetch(`/api/plugins/scan?probeExternal=${probeExternal}`);
  },

  freezeTrack(
    projectId: string,
    trackId: string
  ): Promise<{ trackId: string; frozen: boolean; fromCache: boolean; freezeState: Record<string, unknown>; project: Project }> {
    return apiFetch(
      `/api/projects/${encodeURIComponent(projectId)}/tracks/${encodeURIComponent(trackId)}/freeze`,
      { method: "POST" }
    );
  },

  unfreezeTrack(
    projectId: string,
    trackId: string
  ): Promise<{ trackId: string; frozen: boolean; project: Project }> {
    return apiFetch(
      `/api/projects/${encodeURIComponent(projectId)}/tracks/${encodeURIComponent(trackId)}/unfreeze`,
      { method: "POST" }
    );
  },

  diagnoseTrack(projectId: string, trackId: string): Promise<Record<string, unknown>> {
    return apiFetch(
      `/api/projects/${encodeURIComponent(projectId)}/tracks/${encodeURIComponent(trackId)}/diagnose`,
      { method: "POST" }
    );
  },

  async exportServerWav(
    projectId: string,
    useLoopRange = false
  ): Promise<{ blob: Blob; filename: string; durationSec: number; peakDbfs: number; integratedLufs: number }> {
    const res = await fetch(`/api/projects/${encodeURIComponent(projectId)}/export/studio-wav`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ useLoopRange }),
    });
    if (!res.ok) throw new Error(`HTTP ${res.status} exporting studio WAV`);
    const blob = await res.blob();
    return {
      blob,
      filename: res.headers.get("X-Export-Filename") || "studio_mix_48k.wav",
      durationSec: parseFloat(res.headers.get("X-Export-Duration-Sec") || "0"),
      peakDbfs: parseFloat(res.headers.get("X-Export-Peak-Dbfs") || "-96"),
      integratedLufs: parseFloat(res.headers.get("X-Export-Lufs") || "-60"),
    };
  },

  // --- Phase 05.1: Permanent Production Policy, Taste Profile & Studio Preview Parity ---

  getProductionPolicy(): Promise<Record<string, unknown>> {
    return apiFetch("/api/production/policy");
  },

  getTasteProfile(projectId?: string): Promise<Record<string, unknown>> {
    const q = projectId ? `?projectId=${encodeURIComponent(projectId)}` : "";
    return apiFetch(`/api/production/taste${q}`);
  },

  getStudioPreviewStatus(projectId: string): Promise<{
    projectId: string;
    projectRevision: number;
    previewStatus: "Original Audio" | "Realtime Preview" | "Studio Preview" | "Rendering" | "Outdated Preview" | "Failed";
    needsStudioRender: boolean;
    currentRenderHash: string;
    upToDate: boolean;
    audioAvailable: boolean;
    audioUrl: string | null;
    noteKo: string;
    error: string | null;
  }> {
    return apiFetch(`/api/projects/${encodeURIComponent(projectId)}/studio-preview/status`);
  },

  renderStudioPreview(projectId: string): Promise<{
    projectId: string;
    projectRevision: number;
    previewStatus: "Original Audio" | "Realtime Preview" | "Studio Preview" | "Rendering" | "Outdated Preview" | "Failed";
    needsStudioRender: boolean;
    currentRenderHash: string;
    upToDate: boolean;
    audioAvailable: boolean;
    audioUrl: string | null;
    noteKo: string;
    error: string | null;
  }> {
    return apiFetch(`/api/projects/${encodeURIComponent(projectId)}/studio-preview/render`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({}),
    });
  },

  // --- Phase 05.4: Music Continuity & Version Control ---

  listMusicVersions(projectId: string): Promise<{
    projectId: string;
    rootVersionId: string | null;
    activeVersionId: string | null;
    lastGeneratedVersionId: string | null;
    lastApprovedVersionId: string | null;
    versions: Array<{
      versionId: string;
      label: string;
      parentVersionId?: string | null;
      rootVersionId: string;
      branchName?: string;
      editIntent: string;
      editMethod: string;
      userInstruction: string;
      audioAssetId?: string | null;
      subjectiveStatus: "UNVERIFIED" | "APPROVED" | "REJECTED" | "NEEDS_REVISION";
      userApproved: boolean;
      createdAt: string;
    }>;
  }> {
    return apiFetch(`/api/projects/${encodeURIComponent(projectId)}/continuity/versions`);
  },

  selectMusicVersion(
    projectId: string,
    versionId: string,
    approve = false
  ): Promise<{ activeVersionId: string; revision: number }> {
    return apiFetch(
      `/api/projects/${encodeURIComponent(projectId)}/continuity/versions/${encodeURIComponent(versionId)}/select`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ approve }),
      }
    );
  },

  restoreMusicVersion(
    projectId: string,
    versionId: string,
    restoreFx = true
  ): Promise<{ activeVersionId: string; revision: number }> {
    return apiFetch(
      `/api/projects/${encodeURIComponent(projectId)}/continuity/versions/${encodeURIComponent(versionId)}/restore`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ restoreFx }),
      }
    );
  },

  // --- Layer-First Production Architecture (Phase 02–09) ---

  getLayerFirstCapabilities(): Promise<Record<string, unknown>> {
    return apiFetch("/api/layer-first/capabilities");
  },

  getLayerFirstState(projectId: string): Promise<Record<string, unknown>> {
    return apiFetch(`/api/projects/${encodeURIComponent(projectId)}/layer-first/state`);
  },

  getLayerFirstContext(projectId: string): Promise<Record<string, unknown>> {
    return apiFetch(`/api/projects/${encodeURIComponent(projectId)}/layer-first/context`);
  },

  createLayerFirstSession(
    projectId: string,
    body: {
      role: string;
      style?: string;
      engineId?: string;
      startBar?: number;
      endBar?: number;
      trackId?: string | null;
      takeLabel?: string;
      applyToTimeline?: boolean;
    }
  ): Promise<Record<string, unknown>> {
    return apiFetch(`/api/projects/${encodeURIComponent(projectId)}/layer-first/sessions`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  },

  setLayerFirstApproval(
    projectId: string,
    sessionId: string,
    body: { approvalState?: string; lockState?: string; musicalQualityStatus?: string; feedbackNote?: string }
  ): Promise<Record<string, unknown>> {
    return apiFetch(
      `/api/projects/${encodeURIComponent(projectId)}/layer-first/sessions/${encodeURIComponent(sessionId)}/approval`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      }
    );
  },

  activateLayerFirstSession(projectId: string, sessionId: string): Promise<Record<string, unknown>> {
    return apiFetch(
      `/api/projects/${encodeURIComponent(projectId)}/layer-first/sessions/${encodeURIComponent(sessionId)}/activate`,
      { method: "POST" }
    );
  },

  regenerateLayerFirstBars(
    projectId: string,
    trackId: string,
    body: { startBar: number; endBar: number; style?: string; takeLabel?: string }
  ): Promise<Record<string, unknown>> {
    return apiFetch(
      `/api/projects/${encodeURIComponent(projectId)}/layer-first/tracks/${encodeURIComponent(trackId)}/regenerate-bars`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      }
    );
  },

  extendLayerFirstSection(
    projectId: string,
    body: { fromEndBar?: number; toEndBar?: number; sectionName?: string }
  ): Promise<Record<string, unknown>> {
    return apiFetch(`/api/projects/${encodeURIComponent(projectId)}/layer-first/arrangement/extend`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  },

  // Phase 06.0: YuE2 Native Studio & Selective Music Editing APIs
  getYuE2StudioCapabilities(): Promise<Record<string, unknown>> {
    return apiFetch("/api/yue2-studio/capabilities");
  },

  getYuE2StudioState(projectId: string): Promise<Record<string, unknown>> {
    return apiFetch(`/api/yue2-studio/projects/${encodeURIComponent(projectId)}/state`);
  },

  parseYuE2EditContract(
    projectId: string,
    body: { prompt: string; parentSongId?: string | null }
  ): Promise<Record<string, unknown>> {
    return apiFetch(`/api/yue2-studio/projects/${encodeURIComponent(projectId)}/parse-contract`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  },

  retakeYuE2Section(
    projectId: string,
    body: {
      parentSongId?: string | null;
      startBar: number;
      endBar: number;
      lmSeed?: number;
      styleOverride?: string | null;
      abcOverride?: string | null;
      opName?: string;
      takeVersion?: string;
      setActive?: boolean;
    }
  ): Promise<Record<string, unknown>> {
    return apiFetch(`/api/yue2-studio/projects/${encodeURIComponent(projectId)}/retake`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  },

  replaceYuE2Stem(
    projectId: string,
    body: {
      parentSongId?: string | null;
      targetStem?: string;
      startBar: number;
      endBar: number;
      lmSeed?: number;
      styleOverride?: string | null;
      takeVersion?: string;
    }
  ): Promise<Record<string, unknown>> {
    return apiFetch(`/api/yue2-studio/projects/${encodeURIComponent(projectId)}/replace-stem`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  },

  restoreYuE2Version(projectId: string, songId: string): Promise<Record<string, unknown>> {
    return apiFetch(
      `/api/yue2-studio/projects/${encodeURIComponent(projectId)}/restore/${encodeURIComponent(songId)}`,
      { method: "POST" }
    );
  },

  // Phase 06.1: Expressive ABC-Compiled Edit & Song Audio Streaming for Instant A/B Looping
  yue2SongAudioUrl(projectId: string, songId: string): string {
    return `/api/yue2-studio/projects/${encodeURIComponent(projectId)}/songs/${encodeURIComponent(songId)}/audio`;
  },

  compileYuE2ExpressiveEdit(
    projectId: string,
    body: {
      prompt: string;
      parentSongId?: string | null;
      startBar: number;
      endBar: number;
      preset?: string | null;
      chordsOverride?: string[] | null;
      melodyShiftSemitones?: number | null;
      insModeOverride?: string | null;
      cfgScaleOverride?: number | null;
      lyricsOverride?: string | null;
    }
  ): Promise<Record<string, unknown>> {
    return apiFetch(`/api/yue2-studio/projects/${encodeURIComponent(projectId)}/compile-edit`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  },

  runYuE2ExpressiveEdit(
    projectId: string,
    body: {
      prompt: string;
      parentSongId?: string | null;
      startBar: number;
      endBar: number;
      preset?: string | null;
      chordsOverride?: string[] | null;
      melodyShiftSemitones?: number | null;
      insModeOverride?: string | null;
      cfgScaleOverride?: number | null;
      lyricsOverride?: string | null;
      lmSeed?: number;
      takeVersion?: string | null;
      setActive?: boolean;
    }
  ): Promise<Record<string, unknown>> {
    return apiFetch(`/api/yue2-studio/projects/${encodeURIComponent(projectId)}/expressive-edit`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  },
};

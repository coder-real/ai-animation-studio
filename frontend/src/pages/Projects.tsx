import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { endpoints } from "../lib/api";
import { useApi } from "../lib/hooks";
import { formatDate } from "../lib/format";
import type { ProjectInput, ProviderCatalogEntry } from "../lib/types";
import { Badge, EmptyState, ErrorBanner, Loading, Modal, useToast } from "../components/ui";
import { Icon } from "../components/Icons";

const EMPTY_FORM: ProjectInput = {
  title: "",
  description: "",
  animation_style: "",
  target_audience: "",
  aspect_ratio: "16:9",
  resolution: "1080p",
  frame_rate: 24,
  default_video_provider: null,
};

export function ProjectForm({
  initial,
  videoProviders,
  submitLabel,
  onSubmit,
  busy,
}: {
  initial: ProjectInput;
  videoProviders: ProviderCatalogEntry[];
  submitLabel: string;
  onSubmit: (input: ProjectInput) => void;
  busy: boolean;
}) {
  const [form, setForm] = useState<ProjectInput>(initial);
  const set = (key: keyof ProjectInput, value: string | number | null) =>
    setForm((current) => ({ ...current, [key]: value }));

  return (
    <form
      onSubmit={(event) => {
        event.preventDefault();
        if (form.title.trim()) onSubmit({ ...form, title: form.title.trim() });
      }}
    >
      <div className="field">
        <label>Project title *</label>
        <input
          className="input"
          value={form.title}
          onChange={(event) => set("title", event.target.value)}
          placeholder="e.g. Village Tales"
          maxLength={200}
          required
          autoFocus
        />
      </div>
      <div className="field">
        <label>Description</label>
        <textarea
          className="input"
          value={form.description}
          onChange={(event) => set("description", event.target.value)}
          placeholder="What is this series about?"
        />
      </div>
      <div className="form-row">
        <div className="field">
          <label>Animation style</label>
          <input
            className="input"
            value={form.animation_style}
            onChange={(event) => set("animation_style", event.target.value)}
            placeholder="e.g. stylized 3D, watercolor 2D"
          />
        </div>
        <div className="field">
          <label>Target audience</label>
          <input
            className="input"
            value={form.target_audience}
            onChange={(event) => set("target_audience", event.target.value)}
            placeholder="e.g. family, kids 6–10"
          />
        </div>
      </div>
      <div className="form-row-3">
        <div className="field">
          <label>Aspect ratio</label>
          <select
            className="input"
            value={form.aspect_ratio}
            onChange={(event) => set("aspect_ratio", event.target.value)}
          >
            {["16:9", "9:16", "1:1", "4:3", "21:9"].map((ratio) => (
              <option key={ratio} value={ratio}>
                {ratio}
              </option>
            ))}
          </select>
        </div>
        <div className="field">
          <label>Resolution</label>
          <select
            className="input"
            value={form.resolution}
            onChange={(event) => set("resolution", event.target.value)}
          >
            {["360p", "720p", "1080p", "4k"].map((resolution) => (
              <option key={resolution} value={resolution}>
                {resolution}
              </option>
            ))}
          </select>
        </div>
        <div className="field">
          <label>Frame rate</label>
          <select
            className="input"
            value={form.frame_rate}
            onChange={(event) => set("frame_rate", Number(event.target.value))}
          >
            {[24, 25, 30].map((fps) => (
              <option key={fps} value={fps}>
                {fps} fps
              </option>
            ))}
          </select>
        </div>
      </div>
      <div className="field">
        <label>Preferred video provider</label>
        <select
          className="input"
          value={form.default_video_provider ?? ""}
          onChange={(event) => set("default_video_provider", event.target.value || null)}
        >
          <option value="">Decide at generation time</option>
          {videoProviders.map((provider) => (
            <option key={provider.provider_type} value={provider.provider_type}>
              {provider.display_name}
              {provider.integration_status === "available_mock"
                ? " (mock)"
                : provider.integration_status === "planned"
                  ? ` (planned ${provider.milestone})`
                  : " (unsupported)"}
            </option>
          ))}
        </select>
        <span className="hint">
          A preference only — actual availability and capacity are checked before every generation.
        </span>
      </div>
      <div className="modal-actions">
        <button className="btn primary" type="submit" disabled={busy || !form.title.trim()}>
          {busy ? "Saving…" : submitLabel}
        </button>
      </div>
    </form>
  );
}

export function Projects() {
  const projects = useApi(() => endpoints.listProjects());
  const catalog = useApi(() => endpoints.providers());
  const [creating, setCreating] = useState(false);
  const [busy, setBusy] = useState(false);
  const toast = useToast();
  const navigate = useNavigate();

  const videoProviders = (catalog.data ?? []).filter((entry) => entry.category === "video");

  const create = async (input: ProjectInput) => {
    setBusy(true);
    try {
      const project = await endpoints.createProject(input);
      toast.push("success", `Project “${project.title}” created and saved locally.`);
      setCreating(false);
      projects.reload();
      navigate(`/projects/${project.id}`);
    } catch (err) {
      toast.push("error", err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <div className="row mb">
        <div>
          <div className="muted small">
            Each project keeps its own characters, environments and continuity — series never share bibles.
          </div>
        </div>
        <div className="spacer" />
        <button className="btn primary" onClick={() => setCreating(true)}>
          <Icon name="plus" size={15} /> New project
        </button>
      </div>

      {projects.error && <ErrorBanner message={projects.error} />}
      {projects.loading && <Loading />}
      {projects.data && projects.data.length === 0 && (
        <EmptyState
          icon="film"
          title="No projects yet"
          body="Create your first animation project. It is stored in the local SQLite database and survives restarts."
          action={
            <button className="btn primary" onClick={() => setCreating(true)}>
              <Icon name="plus" size={15} /> Create a project
            </button>
          }
        />
      )}
      <div className="grid grid-3">
        {(projects.data ?? []).map((project) => (
          <div
            key={project.id}
            className="card project-card"
            onClick={() => navigate(`/projects/${project.id}`)}
            role="button"
            tabIndex={0}
            onKeyDown={(event) => event.key === "Enter" && navigate(`/projects/${project.id}`)}
          >
            <h3>{project.title}</h3>
            <div className="project-style">{project.animation_style || "Style not set"}</div>
            <div className="row wrap mt" style={{ gap: 6 }}>
              <Badge>{project.aspect_ratio}</Badge>
              <Badge>{project.resolution}</Badge>
              <Badge>{project.frame_rate} fps</Badge>
              {project.default_video_provider && <Badge tone="cyan">{project.default_video_provider}</Badge>}
            </div>
            <div className="faint small mt">Created {formatDate(project.created_at)}</div>
          </div>
        ))}
      </div>

      {creating && (
        <Modal
          title="New animation project"
          subtitle="Stored locally. Characters, environments and episodes attach to this project in Milestone 4."
          onClose={() => setCreating(false)}
        >
          <ProjectForm
            initial={EMPTY_FORM}
            videoProviders={videoProviders}
            submitLabel="Create project"
            onSubmit={create}
            busy={busy}
          />
        </Modal>
      )}
    </>
  );
}

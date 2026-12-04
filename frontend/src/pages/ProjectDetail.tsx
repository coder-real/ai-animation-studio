import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { endpoints } from "../lib/api";
import { useApi } from "../lib/hooks";
import { formatDate } from "../lib/format";
import type { ProjectInput } from "../lib/types";
import { Badge, ErrorBanner, Loading, Modal, useToast } from "../components/ui";
import { Icon } from "../components/Icons";
import { ProjectForm } from "./Projects";

export function ProjectDetail() {
  const { id } = useParams<{ id: string }>();
  const project = useApi(() => endpoints.getProject(id!), [id]);
  const catalog = useApi(() => endpoints.providers());
  const [editing, setEditing] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [busy, setBusy] = useState(false);
  const toast = useToast();
  const navigate = useNavigate();

  if (project.error) return <ErrorBanner message={project.error} />;
  if (!project.data) return <Loading />;

  const data = project.data;
  const videoProviders = (catalog.data ?? []).filter((entry) => entry.category === "video");

  const save = async (input: ProjectInput) => {
    setBusy(true);
    try {
      await endpoints.updateProject(data.id, input);
      toast.push("success", "Project updated.");
      setEditing(false);
      project.reload();
    } catch (err) {
      toast.push("error", err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  };

  const toggleArchive = async () => {
    try {
      await endpoints.updateProject(data.id, { archived: !data.archived_at });
      toast.push("success", data.archived_at ? "Project restored." : "Project archived.");
      project.reload();
    } catch (err) {
      toast.push("error", err instanceof Error ? err.message : String(err));
    }
  };

  const remove = async () => {
    setBusy(true);
    try {
      await endpoints.deleteProject(data.id);
      toast.push("success", `Project “${data.title}” deleted.`);
      navigate("/projects");
    } catch (err) {
      toast.push("error", err instanceof Error ? err.message : String(err));
      setBusy(false);
    }
  };

  const formValues: ProjectInput = {
    title: data.title,
    description: data.description,
    animation_style: data.animation_style,
    target_audience: data.target_audience,
    aspect_ratio: data.aspect_ratio,
    resolution: data.resolution,
    frame_rate: data.frame_rate,
    default_video_provider: data.default_video_provider,
  };

  return (
    <>
      <div className="row mb">
        <Link to="/projects" className="btn ghost sm">
          <Icon name="back" size={14} /> All projects
        </Link>
        <div className="spacer" />
        <button className="btn sm" onClick={() => setEditing(true)}>
          Edit
        </button>
        <button className="btn sm" onClick={toggleArchive}>
          {data.archived_at ? "Restore" : "Archive"}
        </button>
        <button className="btn danger sm" onClick={() => setConfirmDelete(true)}>
          <Icon name="trash" size={14} /> Delete
        </button>
      </div>

      <div className="card mb">
        <div className="row">
          <h2 style={{ margin: 0, fontSize: 20 }}>{data.title}</h2>
          {data.archived_at && <Badge tone="amber">Archived</Badge>}
        </div>
        <p className="muted">{data.description || "No description."}</p>
        <dl className="kv">
          <dt>Project ID</dt>
          <dd className="mono">{data.id}</dd>
          <dt>Animation style</dt>
          <dd>{data.animation_style || "—"}</dd>
          <dt>Target audience</dt>
          <dd>{data.target_audience || "—"}</dd>
          <dt>Format</dt>
          <dd>
            {data.aspect_ratio} · {data.resolution} · {data.frame_rate} fps
          </dd>
          <dt>Preferred video provider</dt>
          <dd>{data.default_video_provider ?? "Decide at generation time"}</dd>
          <dt>Production rules</dt>
          <dd className="mono">{JSON.stringify(data.production_rules)}</dd>
          <dt>Created</dt>
          <dd>{formatDate(data.created_at)}</dd>
          <dt>Last updated</dt>
          <dd>{formatDate(data.updated_at)}</dd>
        </dl>
      </div>

      <div className="grid grid-3">
        <div className="card">
          <h3>Character bible</h3>
          <p className="muted small">
            Permanent character records — appearance, clothing, voice, references and
            change restrictions. <Badge tone="violet">M4</Badge>
          </p>
        </div>
        <div className="card">
          <h3>Environment bible</h3>
          <p className="muted small">
            Locations with architecture, lighting, palette, props and camera rules.{" "}
            <Badge tone="violet">M4</Badge>
          </p>
        </div>
        <div className="card">
          <h3>Episodes</h3>
          <p className="muted small">
            Script, scene breakdown, clip plan and production status per episode.{" "}
            <Badge tone="violet">M4–M5</Badge>
          </p>
        </div>
      </div>

      {editing && (
        <Modal title="Edit project" onClose={() => setEditing(false)}>
          <ProjectForm
            initial={formValues}
            videoProviders={videoProviders}
            submitLabel="Save changes"
            onSubmit={save}
            busy={busy}
          />
        </Modal>
      )}

      {confirmDelete && (
        <Modal
          title="Delete project?"
          subtitle="This permanently removes the project record. Downloaded media files on disk are kept."
          onClose={() => setConfirmDelete(false)}
        >
          <p className="muted">
            Delete <b>{data.title}</b>? This cannot be undone.
          </p>
          <div className="modal-actions">
            <button className="btn" onClick={() => setConfirmDelete(false)}>
              Cancel
            </button>
            <button className="btn danger" onClick={remove} disabled={busy}>
              {busy ? "Deleting…" : "Delete permanently"}
            </button>
          </div>
        </Modal>
      )}
    </>
  );
}

import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { endpoints } from "../lib/api";
import { useApi } from "../lib/hooks";
import { subscribeActivity } from "../lib/ws";
import { ROADMAP } from "../lib/nav";
import { timeAgo } from "../lib/format";
import type { ActivityEvent } from "../lib/types";
import { Badge, ErrorBanner, Loading } from "../components/ui";
import { Icon } from "../components/Icons";

function ActivityFeed() {
  const [events, setEvents] = useState<ActivityEvent[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    endpoints
      .activity(40)
      .then((data) => !cancelled && setEvents(data))
      .catch((err: unknown) => !cancelled && setError(err instanceof Error ? err.message : String(err)));
    const unsubscribe = subscribeActivity((message) => {
      if (message.type === "activity") {
        setEvents((current) => [message.event, ...(current ?? [])].slice(0, 40));
      }
    });
    return () => {
      cancelled = true;
      unsubscribe();
    };
  }, []);

  if (error) return <ErrorBanner message={error} />;
  if (!events) return <Loading />;
  if (events.length === 0) return <p className="muted small">No activity yet.</p>;
  return (
    <div className="feed">
      {events.map((event) => (
        <div key={event.id} className="feed-item">
          <span className={`feed-level ${event.level}`} />
          <div>
            <div>{event.message}</div>
            <div className="feed-component">
              {event.component} · {event.event_type}
            </div>
          </div>
          <span className="feed-time">{timeAgo(event.ts)}</span>
        </div>
      ))}
    </div>
  );
}

export function Dashboard() {
  const projects = useApi(() => endpoints.listProjects());
  const connections = useApi(() => endpoints.connections());
  const system = useApi(() => endpoints.systemInfo());
  const catalog = useApi(() => endpoints.providers());

  const attention = (catalog.data ?? []).filter(
    (entry) => entry.integration_status !== "available_mock",
  );

  return (
    <>
      <div className="grid grid-4 mb">
        <div className="card stat">
          <span className="stat-label">Active projects</span>
          <span className="stat-value">{projects.data?.length ?? "—"}</span>
          <span className="stat-note">
            <Link to="/projects">Manage projects →</Link>
          </span>
        </div>
        <div className="card stat">
          <span className="stat-label">Provider connections</span>
          <span className="stat-value">{connections.data?.length ?? "—"}</span>
          <span className="stat-note">
            <Link to="/accounts">Account centre →</Link>
          </span>
        </div>
        <div className="card stat">
          <span className="stat-label">Episodes in production</span>
          <span className="stat-value">—</span>
          <span className="stat-note">Episode engine arrives in M4–M5</span>
        </div>
        <div className="card stat">
          <span className="stat-label">Clips generated</span>
          <span className="stat-value">—</span>
          <span className="stat-note">Generation engine arrives in M6</span>
        </div>
      </div>

      <div className="grid grid-2 mb">
        <div className="card">
          <h3>Recent activity</h3>
          <p className="card-sub">Live production log — persisted in SQLite, streamed over WebSocket.</p>
          <ActivityFeed />
        </div>
        <div>
          <div className="card mb">
            <h3>System status</h3>
            {system.error && <ErrorBanner message={system.error} />}
            {!system.data && !system.error && <Loading />}
            {system.data && (
              <dl className="kv">
                <dt>Backend</dt>
                <dd>
                  v{system.data.app_version} · Python {system.data.python_version} · {system.data.platform}
                </dd>
                <dt>Data directory</dt>
                <dd className="mono">{system.data.data_dir}</dd>
                <dt>Database</dt>
                <dd className="mono">
                  {system.data.database_path} ({system.data.migrations_applied} migration
                  {system.data.migrations_applied === 1 ? "" : "s"})
                </dd>
                <dt>Credential vault</dt>
                <dd>
                  {system.data.credential_backend}{" "}
                  {system.data.credential_backend_is_os_vault ? (
                    <Badge tone="green">OS vault</Badge>
                  ) : (
                    <Badge tone="amber">dev fallback</Badge>
                  )}
                </dd>
                <dt>FFmpeg</dt>
                <dd>
                  {system.data.ffmpeg_available ? (
                    <Badge tone="green">available</Badge>
                  ) : (
                    <Badge tone="amber">not installed — needed for M9 assembly</Badge>
                  )}
                </dd>
                <dt>Local API token</dt>
                <dd>{system.data.token_required ? "enforced (desktop mode)" : "off (dev mode)"}</dd>
              </dl>
            )}
          </div>
          <div className="card">
            <h3>Provider attention</h3>
            <p className="card-sub">Integration status verified against official docs on 2026-12-04.</p>
            {attention.slice(0, 4).map((entry) => (
              <div key={entry.provider_type} className="row mb" style={{ marginBottom: 9 }}>
                <Icon name={entry.category === "video" ? "film" : "chat"} size={15} />
                <span className="small">{entry.display_name}</span>
                <div className="spacer" />
                {entry.integration_status === "unsupported" ? (
                  <Badge tone="red">no official API</Badge>
                ) : (
                  <Badge tone="violet">{entry.milestone}</Badge>
                )}
              </div>
            ))}
            <Link to="/accounts" className="small">
              Review all providers →
            </Link>
          </div>
        </div>
      </div>

      <div className="card">
        <h3>Development roadmap</h3>
        <p className="card-sub">
          Milestone discipline: every stage ships working, tested software before the next begins.
        </p>
        <div className="roadmap">
          {ROADMAP.map((entry) => (
            <span key={entry.id} className={`roadmap-chip ${entry.status}`}>
              <b>{entry.id}</b> {entry.title}
              {entry.status === "complete" && <Icon name="check" size={13} />}
            </span>
          ))}
        </div>
      </div>
    </>
  );
}

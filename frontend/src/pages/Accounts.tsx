import { useState } from "react";
import { endpoints } from "../lib/api";
import { useApi } from "../lib/hooks";
import { formatDate, integrationStatusLabel } from "../lib/format";
import type { Connection, ProviderCatalogEntry, UsageSnapshot } from "../lib/types";
import {
  Badge,
  ConfidenceBadge,
  ConnectionStatusBadge,
  EmptyState,
  ErrorBanner,
  Loading,
  Modal,
  useToast,
} from "../components/ui";
import { Icon } from "../components/Icons";

function statusTone(entry: ProviderCatalogEntry): string {
  if (entry.integration_status === "available_mock") return "cyan";
  if (entry.integration_status === "planned") return "violet";
  return "red";
}

function ProviderCard({ entry }: { entry: ProviderCatalogEntry }) {
  return (
    <div className="card provider-card">
      <div className="provider-head">
        <div className="provider-icon">
          <Icon name={entry.category === "video" ? "film" : "chat"} size={17} />
        </div>
        <div>
          <div className="provider-name">{entry.display_name}</div>
          <div className="row" style={{ gap: 6, marginTop: 3 }}>
            <Badge tone={statusTone(entry)}>
              {integrationStatusLabel(entry.integration_status)}
              {entry.milestone ? ` · ${entry.milestone}` : ""}
            </Badge>
            <Badge>{entry.category}</Badge>
          </div>
        </div>
      </div>
      <div className="provider-summary">{entry.summary}</div>
      <div className="cap-chips">
        {Object.entries(entry.capabilities).map(([name, capability]) => (
          <span
            key={name}
            className={`cap-chip ${capability.supported ? "yes" : "no"}`}
            title={capability.note}
          >
            {name.replaceAll("_", " ")}
          </span>
        ))}
      </div>
      {entry.limitations.length > 0 && (
        <ul className="limitations">
          {entry.limitations.map((limitation) => (
            <li key={limitation}>{limitation}</li>
          ))}
        </ul>
      )}
      <div className="row" style={{ marginTop: "auto" }}>
        {entry.cost_notes && <span className="faint small">{entry.cost_notes}</span>}
        <div className="spacer" />
        {entry.docs_url && (
          <a href={entry.docs_url} target="_blank" rel="noreferrer" className="small row" style={{ gap: 4 }}>
            Docs <Icon name="external" size={12} />
          </a>
        )}
      </div>
    </div>
  );
}

function AddConnectionModal({
  catalog,
  onClose,
  onCreated,
}: {
  catalog: ProviderCatalogEntry[];
  onClose: () => void;
  onCreated: () => void;
}) {
  const [providerType, setProviderType] = useState("mock-ai");
  const [displayName, setDisplayName] = useState("");
  const [account, setAccount] = useState("");
  const [secret, setSecret] = useState("");
  const [quota, setQuota] = useState(5);
  const [generationSeconds, setGenerationSeconds] = useState(0.5);
  const [failDownloadOnce, setFailDownloadOnce] = useState(false);
  const [busy, setBusy] = useState(false);
  const toast = useToast();

  const submit = async () => {
    setBusy(true);
    try {
      const config: Record<string, unknown> =
        providerType === "mock-video"
          ? { quota, generation_s: generationSeconds, fail_download_once: failDownloadOnce }
          : {};
      await endpoints.createConnection({
        provider_type: providerType,
        display_name: displayName.trim(),
        account_identifier: account.trim(),
        secret: secret || undefined,
        config,
      });
      toast.push("success", "Connection registered. Run a connection test to verify it.");
      onCreated();
      onClose();
    } catch (err) {
      toast.push("error", err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <Modal
      title="Add provider connection"
      subtitle="Only implemented connectors can be added. Planned integrations unlock in their milestone."
      onClose={onClose}
    >
      <div className="field">
        <label>Provider</label>
        <select className="input" value={providerType} onChange={(event) => setProviderType(event.target.value)}>
          {catalog.map((entry) => (
            <option
              key={entry.provider_type}
              value={entry.provider_type}
              disabled={entry.integration_status !== "available_mock"}
            >
              {entry.display_name}
              {entry.integration_status === "planned"
                ? ` — planned ${entry.milestone}`
                : entry.integration_status === "unsupported"
                  ? " — unsupported"
                  : " — simulation"}
            </option>
          ))}
        </select>
      </div>
      <div className="field">
        <label>Display name *</label>
        <input
          className="input"
          value={displayName}
          onChange={(event) => setDisplayName(event.target.value)}
          placeholder="e.g. Primary reasoner (sim)"
          maxLength={120}
        />
      </div>
      <div className="field">
        <label>Account identifier</label>
        <input
          className="input"
          value={account}
          onChange={(event) => setAccount(event.target.value)}
          placeholder="Optional label, e.g. workspace or email"
        />
      </div>
      <div className="field">
        <label>API key / secret</label>
        <input
          className="input"
          type="password"
          value={secret}
          onChange={(event) => setSecret(event.target.value)}
          placeholder="Optional for mocks — type 'invalid' to simulate an auth failure"
          autoComplete="off"
        />
        <span className="hint">
          Stored only in the credential vault (Windows Credential Manager on Windows). Never in the
          database, logs or config files.
        </span>
      </div>

      {providerType === "mock-video" && (
        <>
          <div className="form-row">
            <div className="field">
              <label>Simulated quota (generations)</label>
              <input
                className="input"
                type="number"
                min={0}
                max={1000}
                value={quota}
                onChange={(event) => setQuota(Number(event.target.value))}
              />
            </div>
            <div className="field">
              <label>Simulated generation time (s)</label>
              <input
                className="input"
                type="number"
                min={0.01}
                max={60}
                step={0.05}
                value={generationSeconds}
                onChange={(event) => setGenerationSeconds(Number(event.target.value))}
              />
            </div>
          </div>
          <div className="field">
            <label className="row" style={{ gap: 8, cursor: "pointer" }}>
              <input
                type="checkbox"
                checked={failDownloadOnce}
                onChange={(event) => setFailDownloadOnce(event.target.checked)}
              />
              Fail the first download once (tests download-retry vs regeneration)
            </label>
          </div>
        </>
      )}

      <div className="modal-actions">
        <button className="btn" onClick={onClose}>
          Cancel
        </button>
        <button className="btn primary" onClick={submit} disabled={busy || !displayName.trim()}>
          {busy ? "Adding…" : "Add connection"}
        </button>
      </div>
    </Modal>
  );
}

function UsageModal({ snapshot, onClose }: { snapshot: UsageSnapshot; onClose: () => void }) {
  return (
    <Modal
      title="Usage snapshot"
      subtitle="Confidence is always labelled — the studio never invents balances."
      onClose={onClose}
    >
      <dl className="kv">
        <dt>Confidence</dt>
        <dd>
          <ConfidenceBadge confidence={snapshot.confidence} />
        </dd>
        <dt>Provider</dt>
        <dd>{snapshot.provider_type}</dd>
        <dt>Unit</dt>
        <dd>{snapshot.unit ?? "—"}</dd>
        <dt>Limit</dt>
        <dd>{snapshot.limit ?? "unknown"}</dd>
        <dt>Consumed</dt>
        <dd>{snapshot.consumed ?? "unknown"}</dd>
        <dt>Remaining</dt>
        <dd>{snapshot.remaining ?? "unknown"}</dd>
        <dt>Resets at</dt>
        <dd>{snapshot.reset_at ? formatDate(snapshot.reset_at) : "not exposed"}</dd>
        <dt>Source</dt>
        <dd>{snapshot.source}</dd>
      </dl>
      {snapshot.notes && <p className="muted small mt">{snapshot.notes}</p>}
      <div className="modal-actions">
        <button className="btn" onClick={onClose}>
          Close
        </button>
      </div>
    </Modal>
  );
}

export function Accounts() {
  const catalog = useApi(() => endpoints.providers());
  const connections = useApi(() => endpoints.connections());
  const [adding, setAdding] = useState(false);
  const [usage, setUsage] = useState<UsageSnapshot | null>(null);
  const [testingId, setTestingId] = useState<string | null>(null);
  const toast = useToast();

  const test = async (connection: Connection) => {
    setTestingId(connection.id);
    try {
      const result = await endpoints.testConnection(connection.id);
      toast.push(result.ok ? "success" : "error", result.message);
      connections.reload();
    } catch (err) {
      toast.push("error", err instanceof Error ? err.message : String(err));
    } finally {
      setTestingId(null);
    }
  };

  const showUsage = async (connection: Connection) => {
    try {
      setUsage(await endpoints.connectionUsage(connection.id));
      connections.reload();
    } catch (err) {
      toast.push("error", err instanceof Error ? err.message : String(err));
    }
  };

  const remove = async (connection: Connection) => {
    try {
      await endpoints.deleteConnection(connection.id);
      toast.push("success", `Connection “${connection.display_name}” removed (secret deleted from vault).`);
      connections.reload();
    } catch (err) {
      toast.push("error", err instanceof Error ? err.message : String(err));
    }
  };

  return (
    <>
      <div className="row mb">
        <div className="muted small">
          Provider-independent registry. Every service is an isolated connector — swapping providers
          never touches the production engine.
        </div>
        <div className="spacer" />
        <button className="btn primary" onClick={() => setAdding(true)}>
          <Icon name="plus" size={15} /> Add connection
        </button>
      </div>

      <div className="card mb">
        <h3>Your connections</h3>
        {connections.error && <ErrorBanner message={connections.error} />}
        {connections.loading && <Loading />}
        {connections.data && connections.data.length === 0 && (
          <EmptyState
            icon="plug"
            title="No connections registered"
            body="Add a mock connector to exercise the architecture now. Real Arena and Claude connectors arrive in Milestone 2; video providers in Milestone 6."
          />
        )}
        {connections.data && connections.data.length > 0 && (
          <table className="table">
            <thead>
              <tr>
                <th>Name</th>
                <th>Provider</th>
                <th>Status</th>
                <th>Secret</th>
                <th>Last connected</th>
                <th style={{ textAlign: "right" }}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {connections.data.map((connection) => (
                <tr key={connection.id}>
                  <td>
                    <b>{connection.display_name}</b>
                    {connection.account_identifier && (
                      <div className="faint small">{connection.account_identifier}</div>
                    )}
                  </td>
                  <td className="mono small">{connection.provider_type}</td>
                  <td>
                    <ConnectionStatusBadge status={connection.status} />
                    {connection.last_error && (
                      <div className="faint small" style={{ maxWidth: 220 }}>
                        {connection.last_error}
                      </div>
                    )}
                  </td>
                  <td>{connection.has_secret ? <Badge tone="green">in vault</Badge> : <span className="faint">none</span>}</td>
                  <td className="small muted">{formatDate(connection.last_connected_at)}</td>
                  <td style={{ textAlign: "right", whiteSpace: "nowrap" }}>
                    <button
                      className="btn sm"
                      onClick={() => test(connection)}
                      disabled={testingId === connection.id}
                    >
                      <Icon name="refresh" size={13} />
                      {testingId === connection.id ? "Testing…" : "Test"}
                    </button>{" "}
                    <button className="btn sm" onClick={() => showUsage(connection)}>
                      Usage
                    </button>{" "}
                    <button className="btn danger sm" onClick={() => remove(connection)}>
                      <Icon name="trash" size={13} />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      <h3 style={{ fontSize: 13, letterSpacing: 0.3, margin: "20px 0 12px" }}>
        PROVIDER CATALOG — verified 2026-12-04
      </h3>
      {catalog.error && <ErrorBanner message={catalog.error} />}
      {catalog.loading && <Loading />}
      <div className="grid grid-2">
        {(catalog.data ?? []).map((entry) => (
          <ProviderCard key={entry.provider_type} entry={entry} />
        ))}
      </div>

      {adding && catalog.data && (
        <AddConnectionModal
          catalog={catalog.data}
          onClose={() => setAdding(false)}
          onCreated={connections.reload}
        />
      )}
      {usage && <UsageModal snapshot={usage} onClose={() => setUsage(null)} />}
    </>
  );
}

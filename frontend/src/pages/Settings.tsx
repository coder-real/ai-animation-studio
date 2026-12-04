import { useEffect, useState } from "react";
import { endpoints } from "../lib/api";
import { useApi } from "../lib/hooks";
import { Badge, ErrorBanner, Loading, useToast } from "../components/ui";

export function Settings() {
  const settings = useApi(() => endpoints.settings());
  const system = useApi(() => endpoints.systemInfo());
  const [displayName, setDisplayName] = useState("");
  const [concurrency, setConcurrency] = useState("2");
  const [theme, setTheme] = useState(
    document.documentElement.getAttribute("data-theme") ?? "dark",
  );
  const toast = useToast();

  useEffect(() => {
    if (settings.data) {
      setDisplayName(settings.data["studio.display_name"] ?? "");
      setConcurrency(settings.data["production.default_concurrency"] ?? "2");
    }
  }, [settings.data]);

  const save = async (key: string, value: string | number) => {
    try {
      await endpoints.putSetting(key, value);
      toast.push("success", "Setting saved.");
      settings.reload();
    } catch (err) {
      toast.push("error", err instanceof Error ? err.message : String(err));
    }
  };

  const switchTheme = async (next: string) => {
    setTheme(next);
    document.documentElement.setAttribute("data-theme", next);
    localStorage.setItem("studio.theme", next);
    await save("ui.theme", next);
  };

  return (
    <>
      {settings.error && <ErrorBanner message={settings.error} />}
      {settings.loading && <Loading />}
      <div className="grid grid-2 mb">
        <div className="card">
          <h3>Studio preferences</h3>
          <div className="field">
            <label>Studio display name</label>
            <div className="row">
              <input
                className="input"
                value={displayName}
                onChange={(event) => setDisplayName(event.target.value)}
                maxLength={120}
              />
              <button className="btn" onClick={() => save("studio.display_name", displayName)}>
                Save
              </button>
            </div>
          </div>
          <div className="field">
            <label>Default generation concurrency (1–8)</label>
            <div className="row">
              <input
                className="input"
                type="number"
                min={1}
                max={8}
                value={concurrency}
                onChange={(event) => setConcurrency(event.target.value)}
                style={{ maxWidth: 110 }}
              />
              <button className="btn" onClick={() => save("production.default_concurrency", Number(concurrency))}>
                Save
              </button>
            </div>
            <span className="hint">
              Enforced by the provider-aware scheduler when it lands in Milestone 8.
            </span>
          </div>
          <div className="field">
            <label>Theme</label>
            <div className="row">
              <button
                className={`btn ${theme === "dark" ? "primary" : ""}`}
                onClick={() => switchTheme("dark")}
              >
                Dark
              </button>
              <button
                className={`btn ${theme === "light" ? "primary" : ""}`}
                onClick={() => switchTheme("light")}
              >
                Light
              </button>
            </div>
          </div>
        </div>

        <div className="card">
          <h3>Security & storage</h3>
          {system.data ? (
            <>
              <dl className="kv">
                <dt>Data directory</dt>
                <dd className="mono">{system.data.data_dir}</dd>
                <dt>Database</dt>
                <dd className="mono">{system.data.database_path}</dd>
                <dt>Credential vault</dt>
                <dd>
                  {system.data.credential_backend}{" "}
                  {system.data.credential_backend_is_os_vault ? (
                    <Badge tone="green">OS vault</Badge>
                  ) : (
                    <Badge tone="amber">dev fallback</Badge>
                  )}
                </dd>
                <dt>Local API token</dt>
                <dd>{system.data.token_required ? "enforced" : "off (dev mode)"}</dd>
                <dt>Desktop mode</dt>
                <dd>{system.data.desktop ? "yes (Electron)" : "no (web/dev)"}</dd>
              </dl>
              <p className="muted small mt">
                On Windows, secrets are protected by Windows Credential Manager (DPAPI). The
                encrypted dev fallback exists only for headless development and is always labelled.
                See <code>docs/SECURITY.md</code>.
              </p>
            </>
          ) : (
            <Loading />
          )}
        </div>
      </div>

      <div className="card">
        <h3>About this build</h3>
        <p className="muted small">
          AI Animation Studio v{system.data?.app_version ?? "0.1.0"} — Milestone 1 (Foundation).
          Architecture: Electron + React/TypeScript frontend, Python/FastAPI backend, SQLite with
          versioned migrations, OS-vault credential storage, provider-independent connectors.
          Documentation lives in <code>docs/</code>: ARCHITECTURE, DATABASE, INTEGRATIONS, SECURITY,
          DEPENDENCIES, MILESTONE-1, ROADMAP, TESTING.
        </p>
      </div>
    </>
  );
}

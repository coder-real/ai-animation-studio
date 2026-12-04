/**
 * Backend API client.
 *
 * Resolution order:
 * 1. Electron desktop: the preload script exposes `window.studioDesktop`
 *    with an absolute loopback base URL and the per-launch API token.
 * 2. Web / dev preview: same-origin `/api`, proxied by Vite to FastAPI.
 *
 * The browser never calls localhost directly in the preview environment.
 */

import type {
  ActivityEvent,
  Connection,
  ConnectionTestResult,
  Health,
  Project,
  ProjectInput,
  ProviderCatalogEntry,
  SystemInfo,
  UsageSnapshot,
} from "./types";

export interface DesktopBridge {
  apiBase: string;
  wsBase: string;
  apiToken?: string;
}

declare global {
  interface Window {
    studioDesktop?: DesktopBridge;
  }
}

export function getDesktopBridge(): DesktopBridge | undefined {
  return typeof window !== "undefined" ? window.studioDesktop : undefined;
}

export function getApiBase(): string {
  return getDesktopBridge()?.apiBase ?? "/api";
}

export function getWsUrl(): string {
  const bridge = getDesktopBridge();
  if (bridge) {
    const suffix = bridge.apiToken ? `?token=${encodeURIComponent(bridge.apiToken)}` : "";
    return `${bridge.wsBase}/ws${suffix}`;
  }
  if (typeof window === "undefined") return "";
  const proto = window.location.protocol === "https:" ? "wss" : "ws";
  return `${proto}://${window.location.host}/api/ws`;
}

export function buildHeaders(): Record<string, string> {
  const headers: Record<string, string> = { "Content-Type": "application/json" };
  const token = getDesktopBridge()?.apiToken;
  if (token) headers["X-Studio-Token"] = token;
  return headers;
}

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
    this.name = "ApiError";
  }
}

async function request<T>(
  path: string,
  options: { method?: string; body?: unknown } = {},
): Promise<T> {
  const response = await fetch(`${getApiBase()}${path}`, {
    method: options.method ?? "GET",
    headers: buildHeaders(),
    body: options.body !== undefined ? JSON.stringify(options.body) : undefined,
  });
  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const data = await response.json();
      if (typeof data.detail === "string") detail = data.detail;
      else if (data.detail) detail = JSON.stringify(data.detail);
    } catch {
      /* non-JSON error body */
    }
    throw new ApiError(response.status, detail);
  }
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

export const endpoints = {
  health: () => request<Health>("/health"),
  systemInfo: () => request<SystemInfo>("/system/info"),
  activity: (limit = 50) => request<ActivityEvent[]>(`/activity?limit=${limit}`),

  listProjects: (includeArchived = false) =>
    request<Project[]>(`/projects?include_archived=${includeArchived}`),
  getProject: (id: string) => request<Project>(`/projects/${id}`),
  createProject: (input: ProjectInput) =>
    request<Project>("/projects", { method: "POST", body: input }),
  updateProject: (id: string, patch: Partial<ProjectInput> & { archived?: boolean }) =>
    request<Project>(`/projects/${id}`, { method: "PATCH", body: patch }),
  deleteProject: (id: string) => request<void>(`/projects/${id}`, { method: "DELETE" }),

  providers: () => request<ProviderCatalogEntry[]>("/providers"),
  connections: () => request<Connection[]>("/connections"),
  createConnection: (input: {
    provider_type: string;
    display_name: string;
    account_identifier?: string;
    secret?: string;
    config?: Record<string, unknown>;
  }) => request<Connection>("/connections", { method: "POST", body: input }),
  testConnection: (id: string) =>
    request<ConnectionTestResult>(`/connections/${id}/test`, { method: "POST" }),
  connectionUsage: (id: string) => request<UsageSnapshot>(`/connections/${id}/usage`),
  deleteConnection: (id: string) => request<void>(`/connections/${id}`, { method: "DELETE" }),

  settings: () => request<Record<string, string>>("/settings"),
  putSetting: (key: string, value: string | number | boolean) =>
    request<Record<string, string>>(`/settings/${key}`, { method: "PUT", body: { value } }),
};

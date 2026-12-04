export interface Health {
  status: string;
  app: string;
  version: string;
  time: string;
}

export interface Project {
  id: string;
  title: string;
  description: string;
  animation_style: string;
  target_audience: string;
  aspect_ratio: string;
  resolution: string;
  frame_rate: number;
  default_video_provider: string | null;
  production_rules: Record<string, unknown>;
  created_at: string;
  updated_at: string;
  archived_at: string | null;
}

export interface ProjectInput {
  title: string;
  description: string;
  animation_style: string;
  target_audience: string;
  aspect_ratio: string;
  resolution: string;
  frame_rate: number;
  default_video_provider: string | null;
}

export type IntegrationStatus = "available_mock" | "planned" | "unsupported";

export interface CapabilityInfo {
  supported: boolean;
  note: string;
}

export interface ProviderCatalogEntry {
  provider_type: string;
  display_name: string;
  category: "reasoning" | "video" | "auth";
  integration_status: IntegrationStatus;
  milestone: string | null;
  is_mock: boolean;
  auth_method: string;
  docs_url: string | null;
  summary: string;
  capabilities: Record<string, CapabilityInfo>;
  limitations: string[];
  cost_notes: string | null;
}

export type ConnectionStatus =
  | "connected"
  | "disconnected"
  | "auth_required"
  | "rate_limited"
  | "unavailable"
  | "restricted"
  | "error";

export interface Connection {
  id: string;
  provider_type: string;
  display_name: string;
  account_identifier: string;
  auth_method: string;
  status: ConnectionStatus;
  capabilities: Record<string, CapabilityInfo>;
  has_secret: boolean;
  config: Record<string, unknown>;
  last_connected_at: string | null;
  last_usage_sync_at: string | null;
  last_error: string | null;
  created_at: string;
  updated_at: string;
}

export interface ConnectionTestResult {
  ok: boolean;
  message: string;
  account_info: Record<string, unknown>;
  error_class: string | null;
}

export interface UsageSnapshot {
  provider_type: string;
  connection_id: string;
  confidence: "confirmed" | "estimated" | "unknown";
  unit: string | null;
  limit: number | null;
  consumed: number | null;
  remaining: number | null;
  reset_at: string | null;
  source: string;
  notes: string;
}

export interface ActivityEvent {
  id: number;
  ts: string;
  level: "debug" | "info" | "warning" | "error";
  component: string;
  event_type: string;
  message: string;
  details: Record<string, unknown>;
  project_id: string | null;
}

export interface SystemInfo {
  app_version: string;
  python_version: string;
  platform: string;
  data_dir: string;
  database_path: string;
  credential_backend: string;
  credential_backend_is_os_vault: boolean;
  ffmpeg_available: boolean;
  desktop: boolean;
  token_required: boolean;
  migrations_applied: number;
  implemented_providers: string[];
}

export type WsMessage =
  | { type: "hello"; version: string }
  | { type: "ping" }
  | { type: "activity"; event: ActivityEvent };

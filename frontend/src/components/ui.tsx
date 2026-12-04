import { createContext, useCallback, useContext, useMemo, useState } from "react";
import type { ReactNode } from "react";
import { Icon } from "./Icons";
import { connectionStatusLabel } from "../lib/format";

/* ---------- Badge ---------- */

export function Badge({ tone = "gray", children }: { tone?: string; children: ReactNode }) {
  return <span className={`badge ${tone}`}>{children}</span>;
}

export function ConnectionStatusBadge({ status }: { status: string }) {
  const tones: Record<string, string> = {
    connected: "green",
    disconnected: "gray",
    auth_required: "amber",
    rate_limited: "amber",
    unavailable: "amber",
    restricted: "red",
    error: "red",
  };
  return <Badge tone={tones[status] ?? "gray"}>{connectionStatusLabel(status)}</Badge>;
}

export function ConfidenceBadge({ confidence }: { confidence: string }) {
  const tones: Record<string, string> = { confirmed: "green", estimated: "amber", unknown: "gray" };
  return <Badge tone={tones[confidence] ?? "gray"}>{confidence.toUpperCase()}</Badge>;
}

/* ---------- Modal ---------- */

export function Modal({
  title,
  subtitle,
  onClose,
  children,
}: {
  title: string;
  subtitle?: string;
  onClose: () => void;
  children: ReactNode;
}) {
  return (
    <div
      className="modal-overlay"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget) onClose();
      }}
    >
      <div className="modal" role="dialog" aria-modal="true" aria-label={title}>
        <div className="row">
          <h2>{title}</h2>
          <div className="spacer" />
          <button className="btn ghost sm" onClick={onClose} aria-label="Close">
            <Icon name="x" size={15} />
          </button>
        </div>
        {subtitle && <div className="modal-sub">{subtitle}</div>}
        {children}
      </div>
    </div>
  );
}

/* ---------- Empty state ---------- */

export function EmptyState({
  icon = "spark",
  title,
  body,
  action,
}: {
  icon?: string;
  title: string;
  body: string;
  action?: ReactNode;
}) {
  return (
    <div className="empty">
      <div className="empty-icon">
        <Icon name={icon} size={30} />
      </div>
      <h3>{title}</h3>
      <p>{body}</p>
      {action}
    </div>
  );
}

/* ---------- Loading / error ---------- */

export function Loading() {
  return (
    <div className="loading-row">
      <span className="spinner" /> Loading…
    </div>
  );
}

export function ErrorBanner({ message }: { message: string }) {
  return <div className="error-banner">⚠ {message}</div>;
}

/* ---------- Toasts ---------- */

interface Toast {
  id: number;
  kind: "info" | "success" | "error";
  message: string;
}

interface ToastContextValue {
  push: (kind: Toast["kind"], message: string) => void;
}

const ToastContext = createContext<ToastContextValue>({ push: () => undefined });

export function useToast() {
  return useContext(ToastContext);
}

let toastSeq = 0;

export function ToastProvider({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<Toast[]>([]);

  const push = useCallback((kind: Toast["kind"], message: string) => {
    const id = ++toastSeq;
    setToasts((current) => [...current.slice(-4), { id, kind, message }]);
    setTimeout(() => {
      setToasts((current) => current.filter((toast) => toast.id !== id));
    }, 4500);
  }, []);

  const value = useMemo(() => ({ push }), [push]);

  return (
    <ToastContext.Provider value={value}>
      {children}
      <div className="toast-host">
        {toasts.map((toast) => (
          <div key={toast.id} className={`toast ${toast.kind}`}>
            {toast.message}
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
}

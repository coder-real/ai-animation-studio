import { NavLink, Outlet, useLocation } from "react-router-dom";
import { NAV_ITEMS } from "../lib/nav";
import { useBackendHealth } from "../lib/hooks";
import { Icon } from "./Icons";

function pageTitle(pathname: string): string {
  if (pathname.startsWith("/projects/")) return "Project";
  const item = NAV_ITEMS.find((nav) => nav.path === pathname);
  return item?.label ?? "AI Animation Studio";
}

export function Layout() {
  const location = useLocation();
  const { healthy, version } = useBackendHealth();

  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="logo">
          <div className="logo-mark">
            <Icon name="play" size={17} />
          </div>
          <div>
            <div className="logo-text">AI Animation Studio</div>
            <div className="logo-sub">Production engine</div>
          </div>
        </div>
        <nav className="nav">
          {NAV_ITEMS.map((item) => (
            <NavLink
              key={item.path}
              to={item.path}
              end={item.path === "/"}
              className={({ isActive }) => `nav-item ${isActive ? "active" : ""}`}
            >
              <Icon name={item.icon} />
              <span>{item.label}</span>
              {item.milestone && <span className="nav-tag">{item.milestone}</span>}
            </NavLink>
          ))}
        </nav>
        <div className="sidebar-foot">
          Milestone 1 · Foundation
          <br />
          Local-first · v{version || "0.1.0"}
        </div>
      </aside>
      <div className="main">
        <header className="topbar">
          <h1>{pageTitle(location.pathname)}</h1>
          <div className="spacer" />
          <span className="pill" title={healthy ? "Backend reachable" : "Backend unreachable"}>
            <span className={`dot ${healthy === null ? "amber" : healthy ? "green" : "red"}`} />
            {healthy === null ? "Connecting…" : healthy ? "Backend online" : "Backend offline"}
          </span>
        </header>
        <main className="content">
          <Outlet />
        </main>
      </div>
    </div>
  );
}

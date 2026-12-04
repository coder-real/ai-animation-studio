export interface NavItem {
  path: string;
  label: string;
  icon: string;
  /** Milestone that delivers the full page; null when live in M1. */
  milestone: string | null;
}

export const NAV_ITEMS: NavItem[] = [
  { path: "/", label: "Dashboard", icon: "dashboard", milestone: null },
  { path: "/studio", label: "AI Studio", icon: "chat", milestone: "M3" },
  { path: "/projects", label: "Projects", icon: "film", milestone: null },
  { path: "/queue", label: "Production Queue", icon: "queue", milestone: "M8" },
  { path: "/accounts", label: "Accounts", icon: "plug", milestone: null },
  { path: "/credits", label: "Credits", icon: "gauge", milestone: "M8" },
  { path: "/media", label: "Media Library", icon: "folder", milestone: "M4" },
  { path: "/settings", label: "Settings", icon: "gear", milestone: null },
];

export interface RoadmapEntry {
  id: string;
  title: string;
  status: "complete" | "next" | "planned";
}

export const ROADMAP: RoadmapEntry[] = [
  { id: "M1", title: "Foundation", status: "complete" },
  { id: "M2", title: "Account management", status: "next" },
  { id: "M3", title: "AI orchestrator", status: "planned" },
  { id: "M4", title: "Project manager", status: "planned" },
  { id: "M5", title: "Episode planning", status: "planned" },
  { id: "M6", title: "Video generation", status: "planned" },
  { id: "M7", title: "Continuity engine", status: "planned" },
  { id: "M8", title: "Automation & credits", status: "planned" },
  { id: "M9", title: "Post-production", status: "planned" },
  { id: "M10", title: "Release", status: "planned" },
];

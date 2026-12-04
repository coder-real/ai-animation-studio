import { Navigate, Route, Routes } from "react-router-dom";
import { Layout } from "./components/Layout";
import { Dashboard } from "./pages/Dashboard";
import { AIStudio } from "./pages/AIStudio";
import { Projects } from "./pages/Projects";
import { ProjectDetail } from "./pages/ProjectDetail";
import { Queue } from "./pages/Queue";
import { Accounts } from "./pages/Accounts";
import { Credits } from "./pages/Credits";
import { MediaLibrary } from "./pages/MediaLibrary";
import { Settings } from "./pages/Settings";

export function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Dashboard />} />
        <Route path="/studio" element={<AIStudio />} />
        <Route path="/projects" element={<Projects />} />
        <Route path="/projects/:id" element={<ProjectDetail />} />
        <Route path="/queue" element={<Queue />} />
        <Route path="/accounts" element={<Accounts />} />
        <Route path="/credits" element={<Credits />} />
        <Route path="/media" element={<MediaLibrary />} />
        <Route path="/settings" element={<Settings />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}

import { existsSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

export const repoRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "..");

/** Resolve the project Python: explicit override → repo venv → system. */
export function resolvePython() {
  if (process.env.STUDIO_PYTHON) return process.env.STUDIO_PYTHON;
  const windows = path.join(repoRoot, ".venv", "Scripts", "python.exe");
  const posix = path.join(repoRoot, ".venv", "bin", "python");
  if (existsSync(windows)) return windows;
  if (existsSync(posix)) return posix;
  return process.platform === "win32" ? "python" : "python3";
}

/** System Python used to create the venv itself. */
export function systemPython() {
  return process.env.STUDIO_PYTHON || (process.platform === "win32" ? "python" : "python3");
}

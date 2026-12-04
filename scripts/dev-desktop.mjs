/**
 * Desktop dev mode: starts the Vite dev server, waits for it, then launches
 * Electron pointed at it. Electron spawns its own token-protected backend.
 */
import { spawn } from "node:child_process";
import { createRequire } from "node:module";
import path from "node:path";
import { repoRoot } from "./lib/python.mjs";

const require = createRequire(import.meta.url);
const devUrl = "http://127.0.0.1:5173";

const vite = spawn("npm", ["--prefix", "frontend", "run", "dev"], {
  cwd: repoRoot,
  stdio: "inherit",
  shell: process.platform === "win32",
});

async function waitForVite(timeoutMs = 60000) {
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline) {
    try {
      const response = await fetch(devUrl);
      if (response.ok) return;
    } catch {
      /* not up yet */
    }
    await new Promise((resolve) => setTimeout(resolve, 400));
  }
  throw new Error("Vite dev server did not start in time");
}

let electron = null;
try {
  await waitForVite();
  const electronPath = require("electron");
  electron = spawn(electronPath, ["."], {
    cwd: repoRoot,
    stdio: "inherit",
    env: { ...process.env, STUDIO_DEV_URL: devUrl },
  });
  electron.on("exit", (code) => {
    vite.kill("SIGTERM");
    process.exit(code ?? 0);
  });
} catch (error) {
  console.error(error);
  vite.kill("SIGTERM");
  process.exit(1);
}

for (const signal of ["SIGINT", "SIGTERM"]) {
  process.on(signal, () => {
    electron?.kill(signal);
    vite.kill(signal);
  });
}

"use strict";

/**
 * Backend process management for the Electron shell.
 * Kept in a plain CommonJS module with injectable dependencies so it can be
 * unit-tested with node:test without launching Electron.
 */

const http = require("node:http");
const net = require("node:net");
const fs = require("node:fs");
const path = require("node:path");
const { spawn } = require("node:child_process");

function resolveBackendPython(repoRoot, env = process.env, platform = process.platform) {
  if (env.STUDIO_PYTHON) return env.STUDIO_PYTHON;
  const windowsVenv = path.join(repoRoot, ".venv", "Scripts", "python.exe");
  const posixVenv = path.join(repoRoot, ".venv", "bin", "python");
  if (fs.existsSync(windowsVenv)) return windowsVenv;
  if (fs.existsSync(posixVenv)) return posixVenv;
  return platform === "win32" ? "python" : "python3";
}

function buildBackendArgs(port) {
  return [
    "-m", "uvicorn", "app.main:create_app", "--factory",
    "--host", "127.0.0.1",
    "--port", String(port),
  ];
}

function findFreePort(start = 8756) {
  return new Promise((resolve, reject) => {
    const server = net.createServer();
    server.unref();
    server.on("error", (err) => {
      if (err.code === "EADDRINUSE") resolve(findFreePort(start + 1));
      else reject(err);
    });
    server.listen(start, "127.0.0.1", () => {
      const { port } = server.address();
      server.close(() => resolve(port));
    });
  });
}

function waitForHealth(port, { timeoutMs = 30000, intervalMs = 250 } = {}) {
  return new Promise((resolve, reject) => {
    const deadline = Date.now() + timeoutMs;
    const retry = () => {
      if (Date.now() > deadline) {
        reject(new Error(`Backend on port ${port} did not become healthy within ${timeoutMs}ms`));
      } else {
        setTimeout(attempt, intervalMs);
      }
    };
    const attempt = () => {
      const request = http.get(
        { host: "127.0.0.1", port, path: "/api/health", timeout: 2000 },
        (response) => {
          response.resume();
          if (response.statusCode === 200) resolve(true);
          else retry();
        },
      );
      request.on("error", retry);
      request.on("timeout", () => {
        request.destroy();
        retry();
      });
    };
    attempt();
  });
}

function spawnBackend({ repoRoot, port, dataDir, apiToken, env = process.env }) {
  const python = resolveBackendPython(repoRoot, env);
  return spawn(python, buildBackendArgs(port), {
    cwd: path.join(repoRoot, "backend"),
    env: {
      ...env,
      STUDIO_DATA_DIR: dataDir,
      STUDIO_API_TOKEN: apiToken,
      STUDIO_DESKTOP: "1",
      STUDIO_HOST: "127.0.0.1",
      STUDIO_PORT: String(port),
    },
    stdio: ["ignore", "pipe", "pipe"],
    windowsHide: true,
  });
}

function stopBackend(child, platform = process.platform) {
  if (!child || child.exitCode !== null || child.pid === undefined) return;
  if (platform === "win32") {
    // Kill the whole process tree (uvicorn may spawn workers).
    spawn("taskkill", ["/pid", String(child.pid), "/T", "/F"], { windowsHide: true });
  } else {
    child.kill("SIGTERM");
    const force = setTimeout(() => {
      if (child.exitCode === null) child.kill("SIGKILL");
    }, 3000);
    force.unref();
  }
}

module.exports = {
  resolveBackendPython,
  buildBackendArgs,
  findFreePort,
  waitForHealth,
  spawnBackend,
  stopBackend,
};

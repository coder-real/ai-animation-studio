"use strict";

/**
 * AI Animation Studio — Electron main process.
 *
 * Responsibilities:
 * 1. Spawn the local FastAPI backend on a free loopback port with a
 *    per-launch API token (defence against other local processes / CSRF).
 * 2. Wait for backend health, then open the studio window.
 * 3. Expose backend coordinates to the renderer via a sandboxed preload.
 * 4. Kill the backend process tree on quit (taskkill /T on Windows).
 */

const { app, BrowserWindow } = require("electron");
const path = require("node:path");
const crypto = require("node:crypto");
const backend = require("./lib/backend.cjs");

const repoRoot = path.resolve(__dirname, "..");
const devUrl = process.env.STUDIO_DEV_URL || "";

let backendChild = null;
let mainWindow = null;

const gotLock = app.requestSingleInstanceLock();
if (!gotLock) {
  app.quit();
} else {
  app.on("second-instance", () => {
    if (mainWindow) {
      if (mainWindow.isMinimized()) mainWindow.restore();
      mainWindow.focus();
    }
  });
  app.whenReady().then(start).catch((error) => {
    console.error("Startup failed:", error);
    app.quit();
  });
}

async function start() {
  const port = await backend.findFreePort(8756);
  const apiToken = crypto.randomBytes(24).toString("hex");
  const dataDir =
    process.env.STUDIO_DATA_DIR ||
    (devUrl ? path.join(repoRoot, "data") : path.join(app.getPath("userData"), "studio-data"));

  backendChild = backend.spawnBackend({ repoRoot, port, dataDir, apiToken });
  backendChild.stdout.on("data", (chunk) => process.stdout.write(`[backend] ${chunk}`));
  backendChild.stderr.on("data", (chunk) => process.stderr.write(`[backend] ${chunk}`));
  backendChild.on("exit", (code) => {
    backendChild = null;
    if (code !== 0 && !app.isQuitting) {
      console.error(`Backend exited unexpectedly with code ${code}`);
    }
  });

  await backend.waitForHealth(port, { timeoutMs: 45000 });

  const bridgeConfig = {
    apiBase: `http://127.0.0.1:${port}/api`,
    wsBase: `ws://127.0.0.1:${port}/api`,
    apiToken,
  };

  mainWindow = new BrowserWindow({
    width: 1440,
    height: 900,
    minWidth: 1080,
    minHeight: 700,
    backgroundColor: "#0b0e14",
    title: "AI Animation Studio",
    webPreferences: {
      preload: path.join(__dirname, "preload.cjs"),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true,
      additionalArguments: [`--studio-config=${JSON.stringify(bridgeConfig)}`],
    },
  });

  if (devUrl) {
    await mainWindow.loadURL(devUrl);
    mainWindow.webContents.openDevTools({ mode: "detach" });
  } else {
    await mainWindow.loadFile(path.join(repoRoot, "frontend", "dist", "index.html"));
  }

  mainWindow.on("closed", () => {
    mainWindow = null;
  });
}

app.on("window-all-closed", () => {
  app.quit();
});

app.on("before-quit", () => {
  app.isQuitting = true;
  backend.stopBackend(backendChild);
});

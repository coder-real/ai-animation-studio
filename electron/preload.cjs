"use strict";

/**
 * Sandboxed preload: exposes only the backend coordinates and launch token.
 * No Node APIs leak into the renderer (contextIsolation + sandbox).
 */

const { contextBridge } = require("electron");

const PREFIX = "--studio-config=";
const arg = process.argv.find((value) => value.startsWith(PREFIX));
let config = {};
if (arg) {
  try {
    config = JSON.parse(arg.slice(PREFIX.length));
  } catch {
    config = {};
  }
}

contextBridge.exposeInMainWorld("studioDesktop", {
  desktop: true,
  apiBase: config.apiBase,
  wsBase: config.wsBase,
  apiToken: config.apiToken,
});

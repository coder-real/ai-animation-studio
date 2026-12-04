"use strict";

const { test } = require("node:test");
const assert = require("node:assert/strict");
const http = require("node:http");
const os = require("node:os");
const path = require("node:path");
const fs = require("node:fs");
const net = require("node:net");

const {
  resolveBackendPython,
  buildBackendArgs,
  findFreePort,
  waitForHealth,
} = require("./backend.cjs");

test("resolveBackendPython honours STUDIO_PYTHON override", () => {
  const result = resolveBackendPython("/nonexistent", { STUDIO_PYTHON: "/custom/python" }, "linux");
  assert.equal(result, "/custom/python");
});

test("resolveBackendPython falls back per platform when no venv exists", () => {
  const empty = fs.mkdtempSync(path.join(os.tmpdir(), "studio-no-venv-"));
  assert.equal(resolveBackendPython(empty, {}, "win32"), "python");
  assert.equal(resolveBackendPython(empty, {}, "linux"), "python3");
  fs.rmSync(empty, { recursive: true, force: true });
});

test("resolveBackendPython finds a POSIX venv", () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "studio-venv-"));
  const venvBin = path.join(root, ".venv", "bin");
  fs.mkdirSync(venvBin, { recursive: true });
  fs.writeFileSync(path.join(venvBin, "python"), "");
  assert.equal(resolveBackendPython(root, {}, "linux"), path.join(venvBin, "python"));
  fs.rmSync(root, { recursive: true, force: true });
});

test("buildBackendArgs pins loopback, factory and port", () => {
  const args = buildBackendArgs(8791);
  assert.ok(args.includes("--factory"));
  assert.ok(args.includes("app.main:create_app"));
  const hostIndex = args.indexOf("--host");
  assert.equal(args[hostIndex + 1], "127.0.0.1");
  const portIndex = args.indexOf("--port");
  assert.equal(args[portIndex + 1], "8791");
});

test("findFreePort returns a bindable port", async () => {
  const port = await findFreePort(8900);
  assert.ok(port >= 8900);
  await new Promise((resolve, reject) => {
    const server = net.createServer();
    server.on("error", reject);
    server.listen(port, "127.0.0.1", () => server.close(resolve));
  });
});

test("waitForHealth resolves against a healthy server", async () => {
  const server = http.createServer((req, res) => {
    if (req.url === "/api/health") {
      res.writeHead(200, { "Content-Type": "application/json" });
      res.end(JSON.stringify({ status: "ok" }));
    } else {
      res.writeHead(404);
      res.end();
    }
  });
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  const { port } = server.address();
  try {
    assert.equal(await waitForHealth(port, { timeoutMs: 3000, intervalMs: 50 }), true);
  } finally {
    await new Promise((resolve) => server.close(resolve));
  }
});

test("waitForHealth rejects after timeout when nothing listens", async () => {
  // Grab then release a port so it is (almost certainly) closed.
  const port = await findFreePort(9100);
  await assert.rejects(
    waitForHealth(port, { timeoutMs: 400, intervalMs: 50 }),
    /did not become healthy/,
  );
});

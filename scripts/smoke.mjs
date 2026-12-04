/**
 * Live end-to-end smoke test against a running backend.
 * Usage: node scripts/smoke.mjs  (backend must be running; npm run dev)
 * Override target: STUDIO_SMOKE_BASE=http://127.0.0.1:8000
 */
const base = process.env.STUDIO_SMOKE_BASE ?? "http://127.0.0.1:8000";
let passed = 0;
let failed = 0;

async function check(name, fn) {
  try {
    await fn();
    passed += 1;
    console.log(`  ✔ ${name}`);
  } catch (error) {
    failed += 1;
    console.error(`  ✖ ${name}: ${error.message}`);
  }
}

function assert(condition, message) {
  if (!condition) throw new Error(message);
}

async function api(path, options = {}) {
  const response = await fetch(`${base}/api${path}`, {
    method: options.method ?? "GET",
    headers: { "Content-Type": "application/json" },
    body: options.body !== undefined ? JSON.stringify(options.body) : undefined,
  });
  const text = await response.text();
  let data = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    /* non-JSON */
  }
  return { status: response.status, data };
}

console.log(`Smoke testing ${base}\n`);

let projectId = null;
let connectionId = null;

await check("health", async () => {
  const { status, data } = await api("/health");
  assert(status === 200 && data.status === "ok", "health not ok");
});

await check("system info", async () => {
  const { status, data } = await api("/system/info");
  assert(status === 200 && data.app_version, "no system info");
  console.log(`      credential backend: ${data.credential_backend}, ffmpeg: ${data.ffmpeg_available}`);
});

await check("provider catalog", async () => {
  const { status, data } = await api("/providers");
  assert(status === 200 && data.length >= 6, "catalog missing");
});

await check("create project", async () => {
  const { status, data } = await api("/projects", {
    method: "POST",
    body: { title: "Smoke Test Series", animation_style: "3D", default_video_provider: "mock-video" },
  });
  assert(status === 201 && data.id, "project not created");
  projectId = data.id;
});

await check("project persisted", async () => {
  const { status, data } = await api(`/projects/${projectId}`);
  assert(status === 200 && data.title === "Smoke Test Series", "project not persisted");
});

await check("register mock video connection", async () => {
  const { status, data } = await api("/connections", {
    method: "POST",
    body: {
      provider_type: "mock-video",
      display_name: "Smoke sim",
      config: { quota: 2, generation_s: 0.05 },
    },
  });
  assert(status === 201 && data.id, "connection not created");
  connectionId = data.id;
});

await check("connection test", async () => {
  const { status, data } = await api(`/connections/${connectionId}/test`, { method: "POST" });
  assert(status === 200 && data.ok === true, "connection test failed");
});

await check("usage labelled estimated", async () => {
  const { status, data } = await api(`/connections/${connectionId}/usage`);
  assert(status === 200 && data.confidence === "estimated", "usage not estimated");
});

await check("planned provider honestly rejected", async () => {
  const { status, data } = await api("/connections", {
    method: "POST",
    body: { provider_type: "arena", display_name: "Should 501" },
  });
  assert(status === 501 && /M2/.test(data.detail), "expected clear 501");
});

await check("activity recorded", async () => {
  const { status, data } = await api("/activity?limit=20");
  assert(status === 200 && data.some((event) => event.event_type === "project_created"), "no activity");
});

await check("cleanup", async () => {
  const del1 = await api(`/connections/${connectionId}`, { method: "DELETE" });
  const del2 = await api(`/projects/${projectId}`, { method: "DELETE" });
  assert(del1.status === 204 && del2.status === 204, "cleanup failed");
});

console.log(`\n${passed} passed, ${failed} failed`);
process.exit(failed ? 1 : 0);

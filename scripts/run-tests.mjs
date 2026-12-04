/** Run all three suites: backend (pytest), frontend (vitest), electron (node:test). */
import { spawnSync } from "node:child_process";
import path from "node:path";
import { repoRoot, resolvePython } from "./lib/python.mjs";

const suites = [
  {
    name: "backend (pytest)",
    command: resolvePython(),
    args: ["-m", "pytest"],
    cwd: path.join(repoRoot, "backend"),
    shell: false,
  },
  {
    name: "frontend (vitest)",
    command: "npm",
    args: ["--prefix", "frontend", "test"],
    cwd: repoRoot,
    shell: process.platform === "win32",
  },
  {
    name: "electron (node:test)",
    command: process.execPath,
    args: ["--test", "electron/lib/backend.test.cjs"],
    cwd: repoRoot,
    shell: false,
  },
];

let failed = false;
for (const suite of suites) {
  console.log(`\n=== ${suite.name} ===`);
  const result = spawnSync(suite.command, suite.args, {
    cwd: suite.cwd,
    stdio: "inherit",
    shell: suite.shell,
  });
  if (result.status !== 0) failed = true;
}
process.exit(failed ? 1 : 0);

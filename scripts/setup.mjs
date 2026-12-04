/**
 * One-command dev setup, cross-platform (Windows / macOS / Linux):
 *   node scripts/setup.mjs   (or: npm run setup)
 *
 * 1. npm install (root: Electron + concurrently)
 * 2. npm install (frontend)
 * 3. python -m venv .venv
 * 4. pip install -r backend/requirements-dev.txt
 */
import { spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
import path from "node:path";
import { repoRoot, resolvePython, systemPython } from "./lib/python.mjs";

function run(command, args, options = {}) {
  console.log(`\n▶ ${command} ${args.join(" ")}`);
  const result = spawnSync(command, args, {
    cwd: repoRoot,
    stdio: "inherit",
    shell: process.platform === "win32",
    ...options,
  });
  if (result.status !== 0) {
    console.error(`✖ Step failed: ${command} ${args.join(" ")}`);
    process.exit(result.status ?? 1);
  }
}

run("npm", ["install"]);
run("npm", ["--prefix", "frontend", "install"]);

if (!existsSync(path.join(repoRoot, ".venv"))) {
  run(systemPython(), ["-m", "venv", ".venv"]);
}
run(resolvePython(), ["-m", "pip", "install", "--upgrade", "pip"]);
run(resolvePython(), ["-m", "pip", "install", "-r", "backend/requirements-dev.txt"]);

console.log("\n✔ Setup complete. Start developing with: npm run dev");

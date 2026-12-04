import { spawnSync } from "node:child_process";
import path from "node:path";
import { repoRoot, resolvePython } from "./lib/python.mjs";

const result = spawnSync(resolvePython(), ["-m", "pytest", ...process.argv.slice(2)], {
  cwd: path.join(repoRoot, "backend"),
  stdio: "inherit",
});
process.exit(result.status ?? 1);

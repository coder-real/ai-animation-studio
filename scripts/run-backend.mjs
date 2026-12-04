import { spawn } from "node:child_process";
import path from "node:path";
import { repoRoot, resolvePython } from "./lib/python.mjs";

const host = process.env.STUDIO_HOST ?? "127.0.0.1";
const port = process.env.STUDIO_PORT ?? "8000";

const child = spawn(
  resolvePython(),
  ["-m", "uvicorn", "app.main:create_app", "--factory", "--host", host, "--port", port],
  {
    cwd: path.join(repoRoot, "backend"),
    env: { ...process.env, STUDIO_HOST: host, STUDIO_PORT: port },
    stdio: "inherit",
  },
);

for (const signal of ["SIGINT", "SIGTERM"]) {
  process.on(signal, () => child.kill(signal));
}
child.on("exit", (code) => process.exit(code ?? 0));

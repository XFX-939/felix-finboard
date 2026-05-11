import { spawn } from "node:child_process";
import { fileURLToPath } from "node:url";

const command = process.argv[2] ?? "dev";
const args = process.argv.slice(3);
const nextCli = fileURLToPath(new URL("../node_modules/next/dist/bin/next", import.meta.url));
const usesBundlerFlag = args.some((arg) => arg === "--webpack" || arg === "--turbopack");
const normalizedArgs =
  (command === "dev" || command === "build") && !usesBundlerFlag ? [...args, "--webpack"] : args;

const child = spawn(process.execPath, [nextCli, command, ...normalizedArgs], {
  stdio: "inherit",
  env: {
    ...process.env,
    NEXT_TELEMETRY_DISABLED: "1",
    NEXT_TEST_WASM: "1",
    NEXT_TEST_WASM_DIR: "node_modules/@next/swc-wasm-nodejs",
  },
});

child.on("exit", (code, signal) => {
  if (signal) {
    process.kill(process.pid, signal);
  } else {
    process.exit(code ?? 0);
  }
});

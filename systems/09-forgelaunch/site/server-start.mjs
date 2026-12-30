import { spawn } from "node:child_process";

const port = process.env.PORT || "8080";
const child = spawn(
  "./node_modules/.bin/next",
  ["start", "-H", "0.0.0.0", "-p", port],
  { stdio: "inherit", env: process.env }
);

child.on("exit", (code) => {
  process.exit(code ?? 0);
});

import { chmodSync, copyFileSync, existsSync, mkdirSync } from "node:fs";
import { join } from "node:path";
import { argv, env, exit, stderr, stdout } from "node:process";

function printHelp(): void {
  stdout.write(
    [
      "ORBIT DODGE — make.fun submission handoff",
      "",
      "Usage: node main.ts [--help]",
      "",
      "Copies POST.json from MAKEFUN_BOT_DIR (default: /bot)",
      "to MAKEFUN_OUTPUT_DIR (default: /output) with mode 0644.",
      "",
    ].join("\n"),
  );
}

function main(): void {
  if (argv.includes("--help") || argv.includes("-h")) {
    printHelp();
    return;
  }

  stdout.write("ORBIT DODGE: preparing POST.json handoff\n");

  const botDir: string = env.MAKEFUN_BOT_DIR || "/bot";
  const outputDir: string = env.MAKEFUN_OUTPUT_DIR || "/output";
  const srcPath: string = join(botDir, "POST.json");
  const dstPath: string = join(outputDir, "POST.json");

  if (!existsSync(srcPath)) {
    stderr.write(`Error: missing source file: ${srcPath}\n`);
    exit(1);
  }

  mkdirSync(outputDir, { recursive: true });
  copyFileSync(srcPath, dstPath);
  chmodSync(dstPath, 0o644);
}

main();

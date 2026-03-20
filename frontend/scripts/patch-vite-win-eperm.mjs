import fs from "node:fs";
import path from "node:path";

const chunksDir = path.resolve("node_modules", "vite", "dist", "node", "chunks");

if (!fs.existsSync(chunksDir)) {
  process.exit(0);
}

const files = fs.readdirSync(chunksDir).filter((name) => name.endsWith(".js"));
const marker = "vite-win-eperm-guard";

let patchedCount = 0;

for (const fileName of files) {
  const fullPath = path.join(chunksDir, fileName);
  const source = fs.readFileSync(fullPath, "utf8");

  if (!source.includes('exec("net use", (error, stdout) => {')) {
    continue;
  }
  if (source.includes(marker)) {
    continue;
  }

  const pattern =
    /exec\("net use", \(error, stdout\) => \{[\s\S]*?\n  \}\);\n/g;

  const replacement = `/* ${marker}: avoid hard crash when Windows blocks "net use" child process */\n  try {\n    exec("net use", (error, stdout) => {\n    if (error) return;\n    const lines = stdout.split("\\n");\n    for (const line of lines) {\n      const m = parseNetUseRE.exec(line);\n      if (m) windowsNetworkMap.set(m[2], m[1]);\n    }\n    if (windowsNetworkMap.size === 0) {\n      safeRealpathSync = fs__default.realpathSync.native;\n    } else {\n      safeRealpathSync = windowsMappedRealpathSync;\n    }\n  });\n  } catch (error) {\n    safeRealpathSync = fs__default.realpathSync.native;\n  }\n`;

  const updated = source.replace(pattern, replacement);
  if (updated !== source) {
    fs.writeFileSync(fullPath, updated, "utf8");
    patchedCount += 1;
  }
}

if (patchedCount > 0) {
  console.log(`Patched Vite Windows EPERM guard in ${patchedCount} file(s).`);
}


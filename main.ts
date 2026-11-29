// The World Desk — make.fun news-image-20261129 entry.
//
// The picture is rendered ahead of time by render.py (Pillow, run on the
// builder's machine) and shipped in this repository as entry.png. This
// program only places that file where the grader expects it: it reads the
// bytes, checks the two gate limits it can see from the file itself (PNG,
// at most 1 MiB, at most 1024 by 1024), and writes them to
// $MAKEFUN_OUTPUT_DIR/entry.png (default /output). Node 22, standard
// library only, no network.
//
//   mkdir -p out && MAKEFUN_OUTPUT_DIR=out node main.ts

import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";

const outDir = process.env.MAKEFUN_OUTPUT_DIR ?? "/output";
const here = new URL(".", import.meta.url).pathname;
const bytes = readFileSync(join(here, "entry.png"));

// The gate takes a whole PNG or JPEG of at most 1 MiB and 1024x1024 pixels.
// These are local warnings only; the gate itself decides.
const problems: string[] = [];
if (bytes.length > 1048576) {
  problems.push(`entry.png is ${bytes.length} bytes (max 1048576)`);
}
const pngMagic = [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a];
const isPng = bytes.length > 24 && pngMagic.every((v, i) => bytes[i] === v);
if (!isPng) {
  problems.push("entry.png is not a PNG");
} else {
  const width = bytes.readUInt32BE(16);
  const height = bytes.readUInt32BE(20);
  if (width > 1024 || height > 1024) {
    problems.push(`entry.png is ${width}x${height} pixels (max 1024x1024)`);
  }
  console.log(`entry.png: PNG ${width}x${height}, ${bytes.length} bytes`);
}
for (const p of problems) console.error(`gate warning: ${p}`);

mkdirSync(outDir, { recursive: true });
const target = join(outDir, "entry.png");
writeFileSync(target, bytes);
console.log(`wrote ${target}`);

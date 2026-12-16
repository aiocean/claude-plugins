#!/usr/bin/env bun
/**
 * Pre-compute embeddings for all UI/UX reference markdown files.
 * Uses snowflake-arctic-embed-xs (384-dim) via @huggingface/transformers (local, no API key).
 *
 * Usage: bun build-embeddings.ts
 * Output: embeddings.json in the same directory
 */

import { readdir, readFile, writeFile } from "node:fs/promises";
import { join, basename } from "node:path";
import { existsSync } from "node:fs";
import { execSync, spawnSync } from "node:child_process";

// Auto-install dependencies if missing
const SCRIPT_DIR_INIT = import.meta.dirname;
if (!existsSync(join(SCRIPT_DIR_INIT, "node_modules"))) {
  console.error("Installing dependencies...");
  execSync("bun install --silent", { cwd: SCRIPT_DIR_INIT, stdio: "inherit" });
  // Bun cannot resolve a package installed after the process started; re-run in a fresh process.
  const rerun = spawnSync(process.execPath, process.argv.slice(1), { stdio: "inherit" });
  process.exit(rerun.status ?? 1);
}

const { pipeline } = await import("@huggingface/transformers");

const SCRIPT_DIR = import.meta.dirname;
const SKILL_DIR = join(SCRIPT_DIR, "..");
const REFS_DIR = join(SKILL_DIR, "references");
const MODEL_ID = "Snowflake/snowflake-arctic-embed-xs";
const OUTPUT_FILE = join(SCRIPT_DIR, "embeddings.json");

interface TopicEmbedding {
  id: string;
  title: string;
  category: string;
  file: string;
  vector: number[];
}

async function extractTitle(content: string): Promise<string> {
  const match = content.match(/^#\s+(.+)$/m);
  return match ? match[1].trim() : "Unknown";
}


async function main() {
  console.log(`Loading embedding model: ${MODEL_ID}...`);
  const embedder = await pipeline("feature-extraction", MODEL_ID);

  const results: TopicEmbedding[] = [];

  // Get all subdirectories in references/
  let categories: string[];
  try {
    categories = (await readdir(REFS_DIR)).sort();
  } catch {
    console.error("No references directory found at", REFS_DIR);
    process.exit(1);
  }

  for (const category of categories) {
    const catDir = join(REFS_DIR, category);
    let files: string[];
    try {
      const entries = await readdir(catDir);
      files = entries.filter((f) => f.endsWith(".md")).sort();
    } catch {
      // Not a directory, might be a file directly in references/
      if (category.endsWith(".md")) {
        const filePath = join(REFS_DIR, category);
        const content = await readFile(filePath, "utf-8");
        const title = await extractTitle(content);

        console.log(`  Embedding: ${title} (${category})`);

        const output = await embedder(content, { pooling: "cls", normalize: true });
        const vector = Array.from(output.data as Float32Array);

        results.push({
          id: basename(category, ".md"),
          title,
          category: "general",
          file: category,
          vector,
        });
      }
      continue;
    }

    for (const file of files) {
      const filePath = join(catDir, file);
      const content = await readFile(filePath, "utf-8");
      const title = await extractTitle(content);

      console.log(`  Embedding: ${title} (${category}/${file})`);

      const output = await embedder(content, { pooling: "cls", normalize: true });
      const vector = Array.from(output.data as Float32Array);

      results.push({
        id: basename(file, ".md"),
        title,
        category,
        file: `${category}/${file}`,
        vector,
      });
    }
  }

  await writeFile(OUTPUT_FILE, JSON.stringify(results, null, 2));
  console.log(`\nDone! ${results.length} topics embedded → ${OUTPUT_FILE}`);
}

main().catch((err) => {
  console.error("Error:", err);
  process.exit(1);
});

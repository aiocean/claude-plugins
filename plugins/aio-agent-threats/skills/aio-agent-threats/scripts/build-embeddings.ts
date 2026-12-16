#!/usr/bin/env bun
/**
 * Pre-compute embeddings for every aio-agent-threats article.
 * Uses snowflake-arctic-embed-xs (384-dim) via @huggingface/transformers (local, no API key).
 *
 * The model reads at most 512 tokens, and an article is ~3000, so each article is split
 * into `## ` sections (oversized sections further split at paragraph boundaries) and every
 * chunk is embedded on its own. search-vectors.ts scores an article by its best chunk.
 * "Related" and "References" sections are skipped: they name other articles and would
 * pull rankings toward neighbours.
 *
 * Usage: bun build-embeddings.ts   (re-run after editing any article)
 * Output: embeddings.json in the same directory
 */

import { readdir, readFile, writeFile } from "node:fs/promises";
import { join } from "node:path";
import { existsSync } from "node:fs";
import { execSync, spawnSync } from "node:child_process";

const SCRIPT_DIR = import.meta.dirname;

// Auto-install dependencies if missing, then re-run: bun resolves packages against the
// node_modules state at startup, so an import in this same process would still fail.
if (!existsSync(join(SCRIPT_DIR, "node_modules"))) {
  console.error("Installing dependencies...");
  execSync("bun install --silent", { cwd: SCRIPT_DIR, stdio: "inherit" });
  const rerun = spawnSync(process.execPath, process.argv.slice(1), { stdio: "inherit" });
  process.exit(rerun.status ?? 1);
}

const { pipeline } = await import("@huggingface/transformers");

const SKILL_DIR = join(SCRIPT_DIR, "..");
const MODEL_ID = "Snowflake/snowflake-arctic-embed-xs";
const OUTPUT_FILE = join(SCRIPT_DIR, "embeddings.json");
const MAX_CHUNK_TOKENS = 480; // below the model's 512 limit, leaving room for special tokens
const SKIPPED_SECTIONS = /^(Related|References)\b/i;

const VOLUMES = [
  "volume-01-foundations",
  "volume-02-prompt-injection",
  "volume-03-tool-and-mcp",
  "volume-04-memory-and-context",
  "volume-05-multi-agent",
  "volume-06-jailbreak-evasion",
  "volume-07-supply-chain-exfiltration",
  "volume-08-defense-hardening",
];

interface ChunkEmbedding {
  file: string;
  title: string;
  volume: string;
  section: string;
  vector: number[];
}

interface Section {
  heading: string;
  body: string;
}

function extractTitle(content: string): string {
  const match = content.match(/^#\s+(.+)$/m);
  return match ? match[1].trim() : "Unknown";
}

function splitSections(content: string): Section[] {
  return content
    .split(/^(?=## )/m)
    .map((part) => {
      const heading = part.match(/^## (.+)$/m)?.[1].trim() ?? "Overview";
      return { heading, body: part.trim() };
    })
    .filter((s) => s.body.length > 0 && !SKIPPED_SECTIONS.test(s.heading));
}

/** Greedily pack paragraphs into chunks that each fit in MAX_CHUNK_TOKENS. */
function packParagraphs(text: string, countTokens: (s: string) => number): string[] {
  const chunks: string[] = [];
  let current = "";
  for (const para of text.split(/\n\s*\n/)) {
    const candidate = current ? `${current}\n\n${para}` : para;
    if (current && countTokens(candidate) > MAX_CHUNK_TOKENS) {
      chunks.push(current);
      current = para;
    } else {
      current = candidate;
    }
  }
  if (current) chunks.push(current);
  return chunks;
}

const round = (x: number) => Math.round(x * 1e5) / 1e5;

async function main() {
  console.log(`Loading embedding model: ${MODEL_ID}...`);
  const embedder = await pipeline("feature-extraction", MODEL_ID);
  const countTokens = (s: string) => embedder.tokenizer.encode(s).length;

  const results: ChunkEmbedding[] = [];
  let articles = 0;

  for (const volume of VOLUMES) {
    const volDir = join(SKILL_DIR, volume);
    if (!existsSync(volDir)) {
      console.warn(`Skipping ${volume}: directory not found`);
      continue;
    }
    const files = (await readdir(volDir)).filter((f) => f.endsWith(".md")).sort();

    for (const file of files) {
      const content = await readFile(join(volDir, file), "utf-8");
      const title = extractTitle(content);
      let chunkCount = 0;

      for (const section of splitSections(content)) {
        for (const chunk of packParagraphs(section.body, countTokens)) {
          const text = `${title} — ${section.heading}\n\n${chunk}`;
          // the pipeline truncates at 512 tokens, which only bites a single oversized paragraph
          const output = await embedder(text, { pooling: "cls", normalize: true });
          results.push({
            file: `${volume}/${file}`,
            title,
            volume,
            section: section.heading,
            vector: Array.from(output.data as Float32Array, round),
          });
          chunkCount++;
        }
      }
      articles++;
      console.log(`  Embedded: ${title} (${file}) — ${chunkCount} chunks`);
    }
  }

  // One chunk per line keeps the file diffable without a line per number.
  const body = results.map((r) => JSON.stringify(r)).join(",\n");
  await writeFile(OUTPUT_FILE, `[\n${body}\n]\n`);
  console.log(`\nDone! ${articles} articles, ${results.length} chunks embedded → ${OUTPUT_FILE}`);
}

main().catch((err) => {
  console.error("Error:", err);
  process.exit(1);
});

#!/usr/bin/env bun
/**
 * Semantic search across AI-agent attack vectors using pre-computed embeddings.
 * Embeds the query with snowflake-arctic-embed-xs (with the model's retrieval query prefix),
 * scores every article chunk in embeddings.json by cosine similarity, and ranks each
 * article by its best-matching chunk.
 *
 * Usage: bun search-vectors.ts "indirect injection via a poisoned GitHub issue"
 * Options:
 *   --top N    Number of articles (default: 5)
 *   --json     Output as JSON
 */

import { readFile } from "node:fs/promises";
import { join } from "node:path";
import { existsSync } from "node:fs";
import { execSync, spawnSync } from "node:child_process";

const SCRIPT_DIR = import.meta.dirname;
const MODEL_ID = "Snowflake/snowflake-arctic-embed-xs";
// From the model card: prefix queries (not documents) for retrieval.
const QUERY_PREFIX = "Represent this sentence for searching relevant passages: ";
const EMBEDDINGS_FILE = join(SCRIPT_DIR, "embeddings.json");
const USAGE = 'Usage: bun search-vectors.ts "your query here" [--top N] [--json]';

interface ChunkEmbedding {
  file: string;
  title: string;
  volume: string;
  section: string;
  vector: number[];
}

interface SearchResult {
  rank: number;
  title: string;
  volume: string;
  file: string;
  section: string;
  score: number;
}

function usageError(message: string): never {
  console.error(`${message}\n${USAGE}`);
  process.exit(1);
}

function cosineSimilarity(a: number[], b: number[]): number {
  let dot = 0;
  let normA = 0;
  let normB = 0;
  for (let i = 0; i < a.length; i++) {
    dot += a[i] * b[i];
    normA += a[i] * a[i];
    normB += b[i] * b[i];
  }
  return dot / (Math.sqrt(normA) * Math.sqrt(normB));
}

function parseArgs(args: string[]): { query: string; top: number; json: boolean } {
  let top = 5;
  let json = false;
  const queryParts: string[] = [];

  for (let i = 0; i < args.length; i++) {
    if (args[i] === "--top") {
      const n = Number(args[i + 1]);
      if (!Number.isInteger(n) || n <= 0) usageError(`--top needs a positive integer, got "${args[i + 1] ?? ""}"`);
      top = n;
      i++;
    } else if (args[i] === "--json") {
      json = true;
    } else {
      queryParts.push(args[i]);
    }
  }

  return { query: queryParts.join(" "), top, json };
}

async function main() {
  const { query, top, json } = parseArgs(process.argv.slice(2));
  if (!query) usageError("Missing query.");

  if (!existsSync(EMBEDDINGS_FILE)) {
    console.error("embeddings.json not found. Build it first: bun build-embeddings.ts");
    process.exit(1);
  }

  // Auto-install dependencies if missing, then re-run: bun resolves packages against the
  // node_modules state at startup, so an import in this same process would still fail.
  if (!existsSync(join(SCRIPT_DIR, "node_modules"))) {
    console.error("Installing dependencies...");
    execSync("bun install --silent", { cwd: SCRIPT_DIR, stdio: "inherit" });
    const rerun = spawnSync(process.execPath, process.argv.slice(1), { stdio: "inherit" });
    process.exit(rerun.status ?? 1);
  }
  const { pipeline } = await import("@huggingface/transformers");

  const chunks: ChunkEmbedding[] = JSON.parse(await readFile(EMBEDDINGS_FILE, "utf-8"));

  const embedder = await pipeline("feature-extraction", MODEL_ID);
  const output = await embedder(QUERY_PREFIX + query, { pooling: "cls", normalize: true });
  const queryVector = Array.from(output.data as Float32Array);

  // Max-pool: an article scores as its best chunk.
  const best = new Map<string, Omit<SearchResult, "rank">>();
  for (const c of chunks) {
    const score = cosineSimilarity(queryVector, c.vector);
    const current = best.get(c.file);
    if (!current || score > current.score) {
      best.set(c.file, { title: c.title, volume: c.volume, file: c.file, section: c.section, score });
    }
  }

  const results: SearchResult[] = [...best.values()]
    .sort((a, b) => b.score - a.score)
    .slice(0, top)
    .map((s, i) => ({ rank: i + 1, ...s, score: Math.round(s.score * 10000) / 10000 }));

  if (json) {
    console.log(JSON.stringify(results, null, 2));
    return;
  }

  console.log(`\nQuery: "${query}"\n`);
  for (const r of results) {
    console.log(`  ${r.rank}. ${r.title} — score: ${r.score}`);
    console.log(`     ${join(SCRIPT_DIR, "..", r.file)}  (best match: ${r.section})`);
  }
}

main().catch((err) => {
  console.error("Error:", err);
  process.exit(1);
});

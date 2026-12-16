# aio-advisor

Curated decision-support reference for Claude Code — three independently-triggered knowledge bases behind one semantic-search shell. Each routes a problem to the most relevant entries, applies them, synthesizes an answer, and stress-tests it with a counter-frame.

## Skills

| Skill | What it covers | Corpus |
|-------|----------------|--------|
| **aio-mental-models** | Non-technical & strategic reasoning — first principles, inversion, second-order thinking, opportunity cost, probabilistic thinking, … | 54 models in 4 volumes |
| **aio-threat-models** | Security, privacy & AI/ML threat modeling — STRIDE, LINDDUN, PASTA, OCTAVE, Attack Trees, MITRE ATT&CK/ATLAS, Kill Chain, NIST AI RMF, OWASP LLM Top 10, K8s Threat Matrix | 27 frameworks in 7 volumes |
| **aio-architect-advisor** | Architecture *decisions* — a 5-step workflow that picks, applies, and stress-tests patterns for a system you're designing | — |
| **aio-architect-reference** | Architecture *lookup* — semantic search over the pattern encyclopedia; read full articles, compare patterns, browse by volume | 137 patterns in 10 volumes |

The `aio-architect-*` skills share the plugin-root `scripts/` + `volume-*/` corpus; `aio-mental-models` and `aio-threat-models` each carry their own self-contained `scripts/` + `volume-*/` inside their skill folder.

## Install

```bash
/plugin install aio-advisor@aiocean-plugins
# or
npx skills add aiocean/claude-plugins -s aio-advisor
```

## Semantic search

Each knowledge base ships a `search-*.ts` script and a prebuilt, committed `embeddings.json` (snowflake-arctic-embed-xs, runs locally, no API key). The scripts run with `bun` and install their one dependency (`@huggingface/transformers`) on first run:

```bash
bun "${CLAUDE_PLUGIN_ROOT}/scripts/search-patterns.ts" "breaking apart a legacy system" --top 5 --json
bun "${CLAUDE_PLUGIN_ROOT}/skills/aio-mental-models/scripts/search-models.ts" "should I take the offer" --top 3
bun "${CLAUDE_PLUGIN_ROOT}/skills/aio-threat-models/scripts/search-models.ts" "privacy threats in an ML system" --json
```

After adding or editing articles, rebuild that corpus with the `build-embeddings.ts` next to its search script.

## Which skill

- Software architecture decision (patterns, data stores, microservices vs monolith) → **aio-architect-advisor**; look up one pattern → **aio-architect-reference**.
- Non-technical or strategic decision (business, career, product, team) → **aio-mental-models**.
- System-wide threat modeling and framework selection → **aio-threat-models**; AI-agent attack vectors (prompt injection, tool/MCP abuse, memory poisoning) → **aio-agent-threats** (separate plugin).

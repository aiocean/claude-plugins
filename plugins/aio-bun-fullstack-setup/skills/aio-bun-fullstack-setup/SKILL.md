---
name: aio-bun-fullstack-setup
description: |
  Bootstrap or scaffold a Bun fullstack project in one shot — single-port server, Vite dev proxy, monorepo layout,
  and Docker config. Use when starting a new fullstack project with Bun, setting up a bun server with vite proxy,
  creating a monorepo bun layout, configuring docker bun deployment, or bootstrapping a bun project from scratch.
  Skips files that already exist so it never overwrites your work.
when_to_use: scaffold bun, scaffold bun project, bun fullstack, new bun fullstack project, set up bun server with vite proxy, single-port bun + vite scaffold, bun monorepo scaffold, dockerize new bun project, bootstrap bun project
argument-hint: "Project name or path (e.g. my-app)"
effort: medium
---

# Bun Fullstack Setup

## Environment
- bun: !`bun --version 2>/dev/null || echo "NOT INSTALLED"`

## Scaffold Mode (when setting up a new project)

Use this mode to bootstrap a Bun fullstack project, filling in only what is missing.

### Step 1: DETECT
Check what already exists in the project root:
```bash
ls -la package.json bun.lock* Dockerfile docker-compose.yml docker-entrypoint.sh ecosystem.config.cjs .env.example 2>/dev/null
ls -la pkgs/server/package.json pkgs/server/index.ts pkgs/server/config.ts pkgs/server/api.ts 2>/dev/null
ls -la pkgs/webapp/package.json pkgs/webapp/index.html pkgs/webapp/src/ pkgs/webapp/vite.config.ts pkgs/shared/ 2>/dev/null
```

### Step 2: PLAN
Compare against the full project structure and list what needs to be created:

| File | Purpose | Exists? |
|------|---------|---------|
| `package.json` | Root workspace (`pkgs/*`), dev/build scripts | ? |
| `pkgs/shared/package.json`, `pkgs/shared/index.ts` | Shared types package | ? |
| `pkgs/server/package.json` | Server package | ? |
| `pkgs/server/config.ts` | Env validation, fail-fast startup | ? |
| `pkgs/server/api.ts` | API handlers | ? |
| `pkgs/server/index.ts` | Bun server entry (API + static serving) | ? |
| `pkgs/webapp/package.json` | Webapp package with `vite build` script | ? |
| `pkgs/webapp/index.html`, `pkgs/webapp/src/main.ts` | Minimal frontend entry | ? |
| `pkgs/webapp/vite.config.ts` | Vite config with API proxy | ? |
| `ecosystem.config.cjs` | PM2 dev runner (webapp + server) | ? |
| `Dockerfile` | Multi-stage production build | ? |
| `docker-entrypoint.sh` | Container entry script | ? |
| `docker-compose.yml` | Container orchestration | ? |
| `.env.example` | Environment variable documentation | ? |

Present the plan to the user before generating.

### Step 3: GENERATE
Create each missing file using the templates in the Reference section below. Adapt ports, paths, env vars, and the `@project/*` package names to match the user's project name and requirements. If the user wants Vue or React, create the webapp with `bun create vite pkgs/webapp` (pick the framework there) instead of the vanilla `index.html`/`src/main.ts` templates, then apply the `vite.config.ts` proxy below. Then run `bun install` at the root.

### Step 4: VERIFY
Run a quick validation:
```bash
# exec inside the subshell so $! is the bun PID and kill stops the server
(cd pkgs/server && DATA_DIR=./data PORT=3001 exec bun run index.ts) &
SERVER_PID=$!
OK=0
for i in $(seq 1 15); do
  curl -sf http://localhost:3001/api/health >/dev/null && curl -sf http://localhost:3001/api/items >/dev/null && { OK=1; break; }
  sleep 1
done
kill $SERVER_PID 2>/dev/null
[ "$OK" = 1 ] && echo "PASS: server answered /api/health and /api/items" || echo "FAIL: server did not answer within 15s"
bun run build   # builds pkgs/webapp/dist
```
Report FAIL to the user with the server output; do not report the scaffold as working.

---

## Reference Mode (templates and patterns)

Pattern for Bun server that serves API + static frontend on single port in production, with Vite proxy in development.

## Architecture

```
Development:
  Vite (3000) --proxy /api--> Bun Server (3001)

Production:
  Bun Server (3000) serves both:
    /api/*  → API handlers
    /*      → Static files (webapp/dist)
```

## 1. Workspace Packages

Root `package.json` — Bun workspaces link `pkgs/*` together; the Dockerfile copies it before `bun install`:

```json
{
  "name": "project",
  "private": true,
  "workspaces": ["pkgs/*"],
  "scripts": {
    "dev": "bunx pm2 start ecosystem.config.cjs",
    "build": "cd pkgs/webapp && bun run build",
    "start": "cd pkgs/server && bun run index.ts"
  }
}
```

`pkgs/server/package.json`:

```json
{
  "name": "@project/server",
  "version": "0.0.1",
  "private": true,
  "type": "module",
  "dependencies": {
    "@project/shared": "workspace:*"
  },
  "devDependencies": {
    "@types/bun": "^1.4.5"
  }
}
```

`pkgs/webapp/package.json`:

```json
{
  "name": "@project/webapp",
  "version": "0.0.1",
  "private": true,
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "vite build"
  },
  "dependencies": {
    "@project/shared": "workspace:*"
  },
  "devDependencies": {
    "vite": "^8.3.8"
  }
}
```

`pkgs/webapp/index.html` and `pkgs/webapp/src/main.ts` — minimal vanilla entry that proves the `/api` path works end to end:

```html
<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <title>project</title>
  </head>
  <body>
    <div id="app">loading…</div>
    <script type="module" src="/src/main.ts"></script>
  </body>
</html>
```

```typescript
// pkgs/webapp/src/main.ts
const app = document.querySelector("#app");
fetch("/api/health")
  .then((r) => r.text())
  .then((text) => {
    if (app) app.textContent = `API: ${text}`;
  });
```

`pkgs/shared/package.json`:

```json
{
  "name": "@project/shared",
  "version": "0.0.1",
  "private": true,
  "types": "./index.ts"
}
```

Create `pkgs/shared/index.ts` as the entry point for shared types:

```typescript
// pkgs/shared/index.ts
// Shared types used by both server and webapp
export type {}; // extend with your shared types
```

## 2. Config with Env Validation

Create `config.ts` - validates required env vars at startup, fails fast if missing:

```typescript
// pkgs/server/config.ts
function required(name: string): string {
  const value = process.env[name];
  if (!value) {
    console.error(`❌ Missing required environment variable: ${name}`);
    process.exit(1);
  }
  return value;
}

export const config = {
  // Required - app fails if missing
  dataDir: required("DATA_DIR"),

  // Optional with defaults
  port: parseInt(process.env.PORT || "3000", 10),
  nodeEnv: process.env.NODE_ENV || "development",

  get isDev() {
    return this.nodeEnv === "development";
  },
  get isProd() {
    return this.nodeEnv === "production";
  },
};

console.log(`📁 DATA_DIR: ${config.dataDir}`);
console.log(`🔌 PORT: ${config.port}`);
```

**Key principle**: Import config first in index.ts to validate before anything else runs.

## 3. API Handlers

```typescript
// pkgs/server/api.ts
const items = [{ id: "1", name: "example" }];

export function listItems(): Response {
  return Response.json(items);
}

export function getItem(id: string): Response {
  const item = items.find((i) => i.id === id);
  return item ? Response.json(item) : Response.json({ error: "not found" }, { status: 404 });
}
```

## 4. Server (Single Port, Dual Mode)

```typescript
// pkgs/server/index.ts
import { config } from "./config"; // Validate env first!
import { serve, file } from "bun";
import { join } from "path";
import { listItems, getItem } from "./api";

const STATIC_DIR = join(import.meta.dir, "../webapp/dist");

serve({
  port: config.port,
  routes: {
    // Health check — used by smoke test, load balancers, and the docker-compose healthcheck
    "/api/health": () => new Response("ok"),

    // API routes
    "/api/items": () => listItems(),
    "/api/items/:id": (req) => getItem(req.params.id),
    // ... more routes
  },

  async fetch(req) {
    // Production: serve static files for non-API routes
    if (config.isProd) {
      const url = new URL(req.url);
      let pathname = url.pathname;

      // SPA: serve index.html for routes without extension
      if (pathname === "/" || !pathname.includes(".")) {
        pathname = "/index.html";
      }

      const f = file(join(STATIC_DIR, pathname));
      if (await f.exists()) return new Response(f);

      // Fallback to index.html for SPA routing
      return new Response(file(join(STATIC_DIR, "index.html")));
    }

    return new Response("Not found", { status: 404 });
  },
});

console.log(`🚀 Server running at http://localhost:${config.port}`);
if (config.isProd) console.log(`📦 Serving static files from ${STATIC_DIR}`);
```

## 5. Vite Proxy (Development)

```typescript
// pkgs/webapp/vite.config.ts
import { defineConfig } from "vite";

export default defineConfig({
  server: {
    port: 3000,
    proxy: {
      "/api": "http://localhost:3001",
    },
  },
});
```

## 6. PM2 Config (Development)

```javascript
// ecosystem.config.cjs
const { join } = require("path");

module.exports = {
  apps: [
    {
      name: "webapp",
      cwd: "./pkgs/webapp",
      script: "bunx",
      args: "vite",
    },
    {
      name: "server",
      cwd: "./pkgs/server",
      script: "bun",
      args: "--watch index.ts",
      env: {
        NODE_ENV: "development",
        PORT: "3001",
        DATA_DIR: join(__dirname, "data"),
      },
    },
  ],
};
```

## 7. Docker Setup

**Dockerfile** (multi-stage build):

```dockerfile
# Stage 1: Build frontend
FROM oven/bun:1 AS frontend-builder
WORKDIR /app
COPY package.json bun.lock* ./
COPY pkgs/webapp/package.json ./pkgs/webapp/
COPY pkgs/shared/package.json ./pkgs/shared/
RUN bun install
COPY pkgs/shared ./pkgs/shared
COPY pkgs/webapp ./pkgs/webapp
WORKDIR /app/pkgs/webapp
RUN bun run build

# Stage 2: Production
FROM oven/bun:1
WORKDIR /app
COPY package.json bun.lock* ./
COPY pkgs/server/package.json ./pkgs/server/
COPY pkgs/shared/package.json ./pkgs/shared/
RUN bun install --production
COPY pkgs/shared ./pkgs/shared
COPY pkgs/server ./pkgs/server
COPY --from=frontend-builder /app/pkgs/webapp/dist ./pkgs/webapp/dist
COPY docker-entrypoint.sh ./
RUN chmod +x docker-entrypoint.sh

EXPOSE 3000
ENV NODE_ENV=production
ENV PORT=3000

CMD ["./docker-entrypoint.sh"]
```

**docker-entrypoint.sh** (simple, single server):

```bash
#!/bin/bash
set -e
cd /app/pkgs/server
exec bun run index.ts
```

**docker-compose.yml**:

```yaml
services:
  app:
    build: .
    ports:
      - "3000:3000"
    volumes:
      - ./data:/app/data
    environment:
      - NODE_ENV=production
      - PORT=3000
      - DATA_DIR=/app/data
    healthcheck:
      test: ["CMD", "bun", "-e", "fetch('http://localhost:3000/api/health').then(r => process.exit(r.ok ? 0 : 1)).catch(() => process.exit(1))"]
      interval: 30s
      timeout: 5s
      retries: 3
```

## 8. .env.example

```bash
# Required
DATA_DIR=/path/to/data

# Optional
PORT=3000
NODE_ENV=development
```

## Project Structure

```
project/
├── pkgs/
│   ├── webapp/          # Frontend (Vite; vanilla, Vue or React)
│   │   ├── package.json
│   │   ├── index.html
│   │   ├── src/main.ts
│   │   ├── dist/        # Built static files
│   │   └── vite.config.ts
│   ├── server/          # Backend (Bun)
│   │   ├── package.json
│   │   ├── config.ts    # Env validation
│   │   ├── index.ts     # Server entry
│   │   └── api.ts       # API handlers
│   └── shared/          # Shared types (package.json, index.ts)
├── data/                # Persistent data
├── package.json         # Workspace root
├── ecosystem.config.cjs # PM2 config
├── docker-compose.yml
├── Dockerfile
├── docker-entrypoint.sh
└── .env.example
```

## Key Principles

1. **Fail fast**: Validate env vars at startup, exit if missing
2. **Single port in prod**: Less complexity, easier deployment
3. **Vite proxy in dev**: Hot reload works, API calls proxied
4. **Config as code**: All paths come from env, not hardcoded
5. **Simple Docker**: One entrypoint, one process

---
name: aio-grafana-diagram
description: |
  Build a Grafana diagram panel (jdbranham-diagram-panel) for live system visualization — scans a codebase, generates a Mermaid topology, and binds each node to a Prometheus/SQL metric so the node is colored by health thresholds. Use when the user wants a grafana diagram, a diagram panel, metric binding on diagram nodes, or a live system diagram. For a standalone shareable diagram (flowchart, sequence, ER, state, etc.) use aio-mermaid. For Grafana dashboards, alerts and observability in general use aio-monitoring-observability.
when_to_use: grafana diagram, grafana diagram panel, jdbranham diagram, jdbranham-diagram-panel, diagram panel, mermaid in grafana, metric binding, bind metrics to diagram nodes, color nodes by metric, live system diagram, live architecture health, service health diagram
argument-hint: "Codebase path or diagram intent"
effort: high
---

# Grafana Dashboard Diagram Generator

## Environment
- grafana-cli: !`which grafana-cli 2>/dev/null || echo "NOT INSTALLED"`

## Objective Workflow

### Phase 1: DISCOVER — Analyze Codebase Architecture

Scan the project to identify system components:

1. **Services**: Find service entry points, main files, Dockerfiles, docker-compose services
2. **APIs**: Identify HTTP routes, gRPC definitions, GraphQL schemas
3. **Data flows**: Trace database connections, message queues, cache layers, external API calls
4. **Infrastructure**: Load balancers, CDNs, monitoring endpoints from config/infra files

```bash
# Example discovery commands
ls docker-compose*.yml Dockerfile* k8s/ infra/ 2>/dev/null
# Look for service definitions, route handlers, DB connection strings
```

Output a component inventory: `[service_name, type, connections[], metrics_available[]]`

### Phase 2: GENERATE — Create Mermaid Diagram Code

Based on discovered components, generate Mermaid syntax:

1. Choose diagram type: `graph LR` (service flow), `graph TB` (layered arch), `sequenceDiagram` (request flow). The plugin bundles **mermaid 10.8.0**, so use `graph`/`flowchart` with classic node shapes (`[ ]`, `( )`, `[( )]`, `{ }`); do NOT use the v11 `@{ shape: ... }` syntax that aio-mermaid recommends — it will not parse here.
2. Create nodes with meaningful IDs matching metric naming conventions (underscores, no special chars)
3. Use subgraphs to group related services (Frontend, Backend, Data, Infrastructure)
4. Add edge labels for protocol/relationship types (HTTP, gRPC, TCP, pub/sub)
5. Keep to 10-15 nodes max for readability

### Phase 3: BIND — Map Metrics to Diagram Nodes

For each node, identify and bind a relevant metric:

1. Match node IDs to available Prometheus/datasource metric aliases (series display name, after the character replacement in "Character Replacement" below)
2. Generate query targets with `format: "time_series"` (required for diagram binding)
3. Ensure every query includes a `time` field — nodes without time series will not update
4. Set thresholds: Green (healthy), Yellow (degraded), Red (critical)
5. Use metric composites when a node health depends on multiple signals (`options.composites`)

### Phase 4: OUTPUT — Generate Importable Grafana Panel JSON

Produce a complete panel JSON block ready to paste into a Grafana dashboard:

```json
{
  "type": "jdbranham-diagram-panel",
  "title": "<generated title>",
  "gridPos": { "h": 8, "w": 12, "x": 0, "y": 0 },
  "targets": [ /* generated queries */ ],
  "options": {
    "mode": "content",
    "content": "<generated mermaid>",
    "useBackground": true,
    "composites": [],
    "metricCharacterReplacements": [],
    "style": ""
  },
  "fieldConfig": {
    "defaults": {
      "custom": { "valueName": "last" },
      "thresholds": { /* generated thresholds */ }
    },
    "overrides": []
  }
}
```

Option keys (from the plugin's `src/module.ts` / `src/config/types.ts`):
- `options.content` — the Mermaid definition (`options.mode` = `"content"`; `"url"` loads it from `options.contentUrl` instead). Any other key is ignored and the panel shows its default `A-series --> B-series` diagram.
- `options.useBackground` — `true` fills the node shape with the threshold color; `false` (default) colors only the indicator text.
- `options.composites` — `[{ "name": "xyz", "members": ["A-series", "B-series"], "valueName": "last", "showLowestValue": false }]`.
- `options.metricCharacterReplacements` — `[{ "replacementPattern": "/-/g", "replaceWithText": "_" }]` (a pattern starting with `/` is treated as a regex).
- `options.style` — custom CSS injected after the plugin's styles.
- `fieldConfig.defaults.custom.valueName` — reducer per series: `last`, `mean`, `min`, `max`, `sum`. It is a field option, not a panel option.

Also output the raw Mermaid code separately so the user can preview at [mermaid.live](https://mermaid.live).

---

## Reference Material

### Installation

The **grafana-diagram** plugin (marketplace: `jdbranham-diagram-panel`) enables dynamic, data-driven diagrams in Grafana using Mermaid.js syntax.

```bash
grafana-cli plugins install jdbranham-diagram-panel
# Restart Grafana after installation
```

### Using in JSON Dashboard

**Panel type ID:** `jdbranham-diagram-panel`

```json
{
  "type": "jdbranham-diagram-panel",
  "title": "Service Health Diagram",
  "gridPos": { "h": 8, "w": 12, "x": 0, "y": 0 },
  "targets": [
    {
      "datasource": "Prometheus",
      "refId": "A",
      "expr": "up{job=\"api\"}",
      "legendFormat": "{{job}}",
      "format": "time_series"
    }
  ],
  "options": {
    "mode": "content",
    "content": "graph LR\n    api --> db\n    api --> cache",
    "useBackground": true
  },
  "fieldConfig": {
    "defaults": { "custom": { "valueName": "last" } },
    "overrides": []
  }
}
```

### Adding Diagram Panel via UI

1. Open dashboard > Click **Add panel** (+ button)
2. Search for `diagram`, select **Diagram** (by jdbranham)

### Quick Start

### Basic Mermaid Diagram

```
graph LR
    A --> B
    B --> C
    C --> A
```

### Named Nodes with Icons

```
graph LR
    LB[Load Balancer] --> web1
    web1 --> app1(fa:fa-check App1)
    web1 --> app2(fa:fa-ban App2)
    app1 --> DB[(Database)]
```

**Icon prefix**: `fa:fa-{icon-name}` (Font Awesome 5)

## Data Binding - The Core Feature

### How It Works

1. Define nodes with IDs in Mermaid syntax
2. Query returns metric series with aliases matching those IDs
3. Plugin matches series alias to node ID and applies color based on value/thresholds

### Character Replacement

The plugin always replaces these characters in series names with `_` (`getDiagramSeriesModel.tsx`: `/"|,|;|=|:|{|}|\//g`):
```
" , ; = : { } /
```

Example: `http{code="500"}` becomes `http_code__500__`.

Any other character (hyphen `-`, dot `.`, space) is kept as-is. To bind a series named `metric-name` to node `metric_name`, add an entry under **Advanced > Metric Character Replacements** (`options.metricCharacterReplacements`, e.g. pattern `/-/g` → `_`), or rename the series with `legendFormat`/alias.

### Example: Binding Metrics to Nodes

**Mermaid Definition:**
```
graph LR
    api --> auth
    api --> db
    auth --> user_db
```

**Query aliases should be:** `api`, `auth`, `db`, `user_db`

**Or use explicit names:**
```
graph LR
    api_gateway[API Gateway] --> auth_service[Auth Service]
```

Query aliases: `api_gateway`, `auth_service`

### Critical: Time Field Required for Mermaid Binding

`jdbranham-diagram-panel` only binds/updates nodes for series that include a **time field**.
If your query returns only a single table value (no time column), stat cards may show data but Mermaid nodes will not update.

This comes from plugin behavior in `getDiagramSeriesModel` (`getTimeField(...)` is required; series without time are skipped).

Use:
- `format: "time_series"`
- `time` column in milliseconds
- metric alias matching your Mermaid node ID/text

MySQL example (working):

```sql
SELECT
  FLOOR(UNIX_TIMESTAMP(Timestamp) / 60) * 60 * 1000 as time,
  COALESCE(
    ROUND(
      SUM(CASE WHEN StatusCode = 'Error' THEN 1 ELSE 0 END) * 100.0 / NULLIF(COUNT(*), 0),
      2
    ),
    0
  ) as lambda_metric
FROM otel.otel_traces
WHERE $__timeFilter(Timestamp)
  AND ServiceName LIKE 'orderfns%'
GROUP BY time
ORDER BY time
```

### Text/Value Rendering Behavior

- `{{value}}` inside Mermaid labels is **not** a guaranteed templating mechanism.
- Plugin appends metric value to a matched node when binding succeeds.
- For reliable matching, use a dedicated metric node with alias text in quotes, e.g.:

```mermaid
graph LR
  lambda --> metric_box["lambda_metric"]
```

- Keep labels with special characters quoted, e.g. `node["Error Rate (%)"]`, to avoid Mermaid parse errors.
- Avoid keeping empty/placeholder targets (e.g. `refId` with no SQL); keep one clean target per metric to reduce ambiguity.

## Thresholds and Colors

### Setting Thresholds

In panel editor > Field options > Standard options > Thresholds:

```
Green: 0-50
Yellow: 50-80
Red: 80-100
```

### Indicator Mode

Panel option **Use shape background for metric indicator** (`options.useBackground`):
- `false` (default): colors the node text based on threshold
- `true`: fills the node shape with threshold color

## Metric Composites

Combine multiple metrics for a single node. The member with the **highest** value wins (or the lowest when **Show lowest value** / `showLowestValue` is on), so set thresholds so that higher = worse, or flip `showLowestValue`.

**Composite Definition in Panel Editor (Composites category):**
```
Name: xyz
Members: A-series, B-series
```

**Diagram uses composite name:**
```
graph LR
    xyz[Combined Status]
```

If `A-series` = 10 (green) and `B-series` = 90 (red), `xyz` shows 90 (red).

## Value Mapping

Convert numeric values to text:

| Value | Text |
|-------|------|
| 0     | OK   |
| 1     | WARN |
| 2     | CRIT |

Display: Node shows "OK" (green), "WARN" (yellow), "CRIT" (red)

## Using Grafana Variables

Variables in diagram are auto-replaced:

```
graph LR
    $server --> $database
    $database --> $cache
```

## Advanced Features

### Theme Colors

Panel editor categories **Style Common: Dark/Light** and **Style FlowChart: Dark/Light** set Mermaid theme variables (font family, shape background, line, text, border colors) separately for Grafana dark and light themes (`options.mermaidThemeVariablesDark` / `options.mermaidThemeVariablesLight`).

### Custom CSS

Panel editor > Advanced > **Custom CSS** (`options.style`), applied after other styles:

```css
.node rect {
  stroke-width: 3px;
}
.edgePath .path {
  stroke-width: 3px;
}
```

### Field Overrides

Per-series configuration:
- Different thresholds per metric
- Custom decimal precision
- Different reducer per series (`custom.valueName`: last/mean/min/max/sum)
- Custom units

### Link Metrics

Link text to metric value in double quotes:

```
graph LR
    A["metric_A"] --> B["metric_B"]
```

## Best Practices

1. **Keep diagrams simple** - Complex diagrams are hard to read
2. **Use meaningful node IDs** - Match your metric naming convention
3. **Limit nodes** - 10-15 nodes max for clarity
4. **Color consistently** - Use same thresholds across all nodes
5. **Test with data** - Verify metric aliases match node IDs exactly
6. **Use subgraphs** - Group related components
7. **Label edges clearly** - Show relationship types

### Subgraph Example

```
graph TB
    subgraph Frontend
        FE1[Web App]
        FE2[Mobile App]
    end
    subgraph Backend
        API[API Gateway]
        SVC[Service]
    end
    FE1 --> API
    FE2 --> API
    API --> SVC
```

## Common Patterns

### Service Health Monitor

```
graph LR
    LB[Load Balancer]
    LB --> S1[Server 1]
    LB --> S2[Server 2]
    LB --> S3[Server 3]
    S1 --> DB[(Database)]
    S2 --> DB
    S3 --> DB
```

Query: Ping/HTTP status for each server and DB.

### Pipeline Status

```
graph LR
    GIT[Git] --> CI[CI/CD]
    CI --> STAGE[Staging]
    STAGE --> PROD[Production]
    PROD --> MONITOR[Monitoring]
```

Query: Build/deploy status metrics.

### Infrastructure Overview

```
graph TB
    subgraph "Data Center A"
        LB1[LB]
        APP1[App Cluster]
    end
    subgraph "Data Center B"
        LB2[LB]
        APP2[App Cluster]
    end
    LB1 --> DB[(Primary DB)]
    LB2 --> DB
    DB --> REPL[(Replica DB)]
```

## Troubleshooting

### Nodes not colored?
- Check metric aliases exactly match node IDs (after character replacement)
- Verify query returns data
- Check thresholds are configured
- Ensure time range has data
- Ensure query has a `time` field and panel target uses `format: "time_series"` (required for diagram binding)

### Diagram not rendering?
- Validate Mermaid syntax at [mermaid.live](https://mermaid.live)
- Check browser console for errors
- Try simpler diagram first
- Quote labels containing `%`, parentheses, or punctuation (example: `node["Error Rate (%)"]`)

### Wrong colors showing?
- Verify threshold values
- Check aggregation method (last/max/min)
- Ensure numeric data types

### Stat shows data but Mermaid node is empty?
- Stat panel can render table-only single values; diagram panel cannot bind those without time series.
- Convert diagram query to time series (`time` + metric alias).
- Confirm alias equals node ID/text after replacement rules.

## Resources

- **Plugin**: https://grafana.com/plugins/jdbranham-diagram-panel
- **Mermaid Docs**: https://mermaid.js.org/intro/
- **Mermaid Live Editor**: https://mermaid.live
- **Icons**: https://fontawesome.com/icons (Font Awesome 5)

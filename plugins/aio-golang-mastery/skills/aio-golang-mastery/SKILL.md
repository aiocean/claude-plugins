---
name: aio-golang-mastery
description: |
  Write, review, and lint Go code. Lint mode runs go build, go vet, golangci-lint, govulncheck, nilaway, deadcode, and race detection (race detector), then applies idiomatic fixes. Reference mode covers concurrency, error handling, generics, testing, gRPC, and production hardening. Use when asked to lint golang, run a go lint pipeline, review go code quality, do go static analysis, write idiomatic go, or apply go best practices.
when_to_use: go code, golang, lint go, review go, go best practices, go concurrency, goroutines, go channels, go error handling, go gRPC, go race condition, go generics, idiomatic go, go testing, govulncheck, nilaway, deadcode, golangci-lint, go lint pipeline, go code quality, go static analysis, go review, lint golang, race detector, golangci, idiomatic golang
argument-hint: "[lint | review | reference] [optional path]"
effort: medium
---

# Go Mastery

## Environment
- go: !`go version 2>/dev/null || echo "NOT INSTALLED"`
- golangci-lint: !`golangci-lint version --short 2>/dev/null || echo "NOT INSTALLED"`
- govulncheck: !`which govulncheck 2>/dev/null || echo "NOT INSTALLED"`
- nilaway: !`which nilaway 2>/dev/null || echo "NOT INSTALLED"`
- deadcode: !`which deadcode 2>/dev/null || echo "NOT INSTALLED"`

## Lint Mode (when user has Go code to review)

Use this mode to systematically lint and fix a Go codebase using the full tooling chain.

Arguments: `lint` (default) runs Steps 1–4. `review` runs Steps 1–2 only and reports findings without editing code. `reference` skips to Reference Mode. A path argument (e.g. `./internal/auth/...`) replaces `./...` in every command below.

### Step 1: RUN
Execute the 7-step tooling chain in order from the module root. Capture all output:
```bash
go build ./...                                # 1. Compilation errors
go vet ./...                                  # 2. Suspicious constructs
golangci-lint run ./...                       # 3. Style, bugs, performance, security
govulncheck ./...                             # 4. Known CVEs in deps and stdlib
nilaway -include-pkgs="$(go list -m)" ./...   # 5. Nil derefs, first-party code only
deadcode -test ./...                          # 6. Unreachable functions (main packages only)
go test -race -count=1 ./...                  # 7. Data races
```
- Skip any tool the Environment block shows as NOT INSTALLED and note it in the report.
- deadcode starts from `main` packages only: on a library module (no `package main`) it fails with `deadcode: no main packages`. Skip it there and note that in the report. `-test` counts calls from tests so test-only helpers are not reported.

### Step 2: ANALYZE
Parse all tool output and group findings:

| Severity | Source | Examples |
|----------|--------|----------|
| **Critical** | govulncheck, race detection | Known CVEs, data races |
| **High** | go vet, nilaway | Nil derefs, printf mismatches, suspicious constructs |
| **Medium** | golangci-lint | Style violations, inefficient code, unchecked errors |
| **Low** | deadcode | Unreachable functions — candidates only; check for exported API used by other modules and `//go:linkname` targets before removing |

### Step 3: FIX
For each finding, apply the idiomatic Go fix using the reference patterns below. Prioritize critical and high severity first. Common fix mappings:
- Unchecked error -> add explicit `if err != nil` handling
- Nil deref -> add nil guard or restructure control flow
- Race condition -> add mutex, use atomic, or redesign with channels
- Dead code -> after the checks in the severity table, remove or gate behind build tag
- CVE in a dependency -> `go get <module>@<Fixed in version>` then `go mod tidy` (no `-u`, which also upgrades unrelated transitive deps)
- CVE in the stdlib (`Found in: net/url@go1.x.y`) -> raise the toolchain to the fixed patch release: `go get toolchain@<Fixed in version>` (e.g. `go get toolchain@go1.25.6`; or `go get toolchain@patch` for the latest patch), then rebuild

### Step 4: VERIFY
Re-run the full tooling chain to confirm all fixes. Repeat Step 3 for any remaining findings.

---

## Reference Mode (patterns and knowledge)

Production-grade Go patterns from Google, Uber, and the Go team, for currently supported Go releases. Version-gated features are marked inline (e.g. Go 1.23+).

## Quick Decision Table

| Need | Solution | Reference |
|------|----------|-----------|
| Error handling rules | Return errors, wrap with %w, handle once | [Error Handling](references/error-handling.md) |
| Concurrency patterns | Worker pool, fan-out/fan-in, pipeline, errgroup | [Concurrency](references/concurrency.md) |
| Interface design | Small interfaces, accept interfaces return structs, DI | [Interfaces](references/interfaces.md) |
| Generics | Type constraints, generic data structures, Result[T] | [Generics](references/generics.md) |
| Testing | TDD, table-driven, benchmarks, fuzzing, mocking | [Testing](references/testing.md) |
| Project layout | cmd/, internal/, pkg/, Dockerfile, Makefile | [Project Structure](references/project-structure.md) |
| Production hardening | Graceful shutdown, rate limiting, health checks, slog | [Production](references/production.md) |
| gRPC services | Protobuf, interceptors, streaming, bufconn testing | [gRPC](references/grpc.md) |
| Static analysis | govulncheck, nilaway, deadcode, golangci-lint, revive | [Static Analysis](references/static-analysis.md) |
| Naming, style & linter enforcement | Naming decision table, linter tiers (MUST/SHOULD/AVOID), production `.golangci.yml` v2, grep-based review | [Naming & Style](references/naming-and-style.md) |

## Core Principles (in order)

1. **Clarity** - purpose and rationale are obvious to the reader
2. **Simplicity** - accomplishes the goal in the simplest way
3. **Concision** - high signal to noise ratio
4. **Maintainability** - easy to modify correctly
5. **Consistency** - matches surrounding codebase

## Naming Conventions

```go
// MixedCaps for exported, mixedCaps for unexported
type HTTPClient struct{}  // Initialisms: all caps (HTTP, URL, ID, API, JSON)
func ServeHTTP()          // Not ServeHttp

// Short variable names for short scopes
for i, v := range items { ... }
func (s *Server) Handle() // Receiver: 1-2 letter abbreviation

// Package names: short, lowercase, no underscores, no plurals
package http    // Good
package utils   // Bad: meaningless name
package models  // Bad: plural

// Don't repeat package name in exported names
package user
func New() *User       // Good: user.New()
func NewUser() *User   // Bad: user.NewUser()
```

## Import Organization

```go
import (
    // Standard library
    "context"
    "fmt"
    "net/http"

    // External packages
    "github.com/gin-gonic/gin"
    "go.uber.org/zap"

    // Internal packages
    "github.com/myorg/myapp/internal/config"
)
```

Rules: three groups separated by blank lines. Never rename imports unless conflict. Never dot imports. Blank imports (`_ "pkg"`) only in main or test files.

## Pointer vs Value Receivers

| Use pointer receiver (`*T`) | Use value receiver (`T`) |
|----------------------------|------------------------|
| Method mutates the receiver | Method does not mutate |
| Struct is large | Struct is small (few fields, no pointers) |
| Consistency: other methods use pointer | Type is a map, func, or chan |
| Must satisfy interface with pointer methods | Basic types (int, string) |

**Rule: don't mix.** Pick one style per type.

## Slices and Maps

```go
// Prefer nil slice (behaves like empty for most ops)
var s []string           // Good: nil, len=0, JSON marshals to null
s := []string{}          // Only when you need JSON [] instead of null

// Preallocate when size is known
results := make([]Result, 0, len(items))

// Copy at API boundaries to prevent mutation
func (s *Store) GetIDs() []string {
    return slices.Clone(s.ids)
}

// Use standard library
slices.Sort(items)                    // Go 1.21+
slices.Contains(items, target)        // Go 1.21+
maps.Clone(m)                         // Go 1.21+
keys := slices.Collect(maps.Keys(m))  // Go 1.23+: maps.Keys returns iter.Seq[K], not a slice
```

## Modern Go Features

```go
// Range-over-func iterators (Go 1.23+)
func All[K, V any](m map[K]V) iter.Seq2[K, V] {
    return func(yield func(K, V) bool) {
        for k, v := range m {
            if !yield(k, v) { return }
        }
    }
}

// Tool directives in go.mod (Go 1.24+)
// tool (
//     golang.org/x/tools/cmd/stringer
//     go.uber.org/mock/mockgen
// )

// Typed atomics (Go 1.19+)
var count atomic.Int64
count.Add(1)

// errors.Join (Go 1.20+)
err := errors.Join(err1, err2, err3)

// slog structured logging (Go 1.21+)
slog.Info("request", "method", r.Method, "path", r.URL.Path, "status", status)
```

## Go Idioms (Quick Reference)

| Idiom | Description |
|-------|-------------|
| Accept interfaces, return structs | Functions take interface params, return concrete types |
| Errors are values | Treat errors as data, not exceptions |
| Make the zero value useful | Types work without explicit init |
| A little copying > a little dependency | Avoid unnecessary deps |
| Return early | Handle errors first, keep happy path unindented |
| Don't communicate by sharing memory | Use channels for goroutine coordination |
| Prefer synchronous functions | Let callers add concurrency |
| Channel buffer: 0 or 1 | Justify anything larger |
| Handle errors once | Don't log AND return an error |

## Anti-Patterns

```go
// Bad: naked returns in long functions
func process() (result int, err error) {
    // ... 50 lines ...
    return  // What is being returned?
}

// Bad: panic for control flow (use only for truly unrecoverable states)
func GetUser(id string) *User {
    user, err := db.Find(id)
    if err != nil { panic(err) }
    return user
}

// Bad: context in struct field
type Request struct {
    ctx context.Context  // Context should be first param
    ID  string
}

// Bad: ignoring errors silently
result, _ := doSomething()

// Bad: error strings with capital or punctuation
fmt.Errorf("Failed to connect.")  // Wrong
fmt.Errorf("connect to db: %w", err)  // Correct
```

## Tooling and golangci-lint config

- Install, flags, output reading and suppression for each lint-chain tool: [Static Analysis](references/static-analysis.md).
- Linter tiers (MUST / SHOULD / AVOID), the 21-rule `revive` set, a copy-pasteable production `.golangci.yml` (v2 syntax) and v1 migration: [Naming & Style §2–§3](references/naming-and-style.md#3-production-grade-golangciyml-v2-syntax). Validate any config with `golangci-lint config verify`.

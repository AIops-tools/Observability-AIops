# Changelog

## v0.13.6 — 2026-12-31

- Explain how to inject the master password at launch and protect process environments, legacy files and backups. Use verified TLS for remote Prometheus, Alertmanager, Grafana and Loki examples.
- Documentation and release metadata only. Runtime behavior and governance are unchanged.

## v0.13.5 — 2026-12-29

- Reject empty, null or undecodable JSON reads with an explicit API error. Keep legitimate empty write acknowledgements.
- Route malformed nonempty write responses through the existing uncertain-outcome path.
- Keep the Loki readiness probe separate from JSON queries and preserve empty reload acknowledgements.

## v0.13.4 — 2026-12-29

- Declare sensitive configuration/query bodies and values at the MCP and applicable direct CLI audit call sites; new audit parameters use the existing redactor. Raw input still reaches the operation unchanged.
- Add 27 privacy regressions covering 9 MCP field cases and 4 direct CLI cases, including pending write intents and completion outcomes where applicable.
- Preserve authorization, risk levels, budgets, operation results, undo behavior and historical audit/undo data.

## v0.13.3 — 2026-12-29

- Add bounded `secret set --stdin` input, retain hidden prompts and legacy `--value` compatibility, and warn about command-line exposure on stderr. Reject invalid or conflicting stdin before unlocking the credential store.
- Default current setup examples to TLS certificate verification and clarify encrypted-store scope and legacy plaintext cleanup.
- Clarify current audit persistence boundaries and retain historical verification evidence.

- Add layered PR/push CI, weekly full/compatibility runs, and full release checks with verified wheel artifacts.

## v0.13.2 — 2026-12-27

- Fixed execution failures and unknown outcomes being returned with a successful MCP envelope. Governance completes on the original result before one SDK conversion; the operation executes once.
- Explicit legacy list/text failure carriers preserve JSON shapes while recording truthful error/unknown audit summaries and avoiding false undo records. Ordinary business lists, nested item errors and literal text remain successful.
- Added direct and actual stdio regressions for outcome flags, audit results, a single durable intent, one execution, success boundaries and raw value compatibility. Authorization, durable-intent enforcement, budgets and undo policy are unchanged.

## v0.13.1 — 2026-11-06

- Clarified the searchable display name to identify the supported products. Install IDs and API behavior are unchanged.

## v0.13.0 — 2026-10-30

### Security and observability (BREAKING)
- **BREAKING:** Writes now require a durable audit intent before contacting the upstream platform. If the audit database cannot accept the intent, the write fails closed; a failed final audit update leaves an unresolved `pending` intent.
- Real writes now commit a durable `pending` audit intent before the upstream call. If audit storage is unavailable, the write does not start; a failed final update leaves a visible pending intent and blocks further writes in that process.
- Audit rows retain outcome metadata instead of full business responses. `AIOPS_WORKFLOW_ID` links calls across a workflow; optional `AIOPS_TELEMETRY=1` emits metadata-only JSON events and `AuditEngine.health()` reports audit failures and pending intents.


## v0.12.0 — 2026-10-15

### Fixed
- The MCP server moved from a top-level `mcp_server` package to
  `observability_aiops.mcp_server`. Every AIops tool used to ship its own top-level
  `mcp_server`, so installing two of them into one environment merged the two
  into one package: `observability-aiops-mcp` could start another tool's server, and
  `observability-aiops undo` wrote audit and undo rows into the other tool's home
  directory. Installs through `uvx`, the Claude Code plugin or the OpenClaw
  bundle were isolated and unaffected. The `observability-aiops-mcp` command is
  unchanged; only code that imported `mcp_server` directly must now import
  `observability_aiops.mcp_server`.

## v0.11.0 — 2026-10-15

### Added
- MCP tool annotations derived from each tool's governance `risk_level`, so
  clients can gate approval from `tools/list` alone. `low` tools advertise
  `readOnlyHint: true`; every other tool advertises `readOnlyHint: false` and
  `destructiveHint: true`. The `medium` tier includes deletes and hard
  power-offs, so a tool is never advertised as non-destructive on the strength
  of its tier. `idempotentHint` only repeats an explicit declaration. The exact
  level is published in `_meta` under `io.github.AIops-tools/riskLevel`. These
  are hints for the client; audit and undo are unchanged.

### Fixed
- `log_error_burst_rca`: an empty baseline window was read as "no errors", so a
  retention or ingestion gap (or a Loki deployed after the window) turned every
  stream into a **new error signature** with a roll-back recommendation. When
  the error baseline is empty, the tool now counts total log lines in that
  window; with no evidence that logs existed, streams are classified
  `no_baseline` instead. The payload adds `baselineReadable`,
  `baselineLogLines` and, if the probe fails, `baselineProbeError`.

## v0.10.4 — 2026-09-17

### Fixed
- The "confirm before anything destructive" row said the CLI adds a double confirmation to
  the write tools. Apart from `undo apply` none of them has a CLI command, `delete_dashboard`
  included, so they are reachable only over MCP where there is no confirmation step — and
  the row sat in the table headed "do not waste prompt budget on these". Corrected, and the
  copyable system prompt now asks the model to confirm them itself.

## v0.10.3 — 2026-09-15

### Fixed
- CLI commands that read the engine without calling an MCP tool now write an
  audit row, as every MCP call does: they run through the same `@governed_tool`
  harness, budget and runaway guard included. Before, an operator's CLI reads
  left no trace in `audit.db`, contrary to the documented guarantee that MCP
  and CLI are audited alike. A test fails if any engine command escapes it.

## v0.10.2 — 2026-09-12

### Changed
- **The ClawHub bundle plugin moved from `@aiops-tools/observability-aiops` to
  `@zw008/observability-aiops`**, matching the publisher the skill has always been under.
  ClawHub cannot move a package between scopes — the scope is the publisher
  identity — so this is a republish under the new name; the old name is
  withdrawn. Install with:
  `openclaw plugins install clawhub:@zw008/observability-aiops`. Nothing about the Python
  package, the CLI, the MCP server or the Claude Code plugin changes.

## v0.10.1 — 2026-09-12

### Added
- **The OpenClaw install path is documented.** The ClawHub bundle channel went
  live but neither the README nor this skill said how to install from it:
  `openclaw plugins install clawhub:@aiops-tools/observability-aiops`. States the `uvx`
  prerequisite (without it the skill installs but reports `Visible to model:
  no`) and that the MCP server is pinned to this exact release.
- **Where an exported master password lives** is now stated next to the
  instruction to export it: readable by every process the shell starts, and
  kept in shell history.

## v0.10.0 — 2026-09-12

### Added
- **Installable as a Claude Code plugin.** `.claude-plugin/plugin.json` plus a
  root `.mcp.json` make this repo a plugin, so `/plugin install observability-aiops@aiops-tools`
  delivers the skill and registers the MCP server in one step. The server is
  pinned to the exact package version the manifest declares, so an audit row
  stays traceable to the code that produced it. Nothing about the tool itself
  changed — the CLI and the standalone MCP server work exactly as before.
- **Installable from ClawHub as an OpenClaw bundle plugin** (`@aiops-tools/observability-aiops`): one install delivers the skill *and* its MCP
  server, pinned to this exact release. `clawhub.ai/plugins`.

### Fixed
- **The skill was invisible to the model in OpenClaw.** Its metadata
  declared `requires.config` (OpenClaw reads that as config *keys*, not file
  paths, so it can never be satisfied), `requires.env` and `requires.bins`
  naming our own CLI — which a plugin user never has on PATH — plus a
  `primaryEnv` that turned a config path into an API-key prompt. Measured on
  OpenClaw 2026.6.35: `Visible to model: no`. It now requires
  `anyBins: [observability-aiops, uvx]` — either one suffices — with every variable kept
  in `optional.env` (still declared, no longer a load gate), which the same
  command reports as `Visible to model: yes`.
## v0.9.0 — 2026-08-10

### Fixed
- **An undetermined outcome no longer exits as a plain failure.** A write whose response was lost carries *both* `error` and `outcomeUnknown`, and the harness deliberately judges unknown first when writing the audit row — the change may have taken effect, so a blind retry could apply it twice. The CLI guard judged `error` first, so the audit said "may have taken effect" while the exit status told a script it had not happened. The two layers now agree (exit 2, not 1), and a test pins the ordering so it cannot silently flip back.
- **The CLI reported a refused or failed governed write as a success.** 1 write call site (`undo apply`) printed the governed twin's payload and exited **0** whatever it said — and `@tool_errors` flattens every refusal, guard rejection and upstream failure into `{"error": ...}` rather than raising, so nothing downstream of a `&&` chain or a CI step could tell a blocked write from a landed one. The dry-run path already exited non-zero, which made the asymmetry worse: the preview was stricter than the write it previews. Results now route through a `checked()` helper — exit 1 on an error payload, exit 2 on an undetermined outcome, unchanged on success. This defect class had been fixed repo-by-repo several times and kept coming back; an audit across the whole line found it live in **18 of the 24 tools at once (87 call sites)**, so each tool now carries an invariant test that fails if any future CLI command prints a governed result without checking it.

## v0.8.0 — 2026-08-03

### Fixed
- **The error-burst RCA could not see a large burst.** Per-stream error counts were the row count of a `query_range` bounded at 100 lines, so every busy stream reported exactly 100 and the current-vs-baseline comparison collapsed. A service going from 25 to 485 errors read as 100 → 100 — **no burst** — and so did a service that had been noisy all along, meaning the analysis failed precisely when the incident was big. Counts now come from Loki's own `count_over_time`, evaluated server-side and exact at any volume; the bounded line query is used only for sample lines, and a stream crowded out of it is still reported with its real count and no samples. Verified against a live Loki 3.0.0: the same seeded 19x spike scores `burstCount: 0` before the fix and `volume_spike` after.
- **`undo apply` replays against the target the original write ran on.** It dispatched the inverse against whatever target the *caller* named — in practice the config's first entry — while the write's own target sat unused in the undo record. On a multi-target config the inverse therefore ran against the wrong host; it only looks harmless because the resource usually is not there, but two hosts holding the same name and the inverse **succeeds on the wrong one, silently**. An explicitly named target still wins. Line-wide: all 24 copies had the identical defect. Caught live in container-host-aiops, where a stop recorded against a Podman target replayed against a Portainer one.

## v0.7.0 — 2026-08-02

### Changed (BREAKING)
- **Requires MCP SDK 2.0** (`mcp[cli]>=2.0,<3.0`). `mcp.server.fastmcp` no longer exists in 2.0; the server is now built with `MCPServer` and reports its package version in the stdio handshake.

### Fixed
- **`undo apply` works from the CLI.** Every write tool is imported lazily inside its own CLI command, so a CLI-driven undo ran in a process where the inverse tool was never registered and failed with "inverse tool is not registered" — for every write tool. Only the MCP entry point, which imports the whole server, worked. Found while live-verifying against a real cluster.
- **An undetermined outcome is audited `unknown`, not `ok`.** The harness only classified a result as undetermined when the payload *also* carried an `error` key, so a write that looked successful but had not been confirmed was recorded as a success.


## v0.6.0 — 2026-07-21

### Changed (BREAKING)
- **Removed the authorization layer** — read-only mode, the approver gate, and rules.yaml deny are gone. The skill no longer decides read vs write; that is the agent's judgement or the connecting account's permissions. `<PREFIX>_READ_ONLY` now has no effect (a startup warning is logged); `<PREFIX>_AUDIT_APPROVED_BY`/`_RATIONALE` are optional audit annotations.
- The retained guarantee is **unbypassable audit over MCP and CLI alike** — no unaudited entry point. Harness = audit + runaway safety guard + undo + sanitize; `risk_level` is a descriptive audit label, not a gate.

See RELEASE_NOTES.md for tool-specific changes.


## v0.5.0 — 2026-07-20

### Fixed
- Harness: a write whose response is lost is audited `status=unknown`, not `error` — it may have taken effect. Undo tokens gain `effectVerified` (undo.db migrated in place).
- Harness: a dry-run no longer records an undo token, and no longer requires a named approver. Guards now run on the preview path.
- Truncated strings end in an ellipsis instead of being cut silently; error messages are capped at 800 chars, not 300.

See RELEASE_NOTES.md for the full detail.

## v0.3.0 — 2026-07-17

### Added
- **New:** Grafana Loki log-stack support (queries + log-burst/volume RCA + alert-log context).
- **Undo executor**: `undo list` / `undo apply <id>` (CLI + MCP) — apply a recorded replayable inverse; the dispatched inverse is re-gated by its own risk tier; single-use, dry-run, double-confirm, both wrapper + inverse audited.

## v0.2.1 — 2026-07-16

### Fixed
- **`secrets.enc` now follows `OBSERVABILITY_AIOPS_HOME`** (secretstore hardcoded the real
  home directory; config/audit/undo already relocated — found in live verification).
- **Audit fidelity**: failures sanitized into `{"error": ...}` results by the MCP error
  layer are now audited as `status=error` (they previously read as `ok`, hiding failed
  attempts from exception reports), and no undo is recorded for a call that failed.
- Undo replay fix: `update_dashboard` treats a 404 on the prior-fetch as create-mode, so `delete_dashboard`'s captured-model undo actually recreates the dashboard.

### Tests
- `doctor` and the `init` wizard are now fully covered (previously ~10–20%); plus a
  regression test for the sanitized-failure audit status.

## v0.2.0 — 2026-07-13

Security-hardening release from a line-wide code review.

### Changed (behavior)
- **Secure by default**: with no `rules.yaml`, high/critical operations now require a
  named approver (`OBSERVABILITY_AUDIT_APPROVED_BY`). A fresh install no longer allows
  destructive writes unattended; `init` seeds a starter `rules.yaml` you can edit,
  and an operator-authored rules file is honoured as-is.
- `__version__` is now single-sourced from package metadata (the previous release
  self-reported a stale version string).
- Sanitize docs no longer overstate scope: it strips control/format characters and
  truncates; semantic prompt-injection resistance must come from the consuming agent.

### Fixed
- Silence ids / dashboard UIDs / label paths are percent-encoded in REST URL paths (path-traversal hardening).

### Tests
- Governance persistence is now tested against REAL `audit.db`/`undo.db` files
  (write → audit row + inverse undo row with captured prior state).
- The CLI confirmed-write path (dry-run / double-confirm / governed execution) is
  covered end-to-end.
- `pytest-cov` added to the dev dependencies.

## v0.1.1

- Fix: `OBSERVABILITY_AIOPS_HOME` now also relocates `config.yaml` (was hardcoded to `~/.observability-aiops`).
- Fix: **CLI writes are now audited + undo-recorded** via the governance path — previously only the MCP tools recorded audit/undo; CLI `manage`/`remediate`/etc. writes now go through the same `@governed_tool` layer (they keep their dry-run + double-confirm). CLI write output is now the governed JSON result. No API/tool changes.


All notable changes to observability-aiops are documented here. This project adheres
to [Semantic Versioning](https://semver.org/).

## [0.1.0] — preview

Initial preview release: governed AI-ops for a **self-hosted observability
stack** — **Prometheus** (HTTP API + PromQL), **Alertmanager** (alerts +
silences), and **Grafana** (dashboards, datasources, folders) — with a bundled
governance harness. One config can span your whole stack.
**Mock-validated only — not yet verified against a live stack.**

### Added

- **30 MCP tools** (24 read, 6 write), every one wrapped with the bundled
  `@governed_tool` harness (audit, policy, token/runaway budget, undo,
  risk-tiers):
  - **Metrics (Prometheus, read)** — `instant_query`, `range_query`,
    `label_values`, `series_metadata`.
  - **Targets & status (read)** — `list_targets` (up/down filter),
    `target_scrape_health`, `dropped_targets`, `prometheus_config_status`,
    `prometheus_tsdb_status`.
  - **Rules (read)** — `list_rules` (recording + alerting), `rule_health`.
  - **Alerts (read)** — `firing_alerts`, `pending_alerts`, `alertmanager_alerts`,
    `list_silences`.
  - **Grafana (read)** — `list_dashboards`, `get_dashboard`, `list_datasources`,
    `datasource_health`, `list_folders`.
  - **Overview (read)** — `observability_overview` (platform-aware snapshot).
  - **Writes** — `create_silence` (med, time-boxed, undo→expire),
    `expire_silence` (med), `create_annotation` (low), `update_dashboard`
    (med, captures prior model, undo→restore), `delete_dashboard` (**high**,
    dry-run, captures prior model before delete, undo→recreate),
    `reload_prometheus_config` (med, records prior config hash).
- **Three flagship analyses** (read) — `firing_alert_rca` (join each firing alert
  to its rule expression → likely cause + action), `target_scrape_health_analysis`
  (rank down/erroring scrape targets and classify each `lastError`), and
  `alert_noise_and_flap_analysis` (frequently-repeated / duplicate alerts →
  dedup/rollup recommendation). Transparent heuristics that report their numbers.
- **Encrypted secret store** — Prometheus/Grafana bearer tokens stored encrypted
  in `~/.observability-aiops/secrets.enc` (Fernet + scrypt); never plaintext on
  disk. Legacy `OBSERVABILITY_<TARGET>_TOKEN` env var honoured as a fallback.
- **CLI** (`observability-aiops`) — `init` platform-picking wizard, `overview`,
  `query instant/range/labels`, `alert firing/silences/rca`, `secret`
  management, and a platform-aware `doctor` (Prometheus `/api/v1/status/buildinfo`,
  Grafana `/api/health`).

### Known limitations

- Preview / mock-only: the Prometheus and Grafana HTTP API responses are mocked
  and need live verification against a real stack. Both are free/open-source and
  trivial to run locally for a `doctor` check.
- Hosted/SaaS monitoring suites (Datadog, New Relic, enterprise NMS) are out of
  scope by design.

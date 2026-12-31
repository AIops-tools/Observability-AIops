# Live verification

## Deployment guidance — v0.13.6 (2026-12-31)

Explain how to inject the master password at launch and protect process environments, legacy files and backups. Use verified TLS for remote Prometheus, Alertmanager, Grafana and Loki examples.

Documentation review only. The examples describe deployment choices. They do not change defaults, enforce access controls or establish new live verification. Runtime and governance code are unchanged.

References include [OWASP Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html), [RFC 6750 §5.3](https://www.rfc-editor.org/rfc/rfc6750.html#section-5.3).

## Response integrity — v0.13.5 (2026-12-29)

Reject empty, null or undecodable JSON reads with an explicit API error. Keep legitimate empty write acknowledgements. Route malformed nonempty write responses through the existing uncertain-outcome path. Keep the Loki readiness probe separate from JSON queries and preserve empty reload acknowledgements.

Local regressions in `tests/test_response_integrity.py` exercise HTTPX response decoding with a mock transport. No new live deployment verification is claimed. These checks cover the tested paths and do not validate every upstream response schema.

References include [HTTP 204 semantics](https://www.rfc-editor.org/rfc/rfc9110.html#section-15.3.5), [JSON syntax](https://www.rfc-editor.org/rfc/rfc8259.html#section-2), [Loki readiness](https://grafana.com/docs/loki/latest/reference/loki-http-api/#readiness-endpoint). The decision to require data for a JSON read is a client contract.

## Audit input privacy — v0.13.4 (2026-12-29)

- Local regressions exercise 9 MCP sensitive-field cases and 4 direct CLI cases (27 tests). Fields: `logql, match, promql, query, selector, text`.
- The same tests fail against the previous released source in an isolated Git archive; the operation receives the original input and new audit parameter values are `***`. Pending intents and final outcomes are checked for applicable write paths. Synthetic operation probes isolate the existing audit integration; this is not a new live-platform verification.
- Only caller declarations and the CLI decorator factory changed. The vendored governance files are byte-for-byte unchanged. Existing authorization, risk, budget and undo semantics are retained.
- This change does not rewrite old audit rows, protect terminal/client transcripts or encrypt raw undo snapshots. Keep existing local file protections and retention procedures.

`observability-aiops` has been **exercised against a live stack** — Prometheus
**3.x**, **Alertmanager**, and **Grafana 13** — in addition to its mock test
suite. This document records exactly what that run covered, what it did **not**,
and the checklist any further live run should follow. It is deliberately
checklist-shaped so the result is reproducible and auditable — not a subjective
"seems fine".

**Scope of the claim**: the Prometheus, Alertmanager and Grafana surfaces (reads,
the three metric RCAs, the silence and dashboard governed writes, and undo
replay) were run against that stack and behaved as the mock suite predicts. The
**Grafana Loki** surface — bounded LogQL reads and the two log analyses — has
**not** been exercised live and is mock-only so far. **That gap was closed on
2026-08-03 — see the section below, which found a real bug.**

## 🔴 Loki, against a real Loki 3.0.0 (2026-08-03): the burst RCA was blind to big bursts

The log surface was the last mock-only part of this tool. Standing up a real
Loki and seeding it with a deliberate fault — one app whose errors jump far above
its own baseline — found that the flagship log analysis fails on exactly the
incidents it exists for.

Per-stream error counts were `len(values)` of a `query_range` **bounded at 100
lines**. Above that they saturate, so both windows of the current-vs-baseline
comparison report 100 and no burst is possible. Two seeded apps made it concrete:

| app | baseline | current | truth | reported before |
|---|---|---|---|---|
| `noisy` | 500 | 500 | not a burst | 100 → 100, not a burst ✓ (by luck) |
| `spiking` | 25 | 485 | **19x burst** | 100 → 100, **no burst** ✗ |

`burstCount: 0` on live data containing a 19x error spike. 100 error lines is a
threshold any service in trouble crosses in seconds, so the failure mode is
"works in the lab, silent during the outage".

Counts now come from Loki's own `count_over_time`, evaluated server-side and
exact at any volume; the bounded line query is kept only for the illustrative
`sampleLines`, and a stream crowded out of that budget is still reported with its
real count and an empty sample list rather than vanishing. Same data after the
fix: `spiking` → `volume_spike` (485 vs 25), `noisy` correctly not flagged.

Also checked and correct on real data: `logs labels`, `logs query`, the canned
`logs errors` tail (its truncation envelope self-reports `truncated: true` with a
human "showing 100 of more available" line), and `log_volume_analysis`'s
high-cardinality ranking against 25 seeded per-pod streams.

## What the mock suite already guarantees

- Every module imports; the CLI builds; every MCP tool carries the
  `@governed_tool` harness marker (`tests/test_smoke.py`).
- The five flagship analyses are unit-tested against synthetic payloads:
  `firing_alert_rca` (alert joined to its rule expression → cause + action),
  `target_scrape_health_analysis` (`lastError` classified as connection refused /
  timeout / auth / DNS / TLS), `alert_noise_and_flap_analysis` (duplicate and
  high-instance alertnames → group_by / inhibition / longer-`for` advice),
  `log_error_burst_rca` (per-stream counts vs a baseline window), and
  `log_volume_analysis` (top streams + high-cardinality labels).
- Loki reads are **bounded by construction**: a stream selector is required, and
  lookback and line count are hard-capped. There is no Loki write surface.
- Reversible writes record the correct inverse: `create_silence` → expire,
  `update_dashboard` → restore the fetched prior model, `delete_dashboard` →
  recreate from the model captured **before** the delete. Silences are
  time-boxed (a positive duration is required).
- Governance persistence: audited rows land in the SQLite audit DB. The harness
  authorizes nothing — there is no read-only, deny-rule, or approver gate to
  test; a high-risk write (`delete_dashboard`) runs and is audited whether or
  not `OBSERVABILITY_AUDIT_APPROVED_BY` is set.

## Prerequisites for a live run

Everything needed is free and open-source, which is what made the recorded run
easy — this is the cheapest tool in the line to verify:

```bash
docker run -d -p 9090:9090 prom/prometheus
docker run -d -p 9093:9093 prom/alertmanager
docker run -d -p 3000:3000 grafana/grafana
docker run -d -p 3100:3100 grafana/loki     # to close the remaining gap
```

- A Grafana **service-account token** (required) and, if Prometheus is secured,
  a bearer token (self-hosted Prometheus is often unauthenticated).
- At least one alerting rule that will actually fire, and a **throwaway
  dashboard** you are willing to edit and delete. Never verify against a
  production Grafana org.

```bash
uv tool install observability-aiops
observability-aiops init       # asks for the platform; encrypted secret store
```

## Verification checklist

Boxes marked ✅ were confirmed against **Prometheus 3.x + Alertmanager +
Grafana 13**. Unticked boxes are open — record them as gaps rather than silently
passing.

### 1. Connectivity (the fastest live gate)
- [x] ✅ `observability-aiops doctor` → green for Prometheus
      (`/api/v1/status/buildinfo`) and Grafana (`/api/health`), with the
      encrypted secret store unlocking correctly.
- [ ] `doctor` green for a Loki target (`/ready` +
      `/loki/api/v1/status/buildinfo`) — **open gap**.

### 2. Reads return real, well-shaped data
- [x] ✅ `observability-aiops overview` → real firing counts, target health, and
      rule health matching the Prometheus UI.
- [x] ✅ `observability-aiops query instant 'up'` and
      `observability-aiops query range 'up' --start <t0> --end <t1> --step 60s`
      → real samples; the range result matches the Prometheus graph.
- [x] ✅ `observability-aiops query labels` → real metric names; `series_metadata`
      returns real series.
- [x] ✅ `list_targets` / `target_scrape_health` / `dropped_targets` → the actual
      scrape targets and their up/down state.
- [x] ✅ `list_rules` / `rule_health` → the real rule groups and evaluation health.
- [x] ✅ `observability-aiops alert firing`, `pending_alerts`,
      `alertmanager_alerts`, `observability-aiops alert silences` → real alerts
      and silences from both Prometheus and Alertmanager.
- [x] ✅ `list_dashboards` / `get_dashboard` / `list_datasources` /
      `datasource_health` / `list_folders` → real Grafana objects.
- [x] ✅ `prometheus_config_status` / `prometheus_tsdb_status` → the config
      Prometheus actually loaded, and real TSDB cardinality figures.
- [ ] `observability-aiops logs labels` / `logs query '<logql>'` /
      `logs errors '<selector>'` against a real Loki — **open gap**.

### 3. The flagship analyses hold up against real telemetry
- [x] ✅ `observability-aiops alert rca` → with alerts deliberately made to fire,
      the RCA joined each to its rule expression and named a defensible cause and
      action; the cited numbers matched the alert's own expression evaluated by
      hand via `query instant`.
- [x] ✅ `target_scrape_health_analysis` → with a scrape target deliberately
      broken, the `lastError` was classified correctly and the suggested fix was
      the right one.
- [x] ✅ `alert_noise_and_flap_analysis` → duplicate/high-instance alertnames were
      identified with sensible group_by / `for` recommendations.
- [ ] `log_error_burst_rca` and `log_volume_analysis` against real Loki streams
      — **open gap** (both are mock-tested only).
- [ ] `alert_log_context <alertname>` mapping a real firing alert's labels onto a
      real Loki stream selector — **open gap**.

### 4. A reversible write + its undo (governance closes the loop)
- [x] ✅ `create_silence` with `dry_run=True` → previewed only; for real → the
      silence appeared in Alertmanager, the result carried an `_undo_id`, and a
      row landed in `~/.observability-aiops/audit.db`.
- [x] ✅ `observability-aiops undo apply <id>` → the recorded inverse
      (`expire_silence`) ran and the silence was expired. **An undo-replay bug
      was found by this very run**, fixed, and is now covered by a regression
      test.
- [x] ✅ `update_dashboard` for real → Grafana showed the new model; `undo apply`
      restored the **captured** prior model, not a reconstruction.
- [x] ✅ `create_annotation` → the annotation appeared on the Grafana timeline.
- [x] ✅ `expire_silence` directly → the silence ended immediately.

### 5. The destructive write runs, is audited, and is recoverable
- [x] ✅ `delete_dashboard <uid>` with `dry_run=True` → previewed only.
- [x] ✅ `delete_dashboard` for real, with `OBSERVABILITY_AUDIT_APPROVED_BY` and
      `OBSERVABILITY_AUDIT_RATIONALE` set → the dashboard was deleted, the
      audit row was tagged `high` with the approver and rationale recorded as
      optional annotations, and `undo apply` recreated the dashboard from the
      model captured **before** the delete.
- [ ] `reload_prometheus_config` against a live Prometheus with a deliberately
      changed scrape config — **open gap** (the reload endpoint was not
      exercised live).

### 6. Governance authorizes nothing, audits everything
- [x] ✅ The harness authorizes nothing — there is no read-only, deny-rule, or
      approver gate to test; the high-risk write ran and was audited whether
      or not an approver was named.
- [x] ✅ Relocation: with `OBSERVABILITY_AIOPS_HOME` set, `audit.db`, the undo
      store, and `secrets.enc` all land under that directory.
- [ ] A tight poll loop trips the runaway budget guard rather than hammering the
      Prometheus API (verified in the mock suite; not re-run live).

### 7. Cleanup
- [x] ✅ Test silences expired, the test dashboard restored/removed, and every
      step above present in the audit DB.

## Criteria to consider it live-verified

1. Every checklist box is ticked against a real stack, and the component
   versions are recorded. **Current status: satisfied for Prometheus 3.x +
   Alertmanager + Grafana 13 across sections 1-7, except the Loki boxes and
   `reload_prometheus_config`.**
2. Any field-shape mismatch found during a run is fixed and covered by a
   regression test. **Current status: satisfied — the undo-replay bug found in
   the live run was fixed and has a regression test.**
3. The run is written up with the date and package version, matching how the
   product line records its other live-verified tools. **Current status:
   satisfied.**

The remaining open boxes are the honest edge of the claim: the **entire Loki
surface** (bounded reads, `log_error_burst_rca`, `log_volume_analysis`,
`alert_log_context`) and `reload_prometheus_config` have **not** been exercised
against a live server.

## Notes for maintainers

- `observability-aiops doctor` is the single fastest live entry point; start there.
- To close the Loki gap: run `grafana/loki` with a log producer (promtail or a
  container writing to stdout), add a `platform: loki` target, then work through
  the section 2 and 3 Loki boxes. Confirm the stream-selector gate and the
  lookback/line caps actually refuse an unbounded query — a rejected query is
  the guard working, and that behaviour is part of what needs verifying.
- To close the reload gap: change a scrape config on disk, call
  `reload_prometheus_config`, and confirm via `prometheus_config_status` that
  Prometheus loaded the new file — and that a **broken** config is rejected,
  leaving the previous config running.
- Because this stack is trivial to run locally, prefer re-running the whole
  checklist on a version bump rather than trusting the previous result.

## Governance hardening — local synthetic verification (2026-10-30)

The shared governance tests exercise a durable `pending` row before a write, refusal when the audit DB cannot persist that row, a visible pending row after finalization failure, explicit reconciliation to `unknown`, async/preview parity, result minimization, and metadata-only telemetry with `AIOPS_WORKFLOW_ID`. The tests use a temporary SQLite DB and synthetic tools; they do not claim a new live upstream write was performed. Existing audit rows and rotated archives from earlier releases are not automatically scrubbed. A pending intent from another process is never auto-reconciled. On POSIX the rotation/intent lock spans processes; on Windows it currently protects only threads in this process.


## MCP execution outcome consistency — 2026-12-27

The shared adapter now executes the SDK tool callable once without result
conversion, waits for the original governed value to complete audit/undo,
then uses SDK metadata conversion and projects explicit execution errors or
outcomeUnknown into isError=true. Ordinary business lists or strings are not
classified by searching their content. Legacy list/text failures have internal
carriers; JSON shapes are retained. Unknown list failures add outcomeUnknown
and the existing verify-before-retry note to their error item. Audit keeps
summary-only error/unknown metadata and does not record false failure undo.
This corrects implementation of the existing outcome contract; no authorization
switch, approval gate, audit bypass or automatic retry was introduced.

The new test_mcp_execution_outcomes.py regressions fail against this repository's
pre-fix HEAD. They cover explicit unknown without an error field, null and
nested item-error successes, raw value compatibility and real stdio sessions.
A synthetic mutation checks durable pending intent before its one execution,
final audit status and no undo on failure. Synthetic failures use this tool's
own existing exception classification; no production requests or faults are
involved. Read-only previews have no uncertain-exception handler and skip that
specific case while still testing explicit unknown result projection. These
are local protocol tests, not newly claimed live platform acceptance.

Release validation for 0.13.2: 344 passed in 123.86s (0:02:03). Ruff, Bandit (zero Medium+)
and all five root gates passed. Fresh outside-checkout wheel installation with
site-packages imports and the resolved MCP SDK passed the outcome suite;
additional declared-return-schema regressions passed in source and installed
environments. This is local protocol evidence, not new live platform testing.


## CLI input and current documentation — 2026-12-29

The new `test_cli_secure_inputs.py` contract covers encrypted stdin storage,
hidden-prompt compatibility, legacy argv warnings on stderr, whitespace and
line-ending handling, bounded reads, and failure before password resolution
or storage for invalid inputs. These use synthetic credentials and isolated
stores; they add no live platform acceptance or production fault evidence.
The original credential path failed the new regressions before the correction.

Current installation examples and capability claims were reviewed separately
from historical verification records. Vendored governance source, platform
operations, authorization, risk levels, budgets and undo design are unchanged.
Full release validation and actual channel acceptance are recorded separately.

Release-candidate validation after the 0.13.3 bump: the locked full
suite passed (388 collected cases), Ruff passed, and Bandit reported zero
Medium-or-higher findings. A fresh outside-checkout installation of the built
wheel matched all Python source hashes and passed the MCP outcome tests.
All 35 tool suites and all five handbook gates passed for this batch.

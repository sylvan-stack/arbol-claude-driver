# Arbol Claude Driver

The Arbol 2 Driver for Claude implements Anthropic Subscription management, inference, native conversation continuity, tools and questions, background work, cancellation, error and quota reports, and development checks. The public interface is one command-line process per operation. Package version `1.0.0`, contract `2`, data format `2` with ordinary format-1 compatibility.

Contract 2 retires Claude z.ai routes. Explicit z.ai selectors, retired records and gateway settings fail before credential resolution or inference, with a remedy to migrate to the Pi Driver. Retired local records, histories and credentials remain available for explicit owner cleanup. The default Anthropic route uses Claude Code’s existing account in `~/.claude`. Sign in and out directly in Claude Code.

## Development

Use `uv` to install the exact CPython version in `.python-version` and the development tools in `uv.lock`. The runtime uses only the Python standard library. Test/gate commands below belong to a separately requested testing/Build scope; follow [TESTS.md](TESTS.md).

```sh
uv sync --locked
uv run --no-sync ruff check .
uv run --no-sync mypy
uv run --no-sync python -m unittest discover -s tests -v
arbol-claude-driver info
```

The Driver is an ordinary command. `bin/arbol-claude-driver` in a Build starts `bin/entry.py` with the bundled interpreter and `-ISB`. There is no public Python library interface. Static checks and packaging do not create a virtual environment or resolve runtime dependencies.

Earlier published offline unit checks covered validated request and error boundaries, the recorded Node 24 history and JSON fingerprints, UTF-16 path encoding, Keychain identity, native history, durable state, concurrent ownership, recovery protection, asynchronous transports and bounded cleanup, sign-in replacement, quoted helpers under spaced interpreter paths, protocol questions/usage, and failed development-check spending. The shared contract suite adds all 38 CLI scenarios, using this executable's Python stand-in:

```sh
.venv/bin/python -I -B ../arbol/conformance/bin/arbol-conformance.py --driver ./bin/arbol-claude-driver
```

Shared conformance is an external tool from the `arbol` repository. It is typed Python (SYL-166) and needs no Node.js. It is not required to execute the Driver. Offline tests use temporary state and homes, synthetic credentials, and loopback listeners; they submit no live inference request.

## Commands and state

```sh
arbol-claude-driver info --state-dir /tmp/claude-driver-state
arbol-claude-driver subscriptions list
arbol-claude-driver subscriptions check anthropic
arbol-claude-driver subscriptions sign-in anthropic
arbol-claude-driver subscriptions update anthropic --label Personal
arbol-claude-driver run --request /tmp/request.json --control
arbol-claude-driver run --subscription anthropic --model haiku 'Answer with the single word: ready'
arbol-claude-driver run --output text --subscription anthropic 'What is 2 + 2?'
arbol-claude-driver runs list
arbol-claude-driver runs stop run-id
```

Settings are read afresh from `~/.arbol/arbol-claude-driver.json`. State defaults to `~/.arbol/drivers/claude/`; `--state-dir` works before or after the command. Format-1 paths and records remain interoperable with previous TypeScript Builds, including Subscription locks, run owners and Chat Session fingerprints. Newer state formats are refused before mutation. `info` succeeds when Claude is missing or too old; commands needing it report `tool_missing` or `tool_unsupported`. The oldest supported Claude version is `2.1.289`.

`anthropic` is the sole runnable Claude Subscription. Run `subscriptions check anthropic` or `subscriptions sign-in anthropic` after signing in directly in Claude Code. These commands refresh the bounded native account status. `sign-in` accepts no input, and an old `--by-code` request receives a remedy to use Claude Code. Inference and model enumeration require positive native status. The default record’s sign-out and removal are refused.

Additional Anthropic records remain local for reads, relabel and permitted removal. Execution and account attachment refuse with `unsupported`. Local removal preserves any old native home. Retired `zai` and `claude-zai`, gateway settings, old secret sources and import routes receive typed refusals. Identity proof remains a local operation.

A short run defaults to tools off. JSON requests specify history, input and tools; CLI fields replace matching JSON fields. `--request -` consumes one JSON line, with later lines reserved for `--control`. Caller labels appear on every event. JSON output includes deltas, whole blocks, tools, questions, usage and exactly one `finished` event; `--output text` writes whole main-answer blocks. Invalid controls emit `control_refused`. Questions accept offered labels, acknowledge duplicate answers harmlessly, and cancel the run on decline.

Matching history, image bytes and working directory resume the saved native conversation. Other histories rebuild native messages and tool results with an ordered reason. An unavailable native session retries once with labelled history. Maps contain identifiers and hashes rather than message text and settle only after successful completion. Adjacent assistant surrogate halves now use the canonical merged fingerprint required by DRV-6; a map carrying the previous defective fingerprint rebuilds safely as `history_differs`.

Stop controls, signals, control-input EOF and a broken output pipe initiate cancellation. Async tasks drain both vendor streams, enforce monotonic start/idle/total clocks, interrupt the vendor and force cleanup after grace. Output backpressure shares an absolute cleanup deadline. Verified process identities and shell ledgers protect against PID reuse and newer run records during recovery. A program that creates its own process group or session remains outside cleanup, as accepted in DRV-D33. Claude Code loads the owner's settings, hooks, skills and MCP configuration from its default profile. Background activity suspends idle limits and stays out of the main answer. Error fields take precedence over wording, rejected credentials stop retries, and observed Anthropic limits update cached account usage.

## Numbered Builds

`arbol-build.json` packages the exact CPython `3.14.8` standalone distribution pinned by URL and SHA-256. A Build contains its executable, private interpreter and standard library, Python source, tests and recorded fixtures. It runs from an arbitrary folder using an ordinary PATH, without a checkout, system Python, uv, Node, npm, dependency download or virtual environment. Claude itself remains an external vendor tool. `package-manifest.json` records the runtime archive identity and file integrity.

```sh
scripts/build                       # prints the Candidate folder
scripts/install <candidate-folder>  # makes it the Installed Build
arbol-claude-driver info
```

`scripts/build` packages committed source as a Candidate in `~/Builds/arbol-candidates/arbol-claude-driver/<build>/`. `scripts/install` moves it to `~/.arbol/installed/arbol-claude-driver/<build>/` and links `~/.arbol/bin/arbol-claude-driver` to its entry. A Build runs no tests. The archived development runner and shared conformance also contain older test-profile and login-flow cases. Review [TESTS.md](TESTS.md) for the test scope.

`scripts/package_build.py --candidate /absolute/empty/folder` packages committed source and the pinned runtime into `driver-payload` for review. `scripts/verify_build.py --candidate <folder> --arbol-repo <arbol-repo> --output <evidence.json>` rehearses relocation, default/named launchers, failed-check retention and withdrawal with synthetic registry checks and zero vendor prompts.

## Subscription lifetime

`info` advertises `capabilities.subscriptionIdentity: 1`. Capture or compare only the exact canonical local selector:

```sh
arbol-claude-driver subscriptions identity anthropic --state-dir /absolute/driver-state
arbol-claude-driver subscriptions identity anthropic --expect '<generation>.<witness>' --state-dir /absolute/driver-state
```

The bounded account-free result is `{version:1,driver:"claude",subscription,generation,witness}`. Each token canonically encodes 32 random bytes. Labels and auth revisions are not proof. Rename and native status refresh retain proof. Permitted removal/recreation changes it. `--expect` compares both tokens under the same short lock. Mismatch returns `in_use` with explicit reselection/rebind; unknown selectors return `not_found`, malformed/unsafe/pending metadata refuses, and newer format returns `state_newer`. Ordinary list remains local and materializes no witness. Format-1 state is refused with `This Build requires Driver state layout 2.`

Every invocation and its metadata helper hold the state identity guard `identity.guard` through final effects and output. Vendor shell and tool clients are notification-only.

## Historical development checks and evidence

Earlier releases exercised `dev stand-in <scenario-folder> -- <vendor-arguments>`, `dev probe`, `dev build-check` and `dev live-check` with the workflow below.

- `dev probe` sends no user record. It checks version, status/catalog, browser handoff without opening a browser, settings, native history, interrupt, skills/MCP and argument refusals. Evidence records shapes and omits account values.
- `dev build-check` requires signed-in `test-anthropic` and available quota, then sends exactly one Haiku message asking for `ready`.
- `dev live-check` is an on-demand six-message Haiku sequence covering output/usage, tools/questions, background attribution, conversation continuation and stopping. It checks cached usage before every message and reports attempted turns, started inference requests, token/cost totals and before/after limits, including failed checks.

These commands save dated evidence in the chosen state's `research/` folder. Historical protocol/probe/live JSON and text records stay under `test/`; the migrated stand-in uses their original envelopes with explicit synthetic scenario variants. `tests/fixtures/migration-vectors.json` retains both historical driver outputs and canonical fingerprints, including the known Claude surrogate defect; `migration-json-vectors.json` independently records Node 24 serialization behavior. The original TypeScript implementation remains available in Git history.

Historical Build `1` passed 81 TypeScript tests, 38 shared scenarios and one Haiku message with Claude `2.1.289` on 7 October 2026. Build `2` deliberately failed before inference and retained its record while leaving Build `1` as default. Those original results remain in `test/build-verification-2026-10-07.json` and `test/numbered-build-{1,2}-2026-10-07.txt`.

| Repository | Version | Artifact corpus |
|---|---|---|
| `arbol` | 2.0.0 | `~/Artifacts/arbol` |
| `arbol-claude-driver` | 1.0.0 | `~/Artifacts/arbol-claude-driver` |
| `arbol-codex-driver` | 1.0.0 | `~/Artifacts/arbol-codex-driver` |
| `arbol-pi-driver` | 1.0.0 | `~/Artifacts/arbol-pi-driver` |
| `arbol-browser` | 1.0.0 | `~/Artifacts/arbol-browser` |

## Sylvan Stack 2

| Repository | Package | Version | Artifact corpus | Artifact repository |
|---|---|---|---|---|
| `arbol-antigravity-driver` | `@sylvan-stack/arbol-antigravity-driver` | 1.0.0 | `~/Artifacts/arbol-antigravity-driver` | `sylvan-stack/arbol-antigravity-driver-artifacts` |
| `workspace-ledger` | `workspace-ledger` (planned) | 1.0.0 | `~/Artifacts/sylvan-stack/repos/workspace-ledger` | `sylvan-stack/workspace-ledger-artifacts` |

## Installation move and sign-in

The normal Driver state uses `~/.arbol/drivers/claude/`. Claude Code retains its account in the native `~/.claude` profile. Earlier Builds could create private `test-*` homes and use the Driver Keychain service. Those records belong to the historical layout move. Use the installation runbook in AFL-14 for the move of Arbol-owned state.

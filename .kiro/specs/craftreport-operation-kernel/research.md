# Research and Design Decisions

## Summary

- **Feature:** craftreport-operation-kernel.
- **Discovery scope:** full discovery for a new core with REST/MCP integration, using approved requirements and previous umbrella research.
- **Approval:** the owner's explicit "approved" on 2026-10-13 applies to the 36 kernel criteria. Design is a separate review.
- **Key findings:** standard installed-package discovery is sufficient; the official MCP low-level server fits a pre-existing typed registry; validation and execution ownership must be shared; durable providers remain a downstream implementation.
- **Evidence scope:** local documentation/inventory, official documentation and registry metadata only. No packages installed, servers started, hooks run or runtime compatibility tests performed.

## Research Log

### Existing Repository and Guidance

Read the kernel brief/requirements, umbrella architecture/research, AGENTS.md, core steering and testing/engineering/breadth/overview. The workspace has no Git metadata, source package, dependency lock or test harness. Existing JavaScript app scripts remain historical evidence.

Applied kiro-spec-design and its full-discovery, synthesis, principles and review rules. Reused kiro-spec-status and completion guidance for limited documentation claims. A fresh read-only SDK research agent checked external integration facts; Design synthesis and gate review were performed inline by the primary agent. No independent Design reviewer is claimed.

### Installed Capabilities and Compatibility

[PyPA entry points](https://packaging.python.org/en/latest/specifications/entry-points/) and [Python metadata](https://docs.python.org/3.12/library/importlib.metadata.html) supply discovery. CraftReport must own allowlisting, collisions, compatibility and activation rollback. Entry points are trusted code, not a sandbox. Use packaging version ranges instead of a home-grown range parser.

Implication: load only selected distribution/name pairs in craftreport.capabilities, validate the complete set, then publish one registry. Keep template packs declarative and separate. Do not introduce plugin hot reload or a marketplace.

### Validation and Canonical Requests

[Pydantic strict mode](https://docs.pydantic.dev/latest/concepts/strict_mode/) documents different strict behavior for JSON versus Python input. [TypeAdapter](https://docs.pydantic.dev/latest/api/type_adapter/) supplies reusable typed validation/schema support.

Implication: one wire codec path for decoded JSON values from both interfaces, with explicit serializers and no business coercion in transport handlers. Framework-independent values remain inward. Declare numeric precision at operation boundaries; plain JSON must not silently truncate large integers or decimals. Fingerprint normalized content and relevant preconditions, not raw request bytes or correlation IDs.

### MCP Registry Adapter and ASGI Lifecycle

Official current docs expose public [low-level Server](https://py.sdk.modelcontextprotocol.io/advanced/low-level-server/) constructor handlers for listing/calling tools. It supports exact registry schemas; business validation remains CraftReport's responsibility. Python fields use snake_case for schema/structured-content fields.

The [server API](https://py.sdk.modelcontextprotocol.io/api/mcp/server/) and [ASGI guide](https://py.sdk.modelcontextprotocol.io/run/asgi/) provide streamable_http_app and session-manager lifecycle. The top-level host lifespan must enter session_manager.run; mounted lifespans are not automatically managed. Preserve /mcp by mounting the subapp at root after REST routes, with its internal path. Authentication configuration is on the low-level server's HTTP app builder. Avoid unauthenticated SDK custom routes for protected REST operations.

[SDK middleware](https://py.sdk.modelcontextprotocol.io/advanced/middleware/) is provisional. Keep stable core guards in the dispatcher rather than making public operation semantics depend on that API.

### Principal, Discovery and Protocol Behavior

The [authorization guide](https://py.sdk.modelcontextprotocol.io/run/authorization/) exposes TokenVerifier.verify_token and request authentication context. It does not provide an identity provider. REST and MCP map trusted HTTP identities into the same core Principal; request arguments never supply authority. Loopback conformance uses generated test identities and cannot bind remotely.

The [tools specification](https://modelcontextprotocol.io/specification/2026-07-28/server/tools) permits authorization-dependent discovery and requires stable ordering. Authorization is repeated on call; schema visibility and receipt visibility are protected too. [Structured output](https://py.sdk.modelcontextprotocol.io/servers/structured-output/) informs canonical result envelopes.

The [protocol-version guide](https://py.sdk.modelcontextprotocol.io/protocol-versions/) describes Client auto negotiation. Record the negotiated version; do not insist that only a legacy initialize exchange demonstrates connection.

### Disconnects and Execution Ownership

[Python asyncio tasks](https://docs.python.org/3.12/library/asyncio-task.html) describes cancellation and shielded waits, including the need to retain strong task references. Shielding is not durable work storage.

Implication: admitted in-process work belongs to the application lifespan, not the waiting HTTP/MCP request. Disconnect does not imply cancellation/failure. The journal owns accepted identity/outcome; future durable handoff requires an identified installed execution owner. No automatic retry after uncertain effect.

### Version Observations and Engineering

Read-only PyPI metadata on 2026-10-13 confirmed MCP 2.3.0, FastAPI 0.143.0, Pydantic 2.14.1, packaging 26.3, Hatchling 1.32.4, uv 0.13.0, Ruff 0.17.0, Pyright 1.1.414, Radon 6.0.1, pre-commit 4.7.0, pytest 9.1.1 and httpx 0.28.1. The prior same-day registry observation for Uvicorn is 0.54.0. These are direct dependency candidates, not a resolved or exercised environment. Sources: [MCP registry](https://pypi.org/pypi/mcp/json), [FastAPI registry](https://pypi.org/pypi/fastapi/json), [Pydantic registry](https://pypi.org/pypi/pydantic/json); other packages use the same official PyPI endpoint.

[Ruff integrations](https://docs.astral.sh/ruff/integrations/), [Pyright configuration](https://microsoft.github.io/pyright/#/configuration) and [Radon API](https://radon.readthedocs.io/en/stable/api.html) inform one pinned check pipeline. Radon supplies raw LLOC, not the project's function-fragment or capability-ownership policy; those are specified and must be tested separately.

## Architecture Pattern Evaluation

| Option | Strength | Cost / outcome |
| --- | --- | --- |
| Small typed core with ports and installed capabilities | Shared semantics; ordinary packages; narrow downstream dependency | Selected; providers need explicit guarantee conformance. |
| Each app owns its REST/MCP logic | Easy isolated demo | Rejected: duplicates access, retries, receipts and validation. |
| General event bus or plugin middleware framework | Broad extensibility | Rejected for this scope: extra lifecycle/order semantics without a required use case. |
| Full persistence implementation in kernel | Could demonstrate production recovery early | Deferred: violates approved split and prematurely selects a database. |
| Only interfaces with mocked handlers | Smallest code footprint | Rejected as acceptance evidence: cannot prove actual registry/client integration. |

## Design Decisions

### Stable Invocation Boundary

Generalize commands/queries and evidence contracts; do not generalize reporting, accounting or app features into this kernel. Registry, guards and thin interfaces have one closure journey and form one bounded Design.

### Adopt Standard Integration Components

Adopt Python entry points, packaging ranges, Pydantic validation, FastAPI/ASGI and the official MCP SDK. Build the operation descriptors, shared guards, scoped retry/evidence semantics and the project-specific conformance suite. There is no custom packaging system, validator language, broker or identity provider.

### Explicit Guarantee Providers

OperationJournal atomically owns retry admission and receipts; ExecutionGuard owns authoritative version/serialization semantics; EvidenceReader verifies references. The kernel enforces use of these contracts. Only test providers are supplied in this slice; absent production providers fail closed. A retry key cannot guarantee exactly-once remote effects.

### One Canonical Payload and Outcome

Generic typed bindings preserve input/output types behind a uniform BoundOperation boundary. Both transports call the same codec/dispatcher, and both expose the same result envelope. Permission checks precede private schema diagnostics and receipt disclosure.

### Bounded Conformance over Real Clients

Run a built wheel and separately installed fixture distribution with real HTTP and ordinary MCP clients. Verify actual synthetic target state and duplicate/disconnect behavior. Keep fixture storage temporary and labeled; do not claim durability or browser/XLSX fidelity. Browser evidence remains the next bounded scope.

### Engineering Choices for Review

The owner subsequently approved Pyright strict, the stated direct tool versions and 50/300/1500 LLOC plus McCabe 10 for the kernel's scoped capabilities. Policy approval is now recorded; installed/pinned/enforced flags remain false. Git initialization, hook installation, dependency locking, measured extraction policy and CI parity are explicit prerequisites before source acceptance.

## Risks & Mitigations

- **Storage ports become a pretend production backend:** keep temporary providers test-only and advertise retention/epoch.
- **Version check passes but later effect races:** require an execution guard spanning effect/handoff and provider-specific serialization/fencing evidence.
- **Input/SDK coercion changes retry identity:** centralize strict decoding and version fingerprint policy; test transport parity.
- **Private schemas/receipts leak during validation:** coarse authorization before payload diagnostics, then resource authorization; no-store discovery.
- **Request cancellation drops work:** application-owned tasks and journal identity, plus actual disconnection tests.
- **Incomplete activation leaks resources:** publish only after all factories succeed; reverse cleanup and cleanup-failure acceptance.
- **Future modules make the kernel grow indefinitely:** file/feature budgets, import checks and one-by-one bounded specs.
- **Dependency metadata mistaken for compatibility:** lock/install/wheel smoke remains an implementation obligation.

## Review and Revalidation

The inline draft review mapped all 36 criteria and checked required boundary/file/interface sections. Two local repairs clarified observation/capability ports and early access checks. No requirements amendment or further decomposition was necessary. Design generation approval remains separate from runtime verification.

Contract, provider guarantee, dependency version and wire-normalization changes trigger downstream revalidation. See [Design](design.md) for the self-contained contracts and executable test plan.

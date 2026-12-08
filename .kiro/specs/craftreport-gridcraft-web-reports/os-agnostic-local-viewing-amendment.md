# OS-agnostic local viewing

Status: **owner-directed on 2026-12-08** through the late-evening menu: the
local Windows launcher was offered to stay, be reframed or be revisited, and
the owner chose **make viewing OS-agnostic** — "open the workbook in any
owned local browser on the operator's host". The direction is the approval,
as with the browser-verification amendments of the same day. This amendment
changes the viewing topology's wording only; no source change is required.
Delivery work still gets the usual fresh-context independent review.

## Trigger

[local-browser-decision.md](local-browser-decision.md) (owner decision
2026-10-16) selected a **local Windows launcher** for live viewing: the user
runs a Windows launcher that opens the isolated visible browser. Development
moved to a Linux-only workstation on 2026-12-08, and after the OS-agnostic
browser-review amendment (same day) the launcher remained the single item
gating the first release on a Windows machine — for a viewing choice, not an
app capability the engine requires. The released web bundle and its WASM
engine run in a browser; the browser's operating system is not part of the
control contract.

## Decision

Local live viewing is OS-agnostic. The operator views the exact controlled
workbook context — the same isolated browser context/page/document CraftReport
controls, with its companion controls — in an owned local browser on the
operator's current host. No operating system is specified, compared or
required for viewing; the OS string is recorded in evidence, as elsewhere.
Everything else in the 2026-10-16 decision stands unchanged: the visible
window must be the exact session controlled by CraftReport; a separately
opened hosting URL starts another engine and is not a shared view; owned
cleanup and the existing disconnect-recovery contract are preserved. Automated
tests remain headless. Visible viewing acceptance remains
`MANUAL_VERIFY_REQUIRED` until an explicit owner request and a separate
visible review — visibility is the gate, not the operating system.

## Consequences

- The first release no longer needs a Windows machine for viewing. The
  remaining manual gate is the visible acceptance itself (any host) plus the
  browser-verification visible journey (task 5.1, same day's amendment).
- [local-browser-decision.md](local-browser-decision.md) stays as a historical
  record; its Windows-launcher-specific wording is superseded by this
  amendment. [local-browser-decision-review.md](local-browser-decision-review.md)
  is unchanged history.
- Design "First-release viewing topology" and task 15 read as above; the
  adopter guide (task 15) documents the local viewing route without an OS
  requirement.

## Limits

No new protocol, framework, dependency, budget exception or unattended
foreground automation. The owned deployment-mode chooser
(`OwnedDeployment.native()`) is unchanged; it only decides how `docker` is
invoked. No acceptance contract, threshold or baseline changes.

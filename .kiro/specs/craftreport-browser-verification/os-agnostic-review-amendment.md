# OS-agnostic browser review

Status: **owner-directed on 2026-12-08**: "this 'native to' crap gets removed.
a browser review is a browser review, regardless of the os." The direction is
the approval, as with
[portable-headless-profile-amendment.md](portable-headless-profile-amendment.md).
This amendment changes the review's acceptance wording only; no source or test
change is required. Code and evidence still get the usual fresh-context
independent review.

## Trigger

[Portable headless profile](portable-headless-profile-amendment.md)
(owner-approved 2026-12-08) made the unattended journey OS-agnostic but kept,
in its decision 3, "the **visible** Windows browser journey of task 5.1" as a
Windows-specific item. Task 5.1 and the design still name a "visible Windows
browser with an owned Debian WSL deployment" and a "Windows development host",
and the 2026-12-08 handover listed a Windows machine as a release blocker for
the browser review. The development workstation is Linux-only, so that wording
gated the review on a machine the project no longer has.

## Decision

The browser review is one review. The visible journey of task 5.1 is the same
journey with the same assertions in a visible owned browser window on the
operator's current host; no operating system is specified, compared or
required for it. The operating-system string is recorded in evidence, as for
the headless profile. Requirements 3.5/3.6 are unchanged: headed review still
means a real visible window, never a silently substituted headless session.
The journey remains `MANUAL_VERIFY_REQUIRED` pending a separate explicit owner
request — visibility is the gate, not the operating system. Automated runs
stay headless; no X server, Xvfb, WSLg or other display service is introduced
for them. The deployment-mode chooser `OwnedDeployment.native()` is unchanged;
it only decides how `docker` is invoked.

## Deltas

- Task 5.1: "Use the Windows development host and recorded isolated Linux
  browser/Debian WSL Docker environment" reads "run on the operator's current
  host in its owned deployment mode; the OS string is recorded, not
  compared". This also resolves the independent review's minor note that the
  bullet still said "Windows development host".
- Task 5.1: "the mandatory visible Windows browser with an owned Debian WSL
  deployment" reads "the mandatory visible journey: the same review in a
  visible owned browser window on the operator's current host". "Both the
  actual owned WSL local headed and owned Linux unattended paths" reads "both
  the visible (manually verified) and unattended paths". "Both mandatory
  profile journeys" reads "both mandatory journeys — visible and unattended";
  unattended-only success retains the visible gap.
- Design "Authorized profile continuation": the "Windows development host …
  Debian WSL Docker" sentence and the "visible Windows browser with an owned
  Debian WSL deployment" paragraph read as above; the status paragraph's
  "visible Windows/owned-WSL journey" reads "visible journey".
- The handover's release blockers: the visible browser journey no longer
  needs a Windows machine; it needs the owner's explicit request and any
  host.
- Portable headless profile amendment, decision 3, clause keeping the visible
  journey Windows-specific: superseded by this amendment. That document is a
  historical record and is not rewritten.

## Limits

The GridCraft local Windows launcher
([local-browser-decision.md](../craftreport-gridcraft-web-reports/local-browser-decision.md),
2026-10-16) is an app viewing feature of the first release, not a browser
review; it is not changed by this amendment. No requirement, threshold,
baseline byte, budget, dependency or display service changes.

Later the same evening the owner made GridCraft local viewing OS-agnostic as
well; that change lives in the GridCraft spec
([os-agnostic-local-viewing-amendment.md](../craftreport-gridcraft-web-reports/os-agnostic-local-viewing-amendment.md))
and supersedes this note's launcher wording.

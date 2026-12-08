"""Installed durable host held at one real persistence cutpoint until its parent kills it.

The wrappers only observe the real providers: every original transaction runs and
commits unchanged. Only a command whose retry key starts with "cut-" is held: at the
named cutpoint its task reports the point on stdout and waits forever, so the
parent's SIGKILL is the only way the process ends.
"""

import asyncio
import json
import os
import runpy
import sys
from collections.abc import Callable, Coroutine
from contextvars import ContextVar
from pathlib import Path
from typing import cast

from craftreport.adapters.storage.bindings import BindingStore
from craftreport.adapters.storage.journal import DurableJournal
from craftreport.adapters.storage.providers import DurableResources
from craftreport.adapters.storage.results import DurableResults
from craftreport.application import ports
from craftreport.contracts import (
    CommandIntent,
    JsonObject,
    Principal,
    Receipt,
    ReceiptState,
    ResourceRef,
)
from craftreport.runtime.values import BindingState

CUTPOINTS = ("before_admission", "after_admission", "after_effect", "after_result", "after_receipt")
TERMINAL = (ReceiptState.COMPLETE, ReceiptState.PARTIAL, ReceiptState.FAILED)


ADMIT, APPLY = DurableJournal.admit, DurableResources.apply
WRITE, RECORD = DurableResults.write, DurableJournal.record
SAVE = BindingStore.save_binding
# Set inside the held command's own execution task only: admission, effect, result
# retention and receipt recording all run in that task, while scheduler loops and
# other requests run in tasks whose context never sees the value.
HELD: ContextVar[str | None] = ContextVar("held", default=None)


class Cutpoint:
    """The one selected point for commands whose retry key starts with cut-."""

    name = ""

    @classmethod
    async def reach(cls, name: str, operation_id: str | None) -> None:
        if name != cls.name:
            return
        print(
            json.dumps({"cutpoint": name, "pid": os.getpid(), "operation_id": operation_id}),
            flush=True,
        )
        await asyncio.Event().wait()


async def admitted(self: DurableJournal, intent: CommandIntent) -> ports.Admission:
    selected = intent.retry_key.caller_key.startswith("cut-")
    if selected:
        await Cutpoint.reach("before_admission", None)
    outcome = await ADMIT(self, intent)
    if selected and isinstance(outcome, ports.Admitted):
        HELD.set(outcome.receipt.operation_id)
        await Cutpoint.reach("after_admission", outcome.receipt.operation_id)
    return outcome


async def applied(
    self: DurableResources, resource: ResourceRef, change: JsonObject, guard: ports.GuardLease
) -> ports.ResourceEffectResult:
    outcome = await APPLY(self, resource, change, guard)
    if (held := HELD.get()) is not None and isinstance(outcome, ports.ResourceEffect):
        await Cutpoint.reach("after_effect", held)
    return outcome


async def saved(
    self: BindingStore,
    principal: Principal,
    expected: BindingState,
    candidate: BindingState,
    operation_id: str | None = None,
) -> BindingState | ports.Missing | ports.VersionConflict | ports.ServiceUnavailable:
    """runtime.control commits lifecycle intent, linked to its operation, here."""
    outcome = await SAVE(self, principal, expected, candidate, operation_id)
    if (held := HELD.get()) is not None and isinstance(outcome, BindingState):
        await Cutpoint.reach("after_effect", held)
    return outcome


async def written(
    self: DurableResults, principal: Principal, operation_id: str, value: JsonObject
) -> str:
    reference = await WRITE(self, principal, operation_id, value)
    if operation_id == HELD.get():
        await Cutpoint.reach("after_result", operation_id)
    return reference


async def recorded(
    self: DurableJournal, operation_id: str, revision: int, update: ports.ReceiptUpdate
) -> ports.RecordResult:
    outcome = await RECORD(self, operation_id, revision, update)
    if operation_id == HELD.get() and isinstance(outcome, Receipt) and outcome.state in TERMINAL:
        await Cutpoint.reach("after_receipt", operation_id)
    return outcome


def install(cutpoint: str) -> None:
    if cutpoint not in CUTPOINTS:
        raise ValueError(f"Unknown cutpoint {cutpoint}")
    Cutpoint.name = cutpoint
    setattr(DurableJournal, "admit", admitted)
    setattr(DurableResources, "apply", applied)
    setattr(DurableResults, "write", written)
    setattr(DurableJournal, "record", recorded)
    setattr(BindingStore, "save_binding", saved)


if __name__ == "__main__":
    install(sys.argv[2])
    serve = cast(
        Callable[[Path], Coroutine[None, None, None]],
        runpy.run_path(str(Path(__file__).with_name("installed_host.py")))["serve"],
    )
    asyncio.run(serve(Path(sys.argv[1]).resolve()))

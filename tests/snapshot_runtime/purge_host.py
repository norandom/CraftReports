"""Run the stopped-host retention purge from the installed wheel and print its outcome."""

import asyncio
import json
import sys
from pathlib import Path

import craftreport
from craftreport.adapters.snapshot_wire import snapshot_codec
from craftreport.adapters.storage import retention
from craftreport.data.values import SnapshotRef


def main(path: Path, deployment: str, selected: str) -> None:
    origin = Path(str(craftreport.__file__)).resolve()
    assert origin.is_relative_to(Path(sys.prefix).resolve())
    chosen = json.loads(selected)
    selection = retention.PurgeSelection(
        tuple(SnapshotRef(feed, version, digest) for feed, version, digest in chosen["snapshots"]),
        tuple(retention.ResultContentRef(op, ref) for op, ref in chosen["results"]),
    )
    outcome = asyncio.run(
        retention.purge_retained(path, deployment, selection, snapshot_codec=snapshot_codec())
    )
    if isinstance(outcome, retention.PurgeReport):
        value: object = {
            "deployment_epoch": outcome.deployment_epoch,
            "snapshots": [
                [ref.feed_id, ref.producer_version, ref.content_digest] for ref in outcome.snapshots
            ],
            "results": [[r.operation_id, r.opaque_reference] for r in outcome.results],
        }
    else:
        value = {"unavailable": outcome.service}
    print(json.dumps({"origin": str(origin), "outcome": value}), flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(), sys.argv[2], sys.argv[3])

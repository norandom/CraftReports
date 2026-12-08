# Data Architecture Options: Python, Polars and Persistence

Status: recommendation for review, 2026-10-13. The user prefers avoiding handwritten SQL and wants feedback on OOP/functional structure, ORM and database alternatives. PostgreSQL remains an earlier conditional preference, now under reconsideration; no database or ORM is newly approved.

## Three Independent Responsibilities

1. **Input transport:** JSON with an explicit type/schema contract for small grids; Arrow IPC candidate for larger typed frames. Transport is not storage or a query language.
2. **Calculation and report preparation:** typed Python functions and Polars expressions consume a pinned snapshot and produce identified results/report content. Polars is broader than pivot middleware.
3. **Persistence and coordination:** store definitions, versions, run receipts, bindings, evidence and dataset/artifact references where durable requirements demand it. Full frames need not be relational rows.

For external pushes: `JSON -> decode and validate -> typed snapshot -> Polars when needed -> report model -> visible dashboard / XLSX`. Already calculated results or content-only reports can skip calculation. Persistence records the input/run/output independently; there is no mandatory JSON -> Polars -> SQL round trip.

For existing database sources: query the selected data through the source adapter -> capture an identified snapshot -> apply Python/Polars methods where needed -> report. Push appropriate selection to the source rather than always copying entire tables.

Polars can construct typed frames from dictionaries and read database results. SQLAlchemy/DBAPI paths may incur row-oriented conversion; Arrow-aware transfer is a candidate to measure, not a guaranteed faster path for every workload. [Frame construction](https://docs.pola.rs/api/python/stable/reference/api/polars.from_dicts.html), [database interoperability](https://docs.pola.rs/user-guide/io/database/).

## OOP at Boundaries, Functional Calculations

Recommended structure: immutable typed contracts and pure transformations for validation, metrics, reconciliation, grouping and compilation; small objects implement repositories, source/app adapters, sessions and runtime jobs. Domain logic receives values/contracts rather than live ORM entities or database sessions.

Use a candidate typed SQLAlchemy ORM for durable entities and its expression API for relational queries. ORM and bulk expression operations coexist; an ORM does not require allocating one Python object for every observation. [Typed mappings](https://docs.sqlalchemy.org/en/20/orm/declarative_tables.html), [insert expressions and bulk operations](https://docs.sqlalchemy.org/en/20/tutorial/data_insert.html).

Prefer Python query expressions to handwritten SQL. Approved report definitions reference registered datasets, fields and methods, not arbitrary SQL text. Any unavoidable engine-specific operation belongs inside an explicit persistence/source adapter, with rationale, parameter binding and tests. Database-specific migrations/bulk loading remain separate from report/domain logic. PostgreSQL COPY is a candidate bulk path, not a reason to force every push through a database. [COPY](https://www.postgresql.org/docs/current/sql-copy.html).

Avoid generic repositories that hide required snapshot/concurrency semantics. Define narrow ports such as accept snapshot, pin run inputs, compare/update binding version and persist artifact receipt. Portability is a tested contract, not a promise of identical behavior across all databases.

## Database Alternatives

The suitability judgments below are architectural recommendations, not benchmark results.

| Option | Fit | Recommendation for this project |
| --- | --- | --- |
| PostgreSQL | Transactional relationships, constraints, concurrent service coordination and optional relational reporting sources. | Leading candidate if durable multi-client state is required. ORM/expression access fits the no-handwritten-SQL preference. [Capabilities](https://www.postgresql.org/about/). |
| SQL Server | Relational workloads plus columnstore-supported analytics; particularly relevant to existing Microsoft data estates. | Source/alternative when real deployment needs justify it; it does not remove query semantics or make JSON ingestion simpler. [Operational analytics](https://learn.microsoft.com/en-us/sql/relational-databases/indexes/get-started-with-columnstore-for-real-time-operational-analytics?view=sql-server-ver17). |
| ClickHouse | Column-oriented analytical scans/aggregations. Transaction support has engine-specific constraints. | Later analytical store if measured history/scan workloads exceed the selected baseline; not the default owner of transactional report/run lifecycles. [Introduction](https://clickhouse.com/docs/get-started/about/intro), [transaction behavior](https://clickhouse.com/docs/concepts/features/operations/insert/transactions). |
| SQLite | Simple embedded durable metadata; concurrent reads but one writer at a time per database. | Possible bounded single-instance deployment if its concurrency/recovery contract suffices; not presumed equivalent to PostgreSQL. [Appropriate uses](https://sqlite.org/whentouse.html). |
| Versioned files without a DB | Dataset/artifact bytes and manifests; minimal machinery for a bounded reference slice. | Valid candidate when service lifecycle/concurrency needs are small. Must still specify atomic publication, retries, restart recovery and retention. |

DuckDB remains excluded. Do not add every alternative as a backend or dependency now. First measure dataset size, push rate, history retention, writers, query shape and durability requirements; choose one default persistence implementation.

## Temporary Tables and Snapshot Consistency

PostgreSQL temp tables are session-scoped, with commit-dependent retention/drop behavior. They are suitable for bounded processing on one owned connection, not shared durable snapshots across API requests, workers and restarts. Candidate shared staging uses explicit run/snapshot IDs and lifecycle-managed persistent storage. [CREATE TABLE](https://www.postgresql.org/docs/current/sql-createtable.html).

Read Committed can expose different committed data to successive queries. A coherent multi-query source extract requires an explicit isolation/snapshot policy; a database transaction still cannot make a remote app mutation atomic. Capture a durable version before ending the extraction transaction, then render/export against that version without holding a database transaction across UI work. [Isolation](https://www.postgresql.org/docs/current/transaction-iso.html).

An ORM does not supply metric conventions, join cardinality, currency/rounding rules, snapshot manifests, out-of-order policy or export consistency. Those are application/domain contracts. SQL and Polars implementations of any shared operation need null, precision, grouping/order, timestamp and boundary-case conformance checks.

## Recommended Initial Shape

External Python producer -> shared validated facade (REST/MCP) -> versioned input/result -> functional report preparation -> GridCraft adapter -> visible dashboard and snapshot-pinned XLSX.

Keep persistence behind narrow ports. Evaluate PostgreSQL plus typed ORM for durable metadata; keep frames in versioned storage unless relational access is justified. Use Polars for selected dataframe processing and supported calculations. Commit one persistence choice during design after the first workload is bounded; do not build a universal SQL/Polars query compiler or multi-database matrix prematurely.

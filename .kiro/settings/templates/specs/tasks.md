# Implementation Plan

<!-- CraftReport project rule: load current testing/engineering/breadth steering and ledger/budget state. -->

Acceptance-critical typed-contract, wiring, real-adapter, browser/native interaction, persistence/read-back and artifact verification work is mandatory and must not use the optional `- [ ]*` test marker. Optional coverage is limited to work that is genuinely outside required acceptance evidence.

Each executable task identifies its capability/code boundary, approved numeric requirement references, observable completion, canonical validation commands or their foundation prerequisite, and affected consumer regression paths. Implement approved engineering hooks/gates before related implementation work lands; do not describe an unimplemented gate as passing.

## Task Format Template

Use whichever pattern fits the work breakdown:

### Major task only
- [ ] {{NUMBER}}.{{PARALLEL_MARK}} {{TASK_DESCRIPTION}}
  - {{DETAIL_ITEM_1}} (Include details only when needed. If the task stands alone, omit bullet items.)
  - _Requirements: {{REQUIREMENT_IDS}}_

### Major + Sub-task structure
- [ ] {{MAJOR_NUMBER}}. {{MAJOR_TASK_SUMMARY}}
- [ ] {{MAJOR_NUMBER}}.{{SUB_NUMBER}}{{SUB_PARALLEL_MARK}} {{SUB_TASK_DESCRIPTION}}
  - {{DETAIL_ITEM_1}}
  - {{DETAIL_ITEM_2}}
  - {{OBSERVABLE_COMPLETION_ITEM}} (At least one detail item should state the observable completion condition for this task.)
  - _Boundary: {{COMPONENT_NAMES}}_ (Only for (P) tasks. Omit when scope is obvious.)
  - _Depends: {{TASK_IDS}}_ (Only for non-obvious cross-boundary dependencies. Most tasks omit this.)
  - _Requirements: {{REQUIREMENT_IDS}}_ (IDs only; do not add descriptions or parentheses.)

> **Parallel marker**: Insert ` (P)` immediately after the task number for tasks that can be executed in parallel. Omit the marker when running in `--sequential` mode.
>
> **Optional test coverage**: Use `- [ ]*` only for supplementary coverage beyond mandatory acceptance evidence; never for required wiring, interaction, persistence or artifact checks.

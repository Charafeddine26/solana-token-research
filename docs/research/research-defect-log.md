# Research suite defect log

| ID | Severity | Reproduction | Expected behavior | Resolution and recheck |
|---|---|---|---|---|
| AUD-01 | High | Render a v1 decision with a string version and missing features | Render missing features and reasons | Type-check legacy and current schemas. Independent audit tests exercise six v1 states, legacy, unknown and missing outcomes. |
| AUD-02 | Medium | Audit an already complete finalized record or inspect a running job | Reuse complete evidence and distinguish spend from caps | Corrected cache reuse and ledger display. Reviewer verified fixture HTTP/status and ledger agreement. |
| DISC-01 | High | Send wrong syntactically valid hint before a different correct hint for the same mint | Preserve both for bounded verification | Deduplication now uses the exact mint/signature/curve hint. Test retains both hints and one cohort identity. |
| PIPE-01 | High | Follow a discovery hint through the former CLI | Verify, paginate, materialize and index it | Added durable queue and batch worker. Independently exercised normal, quiet, unsupported, migrated and partial cases. |
| PIPE-02 | High | Interrupt verification after reservation, interrupt history after a page or halt on exhausted allowance | Keep reservations, resume exact frontier and deny unbudgeted requests | Atomic reservations, cached responses, persisted cursors and per-job retry limits. Independently exercised with interruption, 429, timeout and zero allocation. |
| PIPE-03 | High | Interrupt publication, or let a provider halt arrive mid-batch | Retain terminal dispositions and expose partial coverage | Preserve terminal state through publication retries. Provider halts seal history and allow local publication when storage permits. |
| PIPE-04 | Medium | Deny the first history request at budget preflight | Keep assignment separate from actual history attempt | Mark attempt at the first reservation or successful cache reuse. |
| PIPE-05 | Medium | Earlier candidate awaits a second saved hint while a later candidate is ready | Preserve enrollment order within the ingested frame | FIFO verification blocks later verification while other phases proceed. A later segment may reopen an unresolved mint without rewriting prior assignments. |
| RUN-01 | High | Restart supervisor after using one retry, or reregister same batch | Preserve a maximum of three supervised worker starts and the original wall deadline and caps | Persist each child launch reservation before spawn. Immutable registration and deadline are published atomically. |
| SCALE-01 | High | Treat the earlier 1,000-address plan as 1,000 histories | Expose detailed research target and budget trade-off | Proposal now separately prices 1,000 and 100 detailed attempts. |

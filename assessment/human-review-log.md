# Human Review Log

Checks done by a human reviewer on the assessment docs, newest last. Agent mistakes found in review go to [04-agent-failure-log.md](04-agent-failure-log.md) with Caught by `Human review`.

| Date | Reviewer | What was checked | Result |
|---|---|---|---|
| 2026-12-20 | Jacob Walker | V3, V4, V5 citations (CBTRN02C.cbl 403-420) and P5 (547-552) against 03-business-rules.md | Citations exact; logic matches the doc; F1 mechanism confirmed by reading the code. |
| 2026-12-20 | Jacob Walker | 05 F8 recommendation | Changed from plain fail-fast to retry-then-stop paired with F4, plus a quarantine option with a circuit breaker. |
| 2026-12-20 | Jacob Walker | Upstream PR #32 and issue #64 vs findings | Confirmed matches; findings found independently. |
| 2026-12-22 | Jacob Walker | Three stop rules proposed in the [rebuild](rebuild/README.md#where-it-differs-on-purpose): values that are not numbers, a failed account update, wrong-length records or duplicate master keys (as listed there) | Approved as proposed. |

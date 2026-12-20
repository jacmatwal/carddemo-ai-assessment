# Agent Failure Log

Every mistake the agent made, what was actually true, and how it was caught. Append only.

Categories: Hallucinated name · unresolved copybook · misread PIC/data type · missed control-flow path · wrong CICS semantics · wrong JCL/dataset mapping · overconfident inference · broken citation link · count error · other

| # | Date | What was claimed | What is actually true | How it was caught | Category | Prevention next time |
|---|------|------------------|-----------------------|-------------------|----------|----------------------|
| 1 | 2026-12-20 | Draft counts: 18 BMS copybooks in `app/cpy-bms`, 14 EBCDIC sample files | 17 and 13. `find -type f` also counted `.gitkeep` placeholders | Cross-check: `find` count differed from an earlier `ls` listing | count error | Always add `! -name '.*'` to `find` counts; compare against `ls` once |
| 2 | 2026-12-20 | Draft 01-inventory §6: "reject reasons 100–103 and 109" | 109 is set in 2800-UPDATE-ACCOUNT-REC after the post decision, so it never produces a reject record ([CBTRN02C.cbl:210-216](../app/cbl/CBTRN02C.cbl#L210-L216), [554-558](../app/cbl/CBTRN02C.cbl#L554-L558)) | Opened the main loop while checking the citation | missed control-flow path | Trace a flag from where it is SET to where it is TESTED before describing what it does |
| 3 | 2026-12-20 | Draft 02-dependency-map: "TRANSACT is the only file written by both online and batch code" | ACCTDATA is too (online: COACTUPC, COBIL00C; batch: CBTRN02C, CBACT04C) | Re-read the matrix during verification; confirmed with C35 | overconfident inference | Derive "only/all/none" claims from a command over the matrix, not from memory |
| 4 | 2026-12-20 | Draft citations: COADM01C L139, COMEN02Y L24, COADM02Y L24, README L323 | Start lines are L140, L25, L26, L322; the drafts pointed at a blank line, a group header or the next table row | Script printed the first and last cited line of every link | broken citation link | Run the line-text dump on every new doc before the gate, not just the range check |
| 5 | 2026-12-20 | Draft C34 used `grep -l XREFFILE\|CARDXREF\|…` as a cross-check that 11 programs read CARDXREF | That grep returns 14: it also matches 88-level names (COCRDSLC, COCRDUPC) and paragraph names (CBSTM03A), not only file access | Ran the cross-check; result disagreed | count error | A text match is not a file access. Count from SELECT/EXEC CICS evidence or from the cited table |
| 6 | 2026-12-20 | First C35 command (`$i ~ /[WUD]/`) found the online-and-batch writers | The regex matched letters inside CICS names such as `[CUSTDAT]` and returned false writers | Read the command output row by row | count error | Anchor single-letter tokens with non-letter boundaries; check output, not only totals |

# CardDemo Legacy Assessment

Portfolio project: an AI-assisted modernization assessment of AWS CardDemo, an open-source COBOL/CICS/VSAM/JCL mainframe credit card application. The goal is to show the work a sales engineer at a legacy-modernization company does: qualify the system, extract its business rules, scope a first project, prove it with a small rebuild, and package the method as a reusable skill.

Everything produced here will be read by hiring managers. Accuracy beats volume. Short and specific beats long and general.

## Repo layout

This repo is a fork of https://github.com/aws-samples/aws-mainframe-modernization-carddemo.

- `app/` and every other upstream folder – CardDemo source (read-only)
- `assessment/01-inventory.md` – system inventory (Day 1)
- `assessment/02-dependency-map.md` – Mermaid diagrams (Day 1)
- `assessment/03-business-rules.md` – rules catalog for one module (Days 2–3)
- `assessment/04-agent-failure-log.md` – every mistake the agent made and how it was caught (ongoing)
- `assessment/05-scope.md` – short, customer-facing scope for the first project (posting to statement)
- `assessment/05b-build-spec-cbtrn02c.md` – detailed build spec for slice 1, CBTRN02C (Day 4)
- `assessment/rebuild/` – Python rebuild of one module plus parity tests (Days 5–6)
- `assessment/skills/legacy-assessment/SKILL.md` – reusable assessment skill (Day 7)
- `assessment/README.md` – case study (Day 7)
- `.claude/agents/auditor.md` – read-only auditor subagent used by the verification gate

## Ground rules

1. Never edit upstream files. All new work goes under `assessment/`. Exceptions: agent definitions in `.claude/agents/`, this `CLAUDE.md`, and on Day 7 a short banner at the top of the root `README.md` linking to `assessment/README.md`.
2. Every factual claim about the code cites its source as a relative link with line anchors, so it opens the exact lines on GitHub. From a file in `assessment/`, write it like `[EXAMPLE.cbl:120-148](../app/cbl/EXAMPLE.cbl#L120-L148)`. If you can't cite it, don't write it.
3. Keep facts and inferences apart. Label inferences `Inference (High/Med/Low):`.
4. Count, don't estimate. Use shell commands (find, wc, grep) for any number, and list the commands in an appendix at the bottom of the doc.
5. When unsure, write `UNKNOWN` and add it to an Open Questions section. Never guess a program name, field, file or rule.
6. Log mistakes. Whenever I correct you or a check fails, append to `assessment/04-agent-failure-log.md`: date, what was claimed, what is actually true, how it was caught, who caught it (Caught by), category, and how to prevent it next time.
7. Tables over paragraphs. No marketing language.
8. Commit at the end of each step with a clear message and push the working branch. Never push to `main`, never force-push.

## Verification gate (end of every step)

Before reporting a step done:

1. **Self-check**
   - Re-open 5 randomly chosen citations from the doc you just wrote and confirm the cited lines say what the doc claims, and that each link's path and line numbers are correct.
   - Re-run every count command with `python3 -I assessment/scripts/check_appendix.py <doc>`. It runs each command as GitHub renders it and compares the numbers. Every row must be MATCH. Fix or hand-check any REVIEW, ERROR or SKIP row, and say which in the report.
   - Log any failure with Caught by: `Self-check`.
2. **Auditor**
   - After the self-check, run the `auditor` subagent ([.claude/agents/auditor.md](.claude/agents/auditor.md)) on the doc. It is read-only and never fixes anything. It checks every rule in `03-business-rules.md` and 10 random claims in any other doc.
   - Then run `git status` and confirm the auditor changed no files.
   - Log every FAIL in the failure log with Caught by: `Auditor agent`. If, after re-reading the code, you dispute a FAIL, log it anyway, put the evidence in "What is actually true", and let the human decide.
   - For each omission it flags, fix the doc or add an Open Question. Log the omission if it made a claim in the doc false or incomplete.
   - Fix confirmed FAILs, then re-run the self-check.
3. **Report** pass/fail for each check, including the auditor's PASS / FAIL / UNCLEAR counts.

## COBOL reading checklist (common agent mistakes)

- Resolve every `COPY` member before describing a record layout. Field meanings live in the copybooks.
- Read `PIC` clauses carefully: `V` is an implied decimal point, `S` is signed, `COMP-3` is packed decimal.
- Watch for `REDEFINES` (one storage area, several layouts) and 88-level condition names.
- Trace control flow through `PERFORM`, `PERFORM ... THRU`, `GO TO` and `EVALUATE`, not just top to bottom.
- CICS: `LINK` calls and returns, `XCTL` transfers control without returning, `RETURN TRANSID` sets the next transaction. BMS maps define the screens.
- JCL: `DD` statements map a program's logical file names to datasets. Programs starting with `CO` are online (CICS); `CB` are batch.
- VSAM KSDS files have a primary key; alternate indexes (AIX) give other access paths.
- Note when code style changes between programs. CardDemo's style is intentionally inconsistent.

## Failure-log categories

Hallucinated name · unresolved copybook · misread PIC/data type · missed control-flow path · wrong CICS semantics · wrong JCL/dataset mapping · overconfident inference · broken citation link · count error · incomplete claim · internal inconsistency · evidence-tooling defect · repo rule not followed · recommendation revised in review · misread instruction · reviewer wording

Definitions of the last seven: [04-agent-failure-log.md](assessment/04-agent-failure-log.md) header.

Caught by: Self-check · Auditor agent · Human review

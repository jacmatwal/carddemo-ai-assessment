---
name: legacy-assessment
description: Assess a legacy system from its source code and scope a first modernization project. Produces a fit check, an inventory, a business-rules catalog with cited source lines, a comparison against the original program's real output, and a short customer scope. Use when asked to assess, document, extract rules from, or scope the modernization of a legacy codebase (COBOL, mainframe batch, or similar).
---

# Legacy assessment

Work in this order. Each step ends with the [gate](#gate). Stop for a person where marked **STOP**.

| Step | Question | Output |
|---|---|---|
| 1. Fit check | Should we do this at all? | Section 1 of the [scope template](templates/scope.md) |
| 2. Inventory | What is there? | `01-inventory.md` |
| 3. Pick a slice | What do we prove first? | A recommendation |
| 4. Rules | What does it do? | `03-business-rules.md`, from the [rules template](templates/rules-catalog.md) |
| 5. Run the original | Are the rules right? | Saved outputs and a comparison |
| 6. Scope | What are we offering? | `05-scope.md`, from the [scope template](templates/scope.md) |
| 7. Rebuild | Can we match it? | New code and parity tests |

## Before you start

In Claude Code, copy this folder to `.claude/skills/legacy-assessment/` in the project. Paths below are relative to it.

1. Ask where the source is, who owns it, and which folder you may write to. Treat everything else as read-only.
2. Start the failure log from [its template](templates/failure-log.md). Log every mistake from the first day.
3. Set up an auditor: a separate agent with [these instructions](templates/auditor.md) that did not write the documents. In Claude Code, copy the file to `.claude/agents/auditor.md`.
4. For COBOL or mainframe source, read [references/cobol.md](references/cobol.md).

## Rules of evidence

1. Every claim about the code links to the exact lines. If you can't cite it, don't write it.
2. Label anything the lines don't prove: `Inference (High/Med/Low):`.
3. Count with a command. Put the command and its result in an appendix, so anyone can run it again.
4. When you don't know, write `UNKNOWN` and add an open question with who can answer it. Never guess a name.
5. Say where a result was produced. "Confirmed" on a stand-in compiler is not confirmed in production.

## Steps

### 1. Fit check

Fill in section 1 of the scope template with what the customer can tell you. Leave the sizes and the "can be run" row as `UNKNOWN`; steps 2 and 3 fill them in. Look for reasons to say no: the "We stop if" column lists them.

**STOP.** Show the fit check. Continue only if a person agrees.

### 2. Inventory

List programs, shared layouts, jobs, data files, screens and outside interfaces. Record what calls what, and which programs write each file. List what is referenced but missing from the source.

### 3. Pick a slice

Choose one program or job that matters to the business, is small enough to finish, has clear inputs and outputs, and can be run. Say what you rejected and why.

Complete the fit check with the real sizes, and try to run the slice.

**STOP.** A person picks the slice.

### 4. Rules

One row per rule. Trace the control flow, not just the order on the page. For every flag, follow it from where it is set to where it is tested. For every read and write, say what happens on an error.

Then list what the program does *not* check, and any behaviour that looks unintended. Don't call it a defect until someone who owns the business rule agrees.

### 5. Run the original

Your reading of the code can't prove itself. Get independent results: captured production output is best, then a test run on the real platform, then the unmodified program under a compatible compiler.

1. Predict the results from your rules first, and then run and compare.
2. List every stand-in, and every byte left out of the comparison and why.
3. Write small inputs for the rules the sample data never triggers.
4. Make one run fail partway, then rerun it. Check whether anything is processed twice.

### 6. Scope

Two pages at most, for the person who pays. Put detail in a separate build spec. Every unintended behaviour becomes a decision with a default; the usual default is *match the original first, fix it as a separate release*. Give each time estimate a basis, and say what the basis leaves out.

**STOP.** A person approves the scope, and every change in behaviour.

### 7. Rebuild

1. Keep approved fixes behind a switch, off by default.
2. Compare saved output files byte for byte, not values in memory.
3. Compare on random valid data too. Include unsorted input, shared keys, limits, zeros and overflow.
4. Break the rebuild on purpose and check that the tests notice.
5. To check a fix, make the same change in a throwaway copy of the original and compare.
6. Run each approved fix over a whole file and report who gains and who loses.
7. List every difference from the original, including error paths and messages.

## Gate

Run this at the end of every step, before saying it is done. The scripts need Python 3.8 or later and git.

1. `python3 -I .claude/skills/legacy-assessment/scripts/check_counts.py <doc>`: every row must be MATCH. It does not read the body text, so check that the numbers there are the ones in the appendix, next to the right words.
2. `python3 -I .claude/skills/legacy-assessment/scripts/check_links.py <doc>`: no bad links.
3. Open 5 random citations and check that the lines say what the document claims.
4. Run the auditor. Then check that it changed no files.
5. Log every FAIL, fix it, and repeat 1 to 3. If you dispute a FAIL, log the evidence and let a person decide.
6. Search the other documents for statements the new work made false ("not run", "not built", old counts).
7. Report pass, fail and unclear counts, and say what was not checked again after the fixes.

## Where agents go wrong

From the log of the project this method comes from, as of 2026-12-22: 140 agent mistakes, 104 of them caught by the auditor.

| Mistake | Count | What to do |
|---|---|---|
| Leaving something out | 31 | Build lists from a search of the source, not from memory |
| Stating an inference as fact | 30 | Look for "must", "only", "every", "confirmed" and "matches". Can the cited lines prove that word? |
| Wrong counts | 20 | Never write a number without its command |
| Documents contradicting each other | 12 | Search the others after every change |
| Checking tools that gave wrong evidence | 11 | Plant mistakes and confirm the tool finds them. Nothing checked is not a pass |
| Missed control flow | 10 | Trace flags, loop exits and error paths |

Shortening a document brings back old mistakes. When you cut a sentence, check the log for corrections it carried.

Worked example: <https://github.com/jacmatwal/carddemo-ai-assessment/tree/main/assessment>

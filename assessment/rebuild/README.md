# Rebuild: CBTRN02C in Python

[posting.py](posting.py) does the job of [CBTRN02C.cbl](../../app/cbl/CBTRN02C.cbl), the daily transaction posting program. It follows the rules in [03](../03-business-rules.md) and the decisions in [05b §5](../05b-build-spec-cbtrn02c.md#5-decisions-before-build).

## Does it match the original?

Expected results come from the original COBOL, compiled unmodified with GnuCOBOL, except where the row says otherwise.

| Input | Result |
|---|---|
| CardDemo sample, 300 transactions | Same output |
| Three shorter versions of the sample | Same output |
| 15 small cases (C1), most for rules the sample never triggers: missing card, missing account, exactly at the limit, expired account, and so on | Same output |
| 25 random files of valid data, 25,000 transactions, as coded (C2) | Same output |
| The same 25 random files with F1 fixed, against a copy of the COBOL with [the same one-line fix](../oracle/out/cases/f1-fix.diff) | Same output |
| 10 records, some with values too large for their fields ([03b §6.4](../03b-oracle-comparison.md#64-synthetic-records)) | Same, except the sign of one zero (D4, decided in 05b §5) |

"Same output" means the return code, the job log and all four output files, byte for byte. Two things are left out: the clock timestamp (its format is checked) and filler bytes the original never sets.

"The original" always means the program compiled with GnuCOBOL, not a mainframe run.

The [tests](test_posting.py) also break five rules on purpose, one at a time, and check that the comparison notices.

## Try it

From the repo root, with Python 3 and nothing else to install:

| Command | What it shows |
|---|---|
| `python3 assessment/rebuild/demo.py` | F1 on one account, as coded and fixed |
| `python3 assessment/rebuild/test_posting.py` | All tests, using saved output from the original |
| `python3 assessment/rebuild/posting.py --in app/data/ASCII --out /tmp/posted` | One full run. Return code 4 means some transactions were rejected, as in the original |

With GnuCOBOL installed, [run_original.sh](run_original.sh) runs the original on the cases again, and then [random_compare.py](random_compare.py) repeats the random comparison.

## What fixing F1 would change

In the sample, rejections fall from 38 to 23 (C3). 17 more transactions post. 2 that used to post are now rejected, because earlier purchases on the same account are accepted and use up the limit. The switch is `--fix-f1`; it is off by default.

## Where it differs on purpose

| Situation | Original | Rebuild | Decided in |
|---|---|---|---|
| The run stops partway ([:562-578](../../app/cbl/CBTRN02C.cbl#L562-L578)) | Accounts already updated stay updated. Under GnuCOBOL, a corrected rerun that started with an empty transaction file charged all three test customers twice ([stopped run](../oracle/out/cases/duplicate/acctdata.txt), [rerun](../oracle/out/cases/rerun/acctdata.txt)) | Saves nothing, so a rerun charges once | 05b §5, F4 |
| Card or account file can't be read ([:383-391](../../app/cbl/CBTRN02C.cbl#L383-L391), [:395-421](../../app/cbl/CBTRN02C.cbl#L395-L421)) | Not trapped; the record may post unchecked (Inference (Med)) | Stops. Built and tested, but off: retry once, and set the record aside until the third error | 05b §5, F8 |
| Amount is not a number | No check; IBM leaves the result undefined ([03 §3.6](../03-business-rules.md#36-not-validated-absence-confirmed-by-search)) | Stops and names the record | 05b §5 |
| Category code, merchant ID, or a balance or limit on an account being posted is not a number | No check ([03 §3.6](../03-business-rules.md#36-not-validated-absence-confirmed-by-search)) | Stops and names the record | 05b §5, approved after the build |
| Account update fails ([:554-559](../../app/cbl/CBTRN02C.cbl#L554-L559)) | Carries on (E5) | Stops | 05b §5, approved after the build |
| A daily record is not 350 bytes, or a master file has a duplicate key or a record that is too long | The original's file definitions fix the record length ([:65-97](../../app/cbl/CBTRN02C.cbl#L65-L97)), and its keyed files can't hold duplicate keys | Stops | 05b §5, approved after the build |
| Overflow leaves exactly zero | GnuCOBOL writes −0 | Writes +0 | 05b §5, D4 |
| Filler in a new category balance record | Leftover bytes from the last record read (P2) | Spaces | 05b §4 (not compared) |
| A date is not `YYYY-MM-DD` ([:414](../../app/cbl/CBTRN02C.cbl#L414)) | Compared as text | Same, and listed in `odd_dates.txt` | 05b §5 |

## Limits

- Checked against GnuCOBOL, not z/OS.
- Works on text copies of the files, held in memory. It is not connected to VSAM.
- The read-error behaviour is tested with simulated errors. The original's was read from the code, not run. The retry and set-aside options are switched on in code, not from the command line, because these text files never give a read error.
- No file status is retried until operations says which ones are temporary ([03 Open Question 12](../03-business-rules.md#6-open-questions)).

## Appendix – Count commands

Run from the repo root. Inside table cells, `\|` stands for a plain `|`.

| ID | Command | Result |
|---|---|---|
| C1 | `cut -c5-14 assessment/rebuild/cases/rules/dailytran.txt \| sort -u \| wc -l` | 15 |
| C2 | `cat assessment/rebuild/random_compare.txt` (saved output of `random_compare.py`) | 50 runs, 25 as coded and 25 with the fix;  50,000 transactions; 0 runs with a difference |
| C3 | `python3 -I assessment/rebuild/demo.py \| tail -2` | 300 transactions; 38 rejected as coded, 23 with the fix; 17 rejected only as coded, 2 only with the fix |

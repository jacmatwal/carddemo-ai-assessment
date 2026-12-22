# Reading COBOL and mainframe batch

## Code

- Resolve every `COPY` member before describing a record. Field meanings live there.
- `PIC`: `V` is an implied decimal point, `S` is signed, `COMP-3` is packed. In a signed zoned field the last byte normally holds both the last digit and the sign; `SIGN LEADING` or `SEPARATE` changes that.
- `REDEFINES` gives one area several layouts. Level 88 names are conditions, not fields.
- Trace `PERFORM`, `PERFORM ... THRU`, `GO TO`, `EVALUATE` and `ALTER`. `NEXT SENTENCE` jumps past the next full stop, not to the end of the `IF`.
- `PERFORM UNTIL` tests before each pass, unless it says `WITH TEST AFTER`. Work meant for the last record can sit in a branch that never runs.
- `INVALID KEY` covers key errors only. If a `FILE STATUS` field is declared but never tested, other I/O errors can pass unnoticed.
- Without `ON SIZE ERROR`, a result too large for its field loses its high-order digits (for binary fields, the `TRUNC` compiler option also matters). Compare the size of each target with its operands.
- `INITIALIZE` skips `FILLER`, and a record area keeps what was last in it. Expect leftover bytes in output.
- Dates are often compared as text. That works only in year-month-day order.
- Hard-coded table sizes (`OCCURS`) may have no bounds check.

## Jobs

- `DD` names in the JCL map the program's file names to datasets. Check `DISP` and the generation, such as `(+1)`.
- Sort and copy steps hold logic too: filters, reformatting, sort order.
- The schedule is separate from the JCL. Check every scheduler file, and screens that submit jobs.
- Ask what each file must contain when the job starts, and what is left if it stops partway.

## Online (CICS)

- `LINK` returns to the caller. `XCTL` does not. `RETURN TRANSID` names the next transaction.
- Find every online program that writes the files a batch job uses.

## Running it off the mainframe

- GnuCOBOL can run some batch programs unmodified. Set the dialect and the sign format (`-std=ibm`, `-fsign=EBCDIC` for ASCII data with EBCDIC-style signs).
- It is a stand-in. Sort order, uninitialized storage, the sign of zero and invalid data can differ. List them, and confirm on the real compiler.
- A `CALL` to a platform service can be replaced with a stub. A program that reads system control blocks directly can't; use output from the real platform, or a copy with that section removed, and say so.
- Text tools may drop trailing spaces. Check the record length of every captured file.

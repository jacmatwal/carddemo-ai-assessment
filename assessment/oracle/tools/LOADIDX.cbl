       IDENTIFICATION DIVISION.
       PROGRAM-ID. LOADIDX.
      *================================================================*
      * ORACLE LOADER, NOT CARDDEMO CODE.                              *
      * Copies one line-sequential sample file (DD INFILE) into a      *
      * GnuCOBOL indexed file (DD OUTFILE) whose record length and     *
      * keys match the CardDemo program's SELECT and FD. Records are   *
      * copied byte for byte; short lines are padded with spaces.      *
      * Usage: LOADIDX <kind>, kind = XREF | XREFAIX | ACCT | TCATBAL  *
      *        | DISCGRP. Input must be in key order (it is).          *
      *================================================================*
       ENVIRONMENT DIVISION.
       INPUT-OUTPUT SECTION.
       FILE-CONTROL.
           SELECT IN-FILE ASSIGN TO INFILE
                  ORGANIZATION IS LINE SEQUENTIAL
                  FILE STATUS IS IN-STAT.
           SELECT XREF-OUT ASSIGN TO OUTFILE
                  ORGANIZATION IS INDEXED ACCESS MODE IS SEQUENTIAL
                  RECORD KEY IS XREF-KEY
                  FILE STATUS IS OUT-STAT.
           SELECT XAIX-OUT ASSIGN TO OUTFILE
                  ORGANIZATION IS INDEXED ACCESS MODE IS SEQUENTIAL
                  RECORD KEY IS XAIX-KEY
                  ALTERNATE RECORD KEY IS XAIX-ACCT
                  FILE STATUS IS OUT-STAT.
           SELECT ACCT-OUT ASSIGN TO OUTFILE
                  ORGANIZATION IS INDEXED ACCESS MODE IS SEQUENTIAL
                  RECORD KEY IS ACCT-KEY
                  FILE STATUS IS OUT-STAT.
           SELECT TCAT-OUT ASSIGN TO OUTFILE
                  ORGANIZATION IS INDEXED ACCESS MODE IS SEQUENTIAL
                  RECORD KEY IS TCAT-KEY
                  FILE STATUS IS OUT-STAT.
           SELECT DISC-OUT ASSIGN TO OUTFILE
                  ORGANIZATION IS INDEXED ACCESS MODE IS SEQUENTIAL
                  RECORD KEY IS DISC-KEY
                  FILE STATUS IS OUT-STAT.
       DATA DIVISION.
       FILE SECTION.
       FD  IN-FILE.
       01  IN-REC                  PIC X(300).
       FD  XREF-OUT.
       01  XREF-REC.
           05 XREF-KEY             PIC X(16).
           05 FILLER               PIC X(34).
       FD  XAIX-OUT.
       01  XAIX-REC.
           05 XAIX-KEY             PIC X(16).
           05 FILLER               PIC 9(09).
           05 XAIX-ACCT            PIC 9(11).
           05 FILLER               PIC X(14).
       FD  ACCT-OUT.
       01  ACCT-REC.
           05 ACCT-KEY             PIC 9(11).
           05 FILLER               PIC X(289).
       FD  TCAT-OUT.
       01  TCAT-REC.
           05 TCAT-KEY             PIC X(17).
           05 FILLER               PIC X(33).
       FD  DISC-OUT.
       01  DISC-REC.
           05 DISC-KEY             PIC X(16).
           05 FILLER               PIC X(34).
       WORKING-STORAGE SECTION.
       01  IN-STAT                 PIC XX.
       01  OUT-STAT                PIC XX.
       01  KIND                    PIC X(10).
       01  N-IN                    PIC 9(7) VALUE 0.
       01  N-OUT                   PIC 9(7) VALUE 0.
       PROCEDURE DIVISION.
           ACCEPT KIND FROM ARGUMENT-VALUE
           OPEN INPUT IN-FILE
           EVALUATE KIND
             WHEN 'XREF'    OPEN OUTPUT XREF-OUT
             WHEN 'XREFAIX' OPEN OUTPUT XAIX-OUT
             WHEN 'ACCT'    OPEN OUTPUT ACCT-OUT
             WHEN 'TCATBAL' OPEN OUTPUT TCAT-OUT
             WHEN 'DISCGRP' OPEN OUTPUT DISC-OUT
             WHEN OTHER
               DISPLAY 'LOADIDX: UNKNOWN KIND ' KIND
               MOVE 16 TO RETURN-CODE
               STOP RUN
           END-EVALUATE
           IF IN-STAT NOT = '00' OR OUT-STAT NOT = '00'
              DISPLAY 'LOADIDX: OPEN FAILED ' IN-STAT ' ' OUT-STAT
              MOVE 16 TO RETURN-CODE
              STOP RUN
           END-IF
           PERFORM UNTIL IN-STAT NOT = '00'
              MOVE SPACES TO IN-REC
              READ IN-FILE
              IF IN-STAT = '00'
                 ADD 1 TO N-IN
                 EVALUATE KIND
                   WHEN 'XREF'    WRITE XREF-REC FROM IN-REC
                   WHEN 'XREFAIX' WRITE XAIX-REC FROM IN-REC
                   WHEN 'ACCT'    WRITE ACCT-REC FROM IN-REC
                   WHEN 'TCATBAL' WRITE TCAT-REC FROM IN-REC
                   WHEN 'DISCGRP' WRITE DISC-REC FROM IN-REC
                 END-EVALUATE
                 IF OUT-STAT = '00'
                    ADD 1 TO N-OUT
                 ELSE
                    DISPLAY 'LOADIDX: WRITE STATUS ' OUT-STAT
                            ' AT RECORD ' N-IN
                    MOVE 16 TO RETURN-CODE
                 END-IF
              END-IF
           END-PERFORM
           CLOSE IN-FILE
           EVALUATE KIND
             WHEN 'XREF'    CLOSE XREF-OUT
             WHEN 'XREFAIX' CLOSE XAIX-OUT
             WHEN 'ACCT'    CLOSE ACCT-OUT
             WHEN 'TCATBAL' CLOSE TCAT-OUT
             WHEN 'DISCGRP' CLOSE DISC-OUT
           END-EVALUATE
           DISPLAY 'LOADIDX ' KIND ' READ ' N-IN ' WRITTEN ' N-OUT
           STOP RUN.

       IDENTIFICATION DIVISION.
       PROGRAM-ID. DUMPIDX.
      *================================================================*
      * ORACLE CAPTURE TOOL, NOT CARDDEMO CODE.                        *
      * Reads a GnuCOBOL indexed file (DD INFILE) in primary-key order *
      * and writes each record, byte for byte, as one line of a        *
      * line-sequential text file (DD OUTFILE). Each line has the      *
      * record's own length (ACCT 300, TCATBAL 50, TRAN 350) only when *
      * run with COB_LS_FIXED=TRUE; without it GnuCOBOL drops trailing *
      * spaces.                                                        *
      * Usage: DUMPIDX <kind>, kind = ACCT | TCATBAL | TRAN.           *
      *================================================================*
       ENVIRONMENT DIVISION.
       INPUT-OUTPUT SECTION.
       FILE-CONTROL.
           SELECT ACCT-IN ASSIGN TO INFILE
                  ORGANIZATION IS INDEXED ACCESS MODE IS SEQUENTIAL
                  RECORD KEY IS ACCT-KEY
                  FILE STATUS IS IN-STAT.
           SELECT TCAT-IN ASSIGN TO INFILE
                  ORGANIZATION IS INDEXED ACCESS MODE IS SEQUENTIAL
                  RECORD KEY IS TCAT-KEY
                  FILE STATUS IS IN-STAT.
           SELECT TRAN-IN ASSIGN TO INFILE
                  ORGANIZATION IS INDEXED ACCESS MODE IS SEQUENTIAL
                  RECORD KEY IS TRAN-KEY
                  FILE STATUS IS IN-STAT.
           SELECT OUT-FILE ASSIGN TO OUTFILE
                  ORGANIZATION IS LINE SEQUENTIAL
                  FILE STATUS IS OUT-STAT.
       DATA DIVISION.
       FILE SECTION.
       FD  ACCT-IN.
       01  ACCT-REC.
           05 ACCT-KEY             PIC 9(11).
           05 FILLER               PIC X(289).
       FD  TCAT-IN.
       01  TCAT-REC.
           05 TCAT-KEY             PIC X(17).
           05 FILLER               PIC X(33).
       FD  TRAN-IN.
       01  TRAN-REC.
           05 TRAN-KEY             PIC X(16).
           05 FILLER               PIC X(334).
       FD  OUT-FILE
           RECORD VARYING IN SIZE FROM 1 TO 350 CHARACTERS
           DEPENDING ON WS-LEN.
       01  OUT-REC                 PIC X(350).
       WORKING-STORAGE SECTION.
       01  IN-STAT                 PIC XX.
       01  OUT-STAT                PIC XX.
       01  KIND                    PIC X(10).
       01  N-OUT                   PIC 9(7) VALUE 0.
       01  WS-LEN                  PIC 9(3).
       PROCEDURE DIVISION.
           ACCEPT KIND FROM ARGUMENT-VALUE
           OPEN OUTPUT OUT-FILE
           EVALUATE KIND
             WHEN 'ACCT'    OPEN INPUT ACCT-IN
                            MOVE 300 TO WS-LEN
             WHEN 'TCATBAL' OPEN INPUT TCAT-IN
                            MOVE 50 TO WS-LEN
             WHEN 'TRAN'    OPEN INPUT TRAN-IN
                            MOVE 350 TO WS-LEN
             WHEN OTHER
               DISPLAY 'DUMPIDX: UNKNOWN KIND ' KIND
               MOVE 16 TO RETURN-CODE
               STOP RUN
           END-EVALUATE
           IF IN-STAT NOT = '00'
              DISPLAY 'DUMPIDX: OPEN FAILED ' IN-STAT
              MOVE 16 TO RETURN-CODE
              STOP RUN
           END-IF
           PERFORM UNTIL IN-STAT NOT = '00'
              EVALUATE KIND
                WHEN 'ACCT'    READ ACCT-IN NEXT
                               MOVE ACCT-REC TO OUT-REC
                WHEN 'TCATBAL' READ TCAT-IN NEXT
                               MOVE TCAT-REC TO OUT-REC
                WHEN 'TRAN'    READ TRAN-IN NEXT
                               MOVE TRAN-REC TO OUT-REC
              END-EVALUATE
              IF IN-STAT = '00'
                 WRITE OUT-REC
                 ADD 1 TO N-OUT
              END-IF
           END-PERFORM
           EVALUATE KIND
             WHEN 'ACCT'    CLOSE ACCT-IN
             WHEN 'TCATBAL' CLOSE TCAT-IN
             WHEN 'TRAN'    CLOSE TRAN-IN
           END-EVALUATE
           CLOSE OUT-FILE
           DISPLAY 'DUMPIDX ' KIND ' RECORDS ' N-OUT
           STOP RUN.

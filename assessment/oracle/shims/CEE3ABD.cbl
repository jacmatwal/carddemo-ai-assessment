       IDENTIFICATION DIVISION.
       PROGRAM-ID. CEE3ABD.
      *================================================================*
      * ORACLE SHIM, NOT CARDDEMO CODE.                                *
      * Stands in for the z/OS Language Environment service CEE3ABD,  *
      * which ends the job step with a user abend. GnuCOBOL has no LE. *
      * The shim prints the abend code and stops the run unit with    *
      * RETURN-CODE = abend code. The OS exit status is that value     *
      * modulo 256 (999 shows as 231).                                 *
      *================================================================*
       DATA DIVISION.
       LINKAGE SECTION.
       01  ABCODE                  PIC S9(9) BINARY.
       01  TIMING                  PIC S9(9) BINARY.
       PROCEDURE DIVISION USING ABCODE TIMING.
           DISPLAY 'CEE3ABD SHIM: USER ABEND U' ABCODE
                   ' TIMING ' TIMING
           MOVE ABCODE TO RETURN-CODE
           STOP RUN.

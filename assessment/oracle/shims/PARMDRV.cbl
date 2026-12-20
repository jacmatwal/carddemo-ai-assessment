       IDENTIFICATION DIVISION.
       PROGRAM-ID. PARMDRV.
      *================================================================*
      * ORACLE SHIM, NOT CARDDEMO CODE. Used for CBACT04C only.        *
      * Stands in for JCL "EXEC PGM=<program>,PARM='<text>'". On z/OS  *
      * the system passes the PARM to the main program as a halfword   *
      * length followed by the text (INTCALC.jcl:22 passes 2022071800).*
      * GnuCOBOL cannot pass a PARM to a main program, so this driver  *
      * builds the same area and CALLs the unmodified program.         *
      * Usage: PARMDRV <program> <parm text>                           *
      *================================================================*
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01  PGM-NAME                PIC X(08).
       01  PARM-TEXT               PIC X(100).
       01  EXTERNAL-PARMS.
           05  PARM-LENGTH         PIC S9(04) COMP.
           05  PARM-DATA           PIC X(100).
       PROCEDURE DIVISION.
           ACCEPT PGM-NAME  FROM ARGUMENT-VALUE
           ACCEPT PARM-TEXT FROM ARGUMENT-VALUE
           MOVE PARM-TEXT TO PARM-DATA
           MOVE FUNCTION LENGTH(FUNCTION TRIM(PARM-TEXT TRAILING))
             TO PARM-LENGTH
           CALL PGM-NAME USING EXTERNAL-PARMS
           STOP RUN.

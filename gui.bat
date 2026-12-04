@ECHO OFF

TITLE QC User Interface Server

call C:\Users\Administrator\anaconda3\condabin\activate.bat explorisQC
python C:\repos\lcms-qc\gui.py

pause
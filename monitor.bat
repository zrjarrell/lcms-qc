@ECHO OFF

TITLE QC Postmasters

call C:\Users\Administrator\anaconda3\condabin\activate.bat explorisQC
python C:\repos\lcms-qc\monitoring.py

pause
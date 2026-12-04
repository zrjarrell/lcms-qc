@ECHO OFF

TITLE QC Observer

call C:\Users\Administrator\anaconda3\condabin\activate.bat explorisQC
python C:\repos\lcms-qc\exploris_observer.py

pause
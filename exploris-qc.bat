@ECHO OFF

start cmd /c "C:\repos\lcms-qc\monitor.bat"

call C:\Users\Administrator\anaconda3\condabin\activate.bat explorisQC
python C:\repos\lcms-qc\exploris_observer.py

pause

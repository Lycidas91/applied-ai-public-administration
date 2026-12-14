@echo off
setlocal
pushd "%~dp0" || exit /b 1
echo Phase 2 - Pruefung der Originaldateien von Experiment 01
echo Bitte bei Nachfrage den bisherigen Projektordner oder den Originalordner
echo 01-flood-hazard-map-classification mit data und results auswaehlen.
echo Es werden keine Daten hochgeladen und keine Modelle trainiert.
set "PYTHON=python"
if exist "..\01-flood-hazard-map-classification\.venv\Scripts\python.exe" set "PYTHON=..\01-flood-hazard-map-classification\.venv\Scripts\python.exe"
if exist ".venv\Scripts\python.exe" set "PYTHON=.venv\Scripts\python.exe"
"%PYTHON%" -m src.preflight --choose --report
set "RESULT=%ERRORLEVEL%"
echo.
if "%RESULT%"=="0" (echo Erfolgreich. Alle drei Modelle wurden geprueft.) else (echo Pruefung nicht abgeschlossen. Bitte die Meldungen oben beachten.)
if exist "results\local\*.json" echo Aktueller Bericht bei erfolgreichem Schreiben in results\local.
popd
pause
exit /b %RESULT%

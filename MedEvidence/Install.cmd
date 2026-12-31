@echo off
setlocal
set "TARGET=%LOCALAPPDATA%\MedEvidence-1.0.0"
if not exist "%~dp0MedEvidence\MedEvidence.exe" goto fail
if exist "%TARGET%" goto exists
robocopy "%~dp0MedEvidence" "%TARGET%" /E /XJ /R:1 /W:1 /NFL /NDL
if errorlevel 8 goto fail
powershell.exe -NoProfile -NonInteractive -Command "$s=New-Object -ComObject WScript.Shell; $p=Join-Path ([Environment]::GetFolderPath('Desktop')) 'MedEvidence 1.0.0.lnk'; if(!(Test-Path -LiteralPath $p)){ $l=$s.CreateShortcut($p); $l.TargetPath=Join-Path $env:TARGET 'MedEvidence.exe'; $l.WorkingDirectory=$env:TARGET; $l.Save() }"
if errorlevel 1 goto shortcutFailed
echo Installed in "%TARGET%". Run MedEvidence.exe to begin.
pause
exit /b 0
:shortcutFailed
echo Installed in "%TARGET%" but desktop shortcut could not be created.
echo Start MedEvidence.exe directly.
pause
exit /b 2
:exists
echo Existing installation preserved at "%TARGET%".
pause
exit /b 1
:fail
echo Installation failed. Extract the complete ZIP to a local folder first.
pause
exit /b 1

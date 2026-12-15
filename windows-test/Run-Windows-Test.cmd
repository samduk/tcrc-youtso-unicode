@echo off
setlocal
set "TCRC_TEST_SCRIPT=%~dp0Test-TCRC-Windows.ps1"
powershell.exe -NoProfile -Command ^
  "$ErrorActionPreference = 'Stop'; $argsLine = '-NoProfile -ExecutionPolicy Bypass -File ' + [char]34 + $env:TCRC_TEST_SCRIPT + [char]34 + ' -KeepInstalled'; $child = Start-Process powershell.exe -Verb RunAs -Wait -PassThru -ArgumentList $argsLine; exit $child.ExitCode"
set "result=%errorlevel%"
if "%result%"=="0" (
  echo Automated checks passed. Continue with the manual checks in README.txt.
) else (
  echo Windows checks failed. Run Test-TCRC-Windows.ps1 in Administrator PowerShell for details.
)
pause
exit /b %result%

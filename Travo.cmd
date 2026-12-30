@echo off
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
title Toyota Hilux Camper ^| SnowRunner ^| 5.12.4
echo.
echo    TOYOTA HILUX CAMPER    /    5.12.4    /    WINDOWS x64
echo    Original Hilux 2026 by CarlosTrevino    ^|    mod.io 5690570
echo.
set "TOOLS=.runtime-31411-np260"
set "WHEEL=https://files.pythonhosted.org/packages/48/1d/aeee1f52708337ff427aefb5b69e9eb32f78c03cae4bfdaa6c3740fe0d0a/numpy-2.6.0-cp314-cp314-win_amd64.whl"
set "EMBED=https://www.python.org/ftp/python/3.14.11/python-3.14.11-embed-amd64.zip"
set "NP_SHA=5b527e3b2b601d6c9cd38ff18bdc06c8a78f22d79f2c691044d0e21302c57774"
set "PY_SHA=52b9775fe08eb7344068fb2ea161482cd78fdccbbe921603271cd60aaaec5964"
if exist "%TOOLS%\ready.txt" goto menu
echo    This first run downloads portable Python 3.14.11 and NumPy 2.6.0
echo    from python.org and files.pythonhosted.org into this folder.
echo    No administrator access or system-wide installation is needed.
echo.
"%SystemRoot%\System32\choice.exe" /C YN /N /M "   Download and verify these two packages? [Y/N] "
if errorlevel 2 goto cancel
if not errorlevel 1 goto cancel
if exist "%TOOLS%" (
  echo    Incomplete runtime. Extract this release into a new empty folder.
  goto error
)
mkdir "%TOOLS%" || goto error
call :fetch "%EMBED%" "python.zip" "%PY_SHA%" || goto error
call :fetch "%WHEEL%" "numpy.zip" "%NP_SHA%" || goto error
"%TOOLS%\python.exe" -I -B -c "import sys,numpy; sys.exit(0 if numpy.__version__=='2.6.0' else 1)" || goto error
echo Verified portable runtime>"%TOOLS%\ready.txt"
:menu
"%TOOLS%\python.exe" -I -B -X utf8 "travo\install.py" menu
if errorlevel 1 goto error
echo.
pause
:cancel
popd
exit /b 0
:fetch
echo    Downloading %~2 ...
set "ARCHIVE=%TOOLS%\%~2"
set "EXPECTED=%~3"
"%SystemRoot%\System32\curl.exe" --proto "=https" --proto-redir "=https" -fLsS --retry 2 -o "%ARCHIVE%" "%~1" || exit /b 1
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoLogo -NoProfile -NonInteractive -Command "$ErrorActionPreference='Stop'; $hash=[Security.Cryptography.SHA256]::Create(); $bytes=[IO.File]::ReadAllBytes($env:ARCHIVE); if([BitConverter]::ToString($hash.ComputeHash($bytes)).Replace('-','') -ne $env:EXPECTED){throw 'SHA-256 mismatch'}" || exit /b 1
"%SystemRoot%\System32\tar.exe" -xf "%ARCHIVE%" -C "%TOOLS%" || exit /b 1
exit /b 0
:error
echo.
echo    Setup stopped. Check the message above and see README.md for help.
pause
popd
exit /b 1

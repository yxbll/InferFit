@echo off
setlocal DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
if exist "InferFit.exe" (
    start "" "InferFit.exe" %*
    popd
    exit /b 0
)
python -X utf8 "InferFit-Auto.pyz" studio %*
set "RC=%ERRORLEVEL%"
popd
if not "%RC%"=="0" pause
exit /b %RC%

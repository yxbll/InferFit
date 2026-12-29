@echo off
setlocal DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
python -X utf8 "InferFit-Auto.pyz" desktop %*
set "RC=%ERRORLEVEL%"
popd
if not "%RC%"=="0" pause
exit /b %RC%

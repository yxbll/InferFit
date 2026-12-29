@echo off
setlocal DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
python -X utf8 "InferFit-Auto.pyz" remote memory --profile "profile.local.json" %*
set "RC=%ERRORLEVEL%"
popd
pause
exit /b %RC%

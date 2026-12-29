@echo off
setlocal DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
echo Strata will restart several times. Close other requests before running.
python -X utf8 "InferFit-Auto.pyz" remote experts --profile "profile.local.json" %*
set "RC=%ERRORLEVEL%"
popd
pause
exit /b %RC%

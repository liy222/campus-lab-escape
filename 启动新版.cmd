@echo off
setlocal EnableExtensions DisableDelayedExpansion
chcp 65001 >nul
pushd "%~dp0" || exit /b 1
set "PYTHONUTF8=1"
set "PY_ARGS="
set "PY_CMD=%CAMPUS_PYTHON%"

rem Optional per-checkout interpreter, never committed or applied system-wide.
if not defined PY_CMD if exist ".campus-python.local" set /p "PY_CMD="<".campus-python.local"
if not defined PY_CMD if defined VIRTUAL_ENV if exist "%VIRTUAL_ENV%\Scripts\python.exe" set "PY_CMD=%VIRTUAL_ENV%\Scripts\python.exe"
if not defined PY_CMD if defined CONDA_PREFIX if exist "%CONDA_PREFIX%\python.exe" set "PY_CMD=%CONDA_PREFIX%\python.exe"
if not defined PY_CMD if exist ".venv\Scripts\python.exe" set "PY_CMD=.venv\Scripts\python.exe"
if not defined PY_CMD if exist ".venv-review\Scripts\python.exe" set "PY_CMD=.venv-review\Scripts\python.exe"
if defined PY_CMD goto check
where.exe python.exe >nul 2>nul
if not errorlevel 1 set "PY_CMD=python.exe"
if defined PY_CMD goto check
where.exe py.exe >nul 2>nul
if errorlevel 1 goto missing
set "PY_CMD=py.exe"
set "PY_ARGS=-3"

:check
"%PY_CMD%" %PY_ARGS% -B -c "import fastapi, uvicorn" >nul 2>nul
if errorlevel 1 goto missing
if not exist "frontend\dist-v5\index.html" goto build
"%PY_CMD%" %PY_ARGS% -B -X utf8 -m scripts.run_v5 --open-browser
set "RUN_EXIT=%ERRORLEVEL%"
if not "%RUN_EXIT%"=="0" goto failed
popd
exit /b 0

:missing
echo [错误] 无法使用当前 Python，或未安装 fastapi 和 uvicorn。
echo 请按 README.md 的本地运行步骤安装 backend\requirements.lock.txt 中的依赖。
echo 已有可用环境时，可用 CAMPUS_PYTHON 指定 python.exe 的完整路径。
goto failed

:build
echo [错误] 找不到新版游戏页面。请先按 README.md 的本地运行步骤构建 V5 前端。

:failed
pause
popd
exit /b 1

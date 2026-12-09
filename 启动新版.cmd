@echo off
setlocal EnableDelayedExpansion
chcp 65001 >nul
pushd "%~dp0"
set "PYTHONUTF8=1"
set "GAMEPLAY_VERSION=v5"
set "SQLITE_PATH=./data/game-v5.sqlite"

set "PY_CMD="
set "PY_ARGS="

if defined CAMPUS_PYTHON (
  if exist "%CAMPUS_PYTHON%" (
    set "PY_CMD=%CAMPUS_PYTHON%"
  )
)

if not defined PY_CMD if defined VIRTUAL_ENV (
  if exist "%VIRTUAL_ENV%\Scripts\python.exe" set "PY_CMD=%VIRTUAL_ENV%\Scripts\python.exe"
)

if not defined PY_CMD if defined CONDA_PREFIX (
  if exist "%CONDA_PREFIX%\python.exe" set "PY_CMD=%CONDA_PREFIX%\python.exe"
)

if not defined PY_CMD if exist "%~dp0.venv\Scripts\python.exe" (
  set "PY_CMD=%~dp0.venv\Scripts\python.exe"
)

if not defined PY_CMD (
  where python >nul 2>nul
  if !ERRORLEVEL! EQU 0 set "PY_CMD=python"
)

if not defined PY_CMD (
  where py >nul 2>nul
  if !ERRORLEVEL! EQU 0 (
    set "PY_CMD=py"
    set "PY_ARGS=-3"
  )
)

if not defined PY_CMD (
  echo [ERROR] 未找到可用的 Python 3.11+ 解释器。
  echo 请先安装 Python 并安装后端依赖（pip install -r backend\requirements.txt），
  echo 或在环境变量 CAMPUS_PYTHON 中指定您的 python.exe 路径后重试。
  pause
  popd
  exit /b 1
)

if defined PY_ARGS (
  "%PY_CMD%" %PY_ARGS% -c "import fastapi, uvicorn" >nul 2>nul
) else (
  "%PY_CMD%" -c "import fastapi, uvicorn" >nul 2>nul
)
if errorlevel 1 (
  echo [ERROR] 已检测到 Python（%PY_CMD%），但缺少运行依赖 fastapi / uvicorn。
  echo 请先激活对应虚拟环境，或执行：pip install -r backend\requirements.txt
  echo 也可以通过设置环境变量 CAMPUS_PYTHON 指向已安装依赖的 python.exe。
  pause
  popd
  exit /b 1
)

if defined PY_ARGS (
  "%PY_CMD%" %PY_ARGS% -B -X utf8 -m scripts.run_v5 --open-browser
) else (
  "%PY_CMD%" -B -X utf8 -m scripts.run_v5 --open-browser
)
set "RUN_EXIT=%ERRORLEVEL%"
if not "%RUN_EXIT%"=="0" (
  echo V5 launcher exited with code %RUN_EXIT%.
  pause
)
popd
exit /b %RUN_EXIT%

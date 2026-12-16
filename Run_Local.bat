@echo off
setlocal
cd /d "%~dp0" || goto fail
set "PATH=%SystemRoot%\System32;%SystemRoot%\System32\WindowsPowerShell\v1.0;%PATH%"
set "PYTHONHOME="
set "PYTHONPATH="
set "PYTHONNOUSERSITE=1"
set "ENVROOT=%LOCALAPPDATA%\PO_Pulse\runtime312"
set "PY=%ENVROOT%\Scripts\python.exe"
if not exist "app.py" goto extract
if not exist "requirements.txt" goto extract
echo [1/3] Preparing a separate Python 3.12 environment...
if exist "%PY%" goto verify
if exist "%ENVROOT%\python.exe" goto condaenv
py -3.12 -c "import struct,sys;sys.exit(struct.calcsize('P')!=8)" >nul 2>&1
if errorlevel 1 goto checkpath
py -3.12 -m venv "%ENVROOT%"
if errorlevel 1 goto fail
goto verify
:checkpath
python -c "import struct,sys;sys.exit(sys.version_info[:2]!=(3,12) or struct.calcsize('P')!=8)" >nul 2>&1
if errorlevel 1 goto findconda
python -m venv "%ENVROOT%"
if errorlevel 1 goto fail
goto verify
:findconda
set "CONDA_CMD="
if defined CONDA_EXE if exist "%CONDA_EXE%" set "CONDA_CMD=%CONDA_EXE%"
for %%F in ("%USERPROFILE%\anaconda3\Scripts\conda.exe" "%USERPROFILE%\miniconda3\Scripts\conda.exe" "%ProgramData%\anaconda3\Scripts\conda.exe" "%ProgramData%\miniconda3\Scripts\conda.exe") do if not defined CONDA_CMD if exist "%%~F" set "CONDA_CMD=%%~F"
if not defined CONDA_CMD for /f "delims=" %%F in ('where conda.exe 2^>nul') do if not defined CONDA_CMD set "CONDA_CMD=%%F"
if defined CONDA_CMD goto create
where conda.bat >nul 2>&1
if errorlevel 1 goto missing
set "CONDA_CMD=conda.bat"
:create
echo Downloading Python 3.12 using Conda. This can take several minutes.
call "%CONDA_CMD%" create --prefix "%ENVROOT%" python=3.12 pip -y
if errorlevel 1 goto fail
:condaenv
set "PY=%ENVROOT%\python.exe"
set "PATH=%ENVROOT%;%ENVROOT%\Library\bin;%ENVROOT%\Scripts;%PATH%"
:verify
"%PY%" -c "import sys,struct; print(sys.version); sys.exit(sys.version_info[:2]!=(3,12) or struct.calcsize('P')!=8)"
if errorlevel 1 goto fail
echo [2/3] Checking prebuilt packages...
"%PY%" -m pip install --disable-pip-version-check --only-binary=:all: -r requirements.txt
if errorlevel 1 goto fail
"%PY%" -c "import streamlit,pandas,openpyxl,reportlab,engine,report"
if errorlevel 1 goto fail
echo [3/3] Opening PO Pulse. Keep this window open. Stop with Ctrl+C.
"%PY%" -m streamlit run app.py --server.address 127.0.0.1 --server.headless false --browser.serverAddress localhost
if errorlevel 1 goto fail
exit /b 0
:missing
echo Cannot find 64-bit Python 3.12 or Conda. Try running Run_Local.bat from Anaconda Prompt.
goto fail
:extract
echo Extract all files from the ZIP before opening Run_Local.bat.
:fail
echo Setup stopped. Keep this window open to read the error above.
pause
exit /b 1

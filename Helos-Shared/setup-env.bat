@echo off
REM Ilium/Helos Shared Environment Setup
REM This script configures the environment to use the shared installed programs

REM Set the shared programs root
set "HELIOS_SHARED_ROOT=%~dp0.."
set "INSTALLED_PROGRAMS=%HELIOS_SHARED_ROOT%\InstalledPrograms"

REM Add Ilium programs to PATH (Node.js, miniconda/python, hermes)
set "PATH=%INSTALLED_PROGRAMS%\nodejs;%INSTALLED_PROGRAMS%\miniconda3;%INSTALLED_PROGRAMS%\miniconda3\Scripts;%INSTALLED_PROGRAMS%\miniconda3\Library\bin;%PATH%"

REM Verify installations
node --version
python --version
hermes --version

REM Set Ilium-specific environment variables
set "ILIUM_HOME=%~dp0.."
set "HELOS_HOME=%ILIUM_HOME%\helos"

REM Display environment info
echo.
echo ========================================================
echo Ilium/Helos Development Environment
echo ========================================================
echo ILIUM_HOME: %ILIUM_HOME%
echo HELOS_HOME: %HELOS_HOME%
echo NODE_PATH: %INSTALLED_PROGRAMS%\nodejs
echo CONDA_PATH: %INSTALLED_PROGRAMS%\miniconda3
echo.
echo Environment configured successfully.
echo Use 'hermes' for Hermes or 'python -m helos' for Helos kernel.
echo.
cmd /k

@echo off
cd /d "%~dp0"
if not exist .runtime\sdk\boto3\__init__.py (
 python -m pip install --target .runtime\sdk -r requirements.txt
 if errorlevel 1 goto failed
)
set "PYTHONPATH=%CD%\.runtime\sdk"
python aws_local.py --open
if errorlevel 1 goto failed
exit /b
:failed
pause

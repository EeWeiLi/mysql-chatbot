@echo off
cls
echo =======================================
echo      Welcome to Flask Application 
echo =======================================
echo.

:: Activate Conda environment
echo Loading Application...
::CALL virtual_logic_env\Scripts\activate

echo.
echo Application loaded successfully!
echo Starting Flask application...
echo.

:: Run Application
python application\\tkinter_app.py

pause
@echo off
rem Windows shim: "make eval" from cmd, or ".\make eval" from PowerShell. Uses GNU make if installed, else MinGW's.
where make.exe >nul 2>nul && (make.exe %* & exit /b)
where mingw32-make.exe >nul 2>nul && (mingw32-make.exe %* & exit /b)
echo GNU make not found. Install it (e.g. "choco install make" as admin) or run: .venv\Scripts\python -m autorag.evaluate
exit /b 1

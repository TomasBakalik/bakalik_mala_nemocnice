@echo off
cd /d "%~dp0.."
python -m PyInstaller --onedir --console --contents-directory . --name HospitalPlanner --add-data "config:config" windows_launcher.py
pause
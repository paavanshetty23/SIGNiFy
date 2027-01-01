@echo off
rem Double-click to download and convert the second batch of signs. Safe to run again after a stop.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0convert_new_signs.ps1" -Count 400 -Name everyday-2 -Source dictionary
pause

@echo off
rem Double-click this file. Windows asks for administrator rights, then
rem install.ps1 (in this same folder) installs Show Wizard Remote.
powershell -NoProfile -ExecutionPolicy Bypass -Command "Start-Process powershell -Verb RunAs -ArgumentList '-NoProfile -ExecutionPolicy Bypass -NoExit -File \"%~dp0install.ps1\"'"

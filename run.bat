@echo off
cd /d "%~dp0App"
"%~dp0venvapp\Scripts\streamlit.exe" run App.py

@echo off
setlocal
if not exist .venv\Scripts\activate.bat (
  echo Virtual environment missing. Run setup_windows.bat first.
  pause
  exit /b 1
)
call .venv\Scripts\activate.bat
streamlit run app.py

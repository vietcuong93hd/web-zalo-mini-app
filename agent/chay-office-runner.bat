@echo off
rem Bat cau noi chat Van phong AI. Dong cua so nay thi chat tren web tam dung.
cd /d "%~dp0"
:loop
python office_runner.py
timeout /t 10 /nobreak >nul
goto loop

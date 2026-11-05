@echo off
title zalo-tool
cd /d "%~dp0"
rem Chạy zalo-tool, tự bật lại sau 10 giây nếu bị tắt/lỗi. Đóng cửa sổ này là tắt hẳn.
:loop
echo [%date% %time%] Khoi dong zalo-tool...
call npm.cmd start
echo [%date% %time%] zalo-tool da dung, bat lai sau 10 giay...
timeout /t 10 /nobreak >nul
goto loop

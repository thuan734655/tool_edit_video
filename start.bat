@echo off
echo ========================================
echo        AI Video Editor - Khởi động
echo ========================================
echo.

REM Kiểm tra virtual environment
if not exist venv (
    echo LỖI: Virtual environment chưa được tạo!
    echo Vui lòng chạy install.bat trước
    pause
    exit /b 1
)

REM Kích hoạt virtual environment
echo Kích hoạt virtual environment...
call venv\Scripts\activate.bat

REM Kiểm tra dependencies
echo Kiểm tra dependencies...
python -c "import flask, whisper, torch" 2>nul
if errorlevel 1 (
    echo LỖI: Một số package chưa được cài đặt!
    echo Vui lòng chạy install.bat để cài đặt
    pause
    exit /b 1
)

echo.
echo ✓ Tất cả dependencies đã sẵn sàng
echo ✓ Đang khởi động server...
echo.
echo Mở trình duyệt tại: http://localhost:5000
echo Nhấn Ctrl+C để dừng server
echo.

REM Khởi động Flask app
python app.py

pause 
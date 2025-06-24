@echo off
echo ========================================
echo     AI Video Editor - Cài đặt tự động
echo ========================================
echo.

REM Kiểm tra Python
echo [1/5] Kiểm tra Python...
python --version >nul 2>&1
if errorlevel 1 (
    echo CẢNH BÁO: Python chưa được cài đặt!
    echo Vui lòng tải Python từ: https://python.org
    pause
    exit /b 1
)
echo ✓ Python đã được cài đặt

REM Tạo virtual environment
echo.
echo [2/5] Tạo virtual environment...
if not exist venv (
    python -m venv venv
    echo ✓ Virtual environment đã tạo
) else (
    echo ✓ Virtual environment đã tồn tại
)

REM Kích hoạt virtual environment
echo.
echo [3/5] Kích hoạt virtual environment...
call venv\Scripts\activate.bat

REM Cài đặt dependencies
echo.
echo [4/5] Cài đặt Python packages...
pip install -r requirements.txt
if errorlevel 1 (
    echo LỖI: Không thể cài đặt packages!
    pause
    exit /b 1
)
echo ✓ Packages đã được cài đặt

REM Kiểm tra FFmpeg
echo.
echo [5/5] Kiểm tra FFmpeg...
ffmpeg -version >nul 2>&1
if errorlevel 1 (
    echo CẢNH BÁO: FFmpeg chưa được cài đặt!
    echo Vui lòng:
    echo 1. Tải FFmpeg từ: https://ffmpeg.org/download.html
    echo 2. Giải nén và thêm vào PATH
    echo 3. Khởi động lại Command Prompt
) else (
    echo ✓ FFmpeg đã được cài đặt
)

echo.
echo ========================================
echo            CÀI ĐẶT HOÀN TẤT!
echo ========================================
echo.
echo Để chạy ứng dụng:
echo 1. Mở Command Prompt trong thư mục này
echo 2. Chạy: python app.py
echo 3. Mở trình duyệt: http://localhost:5000
echo.
echo Hoặc chạy file: start.bat
echo.
pause 
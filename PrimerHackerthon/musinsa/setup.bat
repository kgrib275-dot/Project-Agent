@echo off
echo [1/3] 가상환경 생성 중...
python -m venv .venv

echo [2/3] 패키지 설치 중...
call .venv\Scripts\activate.bat
pip install -r requirements.txt

echo [3/3] 완료! 서버 실행 방법:
echo   .venv\Scripts\activate
echo   cd src
echo   uvicorn main:app --reload --port 9500
pause

@echo off
tasklist /fi "imagename eq ollama.exe" 2>nul | find /i "ollama.exe" >nul
if errorlevel 1 (
    start "" /min "%LOCALAPPDATA%\Programs\Ollama\ollama.exe" serve
    timeout /t 3 /nobreak > nul
)
"%LOCALAPPDATA%\Microsoft\WindowsApps\wt.exe" --window new nt --title "ModelFineLab-Server" -d "C:\Users\USER\Desktop\Project Agent\ModelFineLab" -- powershell -NoExit -Command "& 'C:\Users\USER\AppData\Local\Programs\Python\Python312\python.exe' -m streamlit run chat_app.py" ; nt --title "ModelFineLab-Claude" -d "C:\Users\USER\Desktop\Project Agent\ModelFineLab" -- powershell -NoExit -ExecutionPolicy Bypass -Command "& 'C:\Users\USER\AppData\Roaming\npm\claude.cmd'"
timeout /t 5 /nobreak > nul
start "" "http://192.168.14.222:3000"

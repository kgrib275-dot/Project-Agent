@echo off
"%LOCALAPPDATA%\Microsoft\WindowsApps\wt.exe" --window new nt --title "LexAgent-Server" -d "C:\Users\USER\Desktop\Project Agent\LexAgent" -- powershell -NoExit -Command "& 'C:\Users\USER\Desktop\Project Agent\LexAgent\lex-env\Scripts\python.exe' -m streamlit run app.py --server.address 192.168.14.222 --server.port 8501" ; nt --title "LexAgent-Claude" -d "C:\Users\USER\Desktop\Project Agent\LexAgent" -- powershell -NoExit -ExecutionPolicy Bypass -Command "& 'C:\Users\USER\AppData\Roaming\npm\claude.cmd'"
timeout /t 5 /nobreak > nul
start "" "http://192.168.14.222:8501"

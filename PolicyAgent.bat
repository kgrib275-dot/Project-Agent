@echo off
"%LOCALAPPDATA%\Microsoft\WindowsApps\wt.exe" --window new nt --title "PolicyAgent-Server" -d "C:\Users\USER\Desktop\Project Agent\PolicyAgent" -- powershell -NoExit -Command "& 'C:\Users\USER\Desktop\Project Agent\LexAgent\lex-env\Scripts\python.exe' -m streamlit run app.py --server.address 0.0.0.0 --server.port 9002" ; nt --title "PolicyAgent-Claude" -d "C:\Users\USER\Desktop\Project Agent\PolicyAgent" -- powershell -NoExit -ExecutionPolicy Bypass -Command "& 'C:\Users\USER\AppData\Roaming\npm\claude.cmd'"
timeout /t 5 /nobreak > nul
start "" "http://192.168.14.222:9002"

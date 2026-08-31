@echo off
"%LOCALAPPDATA%\Microsoft\WindowsApps\wt.exe" --window new nt --title "PROPTIER AI-Server" -d "C:\Users\USER\Desktop\Project Agent\ProptierAI" -- powershell -NoExit -Command "& 'C:\Users\USER\Desktop\Project Agent\LexAgent\lex-env\Scripts\python.exe' -m streamlit run app.py --server.address 192.168.14.222 --server.port 9101" ; nt --title "PROPTIER AI-Claude" -d "C:\Users\USER\Desktop\Project Agent\ProptierAI" -- powershell -NoExit -ExecutionPolicy Bypass -Command "& 'C:\Users\USER\AppData\Roaming\npm\claude.cmd'"
timeout /t 5 /nobreak > nul
start "" "http://192.168.14.222:9101"

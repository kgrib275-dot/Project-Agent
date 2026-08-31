@echo off
"%LOCALAPPDATA%\Microsoft\WindowsApps\wt.exe" --window new nt --title "AgentPortal-Server" -d "C:\Users\USER\Desktop\Project Agent\AgentPortal" -- powershell -NoExit -Command "& 'C:\Users\USER\Desktop\Project Agent\LexAgent\lex-env\Scripts\python.exe' -m streamlit run app.py --server.address 192.168.14.222 --server.port 9000" ; nt --title "AgentPortal-Claude" -d "C:\Users\USER\Desktop\Project Agent\AgentPortal" -- powershell -NoExit -ExecutionPolicy Bypass -Command "& 'C:\Users\USER\AppData\Roaming\npm\claude.cmd'"
timeout /t 3 /nobreak > nul
start "" "http://192.168.14.222:9000"

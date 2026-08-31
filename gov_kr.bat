@echo off
"%LOCALAPPDATA%\Microsoft\WindowsApps\wt.exe" --window new nt --title "gov_kr-Server" -d "C:\Users\USER\Desktop\Project Agent\gov_kr" -- powershell -NoExit -Command "& 'C:\Users\USER\Desktop\Project Agent\gov_kr\.venv\Scripts\python.exe' -m streamlit run app.py --server.address 192.168.14.222 --server.port 1001" ; nt --title "gov_kr-Claude" -d "C:\Users\USER\Desktop\Project Agent\gov_kr" -- powershell -NoExit -ExecutionPolicy Bypass -Command "& 'C:\Users\USER\AppData\Roaming\npm\claude.cmd'"
timeout /t 5 /nobreak > nul
start "" "http://192.168.14.222:1001"

@echo off
"%LOCALAPPDATA%\Microsoft\WindowsApps\wt.exe" --window new nt --title "day_work_system_6-Server" -d "C:\Users\USER\Desktop\Project Agent\day_work_system_6" -- powershell -NoExit -Command "& 'C:\Users\USER\AppData\Local\Programs\Python\Python312\Scripts\streamlit.exe' run app.py --server.address 192.168.14.222 --server.port 7001" ; nt --title "day_work_system_6-Claude" -d "C:\Users\USER\Desktop\Project Agent\day_work_system_6" -- powershell -NoExit -ExecutionPolicy Bypass -Command "& 'C:\Users\USER\AppData\Roaming\npm\claude.cmd'"
timeout /t 5 /nobreak > nul
start "" "http://192.168.14.222:7001"

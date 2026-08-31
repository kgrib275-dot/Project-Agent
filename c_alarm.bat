@echo off
"%LOCALAPPDATA%\Microsoft\WindowsApps\wt.exe" --window new nt --title "c_alarm-Server" -d "C:\Users\USER\Desktop\Project Agent\c_alarm" -- powershell -NoExit -Command "& 'C:\Users\USER\AppData\Local\Programs\Python\Python312\python.exe' -m streamlit run app.py --server.address 192.168.14.222 --server.port 9999" ; nt --title "c_alarm-Claude" -d "C:\Users\USER\Desktop\Project Agent\c_alarm" -- powershell -NoExit -ExecutionPolicy Bypass -Command "& 'C:\Users\USER\AppData\Roaming\npm\claude.cmd'"
timeout /t 5 /nobreak > nul
start "" "http://192.168.14.222:9999"

@echo off
"%LOCALAPPDATA%\Microsoft\WindowsApps\wt.exe" --window new nt --title "MarketInsight-Server" -d "C:\Users\USER\Desktop\Project Agent\MarketInsight" -- powershell -NoExit -Command "& 'C:\Users\USER\AppData\Local\Programs\Python\Python312\python.exe' -m streamlit run app.py --server.address 192.168.14.222 --server.port 3100" ; nt --title "MarketInsight-Claude" -d "C:\Users\USER\Desktop\Project Agent\MarketInsight" -- powershell -NoExit -ExecutionPolicy Bypass -Command "& 'C:\Users\USER\AppData\Roaming\npm\claude.cmd'"
timeout /t 5 /nobreak > nul
start "" "http://192.168.14.222:3100"

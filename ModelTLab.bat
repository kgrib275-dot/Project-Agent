@echo off
"%LOCALAPPDATA%\Microsoft\WindowsApps\wt.exe" --window new nt --title "ModelTLab-Server" -d "C:\Users\USER\Desktop\Project Agent\ModelTLab" -- powershell -NoExit -Command "& 'C:\Users\USER\AppData\Local\Programs\Python\Python312\python.exe' -m streamlit run chat_app.py" ; nt --title "ModelTLab-Claude" -d "C:\Users\USER\Desktop\Project Agent\ModelTLab" -- powershell -NoExit -ExecutionPolicy Bypass -Command "& 'C:\Users\USER\AppData\Roaming\npm\claude.cmd'"
timeout /t 5 /nobreak > nul
start "" "http://192.168.14.222:3010"

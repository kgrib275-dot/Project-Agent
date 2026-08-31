@echo off
"%LOCALAPPDATA%\Microsoft\WindowsApps\wt.exe" --window new nt --title "Lex-Claude" -d "C:\Users\USER\Desktop\Project Agent\LexAgent" -- powershell -NoExit -ExecutionPolicy Bypass -Command "& 'C:\Users\USER\AppData\Roaming\npm\claude.cmd'"
timeout /t 2 /nobreak > nul
"%LOCALAPPDATA%\Microsoft\WindowsApps\wt.exe" --window 0 nt --title "Poly-Claude" -d "C:\Users\USER\Desktop\Project Agent\PolicyAgent" -- powershell -NoExit -ExecutionPolicy Bypass -Command "& 'C:\Users\USER\AppData\Roaming\npm\claude.cmd'"
timeout /t 1 /nobreak > nul
"%LOCALAPPDATA%\Microsoft\WindowsApps\wt.exe" --window 0 nt --title "Gosi-Claude" -d "C:\Users\USER\Desktop\Project Agent\GosiAgent" -- powershell -NoExit -ExecutionPolicy Bypass -Command "& 'C:\Users\USER\AppData\Roaming\npm\claude.cmd'"
timeout /t 1 /nobreak > nul
"%LOCALAPPDATA%\Microsoft\WindowsApps\wt.exe" --window 0 nt --title "Portal-Claude" -d "C:\Users\USER\Desktop\Project Agent\AgentPortal" -- powershell -NoExit -ExecutionPolicy Bypass -Command "& 'C:\Users\USER\AppData\Roaming\npm\claude.cmd'"
"%LOCALAPPDATA%\Microsoft\WindowsApps\wt.exe" --window 0 nt --title "Lex-Server" -d "C:\Users\USER\Desktop\Project Agent\LexAgent" -- powershell -NoExit -Command "& 'C:\Users\USER\Desktop\Project Agent\LexAgent\lex-env\Scripts\python.exe' -m streamlit run app.py --server.address 192.168.14.222 --server.port 8501"
"%LOCALAPPDATA%\Microsoft\WindowsApps\wt.exe" --window 0 nt --title "Poly-Server" -d "C:\Users\USER\Desktop\Project Agent\PolicyAgent" -- powershell -NoExit -Command "& 'C:\Users\USER\Desktop\Project Agent\LexAgent\lex-env\Scripts\python.exe' -m streamlit run app.py --server.address 0.0.0.0 --server.port 8502"
"%LOCALAPPDATA%\Microsoft\WindowsApps\wt.exe" --window 0 nt --title "Gosi-Server" -d "C:\Users\USER\Desktop\Project Agent\GosiAgent" -- powershell -NoExit -Command "& 'C:\Users\USER\AppData\Local\Programs\Python\Python312\python.exe' -m streamlit run app.py --server.address 192.168.14.222 --server.port 8601"
"%LOCALAPPDATA%\Microsoft\WindowsApps\wt.exe" --window 0 nt --title "Portal-Server" -d "C:\Users\USER\Desktop\Project Agent\AgentPortal" -- powershell -NoExit -Command "& 'C:\Users\USER\Desktop\Project Agent\LexAgent\lex-env\Scripts\python.exe' -m streamlit run app.py --server.address 192.168.14.222 --server.port 9000"
timeout /t 5 /nobreak > nul
start "" "http://192.168.14.222:8501"
start "" "http://192.168.14.222:8502"
start "" "http://192.168.14.222:8601"
start "" "http://192.168.14.222:9000"

@echo off
"%LOCALAPPDATA%\Microsoft\WindowsApps\wt.exe" --window new nt --title "P01-Redis" -- wsl -d Ubuntu -e bash -c "sudo service redis-server start 2>/dev/null; echo Redis running - keep this tab open; exec bash" ; nt --title "P01-Backend" -d "C:\Users\USER\Desktop\Project Agent\JAVA\P_01" -- powershell -NoExit -Command "& '.\gradlew.bat' bootRun --args=--server.port=8090" ; nt --title "P01-Frontend" -d "C:\Users\USER\Desktop\Project Agent\JAVA\P_01\frontend" -- powershell -NoExit -Command "npm run dev" ; nt --title "P01-Claude" -d "C:\Users\USER\Desktop\Project Agent\JAVA\P_01" -- powershell -NoExit -ExecutionPolicy Bypass -Command "& 'C:\Users\USER\AppData\Roaming\npm\claude.cmd'"
timeout /t 10 /nobreak > nul
start "" "http://localhost:5173"

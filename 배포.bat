@echo off
"%LOCALAPPDATA%\Microsoft\WindowsApps\wt.exe" --window new ^
  nt --title "Portal-Server"  -d "C:\Users\USER\Desktop\Project Agent\AgentPortal"  -- powershell -NoExit -Command "& 'C:\Users\USER\Desktop\Project Agent\LexAgent\lex-env\Scripts\python.exe' -m streamlit run app.py --server.address 192.168.10.169 --server.port 9000" ^
; nt --title "Lex-Server"     -d "C:\Users\USER\Desktop\Project Agent\LexAgent"     -- powershell -NoExit -Command "& 'C:\Users\USER\Desktop\Project Agent\LexAgent\lex-env\Scripts\python.exe' -m streamlit run app.py --server.address 192.168.10.169 --server.port 8501" ^
; nt --title "Poly-Server"    -d "C:\Users\USER\Desktop\Project Agent\PolicyAgent"  -- powershell -NoExit -Command "& 'C:\Users\USER\Desktop\Project Agent\LexAgent\lex-env\Scripts\python.exe' -m streamlit run app.py --server.address 0.0.0.0 --server.port 8502" ^
; nt --title "Gosi-Server"    -d "C:\Users\USER\Desktop\Project Agent\GosiAgent"    -- powershell -NoExit -Command "& 'C:\Users\USER\AppData\Local\Programs\Python\Python312\python.exe' -m streamlit run app.py --server.address 192.168.10.169 --server.port 8601"
timeout /t 5 /nobreak > nul
start "" "http://192.168.10.169:9000"

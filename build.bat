@echo off
cd /d "%~dp0"
python -m PyInstaller --noconfirm --clean --onefile ^
  --name SCommunityClient ^
  --paths src ^
  --add-data "assets/icon.png;assets" ^
  --icon assets/icon.ico ^
  --collect-all customtkinter ^
  main.py
if errorlevel 1 exit /b 1
if not exist bin mkdir bin
move /Y "dist\SCommunityClient.exe" "bin\SCommunityClient.exe" >nul
echo.
echo Derlendi: bin\SCommunityClient.exe

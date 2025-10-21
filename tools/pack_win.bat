@echo off
py -3.11 -m pip install --upgrade pyinstaller
py -3.11 -m PyInstaller --noconfirm --onefile --windowed ^
  --name "MyLocalAI" ^
  --add-data "data;data" ^
  main.py
echo Build OK: dist\MyLocalAI.exe

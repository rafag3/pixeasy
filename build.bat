@echo off
:: PixEasy — Script de Build
:: Gera o executável .exe com PyInstaller
:: Execute com duplo clique ou: build.bat

echo.
echo  ================================
echo   PixEasy — Gerando .exe
echo  ================================
echo.

:: Verificar se o PyInstaller está instalado
python -m PyInstaller --version >nul 2>&1
if %errorlevel% neq 0 (
    echo  Instalando PyInstaller...
    pip install pyinstaller
    echo.
)

:: Verificar se o customtkinter está instalado
python -c "import customtkinter" >nul 2>&1
if %errorlevel% neq 0 (
    echo  Instalando dependencias...
    pip install -r requirements.txt
    echo.
)

echo  Compilando PixEasy...
echo.

python -m PyInstaller ^
    --onefile ^
    --windowed ^
    --name "PixEasy" ^
    --icon "assets\icon.ico" ^
    --add-data "assets;assets" ^
    --add-data "data\profiles.json;data" ^
    --collect-all customtkinter ^
    --hidden-import PIL ^
    --hidden-import PIL._tkinter_finder ^
    main.py

if %errorlevel% neq 0 (
    echo.
    echo  ERRO durante a compilacao!
    pause
    exit /b 1
)

echo.
echo  ================================
echo   .exe gerado em: dist\PixEasy.exe
echo  ================================
echo.

:: Abrir a pasta dist automaticamente
explorer dist

pause

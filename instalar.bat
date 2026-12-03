@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo == Planos automaticos CYPE: instalacion ==
where python >nul 2>nul || (echo No se encontro Python 3.12. Instalelo desde python.org y vuelva a ejecutar. & pause & exit /b 1)
if not exist venv (python -m venv venv || (echo No se pudo crear el entorno virtual & pause & exit /b 1))
call venv\Scripts\activate.bat
python -m pip install --upgrade pip >nul
pip install -r requirements.txt || (echo Fallo la instalacion de dependencias & pause & exit /b 1)
if not exist config\local.yaml copy config\local.ejemplo.yaml config\local.yaml >nul
echo.
echo Revise config\local.yaml (ruta de accoreconsole.exe y carpeta de proyectos).
python -m pytest -q || echo ATENCION: alguna prueba fallo.
python herramientas\instalar_skill.py || echo ATENCION: no se pudo instalar la skill /planos de Claude Code.
echo.
echo Listo. Dos formas de uso:
echo   - Con Claude Code: inicie sesion con su cuenta y escriba /planos EST-XXXX
echo   - Sin Claude: iniciar.bat (interfaz en Chrome)
pause

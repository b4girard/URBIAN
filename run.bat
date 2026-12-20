@echo off

echo Verificando ambiente virtual...
if not exist venv (
    echo ERRO: ambiente virtual nao encontrado.
    echo Rode o setup.bat primeiro.
    pause
    exit /b
)

echo Ativando ambiente...
call venv\Scripts\activate

echo Verificando manage.py...
if not exist manage.py (
    echo ERRO: arquivo manage.py nao encontrado.
    pause
    exit /b
)

echo Aplicando migracoes...
python manage.py migrate

echo Iniciando servidor...
start http://127.0.0.1:8000/
python manage.py runserver 8000

pause
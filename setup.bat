@echo off

echo Criando ambiente virtual...
py -m venv venv

echo Ativando ambiente...
call venv\Scripts\activate

echo Atualizando pip...
python -m pip install --upgrade pip

echo Instalando dependencias...
if exist requirements.txt (
    python -m pip install -r requirements.txt
) else (
    echo Arquivo requirements.txt nao encontrado.
)

echo.
echo Ambiente pronto!
pause
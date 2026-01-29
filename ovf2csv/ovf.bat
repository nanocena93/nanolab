@echo off
setlocal enabledelayedexpansion

REM Убедитесь, что вы находитесь в правильной директории перед запуском скрипта

for /d %%d in (*) do (
    echo Переход в папку "%%d"...
    cd "%%d"
    
    REM Проверяем, есть ли файлы .ovf в текущей папке
    if exist *.ovf (
        echo Запуск команды в папке "%%d"...
        mumax3-convert -png -zrange :1 -comp z -color black,white *.ovf
        echo Команда выполнена.
    ) else (
        echo Файлы *.ovf не найдены в папке "%%d". Пропускаем.
    )
    
    echo Возврат в исходную директорию...
    cd ..
    echo.
)

echo Все папки обработаны.
pause
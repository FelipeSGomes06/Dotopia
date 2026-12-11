@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "JAVA_HOME=%USERPROFILE%\.jdks\jdk-25.0.5.1+2"
if not exist "%JAVA_HOME%\bin\java.exe" (
    echo JDK 25 nao encontrado em "%JAVA_HOME%".
    pause
    exit /b 1
)
if not exist "run\config" mkdir "run\config"
if not exist "run\config\dotopia.json" echo {"port":18766,"commands_enabled":false,"voice":{"enabled":false},"tts":{"enabled":false}}> "run\config\dotopia.json"
call gradlew.bat --offline runClient %*
if errorlevel 1 (
    echo Falha ao abrir o Dotopia Lab.
    pause
    exit /b 1
)

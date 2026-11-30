@echo off
SET OLLAMA_MODELS=%~dp0models
SET OLLAMA_HOST=127.0.0.1:11434
SET PATH=%~dp0;%PATH%
echo Starting Ollama server...
echo Models folder: %OLLAMA_MODELS%
echo API: http://%OLLAMA_HOST%
start "Ollama Server" /MIN "%~dp0ollama.exe" serve
timeout /t 3 /nobreak >nul
echo Ollama is running (minimized in taskbar).
echo Close the "Ollama Server" window to stop it.
pause

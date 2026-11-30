@echo off
SET OLLAMA_MODELS=%~dp0models
SET OLLAMA_HOST=127.0.0.1:11434
SET PATH=%~dp0;%PATH%

echo ============================================
echo  Setup: Pulling models for IT5440 research
echo ============================================
echo.

:: Kiem tra server da chay chua
curl -s http://127.0.0.1:11434 >nul 2>&1
IF %ERRORLEVEL% NEQ 0 (
    echo [*] Starting Ollama server...
    start "Ollama Server" /MIN "%~dp0ollama.exe" serve
    timeout /t 4 /nobreak >nul
) ELSE (
    echo [*] Ollama server already running.
)

echo.
echo [1/2] Pulling qwen2.5-coder:3b  (~2 GB) - code understanding model...
"%~dp0ollama.exe" pull qwen2.5-coder:3b

echo.
echo [2/2] Pulling mxbai-embed-large (~670 MB) - embedding model...
"%~dp0ollama.exe" pull mxbai-embed-large

echo.
echo ============================================
echo  Done! Models saved to:
echo  %OLLAMA_MODELS%
echo ============================================
pause

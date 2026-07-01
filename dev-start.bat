@echo off
chcp 65001 >nul
title AutoAgentKit Desktop - Dev Server

echo ========================================
echo  AutoAgentKit Desktop - 开发模式启动
echo ========================================
echo.

:: Kill any existing backend on port 8456
echo [1/4] 清理旧进程...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":8456" ^| findstr "LISTEN"') do (
    taskkill /f /pid %%a >nul 2>&1
)
echo   ✓ 端口 8456 已清理

:: Start backend
echo [2/4] 启动后端 (FastAPI :8456)...
start "AutoAgentKit-Backend" /B python3 backend\run.py
echo   ✓ 后端已启动 (reload=True)

:: Wait for backend to be ready
echo [3/4] 等待后端就绪...
:wait
timeout /t 2 /nobreak >nul
curl.exe -s http://127.0.0.1:8456/api/health >nul 2>&1
if errorlevel 1 goto wait
echo   ✓ 后端就绪

:: Start frontend dev server
echo [4/4] 启动前端 (Vite + Electron)...
echo.
echo   提示: 按 Ctrl+C 停止所有服务
echo.
cd /d "%~dp0"
npx electron-vite dev

:: Cleanup on exit
echo.
echo 正在停止后端...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":8456" ^| findstr "LISTEN"') do (
    taskkill /f /pid %%a >nul 2>&1
)
echo 已停止

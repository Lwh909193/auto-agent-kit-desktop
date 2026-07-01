@echo off
chcp 65001 >nul
title AutoAgentKit Desktop - Build

echo ========================================
echo  AutoAgentKit Desktop - 构建安装包
echo ========================================
echo.

:: Step 1: Build frontend
echo [1/3] 构建前端...
cd /d "%~dp0"
call npx electron-vite build
if errorlevel 1 (
    echo ❌ 前端构建失败
    pause
    exit /b 1
)
echo   ✓ 前端构建完成

:: Step 2: Build installer
echo [2/3] 构建安装包...
echo   注意: 构建完成后会自动退出，最长等待 120 秒

:: Start builder with timeout
start "ElectronBuilder" /B npx electron-builder --win --config

:: Wait for completion (max 120 seconds)
set "BUILDER_PID="
for /f "tokens=2" %%a in ('tasklist /fi "windowtitle eq ElectronBuilder" /nh 2^>nul') do set "BUILDER_PID=%%a"

set "WAIT=0"
:build_wait
timeout /t 5 /nobreak >nul
set /a WAIT+=5

:: Check if builder process is still running
tasklist /fi "pid eq %BUILDER_PID%" 2>nul | findstr /i "node" >nul
if errorlevel 1 goto build_done

:: Check if output file exists
if exist "dist\auto-agent-kit-desktop-*-setup.exe" (
    echo   ✓ 安装包已生成，等待进程退出...
    timeout /t 3 /nobreak >nul
    goto build_done
)

if %WAIT% geq 120 (
    echo   ⚠ 超时，强制结束 builder 进程
    taskkill /f /fi "windowtitle eq ElectronBuilder" >nul 2>&1
    goto build_done
)
goto build_wait

:build_done
:: Force kill any remaining builder processes
echo [3/3] 清理残留进程...
for /f "skip=3 tokens=2" %%a in ('tasklist /fi "imagename eq node.exe" /v /fo list ^| findstr /i "electron-builder"') do (
    taskkill /f /pid %%a >nul 2>&1
)
echo   ✓ 清理完成

:: Verify
echo.
if exist "dist\auto-agent-kit-desktop-*-setup.exe" (
    for %%f in (dist\auto-agent-kit-desktop-*-setup.exe) do (
        set /a SIZE=%%~zf/1024/1024
        echo ✅ 构建成功: %%~nxf (!SIZE! MB)
    )
) else (
    echo ❌ 未找到安装包
)

echo.
pause

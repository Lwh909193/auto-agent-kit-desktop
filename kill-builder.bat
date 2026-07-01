@echo off
chcp 65001 >nul
title AutoAgentKit - Kill Stuck Builders

echo 正在查找残留的 electron-builder 进程...
echo.

set "FOUND=0"
for /f "skip=3 tokens=2 delims= " %%a in ('tasklist /fi "imagename eq node.exe" /v /fo table ^| findstr /i "electron-builder"') do (
    echo  PID: %%a - electron-builder
    taskkill /f /pid %%a >nul 2>&1
    set /a FOUND+=1
)

:: Also kill any install.js (electron download)
for /f "skip=3 tokens=2 delims= " %%a in ('tasklist /fi "imagename eq node.exe" /v /fo table ^| findstr /i "install.js"') do (
    echo  PID: %%a - electron install.js
    taskkill /f /pid %%a >nul 2>&1
    set /a FOUND+=1
)

if %FOUND% gtr 0 (
    echo.
    echo ✅ 已清理 %FOUND% 个残留进程
) else (
    echo 没有找到残留的 builder 进程
)

echo.
pause

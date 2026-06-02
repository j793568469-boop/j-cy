@echo off
chcp 65001 >nul
title Company Hub Agent

echo ========================================
echo   Company Hub Agent 首次配置
echo ========================================
echo.

REM 检查是否已配置
if exist "%~dp0configured" goto :run

set /p NAME="请输入你的姓名: "
set /p SERVER="请输入服务器地址（如 192.168.11.199）: "

REM 写入配置
python -c "
import json
cfg = {
    'server_url': 'ws://%SERVER%:9876/ws',
    'device_name': '%NAME%',
    'token': 'company-hub-secret-2026'
}
json.dump(cfg, open(r'%~dp0agent_config.json', 'w'), indent=2, ensure_ascii=False)
print('配置完成！')
"

echo configured > "%~dp0configured"
echo.
echo 配置已保存，正在启动...
echo.

:run
echo 正在连接服务器...
echo 关闭此窗口即可停止
echo.
"%~dp0agent.exe"
pause

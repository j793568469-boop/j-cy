@echo off
chcp 65001 >nul
title Company Hub Agent 安装

echo ========================================
echo   Company Hub Agent 安装向导
echo ========================================
echo.

REM 检查 Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [错误] 未检测到 Python！
    echo 请先安装 Python: https://www.python.org/downloads/
    echo 安装时勾选 "Add Python to PATH"
    pause
    exit /b 1
)

echo [1/4] 创建安装目录...
set INSTALL_DIR=%USERPROFILE%\CompanyHubAgent
if not exist "%INSTALL_DIR%" mkdir "%INSTALL_DIR%"

echo [2/4] 安装依赖...
pip install websockets --quiet

echo [3/4] 复制文件...
copy /y "%~dp0agent_config.json" "%INSTALL_DIR%\" >nul
copy /y "%~dp0main.py" "%INSTALL_DIR%\" >nul
copy /y "%~dp0config.py" "%INSTALL_DIR%\" >nul
copy /y "%~dp0file_handler.py" "%INSTALL_DIR%\" >nul
copy /y "%~dp0executor.py" "%INSTALL_DIR%\" >nul

echo [4/4] 配置设备名称...
set /p DEVICE_NAME="请输入本机名称（如: 张三）: "
set /p SERVER_IP="请输入服务器 IP（如: 192.168.1.100）: "

python -c "
import json
cfg = json.load(open(r'%INSTALL_DIR%\agent_config.json'))
cfg['device_name'] = '%DEVICE_NAME%'
cfg['server_url'] = 'ws://%SERVER_IP%:9876/ws'
json.dump(cfg, open(r'%INSTALL_DIR%\agent_config.json', 'w'), indent=2, ensure_ascii=False)
print('配置已保存')
"

echo.
echo ========================================
echo   安装完成！
echo   安装目录: %INSTALL_DIR%
echo.
echo   启动方式:
echo   1. 双击运行: %INSTALL_DIR%\start.bat
echo   2. 或打开CMD运行: python %INSTALL_DIR%\main.py
echo ========================================

REM 创建启动脚本
echo @echo off > "%INSTALL_DIR%\start.bat"
echo title Company Hub Agent - %DEVICE_NAME% >> "%INSTALL_DIR%\start.bat"
echo cd /d "%INSTALL_DIR%" >> "%INSTALL_DIR%\start.bat"
echo python main.py >> "%INSTALL_DIR%\start.bat"
echo pause >> "%INSTALL_DIR%\start.bat"

pause

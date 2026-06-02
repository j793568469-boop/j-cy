@echo off
REM ===========================================
REM  Company Hub Agent 打包脚本
REM  在 Windows 上运行，生成 dist/agent.exe
REM ===========================================

echo [1/3] 安装依赖...
pip install websockets pyinstaller --quiet

echo [2/3] 打包 Agent...
pyinstaller --onefile --name agent --clean ^
    --add-data "../agent/agent_config.json;." ^
    ../agent/main.py

echo [3/3] 复制配置文件...
copy ..\agent\agent_config.json dist\

echo.
echo ============================================
echo  打包完成！文件在 dist\agent.exe
echo  将 dist 整个文件夹复制到员工电脑即可运行
echo  运行前请修改 dist\agent_config.json：
echo    - server_url: 改为你的电脑 IP
echo    - device_name: 改为员工姓名
echo    - token: 与服务器保持一致
echo ============================================
pause

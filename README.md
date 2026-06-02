# Company Hub — 企业中枢

公司内部设备管理系统，让你通过 Web 界面远程浏览、下载、推送文件到员工电脑。

## 架构

```
[你的电脑: Server] ←WebSocket→ [员工电脑×20: Agent]
```

## 快速开始

### 1. 安装依赖（你的电脑）

```bash
pip install fastapi uvicorn websockets
```

### 2. 启动服务器

```bash
cd server
python main.py
```

服务器默认运行在 `http://0.0.0.0:9876`

### 3. 配置 Agent（员工电脑）

复制整个 `deploy/dist` 文件夹到员工电脑，修改 `agent_config.json`：

```json
{
  "server_url": "ws://你的电脑IP:9876/ws",
  "device_name": "张三",
  "token": "company-hub-secret-2026"
}
```

然后运行 `agent.exe`（或 `python main.py`）

### 4. 打开管理界面

浏览器访问 `http://你的电脑IP:8765`，输入 Token 即可登录。

## 功能

- 设备列表：查看所有 Agent 的在线状态
- 文件浏览：远程浏览员工电脑目录
- 文件下载：将员工电脑文件下载到本地
- 文件推送：将本地文件推送到员工电脑指定目录
- 命令执行：远程执行 CMD 命令（如静默安装程序）

## 配置说明

| 环境变量 | 默认值 | 说明 |
|---------|--------|------|
| `COMPANY_HUB_HOST` | `0.0.0.0` | 服务器监听地址 |
| `COMPANY_HUB_PORT` | `9876` | 服务器端口 |
| `COMPANY_HUB_TOKEN` | `company-hub-secret-2026` | 授权 Token（必须修改！） |

## 安全提醒

- 部署前务必修改默认 Token
- Agent 只允许访问 `C:\Users`、`D:\`、`E:\` 目录
- 单文件传输限制 100MB
- 建议在内网使用，不要暴露到公网

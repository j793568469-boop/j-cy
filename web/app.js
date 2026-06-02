// --- State ---
let TOKEN = "";
let currentDevice = null;
let currentPath = "";

// --- Auth ---
function doLogin() {
    const input = document.getElementById("auth-token-input");
    const token = input.value.trim();
    if (!token) return;

    TOKEN = token;

    // Test auth by fetching devices
    fetch("/api/devices", { headers: authHeaders() })
        .then(r => {
            if (!r.ok) throw new Error("认证失败");
            document.getElementById("auth-dialog").style.display = "none";
            refreshDevices();
        })
        .catch(e => {
            const err = document.getElementById("auth-error");
            err.textContent = e.message;
            err.style.display = "block";
        });
}

function authHeaders() {
    return { "Authorization": `Bearer ${TOKEN}`, "Content-Type": "application/json" };
}

// --- Devices ---
function refreshDevices() {
    fetch("/api/devices", { headers: authHeaders() })
        .then(r => r.json())
        .then(devices => {
            const list = document.getElementById("device-list");
            list.innerHTML = "";

            const online = devices.filter(d => d.online).length;
            document.getElementById("device-count").textContent = `设备: ${devices.length}`;
            document.getElementById("online-count").textContent = `在线: ${online}`;

            // Sort: online first
            devices.sort((a, b) => (b.online - a.online) || a.name.localeCompare(b.name));

            devices.forEach(d => {
                const li = document.createElement("li");
                li.className = d.name === currentDevice ? "active" : "";
                li.innerHTML = `
                    <span class="device-dot ${d.online ? 'online' : 'offline'}"></span>
                    <div class="device-info">
                        <div class="device-name">${escHtml(d.name)}</div>
                        <div class="device-ip">${d.online ? escHtml(d.ip) : '离线'}</div>
                    </div>
                `;
                if (d.online) {
                    li.onclick = () => selectDevice(d.name);
                }
                list.appendChild(li);
            });
        })
        .catch(e => toast("获取设备失败: " + e.message, true));
}

function selectDevice(name) {
    currentDevice = name;
    // Update active state
    document.querySelectorAll("#device-list li").forEach(li => li.classList.remove("active"));
    event.currentTarget.classList.add("active");

    // Navigate to Desktop
    browse(`C:\\Users`);
}

// --- File browsing ---
function browse(path) {
    if (!currentDevice) return;
    currentPath = path;

    const container = document.getElementById("file-list-container");
    const placeholder = document.getElementById("file-placeholder");
    const table = document.getElementById("file-table");

    placeholder.style.display = "none";
    table.style.display = "table";
    document.getElementById("file-tbody").innerHTML =
        `<tr><td colspan="4"><span class="spinner"></span>加载中...</td></tr>`;

    // Update breadcrumb
    document.getElementById("breadcrumb").textContent = `${currentDevice}  ›  ${path}`;

    fetch(`/api/device/${encodeURIComponent(currentDevice)}/browse`, {
        method: "POST",
        headers: authHeaders(),
        body: JSON.stringify({ path }),
    })
    .then(r => r.json())
    .then(data => {
        if (data.error) {
            document.getElementById("file-tbody").innerHTML =
                `<tr><td colspan="4" style="color:red">${escHtml(data.error)}</td></tr>`;
            return;
        }
        renderFileList(data.items || []);
    })
    .catch(e => {
        document.getElementById("file-tbody").innerHTML =
            `<tr><td colspan="4" style="color:red">请求失败: ${escHtml(e.message)}</td></tr>`;
    });
}

function renderFileList(items) {
    const tbody = document.getElementById("file-tbody");
    tbody.innerHTML = "";

    if (items.length === 0) {
        tbody.innerHTML = `<tr><td colspan="4" style="color:#aaa;text-align:center">空目录</td></tr>`;
        return;
    }

    items.forEach(item => {
        const tr = document.createElement("tr");
        const icon = item.is_dir ? "📁" : getFileIcon(item.name);
        const size = item.is_dir ? "-" : formatSize(item.size);
        const errorTag = item.error ? ` <span style="color:#d93025;font-size:11px">(${item.error})</span>` : "";

        const nameHtml = item.is_dir
            ? `<span class="file-name is-dir" onclick="browse('${escJs(currentPath + '\\\\' + item.name)}')">
                 <span class="file-icon">${icon}</span>${escHtml(item.name)}${errorTag}</span>`
            : `<span class="file-name"><span class="file-icon">${icon}</span>${escHtml(item.name)}${errorTag}</span>`;

        const actions = item.is_dir ? "" : `
            <button class="file-btn" onclick="downloadFile('${escJs(currentPath + '\\\\' + item.name)}', '${escJs(item.name)}')">下载</button>
        `;

        tr.innerHTML = `
            <td>${nameHtml}</td>
            <td>${size}</td>
            <td>${item.modified || "-"}</td>
            <td>${actions}</td>
        `;
        tbody.appendChild(tr);
    });
}

function goUp() {
    if (!currentPath) return;
    const parts = currentPath.replace(/\\+$/, "").split("\\");
    if (parts.length <= 1) return;
    parts.pop();
    browse(parts.join("\\"));
}

// --- Download ---
function downloadFile(path, filename) {
    toast("正在下载...");
    fetch(`/api/device/${encodeURIComponent(currentDevice)}/download`, {
        method: "POST",
        headers: authHeaders(),
        body: JSON.stringify({ path }),
    })
    .then(r => r.json())
    .then(data => {
        if (data.error) {
            toast("下载失败: " + data.error, true);
            return;
        }
        // Decode base64 and trigger download
        const bytes = atob(data.content_base64);
        const arr = new Uint8Array(bytes.length);
        for (let i = 0; i < bytes.length; i++) arr[i] = bytes.charCodeAt(i);
        const blob = new Blob([arr]);
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = filename;
        a.click();
        URL.revokeObjectURL(url);
        toast("下载完成: " + filename);
    })
    .catch(e => toast("下载失败: " + e.message, true));
}

// --- Upload ---
function handleUpload(input) {
    const file = input.files[0];
    if (!file) return;
    if (file.size > 100 * 1024 * 1024) {
        toast("文件过大 (最大 100MB)", true);
        return;
    }

    toast("正在上传...");
    const reader = new FileReader();
    reader.onload = () => {
        const base64 = btoa(
            new Uint8Array(reader.result).reduce((s, b) => s + String.fromCharCode(b), "")
        );
        const destPath = currentPath + "\\" + file.name;

        fetch(`/api/device/${encodeURIComponent(currentDevice)}/upload`, {
            method: "POST",
            headers: authHeaders(),
            body: JSON.stringify({ path: destPath, content_base64: base64 }),
        })
        .then(r => r.json())
        .then(data => {
            if (data.error) {
                toast("上传失败: " + data.error, true);
            } else {
                toast("上传完成: " + file.name);
                browse(currentPath); // Refresh
            }
        })
        .catch(e => toast("上传失败: " + e.message, true));
    };
    reader.readAsArrayBuffer(file);
    input.value = ""; // Reset
}

// --- Exec ---
function openExecDialog() {
    if (!currentDevice) { toast("请先选择设备", true); return; }
    document.getElementById("exec-dialog").style.display = "flex";
    document.getElementById("exec-cmd").focus();
    document.getElementById("exec-output").textContent = "";
}

function closeExecDialog() {
    document.getElementById("exec-dialog").style.display = "none";
}

function runExec() {
    const cmd = document.getElementById("exec-cmd").value.trim();
    if (!cmd) return;

    const output = document.getElementById("exec-output");
    output.textContent = "执行中...";

    fetch(`/api/device/${encodeURIComponent(currentDevice)}/exec`, {
        method: "POST",
        headers: authHeaders(),
        body: JSON.stringify({ command: cmd }),
    })
    .then(r => r.json())
    .then(data => {
        if (data.error) {
            output.textContent = "错误: " + data.error;
        } else if (data.data) {
            let text = "";
            if (data.data.stdout) text += data.data.stdout;
            if (data.data.stderr) text += "\n[stderr]\n" + data.data.stderr;
            text += `\n[退出码: ${data.data.returncode}]`;
            output.textContent = text || "(无输出)";
        }
    })
    .catch(e => { output.textContent = "请求失败: " + e.message; });
}

// --- Helpers ---
function formatSize(bytes) {
    if (bytes == null) return "-";
    if (bytes < 1024) return bytes + " B";
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + " KB";
    if (bytes < 1024 * 1024 * 1024) return (bytes / 1024 / 1024).toFixed(1) + " MB";
    return (bytes / 1024 / 1024 / 1024).toFixed(1) + " GB";
}

function getFileIcon(name) {
    const ext = name.split(".").pop().toLowerCase();
    const icons = {
        doc: "📄", docx: "📄", pdf: "📕", xls: "📊", xlsx: "📊",
        ppt: "📽️", pptx: "📽️", jpg: "🖼️", jpeg: "🖼️", png: "🖼️",
        gif: "🖼️", mp4: "🎬", mp3: "🎵", zip: "📦", rar: "📦",
        exe: "⚙️", msi: "⚙️", txt: "📝", csv: "📊", py: "🐍",
        js: "🟨", html: "🌐", css: "🎨",
    };
    return icons[ext] || "📄";
}

function escHtml(s) {
    const div = document.createElement("div");
    div.textContent = s;
    return div.innerHTML;
}

function escJs(s) {
    return s.replace(/\\/g, "\\\\").replace(/'/g, "\\'");
}

function toast(msg, isError = false) {
    const t = document.createElement("div");
    t.className = "toast" + (isError ? " error" : "");
    t.textContent = msg;
    document.body.appendChild(t);
    setTimeout(() => t.remove(), 3000);
}

// --- Auto-refresh devices ---
setInterval(refreshDevices, 15000);

// --- WeChat Decrypt ---
const WECHAT_TOOL_DIR = "C:\\Users\\%USERNAME%\\CompanyHubTools\\wechat-decrypt";
const WECHAT_REPO = "https://github.com/ylytdeng/wechat-decrypt";

function openWechatDialog() {
    if (!currentDevice) { toast("请先选择设备", true); return; }
    document.getElementById("wechat-dialog").style.display = "flex";
    document.getElementById("wechat-output").textContent = "";
    // Reset step statuses
    for (let i = 1; i <= 4; i++) {
        document.getElementById(`ws-status${i}`).textContent = "";
        document.getElementById(`ws-status${i}`).className = "step-status";
    }
}

function closeWechatDialog() {
    document.getElementById("wechat-dialog").style.display = "none";
}

function wsOutput(text) {
    const el = document.getElementById("wechat-output");
    el.textContent += text + "\n";
    el.scrollTop = el.scrollHeight;
}

function wsStatus(step, text, type) {
    const el = document.getElementById(`ws-status${step}`);
    el.textContent = text;
    el.className = "step-status " + type;
}

function wsExecLong(command) {
    return fetch(`/api/device/${encodeURIComponent(currentDevice)}/exec-long`, {
        method: "POST",
        headers: authHeaders(),
        body: JSON.stringify({ command }),
    }).then(r => r.json());
}

function wsExec(command) {
    return fetch(`/api/device/${encodeURIComponent(currentDevice)}/exec`, {
        method: "POST",
        headers: authHeaders(),
        body: JSON.stringify({ command }),
    }).then(r => r.json());
}

// Step 1: Install wechat-decrypt tool
function wechatSetup() {
    wsStatus(1, "安装中...", "loading");
    wsOutput("=== 开始安装微信解密工具 ===");

    const cmd = `powershell -Command "
        $toolDir = '$env:USERPROFILE\\CompanyHubTools\\wechat-decrypt';
        if (Test-Path $toolDir\\main.py) {
            Write-Output 'ALREADY_INSTALLED';
            exit 0;
        }
        New-Item -ItemType Directory -Force -Path $toolDir | Out-Null;
        Write-Output 'Downloading...';
        $zipUrl = '${WECHAT_REPO}/archive/refs/heads/main.zip';
        Invoke-WebRequest -Uri $zipUrl -OutFile $toolDir\\repo.zip -UseBasicParsing;
        Write-Output 'Extracting...';
        Expand-Archive -Path $toolDir\\repo.zip -DestinationPath $toolDir -Force;
        $extracted = Get-ChildItem $toolDir -Directory | Where-Object { $_.Name -match 'wechat-decrypt' } | Select-Object -First 1;
        if ($extracted) {
            Copy-Item $extracted.FullName\\* $toolDir -Recurse -Force;
            Remove-Item $extracted.FullName -Recurse -Force;
        }
        Remove-Item $toolDir\\repo.zip -Force;
        Write-Output 'Installing dependencies...';
        pip install -r $toolDir\\requirements.txt 2>&1;
        Write-Output 'DONE';
    "`;

    wsExecLong(cmd).then(data => {
        if (data.error) {
            wsStatus(1, "失败", "error");
            wsOutput("错误: " + data.error);
        } else {
            const out = data.data?.stdout || "";
            wsOutput(out);
            if (out.includes("DONE") || out.includes("ALREADY_INSTALLED")) {
                wsStatus(1, "已完成 ✓", "success");
                wsOutput("=== 工具安装完成 ===");
            } else {
                wsStatus(1, "可能失败", "error");
            }
        }
    }).catch(e => {
        wsStatus(1, "失败", "error");
        wsOutput("请求失败: " + e.message);
    });
}

// Step 2: Extract encryption key
function wechatExtractKey() {
    const appType = document.getElementById("ws-app-type").value;
    wsStatus(2, "提取中...", "loading");
    wsOutput(`\n=== 提取${appType === 'wecom' ? '企业微信' : '个人微信'}密钥 ===`);

    const toolDir = "$env:USERPROFILE\\CompanyHubTools\\wechat-decrypt";
    const cmd = appType === 'wecom'
        ? `cd /d ${toolDir} && python find_wxwork_keys.py`
        : `cd /d ${toolDir} && python main.py decrypt --key-only`;

    wsExecLong(`powershell -Command "${cmd}"`).then(data => {
        if (data.error) {
            wsStatus(2, "失败", "error");
            wsOutput("错误: " + data.error);
        } else {
            const out = (data.data?.stdout || "") + (data.data?.stderr || "");
            wsOutput(out);
            if (out.toLowerCase().includes("key") || out.includes("success") || out.includes("found")) {
                wsStatus(2, "已提取 ✓", "success");
            } else {
                wsStatus(2, "请检查微信是否在运行", "error");
            }
        }
    }).catch(e => {
        wsStatus(2, "失败", "error");
        wsOutput("请求失败: " + e.message);
    });
}

// Step 3: Decrypt databases
function wechatDecrypt() {
    wsStatus(3, "解密中...", "loading");
    wsOutput("\n=== 解密数据库 ===");

    const toolDir = "$env:USERPROFILE\\CompanyHubTools\\wechat-decrypt";
    const cmd = `cd /d ${toolDir} && python decrypt_db.py`;

    wsExecLong(`powershell -Command "${cmd}"`).then(data => {
        if (data.error) {
            wsStatus(3, "失败", "error");
            wsOutput("错误: " + data.error);
        } else {
            const out = (data.data?.stdout || "") + (data.data?.stderr || "");
            wsOutput(out);
            if (out.includes("decrypt") || out.includes("success") || out.includes("done")) {
                wsStatus(3, "已解密 ✓", "success");
            } else {
                wsStatus(3, "请先提取密钥", "error");
            }
        }
    }).catch(e => {
        wsStatus(3, "失败", "error");
        wsOutput("请求失败: " + e.message);
    });
}

// Step 4: Export chat history
function wechatExport() {
    wsStatus(4, "导出中...", "loading");
    wsOutput("\n=== 导出聊天记录 ===");

    const toolDir = "$env:USERPROFILE\\CompanyHubTools\\wechat-decrypt";
    const cmd = `cd /d ${toolDir} && python export_all_chats.py`;

    wsExecLong(`powershell -Command "${cmd}"`).then(data => {
        if (data.error) {
            wsStatus(4, "失败", "error");
            wsOutput("错误: " + data.error);
        } else {
            const out = (data.data?.stdout || "") + (data.data?.stderr || "");
            wsOutput(out);
            wsStatus(4, "已导出 ✓", "success");
            wsOutput("\n导出文件位于: " + toolDir + "\\export\\");
            wsOutput("可通过文件浏览器下载导出的文件");
        }
    }).catch(e => {
        wsStatus(4, "失败", "error");
        wsOutput("请求失败: " + e.message);
    });
}

// Check status
function wechatCheckStatus() {
    wsOutput("\n=== 检查状态 ===");

    const cmd = `powershell -Command "
        $toolDir = '$env:USERPROFILE\\CompanyHubTools\\wechat-decrypt';
        Write-Output '--- 工具安装 ---';
        if (Test-Path $toolDir\\main.py) { Write-Output '已安装' } else { Write-Output '未安装' };
        Write-Output '';
        Write-Output '--- 微信进程 ---';
        Get-Process WeChat -ErrorAction SilentlyContinue | Select-Object Id,ProcessName | Format-Table -AutoSize;
        Get-Process WXWork -ErrorAction SilentlyContinue | Select-Object Id,ProcessName | Format-Table -AutoSize;
        Write-Output '';
        Write-Output '--- 解密数据 ---';
        if (Test-Path $toolDir\\decrypted) {
            Get-ChildItem $toolDir\\decrypted -File | Select-Object Name,@{N='SizeMB';E={[math]::Round($_.Length/1MB,2)}} | Format-Table -AutoSize;
        } else { Write-Output '无解密数据' };
        Write-Output '';
        Write-Output '--- 导出数据 ---';
        if (Test-Path $toolDir\\export) {
            Get-ChildItem $toolDir\\export -File | Select-Object Name,@{N='SizeMB';E={[math]::Round($_.Length/1MB,2)}} | Format-Table -AutoSize;
        } else { Write-Output '无导出数据' };
    "`;

    wsExec(cmd).then(data => {
        if (data.error) {
            wsOutput("错误: " + data.error);
        } else {
            wsOutput(data.data?.stdout || "(无输出)");
        }
    }).catch(e => {
        wsOutput("请求失败: " + e.message);
    });
}

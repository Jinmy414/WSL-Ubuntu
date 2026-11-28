# 连接和网络排查

## 控制台无法进入桌面

在控制台选择「帮助 → 运行连接诊断」，也可以从安装目录运行 `bin\ds-doctor.cmd`。按下面的顺序找到与你的输出相符的一项，处理后再运行诊断。

1. **发行版已停止。** 看到 `[WSL] Ubuntu-DS 已关机。` 时，诊断会在这里结束。打开 **Ubuntu-DS Console** 或点击「连接桌面」，等启动后再检查。如果显示 `Windows 未注册 Ubuntu-DS。`，先回到[安装指南](installation.md)确认发行版名称和安装进度。
2. **Ubuntu 正在运行，桌面服务尚未就绪。** 看到 `[桌面] GNOME Shell 或远程桌面服务未就绪。` 时，在 PowerShell 运行下面的第一条命令，查看两个用户服务各自的状态。看到 `[桌面] IPv4 中继未运行。` 时，运行第二条检查系统服务。刚启动时可稍候再点「连接桌面」。如果提示找不到服务单元，或服务持续失败，先做[安装前检查](installation.md#安装前检查)，再核对 [GNOME 配置步骤](installation.md#配置-gnome-和-windows-控制台)。

   ```powershell
   wsl.exe -d Ubuntu-DS -- systemctl --user --no-pager status ds-shell-headless.service gnome-remote-desktop-headless.service
   wsl.exe -d Ubuntu-DS -- systemctl --no-pager status ds-rdp-v4.service
   ```

3. **服务已启动，Windows 握手失败。** 看到 `[RDP] Windows 本地端口 3393 握手失败。` 时，继续看下一行。如果显示「Windows 未发现端口监听」，检查 Ubuntu 的 IPv4 中继和 WSL 本地端口转发。在 PowerShell 运行 `wsl.exe -d Ubuntu-DS -- ss -ltn` 查看 Ubuntu 侧监听端口。应由中继监听 `127.0.0.1:3393` 并转发到 `[::1]:3391`。如果显示「端口已有监听」，在 PowerShell 运行 `Get-NetTCPConnection -LocalPort 3393 -State Listen | Select-Object LocalAddress,OwningProcess`，按进程号确认监听者。若确认是其他应用占用，调整该应用后再点「连接桌面」。

   如果显示「服务拒绝安全协商（0x00000003），尚未进入账号登录」，说明 RDP 服务已响应，并报告认证证书不可用。在 Ubuntu-DS 中以配置桌面的普通用户运行 `grdctl --headless status`，核对 TLS 证书和私钥的配置路径，保留默认的凭据隐藏设置。

4. **Windows 握手成功，仍停在登录窗口。** 看到 `[RDP] Windows 本地端口 3393 握手成功。` 表示本机 RDP 端点已经响应，诊断到此尚未验证账号或证书。在远程桌面窗口使用配置 GNOME 时设置的 RDP 凭据；若出现证书提示，按[首次连接](installation.md#首次连接)核对指纹。需要单独查看客户端提示时，可从安装目录运行 `bin\ds-desktop.cmd`。

### 桌面断线后重连

控制台显示「桌面连接中断，正在重试…」时，保持窗口打开，等待它重新连接现有会话。若提示「远程桌面连接失败」，点「连接桌面」重试；仍失败时，从「帮助 → 查看连接日志」查看最近一次尝试停在哪一步。日志位于 `%LOCALAPPDATA%\UbuntuDS\connection.log`。

**重连后只看到空桌面。** 如果 `wsl.exe --list --verbose` 仍显示 Ubuntu-DS 为 `Running`，在 Windows PowerShell 查看 GNOME Shell 用户服务的状态和近期日志。下面的日志命令查看最近 30 分钟；掉线更早时，调整时间范围。

```powershell
wsl.exe -d Ubuntu-DS -- systemctl --user show ds-shell-headless.service -p NRestarts -p ActiveEnterTimestamp
wsl.exe -d Ubuntu-DS -- journalctl --user -u ds-shell-headless.service --since "30 minutes ago" --no-pager
```

`NRestarts` 是服务的自动重启计数，单次看到非零值只能说明此前发生过自动重启。将 `ActiveEnterTimestamp`（最近一次进入活动状态的时间）与掉线时间对齐，再查看该时段日志中是否有 Shell 退出并重新启动的记录。如果确认 Shell 重启，原会话的窗口会随之结束，重新连接无法恢复其中未保存的内容。

普通重连会让 Ubuntu-DS 继续运行。默认关闭整个控制台窗口或选择「关机」会停止发行版，也会结束其中的应用。需要关机时先保存 GNOME 桌面及独立 WSLg 窗口里的工作。只想退出全屏时按 Esc。

## 独立应用提示无法打开显示

从 Windows 启动计算器遇到 `Failed to open display` 或 `cannot open display` 时，在 **Windows PowerShell** 运行以下命令。将最后一行的 `Ubuntu` 换成列表里的实际发行版名称。

```powershell
wsl.exe --list --verbose
wsl.exe --version
wsl.exe -d Ubuntu --exec gnome-calculator --version
```

- 第一条中，所选发行版的 `VERSION` 应为 `2`。如果显示 `1`，可按[首次安装步骤](usage.md#首次只安装一个图形应用)另建 WSL 2 实例。
- 第二条应列出 **WSLg** 版本。如果没有这一项或命令不受支持，按[微软图形应用安装指南](https://learn.microsoft.com/zh-cn/windows/wsl/tutorials/gui-apps)更新 WSL。
- 最后一条只查询计算器版本。若提示找不到程序，请在同一发行版安装 `gnome-calculator`。若显示版本号但运行计算器仍报显示错误，请检查 Windows 的 `%UserProfile%\.wslconfig`。图形支持默认开启。如果文件中已有 `[wsl2]` 下的 `guiApplications=false`，可改为 `true`。保存所有发行版里的工作并关闭控制台后，在 PowerShell 运行 `wsl.exe --shutdown` 会停止所有 WSL 发行版，下次启动即应用新配置。[微软 WSL 配置说明](https://learn.microsoft.com/zh-cn/windows/wsl/wsl-config)

再次从 PowerShell 运行 `wsl.exe -d Ubuntu --exec gnome-calculator`。若已经出现独立窗口，接下来可检查[「开始」菜单的应用入口](usage.md#搜不到应用时)。若仍报同一错误，可在[缺陷报告](https://github.com/Jinmy414/WSL-Ubuntu/issues/new?template=bug.yml)中选择「WSLg 单应用或 Windows『开始』菜单」，附上上述版本和报错。

## Ubuntu 应用的代理未生效

`ds-proxy-watch` 默认使用 Ubuntu 内的 Clash 混合端口 `7897`，也可以切换到跟随 Windows 的手动 HTTP/HTTPS 系统代理。诊断脚本报告 Windows 代理开关、Ubuntu 所选代理、可达性和 GNOME 代理模式，输出中省略代理地址和凭据。若需验证命令实际使用的路径，从安装目录或 ZIP 解压目录运行以下 PowerShell 命令。

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\bin\ds-doctor.ps1 -TestHttps
```

`-TestHttps` 使用项目命令入口的代理逻辑向 `https://example.com/` 发出测试请求，显示 HTTP CONNECT 和目标站点的状态码。`000` 表示未获得目标站点的 HTTP 响应。

通过 `wsl.exe --exec` 直接启动的命令跳过 Bash 的代理初始化。可使用项目命令入口，或显式调用 `/usr/local/bin/ds-proxy-watch --exec <命令>`。缓存了旧设置的应用可能需要重新打开。

### 使用 Ubuntu 内的 Clash

在 Ubuntu 桌面打开 Clash Verge Rev，导入自己的配置并启动代理。使用其「混合端口」，默认示例为 `7897`。保留「系统代理」「TUN 模式」「允许局域网」为关闭状态，由 `ds-proxy-watch` 同步 GNOME 和命令行设置。

使用默认端口时，可直接检查 `--status`。如果 Windows 上也有程序占用同一个端口，Clash 可能自动换端口。把 Ubuntu 内的 Clash 混合端口设为一个独立值，再用下方命令指定同一个值。

```bash
sudo /usr/local/bin/ds-proxy-watch --mode clash 7897
/usr/local/bin/ds-proxy-watch --status
```

`mode=clash` 表示已选择 Ubuntu 本机 Clash。`effective=clash` 表示混合端口通过代理探测。如果 Clash 退出、端口变更或代理不可达，`effective=direct` 表示应用会尝试直接走 WSL 网络路由，Windows 的手动 HTTP/HTTPS 代理不会参与。需要跟随 Windows 手动代理时运行以下命令，已打开的桌面应用可能需要重新打开。

```bash
sudo /usr/local/bin/ds-proxy-watch --mode windows
```

## 提交问题

附上出错步骤、Windows、WSL 和 Ubuntu 版本。完整桌面连接问题可附上 `ds-doctor` 的相关结果。独立应用问题请说明从 PowerShell 启动时的输出，以及「开始」菜单能否找到应用。先删除日志中的真实用户名、主机路径、局域网地址、代理凭据及桌面截图里的私人内容。


## GPU / CUDA 环境检查

打开控制台「帮助 → GPU / CUDA 环境检查」，点「开始检查」。输入框留空时检查 Ubuntu 的系统 Python。若使用 venv 或 Conda，在已激活的项目终端运行 `python -c "import sys; print(sys.executable)"`，将输出的完整 Linux 路径粘贴到输入框，再点「重新检查」。

| 检查项 | 读法 |
| --- | --- |
| NVIDIA GPU | 列出 Ubuntu 中 nvidia-smi 实际识别的显卡及驱动版本。 |
| CUDA 工具链 | 显示 nvcc 路径和版本。缺少编译器时，下面的 PyTorch 检查仍会执行。 |
| PyTorch GPU 运算 | 显示解释器、PyTorch 版本及其构建使用的 CUDA 版本。在当前 CUDA 设备上计算 1² + 2² + 3²，同步并读回结果 14 后显示「通过」。 |

在解压目录的 Ubuntu 终端中也可执行以下命令。第一条使用当前激活的 Python，第二条适合脚本读取。

```bash
python3 bin/ds-gpu.py
python3 bin/ds-gpu.py --python "/path/to/project/.venv/bin/python" --json
```

全部通过时返回 0，有任何一项未通过时返回 1。检查过程中无需 sudo，也不会安装驱动、CUDA 或 Python 包。

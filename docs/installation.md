# 安装 WSL-Ubuntu

准备一台可联网的 Windows 11 x64（Intel 或 AMD）电脑。首次安装需要下载 Ubuntu 和桌面组件。控制台通过 WSL 2 和 Windows 远程桌面客户端（`mstsc.exe`）连接专用的 Ubuntu 26.04 LTS 发行版 `Ubuntu-DS`。第一次安装推荐使用图形向导。需要分别配置 Windows 和 Ubuntu 两端时，直接跳到 [ZIP 手动安装](#使用-zip-手动安装)。

## 使用安装向导

**运行前核对安装器。** 从 [v2.2.1 发布页](https://github.com/Jinmy414/WSL-Ubuntu/releases/tag/v2.2.1) 下载 [Windows 安装器](https://github.com/Jinmy414/WSL-Ubuntu/releases/download/v2.2.1/WSL-Ubuntu-2.2.1-Setup.exe)。右键点击[发行标签中的安装器 SHA-256](https://raw.githubusercontent.com/Jinmy414/WSL-Ubuntu/v2.2.1/checksums/v2.2.1/WSL-Ubuntu-2.2.1-Setup.exe.sha256)，选择“链接另存为”，保存到安装器所在目录，文件名为 `WSL-Ubuntu-2.2.1-Setup.exe.sha256`。若浏览器加上了 `.txt`，请移除该后缀。在此目录打开普通 PowerShell，运行以下命令。

```powershell
$file = '.\WSL-Ubuntu-2.2.1-Setup.exe'
$expected = ((Get-Content -LiteralPath "$file.sha256" -Raw -ErrorAction Stop) -split '\s+')[0]
(Get-FileHash -LiteralPath $file -Algorithm SHA256 -ErrorAction Stop).Hash -eq $expected
(Get-AuthenticodeSignature -LiteralPath $file).Status
```

第一项返回 `True` 表示安装器的 SHA-256 与发行标签中的记录一致。若为 `False`，请暂停安装，通过上面两个官方链接重新下载并核对。如果命令报错，请先检查文件名和所在目录。

第二项显示当前下载文件的 Windows 代码签名状态。若结果为 `NotSigned`，表示该文件未签名，Windows 无法通过代码签名核实发布者身份。

1. 完成核对后，如决定继续安装，双击 **WSL-Ubuntu-2.2.1-Setup.exe**。
2. 在「安装位置」选择 Windows 控制台目录。新建 Ubuntu-DS 时，为虚拟磁盘选择空目录。两处都使用本地盘符路径，各自独立，例如 `D:\UbuntuDS\App` 和 `D:\UbuntuDS\Data`。若向导显示已有 Ubuntu-DS 的磁盘位置，它将复用该发行版。
3. 在「附加功能」勾选需要的应用，也可以全部取消。CC Switch、Clash Verge Rev、ChatGPT 桌面端和 OpenAI Codex CLI 安装在 Ubuntu 中。可勾选「陶橙桌面外观」应用壁纸、Dock 和系统动效。Codex CLI 首次使用时需要登录。
4. 开始安装。向导显示「需要处理」时，点击当前步骤提供的按钮，例如「启用 WSL」或「安装 GNOME 桌面」。按提示创建普通 Linux 用户并设置密码，出现 Linux 命令提示符后输入 `exit` 返回向导。稍后遇到 `sudo` 提示时使用这个密码，输入时终端不会显示字符。
5. 配置 GNOME 时，记下单独设置的远程桌面（RDP）用户名和密码。环境检查超时时，展开「查看详细信息」确认当前步骤，再点「重新检查」。需要取消正在进行的环境检查时，关闭安装向导。若向导显示「需要重启 Windows」，保存工作后重启。如果显示「Windows 已发起重启」，等待本次重启完成。用同一 Windows 账号重新登录，打开下载的同一个安装器，核对已保存的位置和附加功能后继续。如果向导仍在确认虚拟机平台状态，可点「重新检查」。安装完成后转到[首次连接](#首次连接)。

<details><summary>查看安装向导实拍</summary>

![安装向导的五个页面与展开后的进度详情](installer-pages.jpg)

</details>

## 使用 ZIP 手动安装

下载 [WSL-Ubuntu-2.2.1-windows.zip](https://github.com/Jinmy414/WSL-Ubuntu/releases/download/v2.2.1/WSL-Ubuntu-2.2.1-windows.zip)。右键点击[发行标签中的 ZIP SHA-256](https://raw.githubusercontent.com/Jinmy414/WSL-Ubuntu/v2.2.1/checksums/v2.2.1/WSL-Ubuntu-2.2.1-windows.zip.sha256)，选择“链接另存为”，在同一目录保存为 `WSL-Ubuntu-2.2.1-windows.zip.sha256`。若浏览器加上了 `.txt`，请移除该后缀。在此目录打开普通 PowerShell，运行以下命令。

```powershell
$file = '.\WSL-Ubuntu-2.2.1-windows.zip'
$expected = ((Get-Content -LiteralPath "$file.sha256" -Raw -ErrorAction Stop) -split '\s+')[0]
(Get-FileHash -LiteralPath $file -Algorithm SHA256 -ErrorAction Stop).Hash -eq $expected
```

若结果为 `False`，请暂停解压，通过上面两个官方链接重新下载并核对。返回 `True` 后，将 ZIP 解压到 Windows 本地磁盘的固定目录。接下来的命令都从包含 `bin` 和 `setup` 的解压目录运行。

### 准备 Ubuntu-DS

全新 Windows 如果尚未启用 WSL，以管理员身份打开 PowerShell，运行 `wsl.exe --install --no-distribution`。按系统提示重启 Windows，用自己的 Windows 账号登录，回到 ZIP 解压目录，用普通 PowerShell 继续。[微软 WSL 安装说明](https://learn.microsoft.com/zh-cn/windows/wsl/install)

运行 `wsl.exe --list --verbose`。如果已有专用的 Ubuntu 26.04 LTS 发行版 `Ubuntu-DS` 且 VERSION 为 2，可直接进入[安装前检查](#安装前检查)。首次创建时运行以下命令。

```powershell
wsl.exe --update
wsl.exe --install Ubuntu-26.04 --name Ubuntu-DS --version 2
wsl.exe --list --verbose
```

首次打开 Ubuntu 时，按提示创建可使用 `sudo` 的普通用户并设置 Linux 密码。看到 Linux 命令提示符后输入 `exit` 回到 PowerShell，再继续安装前检查。[Canonical 安装文档](https://ubuntu.com/wsl/docs/latest/howto/install-ubuntu-wsl2/)

需要显式配置 Windows 共享网络时，将下载包的 `setup\wslconfig.example` 中的设置合并到 Windows 用户目录的 `.wslconfig`。设置作用于该用户的全部 WSL 2 实例。保存工作并退出所有 WSL 会话后运行 `wsl.exe --shutdown`，再次启动时读取新设置。 [Microsoft WSL 配置文档](https://learn.microsoft.com/zh-cn/windows/wsl/wsl-config)

### 安装前检查

从下载包的解压目录运行以下两个命令。Windows 检查确认 WSL、桌面客户端和本地端口。Ubuntu 检查确认发行版、systemd 用户会话和 RDP 端口。

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\setup\install-windows.ps1 -Check
wsl.exe -d Ubuntu-DS -- bash ./setup/install-guest-desktop.sh --check
```

系统提示启用 systemd 时，在 Ubuntu 的 `/etc/wsl.conf` 中合并以下设置。保存工作并退出 Ubuntu，再从 Windows 运行 `wsl.exe --terminate Ubuntu-DS`，重新执行检查。

```ini
[boot]
systemd=true
```

### 配置 GNOME 和 Windows 控制台

在同一个 PowerShell 窗口依次执行。

```powershell
wsl.exe -d Ubuntu-DS -- bash ./setup/install-guest-desktop.sh
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\setup\install-windows.ps1
```

Ubuntu 安装程序会生成本地 TLS 证书。初次设置时，请按提示创建 RDP 用户名和密码。重复安装使用已有的 RDP 凭据。若要主动重设，向 Ubuntu 安装命令传入 `--reset-rdp-credentials`。 [GNOME Remote Desktop 的单用户无头会话配置](https://github.com/GNOME/gnome-remote-desktop/blob/main/docs/configuration.md#headless-single-user)

从 v1.1.0 起，Ubuntu 安装程序默认从官方 GitHub 安装 Clash Verge Rev，并在本机验证下载包的 SHA-256。首次使用代理需要在 Clash 里导入自己的配置并选择节点。可加 `--skip-clash` 跳过安装，或者在 Ubuntu 内运行 `bash setup/install-clash.sh` 单独重试。 [Clash Verge Rev 官方发布](https://github.com/clash-verge-rev/clash-verge-rev/releases/tag/v2.5.10)

Windows 安装程序默认使用 ZIP 内的 `bin\UbuntuDS-Console.exe`，创建桌面快捷方式与按需启动的保活任务。以前使用的 `-UsePackagedConsole` 参数仍然有效。

## 首次连接

双击 Windows 桌面的 **Ubuntu-DS Console**。看到「请在远程桌面窗口完成登录」时，在 Windows 远程桌面提示框中输入配置 GNOME 时设置的 **RDP 用户名和密码**。安装软件时使用的 `sudo` 密码属于 Linux 用户。进入 GNOME 桌面后，打开一个 Ubuntu 应用即可确认首次登录成功。

若提示验证证书，打开远程桌面提示中的证书详情，查看 SHA-1 指纹。可以与 Ubuntu 安装末尾输出的指纹核对，也可以在 Ubuntu-DS 的默认桌面用户终端重新读取本地证书。

```bash
openssl x509 -in ~/.local/share/gnome-remote-desktop/ubuntu-ds.crt -noout -fingerprint -sha1
```

指纹一致后再确认连接。若不一致，先取消并核对连接目标是否为 `127.0.0.1:3393`，以及是否查看了当前 Ubuntu-DS 的证书。如果提示凭据无效，重新输入配置 GNOME 时设置的账号；确实忘记凭据时，可重新运行 Ubuntu 端安装脚本来重设凭据。在包含 `setup` 的安装目录打开 PowerShell，运行 `wsl.exe -d Ubuntu-DS -- bash ./setup/install-guest-desktop.sh --reset-rdp-credentials --skip-clash`，按提示设置新的 RDP 凭据，再点「连接桌面」。

一直没出现登录窗口时，选择「帮助 → 运行连接诊断」，按[诊断输出](troubleshooting.md#控制台无法进入桌面)区分发行版状态、桌面服务和 Windows 握手问题。已进入桌面后掉线，见[桌面断线后重连](troubleshooting.md#桌面断线后重连)。

## 陶橙桌面与 ChatGPT

安装器中的「陶橙桌面外观」会保存当前用户的外观设置，然后应用壁纸、左侧 Dock 和原生动效。首次新建 Ubuntu-DS 时默认勾选。升级已有工作站时可以自行选择。手动配置时，在解压目录中运行以下命令。

```bash
bash setup/install-components.sh clay
```

如需恢复之前的外观，运行以下命令。此后手动调整过的设置会保留。

```bash
/usr/bin/python3 setup/clay-desktop.py --restore
```

「ChatGPT 桌面端」在 Ubuntu 应用菜单中显示为 **ChatGPT**，使用者自行登录。首次下载约 500 MB，已安装客户端时直接复用。安装 Codex 命令行工具请另行勾选 **OpenAI Codex CLI**。

## 升级与回退

从已有版本升级时，先保存 Ubuntu 中的工作，再关闭旧控制台。运行新版安装器，选择原来的**安装父目录**。例如旧版位于 `D:\UbuntuDS\App\WSL-Ubuntu-2.2.0-windows`，就选择 `D:\UbuntuDS\App`。向导会在该父目录下创建并列的 `WSL-Ubuntu-2.2.1-windows` 目录，复用已注册的 `Ubuntu-DS`，并将桌面快捷方式指向新版。旧版的 `backups` 仍在原目录，清理旧版前请先保存其中的备份。

向导仅在检测到缺少所需 Windows 或 WSL 组件时提示「启用 WSL」。若提示无法确认就绪状态，展开详细信息，检查 WSL 服务和当前账号权限，再点「重新检查」。如果本机已有工作站却提示「安装 Ubuntu」，先用 `wsl.exe --list --verbose` 核对名称和 WSL 版本。只需要更新 Windows 端时，也可以使用下面的 ZIP 方式。两个版本的差异见[更新记录](../CHANGELOG.md)。

- 更新 Windows 控制台时，把新版解压到独立目录，保留旧版目录和下载包。在新目录打开 PowerShell，运行[安装前检查](#安装前检查)中的 Windows 命令。通过后，从同一目录运行 `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\setup\install-windows.ps1`，即可更新桌面快捷方式。回退时可直接打开旧目录中的控制台，或把快捷方式指回旧版。
- 更新 Ubuntu 里的 GNOME、RDP 或代理服务前，先保存工作并用当前安装的控制台备份 `Ubuntu-DS`。旧版可导出 VHDX；支持格式选择的版本也可选 TAR。[备份格式与恢复步骤](usage.md#备份发行版)Windows 控制台与 Ubuntu 服务分别安装。若升级同时改动了 Ubuntu，回退时也需要恢复对应的 Ubuntu 备份。

[控制台日常操作](usage.md) · [返回项目首页](../README.md)

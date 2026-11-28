# 使用 Ubuntu-DS 控制台

双击 Windows 桌面的 **Ubuntu-DS Console**。控制台启动 Ubuntu-DS 后会连接 GNOME 桌面。窗口底部显示连接状态、CPU、内存和运行时间。

| 操作 | 入口 |
| --- | --- |
| 打开 Ubuntu 终端 | 控制台工具栏的「终端」，或运行安装目录中的 `bin\ds.cmd` |
| 从 Windows 运行 Linux 命令 | `bin\ds.cmd <命令>` 会使用 Ubuntu-DS 当前选择的代理模式。需要 root 权限时使用 `bin\ds-root.cmd <命令>` |
| 在独立的远程桌面窗口中连接 | `bin\ds-desktop.cmd` |
| 查看连接卡在哪一步 | 「帮助 → 运行连接诊断」，或运行 `bin\ds-doctor.cmd` |
| 检查 GPU、CUDA 和 PyTorch | 「帮助 → GPU / CUDA 环境检查」，可指定项目使用的 Ubuntu Python 路径 |
| 备份发行版 | 保存工作后，选择「虚拟机 → 备份」。[查看备份进度与保存位置](#备份发行版) |
| 关闭 Ubuntu | 保存工作后，选择「虚拟机 → 关机」。默认情况下，关闭控制台窗口也会停止 Ubuntu-DS |

关机后，在 PowerShell 运行 `wsl --list --verbose`，可以确认 Ubuntu-DS 是否显示为 `Stopped`。任务管理器中的 `VmmemWSL` 属于共享虚拟机，其他运行中的 WSL 2 发行版也会使用它。虚拟机进入空闲状态并达到 `vmIdleTimeout` 后，WSL 会关闭它并释放剩余内存。Windows 11 上的默认空闲等待时间为 1 分钟。[微软 WSL 配置说明](https://learn.microsoft.com/zh-cn/windows/wsl/wsl-config#wslconfig)

## 备份发行版

先保存 GNOME 桌面和独立 WSLg 窗口中的工作。在控制台选择「虚拟机 → 备份」，再选一种格式。确认后，两种备份都会先停止 Ubuntu-DS，再开始导出。

| 菜单选项 | 保存的内容 | 从安装目录用 PowerShell 启动 |
| --- | --- | --- |
| VHDX 虚拟磁盘… | 整块 Ubuntu 虚拟磁盘，适合保留磁盘副本 | `.\bin\ds-backup.cmd` |
| TAR 文件系统… | Ubuntu 文件系统中的文件，包括已安装的软件、配置和用户主目录 | `.\bin\ds-backup.cmd TAR` 或 `.\bin\ds-backup.ps1 -Format TAR` |

在 Ubuntu 中通过 `/mnt/c`、`/mnt/d` 等挂载路径访问的 Windows 文件保存在宿主机上，两种格式都需要另行备份这些文件。

等控制台显示「备份完成」或脚本输出 `Export complete` 后，到本版控制台安装目录的 `backups` 文件夹取带时间戳的 `.vhdx` 或 `.tar` 文件。只有导出成功且文件非空时，脚本才会生成最终文件名。中途要停止，可在备份窗口按 Ctrl+C。

仅 VHDX 导出遇到磁盘共享冲突时会自动重试，最多五次。若持续报告 `ERROR_SHARING_VIOLATION`，请关闭仍在使用 Ubuntu-DS 的程序后重试。要改用 TAR，需重新从菜单或命令行明确选择该格式。

## 验证备份能否恢复

先保存原工作站中打开的文件（包括 WSLg 窗口），关闭原控制台。在 Windows PowerShell 运行 `wsl.exe --list --verbose`，确认原发行版 `Ubuntu-DS` 显示为 `Stopped` 后再继续。为副本选择**未使用的发行版名称**，准备**有足够空间的空目录**。按备份格式选择下面一条命令，把安装目录和备份文件路径换成自己的。导入命令会以所选名称注册副本并保留原工作站。[微软 WSL 导入与导出说明](https://learn.microsoft.com/zh-cn/windows/wsl/basic-commands)

**从 VHDX 导入磁盘副本**

```powershell
wsl.exe --import Ubuntu-DS-VhdCheck D:\WSL\VhdCheck "D:\Backups\Ubuntu-DS-备份时间.vhdx" --vhd
```

**从 TAR 导入文件系统，建立新的 WSL 2 虚拟磁盘**

```powershell
wsl.exe --import Ubuntu-DS-TarCheck D:\WSL\TarCheck "D:\Backups\Ubuntu-DS-备份时间.tar" --version 2
```

验证期间请保持原控制台关闭，用下面的 `wsl.exe -d` 命令按名称进入副本。控制台的 WSL 启停命令指定 `Ubuntu-DS`，而远程桌面客户端连接固定地址 `127.0.0.1:3393`。如果原机和副本同时提供同一端口，可能发生端口冲突或连到另一套桌面。

以 TAR 副本为例，下面的命令查看登录用户和现有主目录。检查 VHDX 副本时，把发行版名称换成上面导入 VHDX 时使用的名称。

```powershell
wsl.exe -d Ubuntu-DS-TarCheck -- whoami
wsl.exe -d Ubuntu-DS-TarCheck -- ls -l /home
```

若默认进入 root，可在 PowerShell 运行 `wsl.exe -d Ubuntu-DS-TarCheck -u 原Linux用户名`，将最后一项换成备份中已有的普通账号。进入副本后用 `id` 核对身份、用 `cd ~` 进入主目录，打开一份熟悉的文档核对内容和访问权限。结束时保存工作、输入 `exit`，再在 PowerShell 运行 `wsl.exe --terminate Ubuntu-DS-TarCheck` 停止这个副本。用 `wsl.exe --list --verbose` 确认副本显示为 `Stopped` 后，再打开原控制台。

## 直接打开一个 Ubuntu 应用

WSLg 可以把已安装的 Linux 应用直接显示为 Windows 窗口。按 **Windows 键**搜索应用名称，选带自己发行版后缀的结果，例如 **Calculator (Ubuntu-DS)**。首次使用可以从下面的计算器开始，无需安装完整 GNOME 桌面、下载控制台或设置远程桌面密码。

### 首次只安装一个图形应用

**1. 在 Windows PowerShell 里选择 Ubuntu。** 运行 `wsl.exe --list --verbose`，按自己的情况继续。

- **已有 Ubuntu 且 VERSION 为 2** 时，记下 NAME 列的完整名称。例如名称是 `Ubuntu-DS`，运行 `wsl.exe -d Ubuntu-DS` 进入它。下文 PowerShell 示例中的 `-d` 后都填写实际名称，星号标出的默认发行版可以照常使用。
- **尚未安装 WSL** 时，以管理员身份打开 PowerShell，运行 `wsl.exe --install` 安装 WSL 和默认的 Ubuntu。如果 Windows 提示重启，请重启并登录，再从「开始」打开 **Ubuntu** 继续初始化。
- **已有 WSL、尚未安装 Ubuntu** 时，在 PowerShell 运行 `wsl.exe --install -d Ubuntu --version 2`。如果安装后没有自动弹出 Ubuntu 终端，运行 `wsl.exe -d Ubuntu` 打开它。[微软 WSL 安装说明](https://learn.microsoft.com/zh-cn/windows/wsl/install)
- **已有 Ubuntu 显示 VERSION 1** 时，WSLg 需要 WSL 2。要保留原来的 Ubuntu，可在当前版 WSL 运行 `wsl.exe --install -d Ubuntu-26.04 --name Ubuntu-Apps --version 2`，把 `Ubuntu-Apps` 换成尚未使用的名称。如果希望转换原发行版，请先备份文件，再按微软的说明操作。[WSL 版本转换](https://learn.microsoft.com/zh-cn/windows/wsl/basic-commands#set-wsl-version-to-1-or-2)

**2. 在 Ubuntu 终端安装计算器。** 新装的 Ubuntu 首次启动时会请你创建普通 Linux 用户并设置密码。看到 Linux 命令提示符后，用该用户运行下面两行。若 `sudo` 提示输入密码，请输入这个 Linux 用户的密码；输入时屏幕不会显示字符。

```bash
sudo apt update
sudo apt install --no-install-recommends gnome-calculator
```

**3. 回到 Windows 打开计算器。** 安装完成后输入 `exit` 离开 Ubuntu 终端。按 **Windows 键**搜索 `Calculator` 或「计算器」，选择带刚才发行版名称的结果，例如 **Calculator (Ubuntu)**。当带数字键盘的计算器出现在独立窗口中，就可以用 **Alt+Tab** 在它与 Windows 应用之间切换了。[搜不到应用时](#搜不到应用时)

<details><summary>查看单独运行的 Ubuntu 计算器</summary>

<img src="wslg-calculator.png" width="245" alt="从 Windows 开始菜单唤醒 Ubuntu 后，GNOME 计算器的历史记录显示 8 × 9 = 72。">

实拍来自 Ubuntu 26.04.1。该 WSL 2 测试发行版原本处于 `Stopped` 状态，点击 Windows「开始」菜单中原有的快捷方式即可唤醒它，并在独立窗口算出 8 × 9 = 72。

</details>

### 搜不到应用时

在 Windows「开始 → 所有应用」中查看对应发行版的分组，或在 PowerShell 运行 `Get-StartApps | Where-Object Name -like '* (Ubuntu*)'` 查看带 Ubuntu 后缀的已注册应用。自定义发行版名称时，将筛选条件中的 `Ubuntu*` 换成实际名称。如果已装好计算器，可以在 PowerShell 直接启动它。将下面的 `Ubuntu` 换成 `wsl.exe --list --verbose` 中所选发行版的名称。

```powershell
wsl.exe -d Ubuntu --exec gnome-calculator
```

若提示找不到 `gnome-calculator`，回到同一发行版执行上面的安装命令。若提示 `Failed to open display` 或 `cannot open display`，请[检查 Windows 上的 WSLg 图形支持](troubleshooting.md#独立应用提示无法打开显示)。

### 从 Windows 打开一份文件

**1. 安装编辑器。** 在 Windows PowerShell 里，把下面的 `Ubuntu` 换成你安装计算器时使用的发行版名称（可用 `wsl.exe --list --verbose` 查看）。若 `sudo` 询问密码，输入该 Ubuntu 普通用户的密码。

```powershell
$ubuntu = 'Ubuntu'
wsl.exe -d $ubuntu -- sudo apt update
wsl.exe -d $ubuntu -- sudo apt install --no-install-recommends gnome-text-editor
```

**2. 新建一份 Windows 笔记。** 在同一个 PowerShell 窗口运行以下命令。笔记保存在 Windows 用户目录的「Ubuntu 笔记」文件夹中，文件名带有创建时间。

```powershell
$dir = Join-Path $env:USERPROFILE 'Ubuntu 笔记'
$name = '第一份笔记 {0}.txt' -f (Get-Date -Format 'yyyyMMdd-HHmmssfff')
$null = New-Item -ItemType Directory -Path $dir -Force -ErrorAction Stop
$note = New-Item -ItemType File -Path $dir -Name $name -ErrorAction Stop
wsl.exe -d $ubuntu --cd "$dir" --exec gnome-text-editor --standalone "$name"
```

**3. 保存并读回。** 在弹出的编辑器窗口输入一行文字，按 **Ctrl+S**，然后关闭该窗口。回到刚才的 PowerShell，运行以下命令。看到刚输入的那一行，就确认修改已保存到 Windows 文件。

```powershell
Get-Content -LiteralPath $note.FullName -Encoding UTF8
```

### 从 PowerShell 打开文本编辑器

如果 Ubuntu-DS 已安装 GNOME 文本编辑器，可以直接运行以下命令。`--standalone` 会启动独立实例，即使 GNOME 桌面里已打开编辑器，也能在 Windows 桌面另开一个窗口。

```powershell
wsl.exe -d Ubuntu-DS --exec env GDK_BACKEND=wayland WAYLAND_DISPLAY=/mnt/wslg/runtime-dir/wayland-0 gnome-text-editor --standalone
```

应用安装在所选发行版的 Linux 文件系统中。保存在 Linux 主目录的文件属于该实例；通过 `/mnt/c`、`/mnt/d` 等挂载路径编辑的文件仍保存在对应的 Windows 磁盘上。在控制台关机或按默认设置关窗会停止 `Ubuntu-DS`，请先保存在该发行版中打开的工作。

[连接和网络排查](troubleshooting.md) · [返回项目首页](../README.md)

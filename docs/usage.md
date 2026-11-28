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

选择「虚拟机 → 备份」并确认后，控制台会打开备份窗口，停止 Ubuntu-DS 并导出虚拟磁盘。保持窗口打开，直到控制台显示「备份完成」。此时可在控制台安装目录的 `backups` 文件夹找到带时间戳的 `Ubuntu-DS-*.vhdx`。只有 WSL 成功结束导出且文件非空时，才会生成这个最终文件名。

如果 WSL 仍在释放磁盘，备份窗口会提示等待并自动重试，最多五次。要中途停止，请在**备份窗口**按 Ctrl+C，等待控制台退出「备份中」状态。若控制台提示磁盘持续占用，请关闭仍在使用 Ubuntu-DS 的程序，稍后再备份。

## 验证备份能否恢复

在已有 VHDX 备份的情况下，可以从 PowerShell 把它恢复到一个独立的 WSL 2 发行版。先运行 `wsl --list --verbose`，为副本选一个尚未使用的名称，并准备一个空目录。把下面的文件名和路径换成自己的。

```powershell
wsl.exe --import Ubuntu-DS-RestoreCheck D:\WSL\RestoreCheck "D:\Backups\Ubuntu-DS-备份时间.vhdx" --vhd
wsl.exe -d Ubuntu-DS-RestoreCheck -- ls /home
```

在副本中打开自己的文件，核对关键文件的内容。控制台仍连接原来的 `Ubuntu-DS`。使用 `--import` 时，副本的磁盘与原始备份可以分别保留。[微软 WSL 导入与导出命令](https://learn.microsoft.com/zh-cn/windows/wsl/basic-commands)

如果导出 VHDX 时报 `ERROR_SHARING_VIOLATION`，先保存工作，关闭使用 Ubuntu-DS 的程序，再重试。`wsl --list --verbose` 显示 `Stopped` 后，Windows 仍可能占用虚拟磁盘。若重试后仍报错，可在空间充足的目录下使用 TAR 导出文件系统，为每份备份选一个新文件名。

```powershell
wsl.exe --export Ubuntu-DS "D:\Backups\Ubuntu-DS-文件备份.tar"
```

等导出命令成功退出后，选择未使用的发行版名称和空目录，导入 TAR 并在副本中核对自己的文件。

```powershell
wsl.exe --import Ubuntu-DS-TarCheck D:\WSL\TarCheck "D:\Backups\Ubuntu-DS-文件备份.tar" --version 2
wsl.exe -d Ubuntu-DS-TarCheck -- ls /home
```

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

若提示找不到 `gnome-calculator`，回到同一发行版执行上面的安装命令。若提示无法打开显示，先确认该发行版的 VERSION 为 2，再按微软说明检查 WSLg。[微软 WSL 图形应用指南](https://learn.microsoft.com/zh-cn/windows/wsl/tutorials/gui-apps)

### 从 Windows 打开一份文件

已安装 GNOME 文本编辑器时，可以从 PowerShell 直接打开 Windows 上的文本文件。例如，要编辑 `D:\工作资料\笔记.txt`，运行下面的命令。将发行版名称、目录和文件名换成自己的。

```powershell
wsl.exe -d Ubuntu-DS --cd "D:\工作资料" --exec gnome-text-editor --standalone "笔记.txt"
```

编辑器会在独立窗口中打开。按 **Ctrl+S** 保存后，从 Windows 再次打开同一文件即可看到修改。

### 从 PowerShell 打开文本编辑器

如果 Ubuntu-DS 已安装 GNOME 文本编辑器，可以直接运行以下命令。`--standalone` 会启动独立实例，即使 GNOME 桌面里已打开编辑器，也能在 Windows 桌面另开一个窗口。

```powershell
wsl.exe -d Ubuntu-DS --exec env GDK_BACKEND=wayland WAYLAND_DISPLAY=/mnt/wslg/runtime-dir/wayland-0 gnome-text-editor --standalone
```

**Ubuntu-DS Console** 连接名为 `Ubuntu-DS` 的发行版。若在另一个 Ubuntu 实例中安装应用，应用和文件会保存在所选实例里。在控制台关机或按默认设置关窗会停止 `Ubuntu-DS`，请先保存在该发行版中打开的工作。

[连接和网络排查](troubleshooting.md) · [返回项目首页](../README.md)

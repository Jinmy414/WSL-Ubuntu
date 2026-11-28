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

按 **Windows 键**打开「开始」，搜索已安装的应用名称。例如，搜索 `Calculator`，选择 **Calculator (Ubuntu-DS)**。名称末尾的 `(Ubuntu-DS)` 表示它来自这套工作站。显示名称可能随系统语言变化，例如窗口标题可能显示为「计算器 (Ubuntu-DS)」。可用入口取决于 Ubuntu-DS 中已安装的应用。

WSLg 将应用窗口显示在 Windows 桌面上，可以用 **Alt+Tab** 在它和 Windows 应用之间切换。「开始」菜单的快捷方式通过 WSL 自带的 `wslg.exe` 启动应用，无需先打开控制台或输入 RDP 密码。要回到带 Dock 的完整 GNOME 桌面，打开 **Ubuntu-DS Console**，通过 RDP 连接原来的桌面会话。

独立应用与控制台共用同一个 Ubuntu-DS 发行版。在控制台选择「关机」或按默认设置关闭控制台窗口，都会停止该发行版。请先保存独立应用中的工作。

### 首次只安装一个图形应用

先按[准备 Ubuntu-DS](installation.md#准备-ubuntu-ds)注册 WSL 2 发行版并创建普通用户。只使用单个应用时，在 PowerShell 运行 `wsl.exe -d Ubuntu-DS` 进入 Ubuntu。以下命令安装 GNOME 计算器。

```bash
sudo apt update
sudo apt install --no-install-recommends gnome-calculator
```

安装完成后，从 Windows「开始」搜索计算器。这条路径无需安装完整 GNOME 桌面、配置远程桌面密码或运行 Windows 控制台安装器。

<details><summary>查看单独运行的 Ubuntu 计算器</summary>

<img src="wslg-calculator.png" width="245" alt="从 Windows 开始菜单打开的 GNOME 计算器，窗口内显示基本模式和数字键盘。">

实拍来自新建的 Ubuntu 26.04 WSL 2 测试发行版。关闭这个窗口即可退出计算器。

</details>

### 从 Windows 打开一份文件

已安装 GNOME 文本编辑器时，可以从 PowerShell 直接打开 Windows 上的文本文件。例如，要编辑 `D:\工作资料\笔记.txt`，运行下面的命令。将目录和文件名换成自己的。

```powershell
wsl.exe -d Ubuntu-DS --cd "D:\工作资料" --exec gnome-text-editor --standalone "笔记.txt"
```

编辑器会在独立窗口中打开。按 **Ctrl+S** 保存后，从 Windows 再次打开同一文件即可看到修改。

### 搜不到应用时

1. 在「开始 → 所有应用」中查看 **Ubuntu-DS** 分组。也可以在 Windows PowerShell 中列出带发行版后缀的入口，再按显示的名称搜索。

   ```powershell
   Get-StartApps | Where-Object { $_.Name -like '* (Ubuntu-DS)' } | Select-Object -ExpandProperty Name
   ```

2. 如果列表中没有目标应用，先在 Ubuntu-DS 中确认它已经安装。若整个分组都没有，运行 `wsl.exe --list --verbose`，确认有名为 `Ubuntu-DS` 的发行版且 VERSION 为 2。[微软 WSL 图形应用指南](https://learn.microsoft.com/zh-cn/windows/wsl/tutorials/gui-apps)

### 从 PowerShell 打开文本编辑器

如果 Ubuntu-DS 已安装 GNOME 文本编辑器，可以直接运行以下命令。`--standalone` 会启动独立实例，即使 GNOME 桌面里已打开编辑器，也能在 Windows 桌面另开一个窗口。

```powershell
wsl.exe -d Ubuntu-DS --exec env GDK_BACKEND=wayland WAYLAND_DISPLAY=/mnt/wslg/runtime-dir/wayland-0 gnome-text-editor --standalone
```

[连接和网络排查](troubleshooting.md) · [返回项目首页](../README.md)

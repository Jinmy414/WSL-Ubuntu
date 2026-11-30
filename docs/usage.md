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

## 直接进入原工作站终端

已经安装 Ubuntu-DS 时，在 Windows PowerShell 运行下面的命令。它会以该发行版的默认 Linux 用户打开终端，起始目录是该用户的主目录。

```powershell
wsl.exe -d Ubuntu-DS --cd ~
```

在终端运行 `whoami` 和 `pwd` 可以确认账号和目录，输入 `exit` 返回 Windows。需要操作原 GNOME 会话中已经打开的窗口时，请使用 **Ubuntu-DS Console**。

[连接和网络排查](troubleshooting.md) · [返回项目首页](../README.md)

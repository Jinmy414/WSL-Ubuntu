<img src="docs/workstation-cover.webp" width="100%" alt="WSL-Ubuntu · 陶橙色工作站横幅">

# Windows 上的 Ubuntu 桌面

在 Windows 11 x64 上双击 **Ubuntu-DS Console**，通过本机远程桌面（RDP）进入 WSL 2 中的 GNOME。回到熟悉的 Ubuntu 桌面，继续使用原有的应用、项目和个人配置。

[<img src="docs/download-windows.svg" width="195" height="36" align="middle" alt="下载 Windows 安装器">](https://github.com/Jinmy414/WSL-Ubuntu/releases/download/v2.2.1/WSL-Ubuntu-2.2.1-Setup.exe)　·　[下载 ZIP](https://github.com/Jinmy414/WSL-Ubuntu/releases/download/v2.2.1/WSL-Ubuntu-2.2.1-windows.zip)　·　[v2.2.1 发布说明与校验值](https://github.com/Jinmy414/WSL-Ubuntu/releases/tag/v2.2.1)

[安装指南](docs/installation.md#使用安装向导) · [首次登录](docs/installation.md#首次连接) · [控制台](docs/usage.md) · [联系维护者](#联系)

<a href="docs/ubuntu-ds-console.png"><img src="docs/ubuntu-ds-console-preview.webp" width="100%" alt="Ubuntu-DS 控制台实拍：GNOME 桌面、左侧应用栏和窗口底部的资源状态栏。点击查看原图。"></a>

## 打开你的桌面

**第一次使用**　运行安装器，完成 Ubuntu-DS 配置。第一次连接时，输入配置 GNOME 时设置的远程桌面用户名和密码。[安装步骤](docs/installation.md#使用安装向导) · [首次登录与证书核对](docs/installation.md#首次连接)

**已经安装**　双击 Windows 桌面的 **Ubuntu-DS Console**。要在独立的远程桌面窗口中使用同一工作站，可运行安装目录里的 `bin\ds-desktop.cmd`。[控制台操作](docs/usage.md)

| 工作站维护 | 指南 |
| --- | --- |
| 无法进入桌面或连接中断 | [远程桌面排障](docs/troubleshooting.md) · [连接原理](docs/architecture.md) |
| 备份文件或迁移工作站 | [备份 Ubuntu-DS](docs/usage.md#备份发行版) · [验证备份能否恢复](docs/usage.md#验证备份能否恢复) |
| 更新已有安装 | [升级与回退](docs/installation.md#升级与回退) · [版本记录](CHANGELOG.md) |

## 联系

维护者 **Jinmy414**　·　邮箱 **[1792267909@qq.com](mailto:1792267909@qq.com)**

安装或使用问题可在 [GitHub Issues](https://github.com/Jinmy414/WSL-Ubuntu/issues) 反馈。涉及安全问题时，请使用[私下报告渠道](SECURITY.md)。

[使用许可](LICENSE) · [v1.0.1 源码版](https://github.com/Jinmy414/WSL-Ubuntu/tree/v1.0.1) · [历史 MIT 许可](LEGACY-MIT.txt)

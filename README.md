# 一二桌宠 · YierDeskPet

Windows 桌面上一二和布布的互动小剧场，带文字私聊、四人房间、角色朗读和定时陪伴。

## 在 Windows 上构建

使用 Windows 10/11 x64、PowerShell 7 和 Python 3.12，在仓库根目录执行以下命令。

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-build.txt
./source/build.ps1
./source/dist/YierDeskPet/YierDeskPet.exe
```

构建脚本从已发布的 v56 程序包中提取运行素材，先验证 SHA-256，只解出动画、头像和音频。已有原版文件时可指定 `-Baseline C:\Downloads\v56.zip`。构建依赖该素材包。角色、图片、配音等第三方内容的权利归各自权利人所有。

## 数据和联网

- 离线互动可在本机运行。故事进度、设备编号和房间会话存放在当前 Windows 用户的本地应用数据目录。
- AI 文字聊天会把聊天内容和相关上下文发给中转服务，经火山方舟生成回复。免邀请码私聊使用本机随机编号和网络地址限额。建房和私人朗读需要邀请码，房间成员按权限朗读。
- 可选的输入联动会读取本机输入活动。不要在公共屏幕上展示敏感内容。房间头像只上传缩小后的图片。
- 克隆后默认连接原服务。自行部署请修改客户端服务地址和更新地址，并使用自己的签名体系。

## 源码与发布

- `source/deskpet.py` 和 `source/daily_chat.py` 负责桌宠、每日播报和主动聊天。
- `source/ark_chat_service.py`、`room_store.py`、`bear_memory.py` 和 `private_quota.py` 是服务端代码。运行时从环境读取配置。语音服务另需模型、预设和依赖。
- 推送到 main 触发 Windows 自动测试、打包和独立运行检查。成功后在 Actions 保存 14 天构建产物。构建号为工作流运行编号加 56。
- GitHub 构建产物未经正式签名。独立的 AWS 发布服务核对仓库、分支、运行者、提交、工作流和产物摘要后，在服务器内签名并发布更新。仓库只包含验签公钥。维护者电脑无需开机。
- 通过启动器启动时，启动器会检查更新。v58 起新启动器在运行期间约每 10 分钟检查一次。旧启动器仍沿用原有周期，也可右键桌宠手动检查更新。

请勿提交本地配置、会话、聊天数据库、密钥或真实用户数据。

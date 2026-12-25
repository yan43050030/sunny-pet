# Sunny 桌宠

Windows 11 上的桌面宠物：Sunny 的形象，接 DeepSeek 或其他兼容 OpenAI 接口的大模型。默认没有声音，不会开机自启。
基于开源项目 [xfy-desktop（mypet）v0.1.4](https://github.com/Kylin93CN/xfy-desktop) 修改。

**使用方法和验收步骤都在这里：[使用与验收说明.md](使用与验收说明.md)**

## 在你的电脑上做出来

不用装 Python、Node 或编译工具，只用 Windows 自带的程序。D 盘留 1 GB 空间就够。

1. **拿到这个仓库**，两种办法选一种，都放到路径短一点的地方，例如 D 盘根目录：
   - 点绿色的 **Code**，再点 **Download ZIP**，然后完整解压。
   - 或者用 git：

     ```
     git clone --depth 1 --single-branch --branch main https://github.com/yan43050030/sunny-pet.git D:\sunny-pet
     ```

2. **双击 `build-sunny.cmd`**。它会从原项目的 GitHub 发布页下载官方便携包（89 MB，断了再运行会接着下），核对校验值，换上 Sunny 的文件，再逐个检查。
   Windows 如果提醒「已保护你的电脑」，是因为脚本没有数字签名：点「更多信息」，再点「仍要运行」。
3. 看到「做好了」以后，打开 `Sunny-Desktop\1-Sunny`，双击 `xfy-desktop.exe`。

接下来怎么填密钥、怎么试、怎么退出，见 [使用与验收说明.md](使用与验收说明.md)。[试用说明.txt](试用说明.txt) 是它的简短版，构建时会放进成品文件夹。

**已经下载过官方包？** 把 `XiaoFeiYu-Desktop-0.1.4-windows-x64.zip` 放在这个仓库的文件夹或「下载」文件夹里，脚本会直接用它；也可以把它拖到 `build-sunny.cmd` 上。

**以后更新：** 重新拿一次仓库，再双击 `build-sunny.cmd`。放在同一个文件夹里时，`1-Sunny` 里的设置和聊天记录会保留。

## 加上 Lily 的声音（可以以后再做）

先做好上面的 `1-Sunny`。语音包约 346 MB，切成 8 份放在 [lily-voice 分支](https://github.com/yan43050030/sunny-pet/tree/lily-voice)，安装时 D 盘再留 2.5 GB 空间。

1. **拿语音包**，两种办法选一种：
   - 在 lily-voice 分支的页面点 **Code**，再点 **Download ZIP**，解压到仓库文件夹旁边。网不稳的话，也可以逐个点开 8 个文件下载，放进仓库里新建的 `lily-voice` 文件夹。
   - 或者在仓库文件夹里运行：

     ```
     git clone --depth 1 --single-branch --branch lily-voice https://github.com/yan43050030/sunny-pet.git lily-voice
     ```

2. 准备好 Lily 的两个权重文件 `lily-v2-e15.ckpt` 和 `lily-v2_e12_s1176.pth`。它们不在这个仓库里。
3. 退出桌宠，双击 `add-lily.cmd`，按提示依次选这两个文件。它会合并并核对语音包，再从 PyPI 下载三个运行库（不到 1 MB）。
4. 看到「装好了」以后，打开 `Sunny-Desktop\2-Sunny-Lily`，双击 `xfy-desktop.exe`。声音仍是关的，怎么打开见使用与验收说明的 3.3。

## 仓库里有什么

| 位置 | 内容 |
| --- | --- |
| `build-sunny.cmd`、`build/` | 构建脚本，和成品每个文件的校验值 |
| `resources/default-roles/` | Sunny 的头像和透明动画 |
| `add-lily.cmd`、`packaging/lily/` | 加上 Lily 声音的安装脚本 |
| `services/`、`apps/desktop/` | 后端和界面源码，`apps/desktop/dist` 是编译好的界面 |
| `tests/` | 测试 |
| `docs/` | 原项目的说明和安装指南 |

和原版比改了这些：语音默认关闭；大模型地址可以自己填，每个地址的密钥分开保存；主角色换成 Sunny；开声音时先出文字，再一句一句出声。

改了源码或界面以后，运行 `python build/make_list.py 官方包.zip` 更新校验值，再双击 `build-sunny.cmd`。

原版自带的 8 段角色动画没有放进来，构建时直接取自官方包。要跑测试（`python -m unittest discover -s tests`），先把官方包里 `resources/default-roles/videos/builtin` 的文件复制到同名文件夹，否则会有 6 项失败。

## 许可

- 代码沿用原项目的 [MIT 许可](LICENSE)，版权归原作者。
- 界面里打包的组件见 [licenses/frontend.txt](licenses/frontend.txt)。
- 「深深」角色动画的署名和非商业使用说明见 [ATTRIBUTION.md](apps/desktop/public/pet-assets/upstream-shenshen/ATTRIBUTION.md)，动画本身不在这个仓库里。
- Sunny 的形象和动画不在 MIT 许可范围内。

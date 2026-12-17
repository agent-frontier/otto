# Otto

[English](README.md) · [项目主页](https://agent-frontier.github.io/otto/) · [使用指南](docs/usage.md)

重新开始，不等于把有用的经验也丢掉。你来定目标，Otto 给模型一个 Bash 终端和一份可编辑的对话记录。
用什么方法、保留哪些上下文，由模型自己决定。

## 为什么做 Otto

假设你要合并两份销售记录，同一笔订单出现在两个文件里。第一次计算时，模型把它算了两次。
核对总额就能发现问题。我们希望另一个智能体可以参考这次检查的结果，换个方法重试，
又不覆盖之前的工作。最终采用哪个结果，由你决定。

| 状态 | 功能 |
|---|---|
| 可用 | 终端、浏览器、编辑历史、用量统计和检查点。 |
| 实验性 | 使用 Python 3.11 及以上版本的可选 SDK 连接 [GitHub Copilot](docs/copilot.md)。 |
| 计划中 | Rust 和 Tauri、隔离的并行任务、共享经过验证的经验。 |

## 快速开始

在 Linux、macOS 或 Windows 的 WSL2 中使用 Git 和 [uv](https://docs.astral.sh/uv/)。

**当前版本没有沙箱。** 命令直接以你的权限执行，不会逐条确认。
请在一次性环境中处理不可信的项目。

```sh
git clone https://github.com/agent-frontier/otto.git
cd otto
uv sync --locked --python 3.12 --extra dev
uv run --no-sync otto --version
```

最后一行会显示 `otto` 和版本号，不会调用模型。PyPI 上的同名包是另一个项目。

选择[模型服务](docs/usage.md#providers)，或按 [Copilot 指南](docs/copilot.md)配置。
运行 `uv run otto` 打开终端界面，或用 `uv run otto web` 打开浏览器。
数据默认保存在 `~/.otto`，不会导入其他应用的账号或会话。

## 详细说明

[设置](docs/config.md) · [安全](docs/security.md) · [工作台](docs/workbench.md) ·
[桌面端](desktop/README.md) (Node 22.12+)

Otto 源自 [Microsoft FreeHand](https://github.com/microsoft/FreeHand)，由独立团队维护。
[MIT 许可证](LICENSE) · [第三方声明](THIRD_PARTY_NOTICES.md)

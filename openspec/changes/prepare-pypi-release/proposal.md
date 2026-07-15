## Why

`openspec-patcher` 已具备可运行的 CLI，但尚未具备可验证、可发布到 PyPI 的项目元数据、分发清单和自动化发布路径。发布准备应明确保留需要项目维护者确认的身份与法律信息。

## What Changes

- 补齐标准 Python 项目元数据、源码分发清单和发布工具可选依赖。
- 增加发行说明、维护者发布清单与本地构建验证流程。
- 增加 GitHub Actions 的测试与 PyPI Trusted Publishing 工作流。
- 验证 wheel 与 sdist 包含运行所需的资源文件和可用命令行入口。

## Capabilities

### New Capabilities
- `pypi-distribution`: 构建、检查和安装可发布的 source/wheel 分发包。
- `release-automation`: 在标签发布后通过 GitHub OIDC 向 PyPI 发布经过验证的分发包。

### Modified Capabilities

- 无。

## Impact

- 修改 `pyproject.toml`，新增发布文档、MANIFEST 和 GitHub 工作流。
- 不改变 patch 渲染或 CLI 的运行时行为。
- 维护者必须在首次发布前填写许可证、作者、仓库 URL、PyPI 项目和 Trusted Publisher 配置。

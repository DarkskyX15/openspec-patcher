## Why

OpenSpec 生成的英文 skills 会影响模型的默认输出语言。直接维护 OpenSpec 的翻译 fork 成本高，且会偏离上游。需要一个独立的本地工具，以可审计、可回退的 patch 在现有 OpenSpec 项目中调整 skill 内容。

## What Changes

- 提供 `osp` Python CLI，用于安装、列出、应用和回退 JSON patch。
- 使用 `paths.json` 将 OpenSpec skill ID 和 coding tool 映射到项目内 skill 路径。
- 支持按 OpenSpec 版本范围选择按行替换 operation，并将多个 patch 从共同基线同时重渲染。
- 在项目根目录创建 `openspec.patch`，记录基线 skill 内容、激活 patch 的 ID 与哈希、以及渲染结果哈希。
- 提供 `restore -f`，在明确要求时忽略当前 skill 哈希并强制重建。

## Capabilities

### New Capabilities
- `patch-catalog`: 管理内置与用户安装的 patch，并校验 patch 文档和哈希。
- `skill-patch-rendering`: 按版本范围解析 patch、从原始 skill 同时渲染多个 patch，并维护可回退清单。
- `patch-cli`: 提供项目发现、应用、状态、列出和回退命令。

### Modified Capabilities

- 无。

## Impact

- 新增 Python 包、内置资源和 pytest 测试。
- 目标项目根目录会在首次 patch 时生成 `openspec.patch`。
- 用户级数据目录会保存安装的 patch 与最近使用的 patch ID。

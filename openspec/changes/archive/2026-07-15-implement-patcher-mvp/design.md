## Context

工具在 OpenSpec 项目中修改由不同 coding tool 使用的 `SKILL.md`。Operation 的行号必须始终相对于未修改的原始 skill；增量修改会在多 patch 场景产生行偏移。

## Goals / Non-Goals

**Goals:**
- 在无第三方运行时依赖的 Python CLI 中实现 patch 安装、应用、状态和回退。
- 用 `paths.json` 消除 tool/skill 路径硬编码。
- 支持多个不重叠 patch 的可重复渲染和单个 patch 回退。
- 对手工改动、缺失 patch 和版本不匹配显式失败。

**Non-Goals:**
- 不翻译完整 OpenSpec skill。
- 不支持模糊文本、正则或 Markdown 结构定位。
- 不支持重叠 position 的合并策略。
- 暂不处理 Nuitka 打包。

## Architecture

`cli` 解析命令；`project` 定位项目根目录；`registry` 从资源读取 skill 路径；`catalog` 管理内置和用户 patch；`manifest` 读写项目 `openspec.patch`；`renderer` 根据原始内容产生最终 skill；`engine` 编排验证、写入和回退。

用户级 patch 仓库位于平台数据目录：Windows 使用 `%LOCALAPPDATA%/openspec-patcher/patches`，Linux 使用 `$XDG_DATA_HOME` 或 `~/.local/share`，macOS 使用 `~/Library/Application Support`。用户状态与 patch 仓库同级。

## Patch Format

```json
{
  "schemaVersion": 1,
  "id": "zh-cn-output",
  "name": "Simplified Chinese output",
  "operations": {
    "1.4.0-1.4.3,1.5.0": [
      {
        "content": "replacement text",
        "positions": [
          {"tool": "opencode", "skill": "openspec-apply-change", "startLine": 12, "endLine": 12}
        ]
      }
    ]
  }
}
```

一个版本键由逗号分隔的精确 `MAJOR.MINOR.PATCH` 或包含端点的 `from-to` 范围组成。不同版本键的范围不得重叠。每个 operation 将 `content` 写入全部 positions；同一目标文件的 position 也不得重叠。

## Manifest and Rendering

项目根目录的 `openspec.patch` 保存：

- `baseSkills`：每个被修改 skill 的路径、tool、ID、完整 `originalContent` 与原始哈希。
- `activePatches`：仅 `{ id, sha256 }`，不复制 patch 文档或版本。
- `renderedSkills`：当前渲染结果的哈希。

应用或回退时，工具从本机 catalog 解析全部 active patch，并要求其 ID 与哈希等于 manifest 记录。每个 position 根据对应 base skill front matter 的 `metadata.generatedBy` 选择唯一版本键。所有 position 汇集后，从 `originalContent` 按起始行倒序替换，形成最终内容。

普通 apply/restore 必须先验证当前文件哈希等于 manifest 渲染哈希。`restore -f` 仅跳过该当前文件哈希检查；它仍校验剩余 patch 的存在、哈希、版本、行范围与重叠。

## Error Handling

- 版本键不匹配、解析失败、位置越界或区间重叠：不写文件。
- 当前内容漂移：普通操作失败；仅回退可通过 `-f` 覆盖。
- 缺少已激活 patch 或 SHA 不一致：不写文件。
- 写入前在内存中计算所有输出；使用临时文件和替换操作提交文件及 manifest。

## Testing

- 版本范围解析和版本键重叠验证。
- 单 patch 与多 patch 的共同基线渲染。
- 行偏移不会影响后续 patch。
- 区间冲突、内容漂移、缺失 patch 与哈希不一致。
- `restore` 与 `restore -f`。
- CLI install、list、apply、status 的基本流程。

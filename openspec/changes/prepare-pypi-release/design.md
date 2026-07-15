## Context

当前项目可以构建 wheel，但元数据只包含最低字段，且未声明可重复的发布校验、sdist 内容或安全发布通道。运行时资源通过 `importlib.resources` 加载，发布产物必须保留 `paths.json` 和内置 patches。

## Goals / Non-Goals

**Goals:**
- 产生可由 PyPI 接受并由 `pip` 安装的 wheel 与 sdist。
- 让 CI 在发布前执行测试、构建和元数据检查。
- 使用 GitHub OIDC Trusted Publishing，避免保存 PyPI API token。
- 将需要维护者作出法律或身份决策的字段集中记录。

**Non-Goals:**
- 不发布包或创建 PyPI 项目。
- 不选择许可证、维护者身份或公开仓库 URL。
- 不引入运行时第三方依赖。

## Decisions

- 使用 setuptools 的显式 `src` 包发现和 `MANIFEST.in`。这同时保证 wheel 与 sdist 包含资源；仅依赖默认 sdist 推断不够透明。
- 将 `build` 与 `twine` 作为可选 `publish` 依赖，而非运行时依赖。终端用户安装不会获得无关工具。
- GitHub Actions 分为验证与发布两个 jobs。发布 job 仅在版本 tag 触发，并由 `pypa/gh-action-pypi-publish` 以 OIDC 执行。
- 发布检查单记录待填元数据。缺少的事实不使用虚假占位符写入 PyPI 元数据。

## Risks / Trade-offs

- Trusted Publisher 需在 PyPI 网页手动建立对应关系 → 文档列出精确配置字段并在 workflow 中固定 workflow 文件名。
- 包名可能已被占用 → 在首次发布前由维护者检查并确认名称。
- `openspec.patch` 是项目运行时状态 → 保持在 `.gitignore`，不打入 source distribution。

## Migration Plan

1. 维护者填写发布清单中的许可证、作者、仓库和 PyPI 信息。
2. 在 PyPI 创建项目或配置 Trusted Publisher。
3. 推送 `v<version>` tag 触发发布；若失败，修正配置后以新版本重新发布，不能覆盖既有 PyPI 版本。

## Open Questions

- 最终许可证及版权年份/权利人。
- PyPI 项目名是否可用，是否需改为组织命名空间。
- 公开源代码仓库的 URL 与 GitHub environment 保护策略。

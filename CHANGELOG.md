# 更新记录

## 0.1.0-rc.1 — 2026-12-24

- 扩展为完整主题：补齐其余 13 种状态（含 Wait 动画）与静态环，覆盖 17 种状态 × 32 / 48 px × 常规 / 静态，共 4 套方案 68 个文件。
- 新增 `packaging/install.ps1`、`uninstall.ps1` 与候选包 `dist/Tide-0.1.0-rc.1.zip`：注册 4 个独立方案名、备份与恢复安装前指针设置、只移除本产品资源。
- 新增全状态对照图 `docs/Tide_states_v1.png`、验证记录 `docs/win32_validation_v2.json`、[完整主题实现与验证](docs/完整主题_实现与验证_v1.md)、[来源与许可清单](docs/来源清单_v1.md)。
- `verify.py` 扩展为 40 个角色资源 + 4 套方案 68 个文件；pytest 20 项通过。
- `pyproject.toml` 增加 `testpaths = ["tests"]`，修复存在 `clickgen-main/` 时 `pytest -q` 收集失败。

## 0.1.0-alpha.3 — 2026-12-24

- 处理 P-01 普通箭头移动拖滞：指针句柄正确时跳过重复 `SetCursor`，仅在悬停区域变化时局部重绘；保留 alpha.2 对照。
- Clickgen 2.2.5 性能对照后保持现有导出器。

## 0.1.0-alpha.2 — 2026-12-24

- 原型：A / B 普通箭头、链接手形、文本工字、后台运行两档共 10 个文件；窗口内试用与自动测试。

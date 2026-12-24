# 潮汐 Tide · 极简主题鼠标指针

[![Release](https://img.shields.io/github/v/release/xiongxq04/tide-cursor?include_prereleases&label=release)](https://github.com/xiongxq04/tide-cursor/releases)
[![Platform](https://img.shields.io/badge/platform-Windows%2010%2F11%20x64-0078D6)](#快速体验)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB)](pyproject.toml)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)

一套面向 Windows 10 / 11 的极简主题鼠标指针：**瓷白箭头 + 深海蓝轮廓 + 一小截鲸尾**。待机和等待时，鲸尾收成两段绕中心游动的蓝色弧线（水环）。整套指针只用三种颜色，在浅色和深色背景上都能看清。

所有图形均为原创 SVG，由项目自带的导出器（Python 实现）编码为 Windows 原生 `.cur` / `.ani` 文件，不依赖 Clickgen、resvg 等第三方工具。

当前版本 **0.1.0-alpha.3**，处于外观与手感评审阶段。

![潮汐指针试用窗口](docs/Tide_window_v1.png)

## 指针预览

![潮汐指针原型对照](docs/Tide_review_v1.png)

> 原尺寸对照图，红框标出实际点击热点。A / B 为普通箭头的两版候选设计，尚待评审定稿。

## 当前版本包含什么

| 角色 | 资源文件 | 说明 |
| --- | --- | --- |
| 普通箭头 A（尾鳍轮廓，主推） | `arrow-a-{32,48}.cur` | 箭杆末端展开为鲸尾，缩小到单色仍有特征 |
| 普通箭头 B（内嵌鲸尾，对照） | `arrow-b-{32,48}.cur` | 保留常规箭头外形，鲸尾嵌在箭身下半部 |
| 链接选择 | `hand-{32,48}.cur` | 食指竖起的手形，鲸尾藏在袖口 |
| 文本选择 | `text-{32,48}.cur` | 窄工字形，两端微弯的浅弧 |
| 后台运行 | `working-{32,48}.ani` | 箭头右上附小水环，12 帧 / 1 秒一圈，只有环在动 |

- **两档尺寸**：32 px 与 48 px，每档带独立校准的点击热点。
- **试用窗口**（PySide6）：只在自身测试区域内把指针替换为潮汐，移出区域或关闭窗口即恢复系统指针。不写系统方案、不安装常驻程序、不监听其他应用、不联网。
- **定位测试**：在窗口内依次点中 10 个圆点，对比 A / B / 系统指针在同一尺寸、背景下的用时与误点次数。
- **验证工具**：`verify.py` 独立解析生成的文件并在 Win32 下回读句柄、热点和动画帧。

尚未包含：全系统安装、其余 12 种 Windows 指针状态（帮助、忙、十字、不可用、调整大小、位置选择等）、桌宠联动、高 DPI 多屏实机适配结论。

## 快速体验

1. 到 [Releases](https://github.com/xiongxq04/tide-cursor/releases) 下载 `Tide-0.1.0-alpha.3.zip` 并解压。
2. 双击 `Tide-0.1.0-alpha.3.exe`，无需安装 Python。
3. 按下面的顺序试一遍：

   | 步骤 | 操作 |
   | --- | --- |
   | 1 | 保持 32 px 与海面背景。按 `S` 用系统指针点一次，再按 `A`、`B` 试两种尾部，三组目标位置相同。切换样式、尺寸或背景会结束当前未完成的一轮。 |
   | 2 | 点「开始点选」，依次点中 10 个圆点；落在目标外的点击计为误点。底部会显示同尺寸、同背景下各样式最近一次的结果。 |
   | 3 | 试试点链接、拖选文字并按 `Ctrl+C`、悬停「后台运行」看水环、拖动分隔线。 |
   | 4 | 换成深色 / 浅色 / 48 px，换个顺序再试。`Esc` 结束当前测试，空闲时 `Esc` 退出。 |

4. 出现偏移时，请记录样式、尺寸、背景、系统缩放和偏移方向，到 [Issues](https://github.com/xiongxq04/tide-cursor/issues) 反馈。

## 本地运行与开发

环境：Windows 10 / 11 x64，Python ≥ 3.11（已验证 CPython 3.14.7），包管理使用 [uv](https://docs.astral.sh/uv/)。在项目根目录运行 PowerShell：

```powershell
uv sync --frozen --python 3.14
$py = ".\.venv\Scripts\python.exe"

& $py build_theme.py        # 由 theme/ 生成 assets/ 下的 CUR、ANI 与预览图
& $py review.py             # 生成 docs/Tide_review_v1.png 对照图
& $py verify.py             # 解析并回读指针文件，写出 docs/win32_validation_v1.json
& $py -m pytest -q          # 运行自动测试
& $py app.py                # 打开试用窗口（--check 可无窗口自检）
.\package.ps1               # 用 PyInstaller 打包到 dist/
```

激活虚拟环境后也可以直接运行 `python app.py`。

### 验证与测试覆盖

| 检查 | 内容 |
| --- | --- |
| 资源重建 | 临时目录重新生成的 10 个指针和 10 个预览图与仓库内 `assets/` 逐字节一致 |
| 文件与热点 | 8 个 CUR、2 个 ANI 全部能被 Win32 加载，回读的宽高、热点与清单一致 |
| 动画 | 每个 ANI 12 帧、每帧 5/60 秒；`DrawIconEx` 在两档尺寸下均画出 12 张不同帧，箭身不动 |
| 交互 | 3 种样式 × 2 档尺寸 × 3 种背景共 18 轮模拟点选，含误点、拖选、分隔线、链接、切换、取消和关闭 |
| 隔离 | 测试前后当前用户的系统指针配置保持不变 |

## 目录结构

```
.
├─ app.py                试用窗口：测试区、点选计时、样式/尺寸/背景切换
├─ theme/                原创 SVG 与主题参数（唯一设计源）
│  ├─ tide.json          配色、尺寸、热点、帧数与节奏
│  └─ *.svg              arrow-a / arrow-b / hand / text / ring
├─ build_theme.py        theme/ → assets/ 导出器，调用 cursors.py 编码 CUR / ANI
├─ cursors.py            单尺寸 CUR 与 RIFF ANI 写入，Win32 句柄加载、回读与释放
├─ paint.py              试用窗口的界面绘制
├─ review.py             生成指针原型对照图
├─ verify.py             独立验收：解析文件、回读 Win32 句柄、导出验证记录
├─ bench_clickgen_v1.py  与 Clickgen 2.2.5 的移动性能对比基准
├─ assets/               生成好的指针文件与预览图（可直接用于打包）
├─ tests/                pytest：资源重建、交互事件、系统指针配置、动画帧绘制
├─ docs/                 测试记录、性能复测、验收看板与对照图
├─ package.ps1           PyInstaller 打包脚本
├─ pyproject.toml        项目与依赖声明
└─ uv.lock               锁定的依赖版本
```

## 设计文档

| 文档 | 内容 |
| --- | --- |
| [鼠标指针设计方案 v1](ds-KM-pet_极简主题鼠标指针设计方案_v1.md) | 造型规格、配色、17 种状态的规划与评审标准 |
| [测试记录 v1](docs/测试记录_v1.md) | alpha.2 本机验证结果 |
| [普通箭头移动性能复测](docs/普通箭头移动性能复测_v1.md) | alpha.3 取消整窗重绘和重复设置指针后的复测 |
| [Clickgen 与潮汐导出器性能对比](docs/Clickgen与潮汐导出器性能对比_v1.md) | 与 Clickgen 2.2.5 的基准对比，结论为保留现有导出器 |
| [开发管理与验收看板 v1](docs/潮汐原型_开发管理与验收看板_v1.md) | 范围、里程碑与验收项 |

## 路线图

- [x] 原创 SVG 与参数化主题（`theme/`）
- [x] 自研 CUR / ANI 导出器与 Win32 回读验证
- [x] 试用窗口、10 点定位测试与自动测试
- [x] 普通箭头移动性能复测
- [ ] 外观评审：普通箭头 A 稿 / B 稿定稿
- [ ] 补齐其余 12 种 Windows 指针状态
- [ ] 安装到当前用户系统指针方案
- [ ] 高 DPI、多屏实机验证与桌宠联动

## 许可

[MIT](LICENSE) © 2026 xiongxq04

---

**English** — Tide is a minimalist cursor theme for Windows 10/11: a porcelain-white arrow with a deep-sea-blue outline and a small whale tail, plus animated water-ring states. All cursors are original SVGs compiled to native `.cur` / `.ani` files by this repository's own encoder. The current alpha ships a PySide6 trial window for evaluating hotspot accuracy and feel. Download the latest zip from Releases and run the exe on Windows x64.
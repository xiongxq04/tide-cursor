# 潮汐 Tide · 极简主题鼠标指针

[![Release](https://img.shields.io/github/v/release/xiongxq04/tide-cursor?include_prereleases&label=release)](https://github.com/xiongxq04/tide-cursor/releases)
[![Platform](https://img.shields.io/badge/platform-Windows%2010%2F11%20x64-0078D6)](#快速体验)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB)](pyproject.toml)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)

一套面向 Windows 10 / 11 的大肥鱼主题鼠标指针：**瓷白箭头 + 正脸圆胖鲸抱鱼配饰**，配品牌蓝 `#4D6BFE`、浅青水花 `#8FD8FF` 与腮红粉 `#FF9EBB`，深藏青描边保证浅色和深色背景上都能看清。链接手袖口露小尾鳍，帮助为气泡问号；后台运行为喷水泡泡旋涡，忙状态为三只小肥鱼绕中心游动（中心保持透明）。

所有图形均为原创 SVG，由项目自带的导出器（Python 实现）编码为 Windows 原生 `.cur` / `.ani` 文件，不依赖 Clickgen、resvg 等第三方工具。

当前版本 **0.1.0-rc.2**：完整主题候选包（17 种状态、32 / 48 px、常规 / 静态两套方案），外观改为「白箭头 + 大肥鱼配饰」方案 A1，待实际试用验收。0.1.0-rc.1 与 0.1.0-alpha.3 的对照记录保留作参照。

![潮汐 17 种状态对照](docs/Tide_states_v1.png)

## 指针预览

- [17 种状态对照图](docs/Tide_states_v1.png)：原尺寸（白 / 深底）与放大热点框，含两个静态变体。
- [普通箭头 A / B 原型对照](docs/Tide_review_v1.png)：原尺寸对照图，红框标出实际点击热点。A1「正脸抱鱼」为默认 Arrow，A2 / `arrow-b`「侧脸趴尾」作对照。
- [原型试用窗口](docs/Tide_window_v1.png)：0.1.0-alpha.3 的窗口内试用界面。

## 当前版本包含什么

**完整主题（0.1.0-rc.2）** 覆盖 17 种 Windows 指针状态、两档尺寸、常规 / 静态两套方案，共 4 套方案 68 个文件：

| 方案 ID | 方案名 | 尺寸 | 包含 |
| --- | --- | --- | --- |
| `tide-32-normal` | 潮汐 32 · 常规 | 32 px | 15 CUR + 2 ANI |
| `tide-32-static` | 潮汐 32 · 静态 | 32 px | 17 CUR |
| `tide-48-normal` | 潮汐 48 · 常规 | 48 px | 15 CUR + 2 ANI |
| `tide-48-static` | 潮汐 48 · 静态 | 48 px | 17 CUR |

- 状态：正常选择、帮助选择、后台运行、忙、精确选择、文本选择、手写、不可用、垂直 / 水平 / 两组对角调整大小、移动、候选、链接选择、位置选择、个人选择；造型与热点见[完整主题实现与验证](docs/完整主题_实现与验证_v1.md)。
- 动画：后台运行（三泡泡旋涡）与忙（三胖鱼绕圈游）为 12 帧 / 1 秒；静态版分别换为固定三泡泡组与静止三胖鱼阵。Wait 热点在环心，中心按设计透明。
- 普通箭头默认用 A1「正脸圆胖鱼抱箭头」；B 稿 `arrow-b`「侧脸胖鱼趴箭尾」保留在 `assets/` 对照。
- 安装脚本 `packaging/install.ps1` 把文件装到 `%LOCALAPPDATA%\Tide\0.1.0-rc.2\` 并注册 4 个方案名，不改当前生效指针；`-Scheme` 可立即应用；`uninstall.ps1` 恢复安装前设置并移除本产品资源。
- **试用窗口**（PySide6）：加载当前 `assets/` 构建，只在自身测试区域内把指针替换为潮汐，移出区域或关闭窗口即恢复系统指针。不写系统方案、不安装常驻程序、不监听其他应用、不联网；用 10 点定位测试对比 A / B / 系统指针。
- **验证工具**：`verify.py` 独立解析生成的文件并在 Win32 下回读句柄、热点和动画帧。

尚未验证：重启 / 重新登录后的加载、鼠标属性窗口内下拉选择、100% / 150% 缩放与混合缩放双屏、Windows 10 独立机器、真实手感与误点、普通箭头 A / B 定稿；其余功能（桌宠联动、第二主题）留待下一轮。

## 安装与试用（完整主题 0.1.0-rc.2）

### 方式一：设置窗口 exe（推荐）

1. 到 [Releases](https://github.com/xiongxq04/tide-cursor/releases) 下载 `Tide-0.1.0-rc.2.exe`（或使用本地 `dist/Tide-0.1.0-rc.2.exe`），双击打开，无需安装 Python、无需管理员权限。
2. 默认停在「方案设置」页：点选四张方案卡片之一（32 / 48 px × 常规 / 静态），点「应用到系统」立即对全系统生效。
3. 首次应用自动备份原指针设置到 `%LOCALAPPDATA%\Tide\backup.json`；点「恢复安装前指针」即可切回原设置。点「系统指针设置」可打开系统 `main.cpl` 面板。
4. 顶栏切到「点选试用」可在窗口内试 A1 / 侧脸对照 / 系统指针并做点选计时测试；文件复制到本机固定目录，关闭窗口不影响已应用的指针。

### 方式二：PowerShell 方案包（纯指针文件）

1. 从 Releases 下载 `Tide-0.1.0-rc.2.zip` 并解压（或使用本地 `dist/Tide-0.1.0-rc.2.zip`）。
2. 在解压目录运行 PowerShell（无需管理员权限）：

   ```powershell
   powershell -ExecutionPolicy Bypass -File install.ps1
   ```

   脚本把指针文件复制到 `%LOCALAPPDATA%\Tide\0.1.0-rc.2\cursors\`，首次安装时备份当前指针设置，并在「鼠标属性 → 指针 → 方案」中注册「潮汐 32 · 常规」「潮汐 32 · 静态」「潮汐 48 · 常规」「潮汐 48 · 静态」四个方案名。
3. 打开「鼠标属性 → 指针」（`Win + R` 输入 `main.cpl`），在「方案」里选择潮汐方案并点击「应用」。也可以在安装时直接应用：`install.ps1 -Scheme tide-32-normal`。
4. 恢复与移除：`uninstall.ps1` 恢复安装前保存的指针设置并移除本产品的方案名与文件；`uninstall.ps1 -SystemDefault` 切回 Windows 内置的 Windows Aero 方案再移除。详见包内 `README.md`。
5. 出现偏移或动画异常时，请记录方案、状态、系统版本与缩放，到 [Issues](https://github.com/xiongxq04/tide-cursor/issues) 反馈。

### 原型试用窗口（0.1.0-alpha.3）

1. 下载 `Tide-0.1.0-alpha.3.zip` 并解压，双击 `Tide-0.1.0-alpha.3.exe`，无需安装 Python。
2. 保持 32 px 与海面背景，按 `S` 用系统指针点一次，再按 `A`、`B` 试两种尾部，三组目标位置相同。
3. 点「开始点选」，依次点中 10 个圆点；落在目标外的点击计为误点。底部显示同尺寸、同背景下各样式最近一次的结果。
4. 试试点链接、拖选文字并按 `Ctrl+C`、悬停「后台运行」看水环、拖动分隔线；换成深色 / 浅色 / 48 px 换个顺序再试。`Esc` 结束当前测试，空闲时 `Esc` 退出。

## 本地运行与开发

环境：Windows 10 / 11 x64，Python ≥ 3.11（已验证 CPython 3.14.7），包管理使用 [uv](https://docs.astral.sh/uv/)。在项目根目录运行 PowerShell：

```powershell
uv sync --frozen --python 3.14
$py = ".\.venv\Scripts\python.exe"

& $py build_theme.py        # 由 theme/ 生成 assets/ 下的 CUR、ANI 与预览图
& $py review.py             # 生成 docs/Tide_review_v1.png 与 docs/Tide_states_v1.png
& $py verify.py             # 解析并回读角色资源与 4 套方案，写出 docs/win32_validation_v2.json
& $py -m pytest -q          # 运行自动测试
& $py app.py                # 打开设置 + 试用窗口（--check 可无窗口自检）
& $py package_theme.py      # 生成完整主题候选包 dist/Tide-0.1.0-rc.2/ 与 .zip
& $py build_exe.py          # 打包单文件设置/试用 exe 到 dist/Tide-0.1.0-rc.2.exe
.\package.ps1               # 用 PyInstaller 打包旧 alpha.3 原型试用窗口
```

激活虚拟环境后也可以直接运行 `python app.py`。

### 验证与测试覆盖

| 检查 | 内容 |
| --- | --- |
| 资源重建 | 临时目录重新生成的 40 个指针资源与 40 张预览图（20 角色 × 2 档）与仓库内 `assets/` 逐字节一致 |
| 文件与热点 | 40 个角色资源与 4 套方案 68 个文件均能被 Win32 加载，回读的宽高、热点、帧数与清单一致 |
| 动画 | 每个 ANI 12 帧、每帧 5/60 秒；`DrawIconEx` 在两档尺寸下均画出 12 张不同帧；后台运行箭身不动，忙的水弧质心恒在画布中心 |
| 交互 | 3 种样式 × 2 档尺寸 × 3 种背景共 18 轮模拟点选，含误点、拖选、分隔线、链接、切换、取消和关闭 |
| 隔离 | 测试前后当前用户的系统指针配置保持不变 |
| 候选包 | 干净目录重建的 74 个包内文件与 `dist/Tide-0.1.0-rc.2` 逐字节一致 |

## 目录结构

```
.
├─ app.py                单窗口双视图：方案设置（应用/恢复/系统面板）+ 点选试用测试区
├─ scheme_manager.py     HKCU 方案安装、应用、备份与恢复（winreg 直写，测试可隔离）
├─ theme/                原创 SVG 与主题参数（唯一设计源）
│  ├─ tide.json          配色、尺寸、热点、帧数与节奏、17 状态映射、4 套方案
│  └─ *.svg              20 个原创图形（arrow-a/b、help、wait、crosshair、pen 等）
├─ build_theme.py        theme/ → assets/ 与 4 套方案导出器，调用 cursors.py 编码 CUR / ANI
├─ cursors.py            单尺寸 CUR 与 RIFF ANI 写入，Win32 句柄加载、回读与释放
├─ paint.py              试用窗口的界面绘制
├─ review.py             生成指针原型对照图与 17 种状态对照图
├─ verify.py             独立验收：解析文件、回读 Win32 句柄、导出验证记录
├─ bench_clickgen_v1.py  与 Clickgen 2.2.5 的移动性能对比基准
├─ package_theme.py      组装完整主题候选包（cursors/、脚本、manifest、README、preview）
├─ packaging/            安装 / 卸载脚本与包内 README
├─ assets/               生成好的角色指针文件与预览图
├─ tests/                pytest：资源重建、方案映射、交互事件、设置注册表隔离往返、动画帧绘制
├─ build_exe.py          PyInstaller 单文件设置/试用窗口打包脚本（输出 dist/Tide-<版本>.exe）
├─ docs/                 测试记录、完整主题验证、来源清单、性能复测、验收看板与对照图
├─ package.ps1           PyInstaller 试用窗口打包脚本
├─ pyproject.toml        项目与依赖声明
├─ uv.lock               锁定的依赖版本
└─ CHANGELOG.md          版本更新记录
```

## 设计文档

| 文档 | 内容 |
| --- | --- |
| [鼠标指针设计方案 v1](ds-KM-pet_极简主题鼠标指针设计方案_v1.md) | 造型规格、配色、17 种状态的规划与评审标准 |
| [测试记录 v1](docs/测试记录_v1.md) | alpha.2 本机验证结果 |
| [完整主题实现与验证 v1](docs/完整主题_实现与验证_v1.md) | 17 种状态、4 套方案、安装/恢复脚本与 rc.1 验证记录 |
| [来源与许可清单 v1](docs/来源清单_v1.md) | 图形、导出器与安装脚本来源，参考但未复用的资料 |
| [普通箭头移动性能复测](docs/普通箭头移动性能复测_v1.md) | alpha.3 取消整窗重绘和重复设置指针后的复测 |
| [Clickgen 与潮汐导出器性能对比](docs/Clickgen与潮汐导出器性能对比_v1.md) | 与 Clickgen 2.2.5 的基准对比，结论为保留现有导出器 |
| [开发管理与验收看板 v1](docs/潮汐原型_开发管理与验收看板_v1.md) | 范围、里程碑与验收项 |

## 路线图

- [x] 原创 SVG 与参数化主题（`theme/`）
- [x] 自研 CUR / ANI 导出器与 Win32 回读验证
- [x] 试用窗口、10 点定位测试与自动测试
- [x] 普通箭头移动性能复测
- [ ] 外观评审：rc.2 大肥鱼方向实机试用验收（Arrow 暂用 A1 正脸抱鱼，B 稿侧脸趴尾对照）
- [x] 补齐其余 13 种 Windows 指针状态与静态方案（0.1.0-rc.1）
- [x] 安装到当前用户系统指针方案与恢复 / 移除（0.1.0-rc.1）
- [ ] 高 DPI、多屏实机验证与桌宠联动

## 许可

[MIT](LICENSE) © 2026 xiongxq04

---

**English** — Tide is a chubby-whale cursor theme for Windows 10/11: a porcelain-white arrow hugged by a round blue whale mascot with a white belly, pink blush and water spout, DeepSeek brand-blue accents (`#4D6BFE`), bubble-swirl AppStarting and a three-whale swimming ring for Wait. All cursors are original SVGs compiled to native `.cur` / `.ani` files by this repository's own encoder. Version 0.1.0-rc.2 is a complete-theme candidate covering 17 Windows cursor states at 32 / 48 px, each in animated and static variants, with PowerShell install / restore / uninstall scripts for the current user.
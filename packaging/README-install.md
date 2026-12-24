# 潮汐 {version} · Windows 指针完整主题

**17 种状态 · 32 / 48 px · 常规 / 静态两套方案 · 只写入当前用户**

## 包含内容

`cursors/` 下有四套方案，每套 17 个状态文件（四套共 68 个）：

| 方案 ID | 方案名 | 尺寸 | 后台运行 / 忙 |
| --- | --- | --- | --- |
| `tide-32-normal` | 潮汐 32 · 常规 | 32 px | 12 帧动画 |
| `tide-32-static` | 潮汐 32 · 静态 | 32 px | 固定泡泡组 / 静止胖鱼阵 |
| `tide-48-normal` | 潮汐 48 · 常规 | 48 px | 12 帧动画 |
| `tide-48-static` | 潮汐 48 · 静态 | 48 px | 固定泡泡组 / 静止胖鱼阵 |

17 个状态按 Windows 方案槽位顺序排列，与系统一致：
正常选择 Arrow、帮助选择 Help、后台运行 AppStarting、忙 Wait、精确选择 Crosshair、文本选择 IBeam、手写 NWPen、不可用 No、垂直调整大小 SizeNS、水平调整大小 SizeWE、对角调整大小一 SizeNWSE、对角调整大小二 SizeNESW、移动 SizeAll、候选 UpArrow、链接选择 Hand、位置选择 Pin、个人选择 Person。

其它文件：`install.ps1`、`uninstall.ps1`、`manifest.json`（状态与文件映射）、`preview.png`（17 种状态对照图）、`LICENSE`。

## 安装前

1. 在 Windows「鼠标属性 → 指针」中，如果已有自定义方案，建议先「另存为」一个可识别的名字。安装脚本不改动其他方案，也不会删除你原有的指针文件。
2. 解压整个压缩包到任意目录，不需要管理员权限。

## 安装

在解压目录打开 PowerShell：

```powershell
powershell -ExecutionPolicy Bypass -File install.ps1
```

脚本会：

- 把指针文件复制到稳定目录 `%LOCALAPPDATA%\Tide\{version}\cursors\`
- 首次安装时把当前指针设置备份到 `%LOCALAPPDATA%\Tide\backup.json`
- 在「鼠标属性 → 指针 → 方案」中注册上面 4 个方案名

随后打开「鼠标属性 → 指针」（`Win + R` 输入 `main.cpl` 回车 → 指针），在「方案」里选择「潮汐 32 · 常规」（或 48、静态）并点击「应用」。

也可以安装后立即应用某个方案：

```powershell
powershell -ExecutionPolicy Bypass -File install.ps1 -Scheme tide-32-normal
```

`-Scheme` 也可以直接写方案名，例如 `"潮汐 48 · 静态"`。之后在「鼠标属性 → 指针」里选别的潮汐方案即可切换，或再次运行 `-Scheme`。

## 恢复与移除

**恢复个人旧方案**：先切回安装前保存的指针设置（立即生效），再移除潮汐注册的 4 个方案名与 `%LOCALAPPDATA%\Tide` 目录：

```powershell
powershell -ExecutionPolicy Bypass -File uninstall.ps1
```

**恢复系统默认**：切回 Windows 内置的 Windows Aero 方案，并同样移除潮汐的方案名与文件：

```powershell
powershell -ExecutionPolicy Bypass -File uninstall.ps1 -SystemDefault
```

如果只是想临时切回系统默认或旧方案、仍保留已安装的潮汐文件，直接在「鼠标属性 → 指针」中选择原方案并应用即可，不必运行卸载脚本。

卸载脚本只删除自己注册的潮汐方案名（`潮汐 …`）与 `%LOCALAPPDATA%\Tide` 目录，不改动其他指针方案、系统设置或你自己的指针文件。

## 当前验证状态与已知限制

- 已在 Windows 11 x64 上验证：68 个方案文件的尺寸、热点、帧长与 Win32 加载回读；`install.ps1` 注册 4 个方案名与备份；`install.ps1 -Scheme tide-32-normal` 应用；`uninstall.ps1` 恢复安装前指针设置并移除方案名与文件；`uninstall.ps1 -SystemDefault` 切回 Windows Aero。
- 未验证：重启或重新登录后的加载效果；「鼠标属性」窗口内下拉列表与预览的界面显示；100% / 150% 显示缩放与混合缩放双屏；Windows 10 独立机器；真实手感与误点。
- 普通箭头（Arrow）默认使用 A1 稿「正脸圆胖鱼抱箭头」；B 稿 `arrow-b`（侧脸胖鱼趴箭尾）保留在仓库中供对照，未进入方案映射。
- 本包只改动当前用户（HKCU）设置，不需要管理员权限；不改动其他指针方案或你原有的指针文件。

## 来源与许可

- 全部图形为项目原创 SVG（`theme/*.svg`），未复用第三方素材；主题色值、状态与热点见仓库的 `theme/tide.json` 与设计方案。
- 指针文件由本项目自带的 Python 导出器从 SVG 生成（`.cur` / `.ani`），不依赖 Clickgen、resvg 等第三方工具。
- 以 MIT 许可发布，见 `LICENSE`。

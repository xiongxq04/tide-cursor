[CmdletBinding()]
param(
    [switch]$SystemDefault,
    [string]$Root = ""
)
$ErrorActionPreference = "Stop"
if (-not $Root) { $Root = Join-Path $env:LOCALAPPDATA "Tide" }
$manifest = Get-Content -Raw -Encoding UTF8 (Join-Path $PSScriptRoot "manifest.json") | ConvertFrom-Json
$hkcu = [Microsoft.Win32.Registry]::CurrentUser
$cursorsKey = "Control Panel\Cursors"
$schemesKey = "Control Panel\Cursors\Schemes"

if (-not ("TideNative" -as [type])) {
    Add-Type @"
using System;
using System.Runtime.InteropServices;
public static class TideNative {
    [DllImport("user32.dll", SetLastError = true)]
    public static extern bool SystemParametersInfo(uint uiAction, uint uiParam, IntPtr pvParam, uint fWinIni);
}
"@
}

function Update-Cursors {
    [TideNative]::SystemParametersInfo(0x0057, 0, [IntPtr]::Zero, 3) | Out-Null
}

$key = $hkcu.OpenSubKey($cursorsKey, $true)
if (-not $key) { throw "无法打开当前用户指针设置" }

if ($SystemDefault) {
    $lm = [Microsoft.Win32.Registry]::LocalMachine.OpenSubKey(
        "SOFTWARE\Microsoft\Windows\CurrentVersion\Control Panel\Cursors\Schemes")
    $raw = $null
    if ($lm) { $raw = $lm.GetValue("Windows Aero"); $lm.Close() }
    if (-not $raw) { throw "未找到系统内置方案 Windows Aero，请在「鼠标属性 → 指针」中手动选择系统方案" }
    $parts = $raw.Split(",")
    for ($i = 0; $i -lt $manifest.states.Count; $i++) {
        $state = $manifest.states[$i]
        $value = if ($i -lt $parts.Count) { $parts[$i] } else { "" }
        if ($value) {
            $key.SetValue($state, $value, [Microsoft.Win32.RegistryValueKind]::ExpandString)
        } else {
            $key.DeleteValue($state, $false)
        }
    }
    $key.SetValue("Scheme Source", 2, [Microsoft.Win32.RegistryValueKind]::DWord)
    $key.SetValue("", "Windows Aero", [Microsoft.Win32.RegistryValueKind]::String)
    Update-Cursors
    Write-Host "已切换为系统默认方案 (Windows Aero)"
} else {
    $backupPath = Join-Path $Root "backup.json"
    if (Test-Path -LiteralPath $backupPath) {
        $snap = Get-Content -Raw -Encoding UTF8 $backupPath | ConvertFrom-Json
        foreach ($state in $manifest.states) {
            $prop = $snap.cursors.PSObject.Properties[$state]
            if ($prop) {
                $key.SetValue($state, [string]$prop.Value, [Microsoft.Win32.RegistryValueKind]::ExpandString)
            } else {
                $key.DeleteValue($state, $false)
            }
        }
        if ($null -ne $snap.scheme_source) {
            $key.SetValue("Scheme Source", [int]$snap.scheme_source, [Microsoft.Win32.RegistryValueKind]::DWord)
        } else {
            $key.DeleteValue("Scheme Source", $false)
        }
        if ($null -ne $snap.scheme_name -and [string]$snap.scheme_name -ne "") {
            $key.SetValue("", [string]$snap.scheme_name, [Microsoft.Win32.RegistryValueKind]::String)
        } else {
            $key.DeleteValue("", $false)
        }
        Update-Cursors
        Write-Host "已恢复安装前的指针设置"
    } else {
        Write-Host "未找到安装前备份，跳过恢复。如需系统默认请运行: uninstall.ps1 -SystemDefault"
    }
}
$key.Close()

$names = @()
$installedPath = Join-Path $Root "installed.json"
if (Test-Path -LiteralPath $installedPath) {
    $installed = Get-Content -Raw -Encoding UTF8 $installedPath | ConvertFrom-Json
    $names = @($installed.schemes)
} else {
    $names = @($manifest.schemes | ForEach-Object { $_.name })
}
$sch = $hkcu.OpenSubKey($schemesKey, $true)
if ($sch) {
    foreach ($name in $names) { $sch.DeleteValue([string]$name, $false) }
    $empty = ($sch.SubKeyCount -eq 0 -and $sch.ValueCount -eq 0)
    $sch.Close()
    if ($empty) { $hkcu.DeleteSubKey($schemesKey, $false) }
    Write-Host ("已移除注册的 " + $names.Count + " 个潮汐方案名")
}

if (Test-Path -LiteralPath $Root) {
    Remove-Item -LiteralPath $Root -Recurse -Force
    Write-Host ("已删除本产品文件: " + $Root)
}

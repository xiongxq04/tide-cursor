[CmdletBinding()]
param(
    [string]$Scheme = "",
    [string]$Root = ""
)
$ErrorActionPreference = "Stop"
if (-not $Root) { $Root = Join-Path $env:LOCALAPPDATA "Tide" }
$pkg = $PSScriptRoot
$manifest = Get-Content -Raw -Encoding UTF8 (Join-Path $pkg "manifest.json") | ConvertFrom-Json
$version = $manifest.version
$installDir = Join-Path $Root $version
$hkcu = [Microsoft.Win32.Registry]::CurrentUser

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

function Get-SchemeFiles($scheme, $base) {
    $paths = @()
    foreach ($state in $manifest.states) {
        $file = $scheme.files.PSObject.Properties[$state]
        if (-not $file) { throw ("映射缺少状态: " + $state) }
        $path = Join-Path $base (Join-Path "cursors" (Join-Path $scheme.id $file.Value))
        if (-not (Test-Path -LiteralPath $path)) { throw ("缺少文件: " + $path) }
        $paths += $path
    }
    return $paths
}

$cursorsDest = Join-Path $installDir "cursors"
New-Item -ItemType Directory -Force -Path $cursorsDest | Out-Null
Copy-Item -Path (Join-Path $pkg "cursors\*") -Destination $cursorsDest -Recurse -Force

$backupPath = Join-Path $Root "backup.json"
if (-not (Test-Path -LiteralPath $backupPath)) {
    $ck = $hkcu.OpenSubKey("Control Panel\Cursors")
    if (-not $ck) { throw "无法读取当前指针设置" }
    $snap = [ordered]@{
        scheme_name   = $ck.GetValue("")
        scheme_source = $ck.GetValue("Scheme Source")
        cursors       = [ordered]@{}
    }
    foreach ($state in $manifest.states) {
        $value = $ck.GetValue($state)
        if ($null -ne $value) { $snap.cursors[$state] = [string]$value }
    }
    $ck.Close()
    $snap | ConvertTo-Json -Depth 5 | Set-Content -Encoding UTF8 $backupPath
    Write-Host ("已保存安装前的指针设置: " + $backupPath)
}

$schemesKey = $hkcu.CreateSubKey("Control Panel\Cursors\Schemes")
$registered = @()
foreach ($item in $manifest.schemes) {
    $paths = Get-SchemeFiles $item $installDir
    $schemesKey.SetValue($item.name, ($paths -join ","), [Microsoft.Win32.RegistryValueKind]::ExpandString)
    $registered += $item.name
}
$schemesKey.Close()

[ordered]@{ version = $version; schemes = $registered } | ConvertTo-Json -Depth 4 |
    Set-Content -Encoding UTF8 (Join-Path $Root "installed.json")

Write-Host ("已安装 " + $manifest.name + " " + $version + " 到 " + $installDir)
Write-Host "已注册的方案:"
foreach ($item in $manifest.schemes) {
    Write-Host ("  " + $item.id + "    " + $item.name)
}

if ($Scheme -ne "") {
    $target = $manifest.schemes | Where-Object { $_.id -eq $Scheme -or $_.name -eq $Scheme }
    if (-not $target) { throw ("未知方案: " + $Scheme) }
    $paths = Get-SchemeFiles $target $installDir
    $key = $hkcu.OpenSubKey("Control Panel\Cursors", $true)
    if (-not $key) { throw "无法写入当前指针设置" }
    for ($i = 0; $i -lt $manifest.states.Count; $i++) {
        $key.SetValue($manifest.states[$i], $paths[$i], [Microsoft.Win32.RegistryValueKind]::ExpandString)
    }
    $key.SetValue("Scheme Source", 1, [Microsoft.Win32.RegistryValueKind]::DWord)
    $key.SetValue("", $target.name, [Microsoft.Win32.RegistryValueKind]::String)
    $key.Close()
    [TideNative]::SystemParametersInfo(0x0057, 0, [IntPtr]::Zero, 3) | Out-Null
    Write-Host ("已应用方案: " + $target.name)
} else {
    Write-Host "在「鼠标属性 → 指针 → 方案」中选择潮汐方案并应用；"
    Write-Host "或重新运行: install.ps1 -Scheme tide-32-normal"
}

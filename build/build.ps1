# 在 Windows 自带的 PowerShell 5.1 里运行。只下载一个文件：mypet v0.1.4 的官方便携包。
param([string]$Official = '')
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
try { [Console]::OutputEncoding = New-Object System.Text.UTF8Encoding $false } catch { }

$Root = Split-Path -Parent $PSScriptRoot
$Work = Join-Path $Root '.work'
$Output = Join-Path $Root 'Sunny-Desktop'
$Name = 'XiaoFeiYu-Desktop-0.1.4-windows-x64.zip'
$Url = "https://github.com/Kylin93CN/xfy-desktop/releases/download/v0.1.4/$Name"
$Size = 89378393
$Sha256 = '055751c80bd79b943959cfc4c882d29c33c3d717bcaebdb05cb28e38583e09ff'

function Test-Official([string]$Path) {
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) { return $false }
    if ((Get-Item -LiteralPath $Path).Length -ne $Size) { return $false }
    return (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash -eq $Sha256
}

function Find-Official {
    $places = @((Join-Path $Work $Name), (Join-Path $Root $Name))
    if ($env:USERPROFILE) { $places += Join-Path (Join-Path $env:USERPROFILE 'Downloads') $Name }
    foreach ($place in $places) { if (Test-Official $place) { return $place } }
    return $null
}

function Get-Official {
    $target = Join-Path $Work $Name
    $part = "$target.part"
    $curl = (Get-Command curl.exe -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1)
    if (-not $curl) { $curl = Get-Command curl -CommandType Application | Select-Object -First 1 }
    $options = @('--location', '--fail', '--show-error', '--retry', '5', '--retry-delay', '3', '--connect-timeout', '20', '--ssl-revoke-best-effort', '--continue-at', '-', '--output', $part)
    # curl 不读 Windows 的系统代理，这里替它读
    if (-not $env:HTTPS_PROXY) {
        $address = [Uri]$Url
        $proxy = [System.Net.WebRequest]::GetSystemWebProxy().GetProxy($address)
        if ($proxy -and $proxy.Host -ne $address.Host) { $options += @('--proxy', "http://$($proxy.Authority)") }
    }
    for ($try = 1; $try -le 3; $try++) {
        if ((Test-Path -LiteralPath $part) -and (Get-Item -LiteralPath $part).Length -ge $Size) {
            if (Test-Official $part) { break }
            Remove-Item -LiteralPath $part
        }
        # curl 把进度写到错误输出，PowerShell 5.1 不能把它当成出错
        $ErrorActionPreference = 'Continue'
        & $curl.Source @options $Url
        $ErrorActionPreference = 'Stop'
        if (Test-Official $part) { break }
    }
    if (-not (Test-Official $part)) {
        throw "官方包没有下载完整。再运行一次会接着下载。`n也可以用浏览器下载这个文件，放进仓库文件夹里再运行：`n$Url"
    }
    Move-Item -LiteralPath $part -Destination $target -Force
    return $target
}

try {
    New-Item -ItemType Directory -Force -Path $Work | Out-Null
    Write-Host '1/3 准备 mypet v0.1.4 官方包（89 MB）'
    if ($Official) {
        if (-not (Test-Official $Official)) { throw "这个文件不是 mypet v0.1.4 的官方便携包：$Official" }
    } else {
        $Official = Find-Official
        if (-not $Official) { $Official = Get-Official }
    }
    Write-Host "  $Official"

    Write-Host '2/3 取出包里自带的 Python'
    Add-Type -AssemblyName System.IO.Compression
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $runtime = Join-Path $Work 'runtime'
    if (Test-Path -LiteralPath $runtime) { Remove-Item -LiteralPath $runtime -Recurse -Force }
    $zip = [System.IO.Compression.ZipFile]::OpenRead($Official)
    try {
        foreach ($entry in $zip.Entries) {
            $inside = $entry.FullName.Substring($entry.FullName.IndexOf('/') + 1)
            if (-not $inside.StartsWith('runtime/') -or $inside.EndsWith('/') -or $inside.StartsWith('runtime/Lib/site-packages/')) { continue }
            if ($inside.Contains('..')) { throw '官方包里有不正常的路径。' }
            $place = Join-Path $Work $inside
            New-Item -ItemType Directory -Force -Path (Split-Path -Parent $place) | Out-Null
            [System.IO.Compression.ZipFileExtensions]::ExtractToFile($entry, $place, $true)
        }
    } finally { $zip.Dispose() }

    Write-Host '3/3 合成 Sunny，并逐个核对文件'
    $python = Join-Path $runtime 'python.exe'
    if ($env:SUNNY_PYTHON) { $python = $env:SUNNY_PYTHON }
    & $python -B -I -X utf8 (Join-Path $PSScriptRoot 'build.py') $Official $Output
    if ($LASTEXITCODE -ne 0) { exit 1 }
    Remove-Item -LiteralPath $runtime -Recurse -Force -ErrorAction SilentlyContinue
    Write-Host ''
    Write-Host "做好了。打开这个文件夹，双击 xfy-desktop.exe：$(Join-Path $Output '1-Sunny')"
} catch {
    Write-Host ''
    Write-Host "没有做好：$($_.Exception.Message)"
    exit 1
}

param([Parameter(Mandatory)][int]$Version)
$ErrorActionPreference = 'Stop'
$out = (Resolve-Path (Join-Path $PSScriptRoot "../release/v$Version")).Path
$name = "一二桌宠-v$Version"
$exe = Join-Path $out "$name.exe"
$src = Join-Path $PSScriptRoot 'UpdateLauncher.cs'
& "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo /define:OFFLINE /target:winexe "/out:$exe" "/resource:$out/public.xml,public.xml" "/resource:$out/latest.json,seed.json" "/resource:$out/v$Version.zip,seed.zip" /r:System.IO.Compression.dll /r:System.IO.Compression.FileSystem.dll /r:System.Web.Extensions.dll /r:System.Windows.Forms.dll /r:System.Drawing.dll $src (Join-Path $PSScriptRoot 'FileDelta.cs')
if ($LASTEXITCODE) { throw '完整首装包构建失败' }
$bundle = Join-Path $out "$name-好友版.zip"
Compress-Archive -LiteralPath $exe -DestinationPath $bundle -CompressionLevel NoCompression -Force
Write-Output $bundle

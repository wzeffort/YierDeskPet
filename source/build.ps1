param([int]$Version=57,[string]$Baseline="")
$ErrorActionPreference='Stop'
Push-Location $PSScriptRoot
try {
  $env:PYTHONUTF8="1"
  $env:QT_QPA_PLATFORM="offscreen"
  if($Baseline){python prepare_assets.py $Baseline}else{python prepare_assets.py}
  if($LASTEXITCODE){throw "asset validation failed"}
  "BUILD_VERSION = $Version" | Set-Content build_version.py -Encoding ascii
  $compiler="$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
  & $compiler /nologo /target:winexe /out:deskpet-updater.exe /resource:update-public.xml,public.xml /r:System.IO.Compression.dll /r:System.IO.Compression.FileSystem.dll /r:System.Web.Extensions.dll /r:System.Windows.Forms.dll /r:System.Drawing.dll UpdateLauncher.cs FileDelta.cs
  if($LASTEXITCODE){throw "launcher build failed"}
  foreach($check in 'test_conversation','test_chat_access','test_update_restart','test_pet_metrics','test_story_rotation','test_story_voices','check_daily_chat','check_quota','check_room_nicknames','check_room_avatars'){
    python "$check.py"
    if($LASTEXITCODE){throw "Failed $check"}
  }
  python -m PyInstaller -y YierDeskPet.spec
  if($LASTEXITCODE){throw "package build failed"}
  $save=$env:LOCALAPPDATA
  try {
    $env:LOCALAPPDATA=Join-Path $env:TEMP ([guid]::NewGuid().ToString("N"))
    $report=Join-Path $env:LOCALAPPDATA 'report.json'
    $p=Start-Process ./dist/YierDeskPet/YierDeskPet.exe -ArgumentList @('--self-test',('"{0}"' -f $report)) -WindowStyle Hidden -Wait -PassThru
    if($p.ExitCode -or !(Test-Path $report)){throw "Frozen self-test failed"}
    Get-Content $report
  }finally{$env:LOCALAPPDATA=$save}
}finally{Pop-Location}

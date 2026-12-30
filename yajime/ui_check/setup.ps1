# 使ひ捨ての Windows 環境に Yajime をインストールし、既定の入力方式にする。
# 表示言語や入力方式の設定を書き換へるので、普段使ふ環境では実行しないこと。
#
# 使ひ方: setup.ps1 インストーラー 出力先のディレクトリ
param(
  [Parameter(Mandatory)] [string] $Installer,
  [Parameter(Mandatory)] [string] $Output
)
$ErrorActionPreference = 'Stop'

# src/win32/base/tsf_profile.cc にある、言語、テキストサービス、プロファイルの識別子。
$inputTip = '0411:{5C44DAC1-B06A-40F0-B914-B2231B3C6FE0}{F7839270-C1BA-4E69-86A3-144DD693C98B}'

New-Item -ItemType Directory -Force $Output | Out-Null

$log = Join-Path (Resolve-Path $Output) 'install.log'
$arguments = "/i `"$(Resolve-Path $Installer)`" /qn /norestart /l*v `"$log`""
$process = Start-Process msiexec.exe -ArgumentList $arguments -Wait -PassThru
# 3010 は、インストールは成功し、再起動が必要なことを表す。
if ($process.ExitCode -notin 0, 3010) {
  throw "インストールに失敗しました (終了コード $($process.ExitCode))"
}

Write-Host 'インストール直後の入力方式:'
Get-WinUserLanguageList | Format-List LanguageTag, InputMethodTips | Out-Host

$languages = New-WinUserLanguageList ja-JP
$languages[0].InputMethodTips.Clear()
$languages[0].InputMethodTips.Add($inputTip)
Set-WinUserLanguageList $languages -Force
Set-WinDefaultInputMethodOverride -InputTip $inputTip
Set-WinUILanguageOverride -Language ja-JP
Set-Culture ja-JP

# 文字の入力を受け持つプログラム。動いてゐれば何も起きない。
Start-Process ctfmon.exe
Start-Sleep -Seconds 5

Write-Host '設定後の入力方式:'
Get-WinUserLanguageList | Format-List LanguageTag, InputMethodTips | Out-Host

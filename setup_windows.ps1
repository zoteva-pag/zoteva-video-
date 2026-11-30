# Zoteva Video Studio — one-time Windows setup
# Run in PowerShell from the skill folder:   powershell -ExecutionPolicy Bypass -File .\setup_windows.ps1
# Optional: -ProjectsDir D:\HelloWokil-Videos   -BlenderDir D:\Apps\Blender   (keeps big files off C:)
param(
  [string]$ProjectsDir = "D:\HelloWokil-Videos",
  [string]$BlenderDir = ""
)
$ErrorActionPreference = "Stop"
$Skill = Split-Path -Parent $MyInvocation.MyCommand.Path
Write-Host "== Zoteva Video Studio setup ==" -ForegroundColor Cyan

function Need($id, $cmd, $extra) {
  if (Get-Command $cmd -ErrorAction SilentlyContinue) { Write-Host "ok   $cmd already installed"; return }
  Write-Host "install $id ..."
  winget install --id $id -e --accept-source-agreements --accept-package-agreements @extra
}
Need "OpenJS.NodeJS.LTS" "node" @()
Need "Gyan.FFmpeg" "ffmpeg" @()
Need "Python.Python.3.12" "python" @()
# Blender: portable ZIP into $BlenderDir (no admin prompt, keeps C: free); else winget MSI.
$BlenderVer = "5.3.0"
if ($BlenderDir) {
  $exe = Join-Path $BlenderDir "blender-$BlenderVer-windows-x64\blender.exe"
  if (-not (Test-Path $exe)) {
    New-Item -ItemType Directory -Force $BlenderDir | Out-Null
    $zip = Join-Path $BlenderDir "blender.zip"
    Write-Host "download Blender $BlenderVer (portable) -> $BlenderDir ..."
    $ProgressPreference = 'SilentlyContinue'
    Invoke-WebRequest "https://download.blender.org/release/Blender5.3/blender-$BlenderVer-windows-x64.zip" -OutFile $zip
    Expand-Archive $zip $BlenderDir -Force
  }
  setx BLENDER $exe | Out-Null; $env:BLENDER = $exe
  Write-Host "ok   blender $exe"
} else { Need "BlenderFoundation.Blender" "blender" @() }

# refresh PATH for this session
$env:Path = [Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [Environment]::GetEnvironmentVariable("Path","User")

Write-Host "python packages ..."
python -m pip install --upgrade numpy scipy soundfile pillow rapidfuzz playwright
# optional English offline aligner; needs a C compiler on some Python versions -> never blocks setup
python -m pip install pocketsphinx 2>$null; if ($LASTEXITCODE -ne 0) { Write-Host "note pocketsphinx skipped (optional, English-only fallback)" }

Write-Host "Remotion engine (npm) ..."
Push-Location (Join-Path $Skill "remotion"); npm install --no-audit --no-fund; Pop-Location

if (-not (Test-Path $ProjectsDir)) { New-Item -ItemType Directory -Path $ProjectsDir | Out-Null }
Write-Host "projects folder: $ProjectsDir"

if (-not $env:ELEVENLABS_API_KEY) {
  Write-Host "`nSet your ElevenLabs key (type it here in PowerShell, never in chat):" -ForegroundColor Yellow
  Write-Host '  setx ELEVENLABS_API_KEY "your-key"'
}
Write-Host "`nSystem check:" -ForegroundColor Cyan
python (Join-Path $Skill "scripts\doctor.py") --projects $ProjectsDir
Write-Host "`nDone. Open a NEW PowerShell, run 'claude', and ask for a video." -ForegroundColor Green

$languages = @(
    "hi-IN", # Hindi
    "bn-IN", # Bengali
    "ta-IN", # Tamil
    "mr-IN", # Marathi
    "te-IN", # Telugu
    "kn-IN", # Kannada
    "ml-IN", # Malayalam
    "gu-IN", # Gujarati
    "pa-IN", # Punjabi
    "or-IN", # Odia
    "as-IN", # Assamese
    "ur-IN"  # Urdu
)

Write-Host "Starting installation of Indian Language Packs..." -ForegroundColor Cyan
Write-Host "Note: This may take several minutes and requires an internet connection." -ForegroundColor Yellow
Write-Host "You might see a Windows User Account Control (UAC) prompt. Please approve it if asked." -ForegroundColor Yellow

foreach ($lang in $languages) {
    Write-Host "Installing $lang..." -NoNewline
    try {
        $status = Get-Language -Language $lang
        if ($status.InstallState -eq "Installed") {
             Write-Host " [ALREADY INSTALLED]" -ForegroundColor Green
        } else {
             Install-Language -Language $lang -CopyToSettings
             Write-Host " [SUCCESS]" -ForegroundColor Green
        }
    } catch {
        Write-Host " [FAILED] - $_" -ForegroundColor Red
        Write-Host "Try running this script as Administrator." -ForegroundColor Gray
    }
}

Write-Host "`nAll operations complete." -ForegroundColor Cyan
Write-Host "To ensure TTS works, please restart your browser after installation." -ForegroundColor Cyan
Start-Sleep -Seconds 5

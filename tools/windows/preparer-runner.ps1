# Prépare l'iPhone pour le runner de Stardive, depuis Windows, sans Mac.
#
# À lancer après chaque redémarrage de l'iPhone :
#   1. Branche l'iPhone en USB, déverrouille-le et touche « Se fier à cet ordinateur » si demandé.
#   2. Lance ce script (clic droit > Exécuter avec PowerShell, ou dans un terminal) :
#        powershell -ExecutionPolicy Bypass -File tools\windows\preparer-runner.ps1
#   3. Sur l'iPhone, ouvre l'app « iCTRLUITests-Runner ». Le bandeau « Automation Running » apparaît.
#
# Ce que fait le script : il monte l'image disque développeur d'Apple (DDI) sur l'iPhone avec
# pymobiledevice3 (outil open source), ce que Xcode fait d'habitude sur Mac. Il ne modifie rien
# d'autre sur l'iPhone. La première fois, il installe pymobiledevice3 dans %USERPROFILE%\.stardive.

$ErrorActionPreference = 'Stop'
$home_dir = Join-Path $env:USERPROFILE '.stardive'
$venv = Join-Path $home_dir 'venv'
$pmd = Join-Path $venv 'Scripts\pymobiledevice3.exe'

function Write-Step($text) { Write-Host "`n==> $text" -ForegroundColor Cyan }
function Stop-WithHelp($text) { Write-Host "`n$text" -ForegroundColor Yellow; Read-Host 'Appuie sur Entrée pour fermer'; exit 1 }

# Le pilote USB d'Apple vient de l'app gratuite « Apple Devices » (Microsoft Store) ou d'iTunes.
if (-not (Get-Service | Where-Object { $_.DisplayName -match 'Apple Mobile Device' })) {
    Stop-WithHelp "Le pilote USB d'Apple manque. Installe l'app gratuite « Apple Devices » depuis le Microsoft Store`n(https://apps.microsoft.com/detail/9np83lwlpz9k), ouvre-la une fois avec l'iPhone branché, puis relance ce script."
}

if (-not (Test-Path $pmd)) {
    Write-Step 'Première utilisation : installation de pymobiledevice3 (une seule fois)'
    $python = Get-Command py -ErrorAction SilentlyContinue
    if (-not $python) { $python = Get-Command python -ErrorAction SilentlyContinue }
    if (-not $python) { Stop-WithHelp 'Python 3 est introuvable. Installe-le depuis https://www.python.org/downloads/ puis relance.' }
    New-Item -ItemType Directory -Force $home_dir | Out-Null
    & $python.Source -m venv $venv
    & (Join-Path $venv 'Scripts\python.exe') -m pip install --quiet --upgrade pip pymobiledevice3
}

Write-Step "Recherche de l'iPhone branché en USB"
$devices = & $pmd usbmux list 2>$null | ConvertFrom-Json
if (-not $devices) {
    Stop-WithHelp "Aucun iPhone trouvé. Branche-le, déverrouille-le, touche « Se fier » sur l'iPhone, puis relance."
}
$device = $devices | Select-Object -First 1
Write-Host ("Trouvé : {0} (iOS {1})" -f $device.DeviceName, $device.ProductVersion)

Write-Step 'Vérification du mode développeur'
$devMode = & $pmd amfi developer-mode-status 2>$null
if ($devMode -notmatch 'true') {
    # The toggle is hidden until a developer app is present; this makes it appear.
    & $pmd amfi reveal-developer-mode 2>$null | Out-Null
    Stop-WithHelp "Le mode développeur est désactivé. Sur l'iPhone : Réglages > Confidentialité et sécurité > Mode développeur > Activer,`npuis redémarre l'iPhone et relance ce script."
}

Write-Step "Montage de l'image disque développeur"
& $pmd mounter auto-mount
if ($LASTEXITCODE -ne 0) {
    Stop-WithHelp "Le montage a échoué. Garde l'iPhone déverrouillé et réessaie. Si ça persiste, débranche/rebranche le câble."
}

Write-Host "`nC'est prêt. Sur l'iPhone, ouvre maintenant l'app « iCTRLUITests-Runner »," -ForegroundColor Green
Write-Host "puis ouvre Stardive et touche Talk. Tu peux débrancher le câble." -ForegroundColor Green
Read-Host 'Appuie sur Entrée pour fermer'

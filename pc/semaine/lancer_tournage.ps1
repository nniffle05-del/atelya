# SEMAINE EN AUTONOMIE (30/11/2026) : LANCER LE TOURNAGE DU JOUR DEPUIS UNE COPIE FIGEE DU CODE.
#
#     powershell -NoProfile -ExecutionPolicy Bypass -File pc\semaine\lancer_tournage.ps1 <essai> <suffixe Unreal ou "aucun"> [logements...]
#     ex. ... lancer_tournage.ps1 jour1 j1          (les quatre logements de travail, niveaux Unreal app001j1...)
#
# Pourquoi : un tournage dure des heures et relit le code du moteur a chaque etape ; le 30/11 une modification en cours a failli
# casser un tournage qui tournait. Ici le tournage tourne dans ..\atelya-tournage, une copie de travail de Git (worktree) mise
# sur le DERNIER ENREGISTREMENT de la branche ; le depot principal reste libre pour continuer a coder.
# Ce que fait ce script : 1. refuse s'il reste des modifications non enregistrees dans moteur/ ou outils/ (le tournage ne les
# verrait pas) ; 2. controle de sante (pc\semaine\sante.ps1 : aucune alerte hors « pas encore sur GitHub ») ; 3. met la copie
# sur l'enregistrement courant ; 4. lance pc/semaine/tournage.sh par lancer_detache.ps1 DE LA COPIE (controle de depart,
# gardien de la memoire, relance). Journal : ..\atelya\b2\semaine\<essai>\tournage.log.
param([Parameter(Mandatory = $true)][string]$Essai, [string]$Suffixe = "aucun",
      [Parameter(ValueFromRemainingArguments = $true)][string[]]$Logements)
$depot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
Set-Location -LiteralPath $depot
$copie = Join-Path (Split-Path -Parent $depot) "atelya-tournage"
if (-not (Test-Path -LiteralPath $copie)) { Write-Output "PAS LANCE : la copie $copie n'existe pas (git worktree add --detach ..\atelya-tournage HEAD)"; exit 1 }
$sales = @(& git status --porcelain -- moteur outils pc/semaine pc/verification verites)
if ($sales.Count) { Write-Output ("PAS LANCE : modifications non enregistrees (le tournage ne les verrait pas) : " + ($sales -join " | ")); exit 2 }
if (Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*pc/semaine/tournage.sh*' -and $_.Name -eq 'bash.exe' }) {
    Write-Output "PAS LANCE : un tournage tourne deja"; exit 3
}
$sante = & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot "sante.ps1")
$graves = @($sante | Where-Object { $_ -match "^ALERTE" -and $_ -notmatch "GitHub" })
if ($graves.Count) { Write-Output ("PAS LANCE : " + ($graves -join " | ")); exit 4 }
$commit = (& git rev-parse HEAD).Trim()
& git -C $copie checkout -q --detach $commit
if ($LASTEXITCODE -ne 0) { Write-Output "PAS LANCE : la copie n'a pas pu etre mise sur $commit"; exit 5 }
Write-Output ("copie du code mise sur " + $commit.Substring(0, 7) + " : " + (& git log -1 --format=%s).Substring(0, [math]::Min(70, (& git log -1 --format=%s).Length)))
$journal = "..\atelya\b2\semaine\$Essai\tournage.log"
$arguments = @("-NoProfile", "-ExecutionPolicy", "Bypass", "-File", (Join-Path $copie "pc\verification\lancer_detache.ps1"),
               "pc/semaine/tournage.sh", $journal, "-BesoinGo", "11", "-Relances", "1", $Essai, $Suffixe) + @($Logements | Where-Object { $_ })
& powershell @arguments
exit $LASTEXITCODE

# LE CONTROLE DE SANTE DE LA SEMAINE EN AUTONOMIE (30/11/2026, demande de NT : « mettre en place plein de verifications pour
# voir deja si tu peux tourner tout seul. Faire attention, voir si tout tourne bien »).
#
#     powershell -NoProfile -ExecutionPolicy Bypass -File pc\semaine\sante.ps1 [-Calculs ..\atelya\b2\semaine]
#
# Une page, lue a chaque reveil et avant chaque long calcul. Chaque ligne commence par « ok » ou par « ALERTE ». Il ne ferme
# rien, ne tue rien, ne supprime rien : il regarde et il ecrit. La derniere ligne dit le nombre d'alertes ; le code de sortie
# est ce nombre (0 = tout va bien). Chaque passage ajoute une ligne a <Calculs>\sante.csv (la trace de la semaine).
# Seuils : memoire libre (RAM + reserve) < 4 Go ; disque D < 30 Go (accord 5 de NT : menage permis en dessous) ou C < 15 Go ;
# carte graphique >= 91 degres (86 en charge est son regime normal) ; redemarrage de Windows en attente ; mises a jour non
# suspendues ; veille possible sur secteur ; PC sur batterie ; editeur Unreal ouvert sans calcul en cours depuis plus de 2 h ;
# calcul detache IMMOBILE (journal sans « code= » et plus aucun fichier ecrit depuis 25 minutes) ou PLANTE ; fichier .ALERTE
# du garde de la memoire ; travail non sauvegarde sur GitHub.
param([string]$Calculs = "..\atelya\b2\semaine")
$depot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
Set-Location -LiteralPath $depot
$alertes = 0
function Dire([bool]$bon, [string]$texte) { if ($bon) { Write-Output "ok      $texte" } else { $script:alertes++; Write-Output "ALERTE  $texte" } }

Write-Output ("=== sante du PC, {0:dddd dd/MM/yyyy HH:mm}" -f (Get-Date))
$os = Get-CimInstance Win32_OperatingSystem
$libre = [math]::Round($os.FreeVirtualMemory / 1MB, 1); $ram = [math]::Round($os.FreePhysicalMemory / 1MB, 1)
Dire ($libre -ge 4) "memoire libre $libre Go (dont memoire vive $ram Go)"
$d = (Get-PSDrive D).Free / 1GB; $c = (Get-PSDrive C).Free / 1GB
Dire ($d -ge 30) ("disque D : {0:N1} Go libres (menage permis sous 30)" -f $d)
Dire ($c -ge 15) ("disque C : {0:N1} Go libres" -f $c)
$temp = -1; $charge = -1
try { $g = (& nvidia-smi --query-gpu=temperature.gpu,utilization.gpu,memory.used --format=csv,noheader,nounits) -split ","; $temp = [int]$g[0]; $charge = [int]$g[1]
      Dire ($temp -lt 91) "carte graphique : $temp degres, occupee a $charge %, $([int]$g[2]) Mo pris" } catch { Dire $false "carte graphique : nvidia-smi ne repond pas" }
$bat = Get-CimInstance Win32_Battery | Select-Object -First 1
if ($bat) { Dire ($bat.BatteryStatus -ne 1) "alimentation : $(if ($bat.BatteryStatus -eq 1) { 'SUR BATTERIE' } else { 'sur secteur' }), batterie $($bat.EstimatedChargeRemaining) %" }
$veille = (powercfg /query SCHEME_CURRENT SUB_SLEEP STANDBYIDLE | Select-String "0x[0-9a-fA-F]{8}" | Select-Object -Last 2 | Select-Object -First 1)
Dire (-not ($veille -and ($veille.Line -notmatch "0x00000000"))) "veille sur secteur : $(if ($veille -and ($veille.Line -notmatch '0x00000000')) { 'POSSIBLE' } else { 'jamais' })"
$redem = (Test-Path 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\WindowsUpdate\Auto Update\RebootRequired') -or (Test-Path 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Component Based Servicing\RebootPending')
Dire (-not $redem) "redemarrage de Windows en attente : $(if ($redem) { 'OUI' } else { 'non' })"
$pause = $null
try { $pause = (Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\WindowsUpdate\UX\Settings' -ErrorAction Stop).PauseUpdatesExpiryTime } catch {}
if ($pause) { $jusqua = [datetime]::Parse($pause); Dire ($jusqua -gt (Get-Date).AddHours(12)) ("mises a jour de Windows suspendues jusqu'au {0:dd/MM HH:mm}" -f $jusqua.ToLocalTime()) }
else { Dire $false "mises a jour de Windows NON suspendues" }
Write-Output ("        dernier demarrage du PC : {0:dd/MM HH:mm}" -f $os.LastBootUpTime)

# les programmes lourds
$lourds = Get-Process | Where-Object { $_.ProcessName -match "Unreal|^blender|^python|^steam$|CrashReport" } | Group-Object ProcessName |
    ForEach-Object { "{0} x{1} {2:N1} Go" -f $_.Name, $_.Count, (($_.Group | Measure-Object PrivateMemorySize64 -Sum).Sum / 1GB) }
Write-Output ("        programmes lourds : " + $(if ($lourds) { $lourds -join " ; " } else { "aucun" }))
$editeur = Get-Process UnrealEditor -ErrorAction SilentlyContinue | Sort-Object StartTime | Select-Object -First 1

# les calculs detaches de la semaine
$enCours = 0
if (Test-Path -LiteralPath $Calculs) {
    $journaux = Get-ChildItem -LiteralPath $Calculs -Recurse -Filter *.log -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -gt (Get-Date).AddHours(-36) -and $_.Name -notmatch "(chaine|construction)\.log$" }  # construction.log = journal de Blender, sans ligne code= : pas un calcul detache
    foreach ($j in $journaux) {
        $queue = @(Get-Content -LiteralPath $j.FullName -Tail 3 -Encoding UTF8 -ErrorAction SilentlyContinue)  # @() : une seule ligne resterait un texte, et « -match » rendrait vrai / faux au lieu des lignes
        $derniere = ($queue | Select-Object -Last 1)
        $fini = @($queue -match "^code=").Count -gt 0
        $age = [int]((Get-Date) - $j.LastWriteTime).TotalMinutes
        if ($fini) {
            $bon = @($queue -match "^code=0").Count -gt 0
            if ($age -lt 720) { Dire $bon "calcul $($j.Name) : $(if ($bon) { 'fini' } else { 'PLANTE' }) il y a $age min" }
        } else {
            $enCours++
            # immobile = ni le journal ni aucun fichier de son dossier n'a bouge depuis 25 minutes
            $recent = Get-ChildItem -LiteralPath $j.DirectoryName -Recurse -File -ErrorAction SilentlyContinue | Sort-Object LastWriteTime -Descending | Select-Object -First 1
            $repos = [int]((Get-Date) - $recent.LastWriteTime).TotalMinutes
            Dire ($repos -lt 25) "calcul $($j.Name) EN COURS : dernier fichier ecrit il y a $repos min ; derniere ligne : $derniere"
        }
        if (Test-Path -LiteralPath "$($j.FullName).ALERTE.txt") {
            $a = Get-Item -LiteralPath "$($j.FullName).ALERTE.txt"
            if ($a.LastWriteTime -gt (Get-Date).AddHours(-12)) { Dire $false "memoire presque pleine pendant $($j.Name) : $(Get-Content -LiteralPath $a.FullName -Tail 1 -Encoding UTF8)" }
        }
    }
}
if ($enCours -eq 0) { Write-Output "        aucun calcul detache en cours" }
if ($editeur -and $enCours -eq 0) { $h = ((Get-Date) - $editeur.StartTime).TotalHours; Dire ($h -lt 2) ("Unreal ouvert sans calcul en cours depuis {0:N1} h" -f $h) }

# la sauvegarde
$branche = (& git rev-parse --abbrev-ref HEAD).Trim()
$sales = @(& git status --porcelain | Where-Object { $_ -notmatch "^\?\? verites/app-002/(plan|masque)" }).Count
$amont = & git rev-parse --abbrev-ref "@{u}" 2>$null
if ($LASTEXITCODE -eq 0) { $avance = [int](& git rev-list --count "@{u}..HEAD") } else { $avance = -1 }
Dire ($branche -eq "semaine-autonome") "branche : $branche"
if ($avance -lt 0) { Dire $false "la branche n'a pas encore ete envoyee sur GitHub" }
else { Dire ($avance -le 3) "$avance enregistrement(s) pas encore sur GitHub ; $sales fichier(s) modifie(s) non enregistre(s)" }
$dernier = (& git log -1 --format=%cr).Trim()
Write-Output "        dernier enregistrement : $dernier"

New-Item -ItemType Directory -Force -Path $Calculs | Out-Null
$csv = Join-Path $Calculs "sante.csv"
if (-not (Test-Path -LiteralPath $csv)) { "heure;alertes;libre_go;ram_go;d_go;c_go;gpu_c;gpu_pct;calculs_en_cours" | Out-File -LiteralPath $csv -Encoding utf8 }
("{0:dd/MM HH:mm};{1};{2};{3};{4:N1};{5:N1};{6};{7};{8}" -f (Get-Date), $alertes, $libre, $ram, $d, $c, $temp, $charge, $enCours) | Out-File -LiteralPath $csv -Encoding utf8 -Append
Write-Output "=== $alertes alerte(s)"
exit $alertes

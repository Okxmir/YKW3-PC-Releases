[CmdletBinding()]
param([string]$Dossier = (Split-Path -Parent $PSScriptRoot))
$ErrorActionPreference = 'Stop'
$root = (Get-Item -LiteralPath $Dossier).FullName
$table = Join-Path $root 'SHA256SUMS.txt'
if (-not (Test-Path -LiteralPath $table -PathType Leaf)) { throw "Liste de controle absente dans $root" }
$entreeTable = Get-Item -LiteralPath $table
if (($entreeTable.Attributes -band [System.IO.FileAttributes]::ReparsePoint) -or $entreeTable.Length -gt 1MB) { throw 'Liste de controle non valide' }
$lignes = Get-Content -LiteralPath $table -Encoding UTF8
$attendusHD = @{'.yhd'=14; '.yhv'=7; '.yht'=7; '.yvc'=4; '.yhp'=0}
$ressources = @{}
foreach ($extension in $attendusHD.Keys) { $ressources[$extension] = 0 }
$compte = 0
$erreurs = 0
$vus = @{}
foreach ($ligne in $lignes) {
    if ($ligne -notmatch '^([a-f0-9]{64})  ([a-z0-9._/-]+)$') { throw 'Ligne de controle incorrecte' }
    $attendu = $Matches[1]
    $nom = $Matches[2]
    if ($nom.Contains('..') -or $nom -eq 'SHA256SUMS.txt' -or $vus.ContainsKey($nom) -or
        $nom -cnotmatch '\A(?:(?:HD/Commun|Licences|Outils|Documentation(?:/Images)?)/)?[A-Za-z0-9_-][A-Za-z0-9._-]*\.(?:exe|dll|txt|zip|html|yhd|yht|yhv|yvc|yhp|png|md|json|ps1|py)\z') {
        throw 'Incorrect name or rewrite in the control list'
    }
    $vus[$nom] = $true
    $chemin = $root
    foreach ($segment in $nom.Split('/')) {
        $chemin = Join-Path $chemin $segment
        if ((Test-Path -LiteralPath $chemin) -and ((Get-Item -LiteralPath $chemin).Attributes -band [System.IO.FileAttributes]::ReparsePoint)) {
            throw "Lien inattendu dans le dossier du jeu   $nom"
        }
    }
    if ($nom.StartsWith('HD/')) {
        if ($nom -match '_0103_' -or $nom -notmatch '^HD/Commun/') {throw "Contenu localise dans le socle   $nom"}
        $extension = [System.IO.Path]::GetExtension($nom)
        if (-not $attendusHD.ContainsKey($extension)) { throw "Type de pack inattendu   $nom" }
        $ressources[$extension] += 1
    }
    $compte += 1
    Write-Progress -Activity 'Verification de Yo-kai Watch 3' -Status $nom -PercentComplete (100.0*$compte/$lignes.Count)
    if (-not (Test-Path -LiteralPath $chemin -PathType Leaf)) {
        Write-Warning "Absent   $nom"
        $erreurs += 1
        continue
    }
    $actuel = (Get-FileHash -LiteralPath $chemin -Algorithm SHA256).Hash
    if ($actuel -ne $attendu) {
        Write-Warning "Modifie  $nom"
        $erreurs += 1
    }
}
Write-Progress -Activity 'Verification de Yo-kai Watch 3' -Completed
foreach ($nom in @('YoKaiWatch3.exe','Configurer.exe','Fabrication.zip','INSTALLATION.txt','Guide.html','Documentation/RAPPORT.md','HD/Commun/polices.yhd','Outils/Catalogue-HD.txt')) {
    if (-not $vus.ContainsKey($nom)) { throw "Liste de controle incomplete   $nom" }
}
foreach ($extension in $attendusHD.Keys) {
    if ($attendusHD[$extension] -ne $ressources[$extension]) { throw "Liste des packs incomplete   $extension" }
}
foreach ($nom in $vus.Keys) {
    if ($nom -cmatch '^HD/(.+)\.(?:yht|yvc)$' -and -not $vus.ContainsKey('HD/'+$Matches[1]+'.yhv')) {
        throw "Film associe absent de la liste   $nom"
    }
}
if ($erreurs) {throw "$erreurs erreur(s) sur $compte fichiers. Les sauvegardes n'ont pas ete touchees."}
Write-Output "Tous les $compte fichiers du socle correspondent a la liste SHA-256."
$catalogue = Get-Content -LiteralPath (Join-Path $root 'Outils/Catalogue-HD.txt') -Encoding UTF8
$rep = Join-Path $root 'HD/Langues'
if (Test-Path -LiteralPath $rep) {
    if ((Get-Item -LiteralPath $rep).Attributes -band [IO.FileAttributes]::ReparsePoint) {throw 'Unexpected link for the language file'}
    foreach ($code in @('en','fr','it','de','es')) {
        $base = Join-Path $rep $code
        if (-not (Test-Path -LiteralPath $base)) {continue}
        if ((Get-Item -LiteralPath $base).Attributes -band [IO.FileAttributes]::ReparsePoint) {throw "Lien inattendu pour $code"}
        $noms = @{}
        foreach ($item in $catalogue) {
            $champs = $item -split '\t'
            if ($champs[0] -cne $code) {continue}
            if ($champs.Length -ne 4 -or $champs[1] -cnotmatch ('^(Traduction\.yhd|Enseignes\.yhp|yw3_evop_0103_' + $code + '\.(yht|yhv|yvc))$') -or
                $champs[2] -notmatch '^\d+$' -or $champs[3] -cnotmatch '^[0-9a-f]{64}$' -or $noms.ContainsKey($champs[1])) {throw "Catalogue invalide pour $code"}
            $noms[$champs[1]] = $true
            $fiche = Get-Item -LiteralPath (Join-Path $base $champs[1])
            if (($fiche.Attributes -band [IO.FileAttributes]::ReparsePoint) -or $fiche.Length -ne [long]$champs[2] -or
                (Get-FileHash -LiteralPath $fiche.FullName -Algorithm SHA256).Hash -ne $champs[3]) {
                throw "Pack modifie ou incomplet   $code   $($champs[1])"
            }
        }
        if ($noms.Count -ne 5) {throw "Pack incomplet   $code"}
        Write-Output "Langue $code   5 fichiers verifies localement."
    }
}

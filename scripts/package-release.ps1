<#
.SYNOPSIS
    Build offline release ZIP archives and SHA-256 checksums for vox-director.
.DESCRIPTION
    Purpose: Package vox-director into two cross-platform ZIP archives (POSIX forward-slash entries)
             under dist/: a standalone skill archive and an Antigravity plugin archive, plus SHA256SUMS.txt.
    Environment: Windows PowerShell 5.1+ or PowerShell 7+ (pwsh).
    Prerequisites: Valid plugin.json and skills/vox-director/ payload in the repository root.
    Idempotency & Safety: Safe to re-run; only writes/overwrites files inside OutDir (default: dist/).
    Verification: Inspect generated ZIP entries and verify hashes against dist/SHA256SUMS.txt.
.EXAMPLE
    .\scripts\package-release.ps1
.EXAMPLE
    .\scripts\package-release.ps1 -Version 1.0.0 -OutDir dist
#>
[CmdletBinding()]
param(
    [string]$Version = '',
    [string]$OutDir = 'dist'
)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem

$RepoRoot = Split-Path -Parent $PSScriptRoot
$PluginJsonPath = Join-Path $RepoRoot 'plugin.json'

if ([string]::IsNullOrWhiteSpace($Version)) {
    $Meta = Get-Content -LiteralPath $PluginJsonPath -Raw -Encoding UTF8 | ConvertFrom-Json
    $Version = [string]$Meta.version
}
if ([string]::IsNullOrWhiteSpace($Version)) {
    throw 'Could not determine release version from plugin.json.'
}

$ResolvedOut = if ([System.IO.Path]::IsPathRooted($OutDir)) {
    $OutDir
} else {
    Join-Path $RepoRoot $OutDir
}
New-Item -ItemType Directory -Path $ResolvedOut -Force | Out-Null

function New-PosixZip {
    param(
        [Parameter(Mandatory = $true)][string]$ZipPath,
        [Parameter(Mandatory = $true)][hashtable[]]$Entries
    )

    if (Test-Path -LiteralPath $ZipPath) {
        Remove-Item -LiteralPath $ZipPath -Force
    }

    $Stream = [System.IO.File]::Open($ZipPath, [System.IO.FileMode]::CreateNew)
    try {
        $Archive = New-Object System.IO.Compression.ZipArchive(
            $Stream,
            [System.IO.Compression.ZipArchiveMode]::Create,
            $false
        )
        try {
            foreach ($Item in $Entries) {
                $SrcPath = [string]$Item.Source
                $EntryName = ([string]$Item.Entry).Replace('\', '/')
                if (-not (Test-Path -LiteralPath $SrcPath -PathType Leaf)) {
                    throw "Missing source file for archive: $SrcPath"
                }
                [void][System.IO.Compression.ZipFileExtensions]::CreateEntryFromFile(
                    $Archive,
                    $SrcPath,
                    $EntryName,
                    [System.IO.Compression.CompressionLevel]::Optimal
                )
            }
        } finally {
            $Archive.Dispose()
        }
    } finally {
        $Stream.Dispose()
    }
}

$SkillSrc = Join-Path $RepoRoot 'skills\vox-director'
$SkillFiles = Get-ChildItem -LiteralPath $SkillSrc -Recurse -File |
    Where-Object { $_.FullName -notmatch '([\\/])__pycache__([\\/])' -and $_.Extension -notin @('.pyc', '.pyo') } |
    Sort-Object FullName

$SkillEntries = @()
foreach ($f in $SkillFiles) {
    $rel = $f.FullName.Substring($SkillSrc.Length + 1).Replace('\', '/')
    $SkillEntries += @{
        Source = $f.FullName
        Entry  = "vox-director/$rel"
    }
}
foreach ($doc in @('LICENSE', 'THIRD_PARTY_NOTICES.md')) {
    $SkillEntries += @{
        Source = Join-Path $RepoRoot $doc
        Entry  = "vox-director/$doc"
    }
}

$PluginEntries = @(
    @{ Source = Join-Path $RepoRoot 'plugin.json'; Entry = 'vox-director/plugin.json' },
    @{ Source = Join-Path $RepoRoot 'assets\logo.svg'; Entry = 'vox-director/assets/logo.svg' }
)
foreach ($f in $SkillFiles) {
    $rel = $f.FullName.Substring($SkillSrc.Length + 1).Replace('\', '/')
    $PluginEntries += @{
        Source = $f.FullName
        Entry  = "vox-director/skills/vox-director/$rel"
    }
}
foreach ($doc in @('README.md', 'README.zh-CN.md', 'LICENSE', 'THIRD_PARTY_NOTICES.md')) {
    $PluginEntries += @{
        Source = Join-Path $RepoRoot $doc
        Entry  = "vox-director/$doc"
    }
}

$SkillZipName = "vox-director-skill-v$Version.zip"
$PluginZipName = "vox-director-plugin-v$Version.zip"
$SkillZipPath = Join-Path $ResolvedOut $SkillZipName
$PluginZipPath = Join-Path $ResolvedOut $PluginZipName

New-PosixZip -ZipPath $SkillZipPath -Entries $SkillEntries
New-PosixZip -ZipPath $PluginZipPath -Entries $PluginEntries

$Checksums = @()
foreach ($zip in @($SkillZipPath, $PluginZipPath)) {
    $hash = (Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash.ToLowerInvariant()
    $name = [System.IO.Path]::GetFileName($zip)
    $Checksums += "$hash  $name"
}

$SumsPath = Join-Path $ResolvedOut 'SHA256SUMS.txt'
$Utf8NoBom = New-Object System.Text.UTF8Encoding($false)
[System.IO.File]::WriteAllText($SumsPath, (($Checksums -join "`n") + "`n"), $Utf8NoBom)

Write-Output "Created release artifacts in $ResolvedOut"
foreach ($line in $Checksums) {
    Write-Output "  $line"
}

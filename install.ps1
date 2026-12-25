<#
.SYNOPSIS
    Install vox-director skill or Antigravity plugin into local client directories.
.DESCRIPTION
    Purpose: Copy the standalone vox-director skill or plugin payload into one or more
             supported AI client directories.
    Environment: Windows PowerShell 5.1+ or PowerShell 7+ (pwsh).
    Prerequisites: Run from the repository root (or any location with the script inside the repo).
    Idempotency & Safety: Refuses to overwrite an existing destination unless -Force is passed.
                          Never modifies unrelated directories or user configuration files.
    Rollback: Remove the installed vox-director directory (or restore from your own backup if -Force was used).
.EXAMPLE
    .\install.ps1 -Target codex
.EXAMPLE
    .\install.ps1 -Target antigravity-plugin -Force
.EXAMPLE
    .\install.ps1 -Dest "D:\custom\skills\vox-director"
#>
[CmdletBinding()]
param(
    [ValidateSet('codex', 'claude', 'antigravity-skill', 'antigravity-plugin', 'cursor', 'all')]
    [string]$Target = 'codex',

    [string]$Dest = '',

    [switch]$Force
)

$ErrorActionPreference = 'Stop'

$RepoRoot = $PSScriptRoot
$SkillSrc = Join-Path $RepoRoot 'skills\vox-director'

if (-not (Test-Path -LiteralPath (Join-Path $SkillSrc 'SKILL.md'))) {
    throw "Cannot locate skill payload at: $SkillSrc"
}

function Copy-SkillPayload {
    param(
        [Parameter(Mandatory = $true)][string]$Destination
    )

    if (Test-Path -LiteralPath $Destination) {
        if (-not $Force) {
            Write-Error "Destination already exists: $Destination. Re-run with -Force to overwrite."
            exit 1
        }
        Remove-Item -LiteralPath $Destination -Recurse -Force
    }

    New-Item -ItemType Directory -Path $Destination -Force | Out-Null
    Copy-Item -Path (Join-Path $SkillSrc '*') -Destination $Destination -Recurse -Force -Exclude '__pycache__'
    Get-ChildItem -LiteralPath $Destination -Recurse -Directory -Filter '__pycache__' | Remove-Item -Recurse -Force
    Get-ChildItem -LiteralPath $Destination -Recurse -File -Include '*.pyc', '*.pyo' | Remove-Item -Force
    Copy-Item -LiteralPath (Join-Path $RepoRoot 'LICENSE') -Destination $Destination -Force
    Copy-Item -LiteralPath (Join-Path $RepoRoot 'THIRD_PARTY_NOTICES.md') -Destination $Destination -Force
    Write-Output "Installed vox-director skill -> $Destination"
}

function Copy-PluginPayload {
    param(
        [Parameter(Mandatory = $true)][string]$Destination
    )

    if (Test-Path -LiteralPath $Destination) {
        if (-not $Force) {
            Write-Error "Destination already exists: $Destination. Re-run with -Force to overwrite."
            exit 1
        }
        Remove-Item -LiteralPath $Destination -Recurse -Force
    }

    New-Item -ItemType Directory -Path $Destination -Force | Out-Null
    $PluginSkillDst = Join-Path $Destination 'skills\vox-director'
    New-Item -ItemType Directory -Path $PluginSkillDst -Force | Out-Null
    $AssetsDst = Join-Path $Destination 'assets'
    New-Item -ItemType Directory -Path $AssetsDst -Force | Out-Null

    Copy-Item -LiteralPath (Join-Path $RepoRoot 'plugin.json') -Destination $Destination -Force
    Copy-Item -LiteralPath (Join-Path $RepoRoot 'assets\logo.svg') -Destination $AssetsDst -Force
    Copy-Item -Path (Join-Path $SkillSrc '*') -Destination $PluginSkillDst -Recurse -Force -Exclude '__pycache__'
    Get-ChildItem -LiteralPath $PluginSkillDst -Recurse -Directory -Filter '__pycache__' | Remove-Item -Recurse -Force
    Get-ChildItem -LiteralPath $PluginSkillDst -Recurse -File -Include '*.pyc', '*.pyo' | Remove-Item -Force

    foreach ($doc in @('README.md', 'README.zh-CN.md', 'LICENSE', 'THIRD_PARTY_NOTICES.md')) {
        Copy-Item -LiteralPath (Join-Path $RepoRoot $doc) -Destination $Destination -Force
    }
    Write-Output "Installed vox-director Antigravity plugin -> $Destination"
}

if (-not [string]::IsNullOrWhiteSpace($Dest)) {
    Copy-SkillPayload -Destination $Dest
    exit 0
}

$Targets = if ($Target -eq 'all') {
    @('codex', 'claude', 'antigravity-skill', 'antigravity-plugin', 'cursor')
} else {
    @($Target)
}

foreach ($t in $Targets) {
    switch ($t) {
        'codex' {
            Copy-SkillPayload -Destination (Join-Path $HOME '.codex\skills\vox-director')
        }
        'claude' {
            Copy-SkillPayload -Destination (Join-Path $HOME '.claude\skills\vox-director')
        }
        'antigravity-skill' {
            Copy-SkillPayload -Destination (Join-Path $HOME '.gemini\config\skills\vox-director')
        }
        'antigravity-plugin' {
            Copy-PluginPayload -Destination (Join-Path $HOME '.gemini\config\plugins\vox-director')
        }
        'cursor' {
            Copy-SkillPayload -Destination (Join-Path $HOME '.cursor\skills\vox-director')
        }
    }
}

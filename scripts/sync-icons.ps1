
#Requires -Version 5.1

<#
.SYNOPSIS
    Synchronizes local technology icons.

.DESCRIPTION
    Downloads and validates SVG icons for the
    Mina Nasser GitHub Profile.

.NOTES
    Project: My Engineering Journey
    Author: Mina Nasser Enjilizy
    Primary Brand Color: #00A86B
#>

[CmdletBinding()]
param(
    [switch]$Force
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

# =========================================================
# 01. Configuration
# =========================================================

$RootPath = Split-Path -Parent $PSScriptRoot

$IconsPath = Join-Path $RootPath "assets/icons"

$LicensesPath = Join-Path $RootPath "assets/licenses"

$DeviconVersion = "v2.16.0"

$DeviconBaseUrl = "https://raw.githubusercontent.com/devicons/devicon/$DeviconVersion/icons"

$Results = New-Object System.Collections.Generic.List[object]

# =========================================================
# 02. Icon Manifest
# =========================================================

$Manifest = [ordered]@{

    "languages" = [ordered]@{
        "csharp"     = "csharp/csharp-original.svg"
        "typescript" = "typescript/typescript-original.svg"
        "javascript" = "javascript/javascript-original.svg"
        "dart"       = "dart/dart-original.svg"
    }

    "backend" = [ordered]@{
        "dotnet" = "dotnetcore/dotnetcore-original.svg"
    }

    "frontend" = [ordered]@{
        "angular"   = "angular/angular-original.svg"
        "html5"     = "html5/html5-original.svg"
        "css3"      = "css3/css3-original.svg"
        "sass"      = "sass/sass-original.svg"
        "bootstrap" = "bootstrap/bootstrap-original.svg"
        "tailwind"  = "tailwindcss/tailwindcss-original.svg"
        "flutter"   = "flutter/flutter-original.svg"
        "rxjs"      = "rxjs/rxjs-original.svg"
    }

    "databases" = [ordered]@{
        "sqlserver" = "microsoftsqlserver/microsoftsqlserver-original.svg"
        "redis"     = "redis/redis-original.svg"
        "mongodb"   = "mongodb/mongodb-original.svg"
        "firebase"  = "firebase/firebase-original.svg"
    }

    "messaging" = [ordered]@{
        "rabbitmq" = "rabbitmq/rabbitmq-original.svg"
    }

    "devops" = [ordered]@{
        "azure"         = "azure/azure-original.svg"
        "azuredevops"   = "azuredevops/azuredevops-original.svg"
        "docker"        = "docker/docker-original.svg"
        "kubernetes"    = "kubernetes/kubernetes-original.svg"
        "githubactions" = "githubactions/githubactions-original.svg"
        "git"           = "git/git-original.svg"
        "github"        = "github/github-original.svg"
    }

    "tools" = [ordered]@{
        "visualstudio" = "visualstudio/visualstudio-original.svg"
        "vscode"       = "vscode/vscode-original.svg"
        "postman"      = "postman/postman-original.svg"
        "jira"         = "jira/jira-original.svg"
        "trello"       = "trello/trello-original.svg"
    }

    "social" = [ordered]@{
        "linkedin" = "linkedin/linkedin-original.svg"
        "vercel"   = "vercel/vercel-original.svg"
    }
}

# =========================================================
# 03. SVG Validation
# =========================================================

function Test-SvgFile {

    param(
        [Parameter(Mandatory)]
        [string]$Path
    )

    if (-not (Test-Path -LiteralPath $Path)) {
        return $false
    }

    if ((Get-Item -LiteralPath $Path).Length -eq 0) {
        return $false
    }

    $reader = $null

    try {
        $settings = New-Object System.Xml.XmlReaderSettings

        $settings.DtdProcessing = [System.Xml.DtdProcessing]::Prohibit
        $settings.XmlResolver = $null

        $reader = [System.Xml.XmlReader]::Create(
            $Path,
            $settings
        )

        $document = New-Object System.Xml.XmlDocument
        $document.XmlResolver = $null

        $document.Load($reader)

        return (
            $document.DocumentElement.LocalName -eq "svg" -and
            $document.DocumentElement.NamespaceURI -eq "http://www.w3.org/2000/svg"
        )
    }
    catch {
        return $false
    }
    finally {
        if ($null -ne $reader) {
            $reader.Dispose()
        }
    }
}

# =========================================================
# 04. Download & Synchronize
# =========================================================

function Sync-Icon {

    param(
        [string]$Category,
        [string]$Name,
        [string]$Source
    )

    $CategoryPath = Join-Path $IconsPath $Category

    New-Item `
        -ItemType Directory `
        -Path $CategoryPath `
        -Force | Out-Null

    $Destination = Join-Path $CategoryPath "$Name.svg"

    $TemporaryFile = "$Destination.download"

    $Url = "$DeviconBaseUrl/$Source"

    if (
        -not $Force -and
        (Test-SvgFile -Path $Destination)
    ) {
        Write-Host "[SKIPPED] $Category/$Name.svg" `
            -ForegroundColor DarkGray

        return "Skipped"
    }

    try {
        Invoke-WebRequest `
            -Uri $Url `
            -OutFile $TemporaryFile `
            -UseBasicParsing `
            -TimeoutSec 30 `
            -ErrorAction Stop

        if (-not (Test-SvgFile -Path $TemporaryFile)) {
            throw "Downloaded file is not a valid SVG."
        }

        Move-Item `
            -LiteralPath $TemporaryFile `
            -Destination $Destination `
            -Force

        Write-Host "[SUCCESS] $Category/$Name.svg" `
            -ForegroundColor Green

        return "Downloaded"
    }
    catch {
        Write-Host "[FAILED] $Category/$Name.svg" `
            -ForegroundColor Red

        Write-Host "         $($_.Exception.Message)" `
            -ForegroundColor DarkYellow

        return "Failed"
    }
    finally {
        if (Test-Path -LiteralPath $TemporaryFile) {
            Remove-Item `
                -LiteralPath $TemporaryFile `
                -Force
        }
    }
}

# =========================================================
# 05. Initialization
# =========================================================

Clear-Host

Write-Host ""
Write-Host "============================================" -ForegroundColor Green
Write-Host " MY ENGINEERING JOURNEY" -ForegroundColor Green
Write-Host " Local Icon Synchronization" -ForegroundColor Green
Write-Host "============================================" -ForegroundColor Green
Write-Host ""

Write-Host "Source  : Devicon $DeviconVersion"
Write-Host "Project : $RootPath"
Write-Host ""

# =========================================================
# 06. Process Manifest
# =========================================================

foreach ($Category in $Manifest.Keys) {

    Write-Host ""
    Write-Host "[$($Category.ToUpper())]" `
        -ForegroundColor Cyan

    foreach ($Name in $Manifest[$Category].Keys) {

        $Status = Sync-Icon `
            -Category $Category `
            -Name $Name `
            -Source $Manifest[$Category][$Name]

        $Results.Add(
            [PSCustomObject]@{
                Category = $Category
                Icon     = $Name
                Status   = $Status
            }
        )
    }
}

# =========================================================
# 07. Source License
# =========================================================

New-Item `
    -ItemType Directory `
    -Path $LicensesPath `
    -Force | Out-Null

$LicensePath = Join-Path $LicensesPath "devicon-LICENSE.txt"
$LicenseTemp = "$LicensePath.download"
$LicenseFailed = $false

try {
    Invoke-WebRequest `
        -Uri "https://raw.githubusercontent.com/devicons/devicon/$DeviconVersion/LICENSE" `
        -OutFile $LicenseTemp `
        -UseBasicParsing `
        -TimeoutSec 30

    if ((Get-Item $LicenseTemp).Length -eq 0) {
        throw "Empty license file."
    }

    Move-Item $LicenseTemp $LicensePath -Force

    Write-Host ""
    Write-Host "[SUCCESS] Devicon license saved." `
        -ForegroundColor Green
}
catch {
    $LicenseFailed = $true

    Write-Warning "Unable to download Devicon license."
}
finally {
    if (Test-Path $LicenseTemp) {
        Remove-Item $LicenseTemp -Force
    }
}

# =========================================================
# 08. Synchronization Summary
# =========================================================

$Downloaded = @(
    $Results | Where-Object Status -eq "Downloaded"
).Count

$Skipped = @(
    $Results | Where-Object Status -eq "Skipped"
).Count

$Failed = @(
    $Results | Where-Object Status -eq "Failed"
).Count

Write-Host ""
Write-Host "============================================" -ForegroundColor Green
Write-Host " SYNCHRONIZATION SUMMARY" -ForegroundColor Green
Write-Host "============================================" -ForegroundColor Green

Write-Host "Total      : $($Results.Count)"
Write-Host "Downloaded : $Downloaded" -ForegroundColor Green
Write-Host "Skipped    : $Skipped" -ForegroundColor Yellow
Write-Host "Failed     : $Failed" -ForegroundColor Red

Write-Host ""

if ($Failed -gt 0) {

    $Results |
        Where-Object Status -eq "Failed" |
        Format-Table -AutoSize
}

if ($Failed -gt 0 -or $LicenseFailed) {

    Write-Warning "Synchronization completed with errors."

    exit 1
}

Write-Host "All icons synchronized successfully." `
    -ForegroundColor Green

exit 0

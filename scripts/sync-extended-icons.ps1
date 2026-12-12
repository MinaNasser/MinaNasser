
#Requires -Version 5.1

<#
.SYNOPSIS
    Generates extended local engineering icons.

.DESCRIPTION
    Creates and validates custom SVG icons for engineering
    concepts and technology identifiers.

    Supports:
    - Windows PowerShell 5.1+
    - Local SVG generation
    - Strongly structured manifest entries
    - Manifest validation
    - Duplicate detection
    - SVG XML validation
    - Safe file replacement
    - Existing asset preservation
    - Force regeneration
    - Detailed generation summary

.NOTES
    Project: My Engineering Journey
    Author: Mina Nasser Enjilizy
    Version: 2.1.0
    Brand Color: #00A86B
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

$ScriptVersion = "2.1.0"

$RootPath = Split-Path -Parent $PSScriptRoot

$IconsPath = Join-Path $RootPath "assets/icons"

$Background = "#0D1715"
$Border = "#00A86B"
$Foreground = "#34D399"
$TextColor = "#ECFDF5"

$Utf8 = New-Object System.Text.UTF8Encoding($false)

$Results = New-Object System.Collections.Generic.List[object]

# =========================================================
# 02. Reusable SVG Symbols
# =========================================================

$Symbols = @{

    code     = '<path d="M8 6L2 12L8 18M16 6L22 12L16 18M14 3L10 21"/>'

    database = '<ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5V19C3 23 21 23 21 19V5M3 12C3 16 21 16 21 12"/>'

    layers   = '<path d="M12 2L22 7L12 12L2 7Z M2 12L12 17L22 12 M2 17L12 22L22 17"/>'

    arrows   = '<path d="M3 7H21L17 3M21 7L17 11M21 17H3L7 13M3 17L7 21"/>'

    network  = '<rect x="9" y="2" width="6" height="6" rx="1"/><rect x="2" y="16" width="6" height="6" rx="1"/><rect x="16" y="16" width="6" height="6" rx="1"/><path d="M12 8V12M5 16V12H19V16"/>'

    box      = '<rect x="3" y="3" width="18" height="18" rx="2"/><path d="M3 9H21M9 9V21"/>'

    blocks   = '<rect x="2" y="2" width="8" height="8" rx="1"/><rect x="14" y="2" width="8" height="8" rx="1"/><rect x="2" y="14" width="8" height="8" rx="1"/><rect x="14" y="14" width="8" height="8" rx="1"/>'

    shield   = '<path d="M12 2L21 6V12C21 17 17 21 12 23C7 21 3 17 3 12V6Z"/><path d="M8 12L11 15L16 9"/>'

    lock     = '<rect x="4" y="10" width="16" height="12" rx="2"/><path d="M8 10V6A4 4 0 0 1 16 6V10M12 14V18"/>'

    key      = '<circle cx="7" cy="8" r="5"/><path d="M11 12L21 22M16 17L19 14M19 20L22 17"/>'

    user     = '<circle cx="12" cy="7" r="4"/><path d="M3 22V19A9 9 0 0 1 21 19V22"/>'

    users    = '<circle cx="9" cy="7" r="4"/><path d="M1 22V19A8 8 0 0 1 17 19V22M17 3A4 4 0 0 1 17 11M19 15C22 16 23 18 23 22"/>'

    eyeoff   = '<path d="M2 12C7 3 17 3 22 12C17 21 7 21 2 12Z"/><circle cx="12" cy="12" r="3"/><path d="M2 2L22 22"/>'

    clock    = '<circle cx="12" cy="12" r="10"/><path d="M12 5V12L17 15"/>'

    bell     = '<path d="M5 10A7 7 0 0 1 19 10V16L22 19H2L5 16ZM9 22H15"/>'

    link     = '<path d="M10 7L13 4A5 5 0 0 1 20 11L17 14M14 17L11 20A5 5 0 0 1 4 13L7 10M8 16L16 8"/>'

    cloud    = '<path d="M6 20A5 5 0 0 1 5 10A7 7 0 0 1 18 8A6 6 0 0 1 18 20Z"/>'

    server   = '<rect x="2" y="2" width="20" height="8" rx="2"/><rect x="2" y="14" width="20" height="8" rx="2"/><path d="M6 6H8M6 18H8M15 6H18M15 18H18"/>'

    pipeline = '<circle cx="4" cy="12" r="3"/><circle cx="12" cy="12" r="3"/><circle cx="20" cy="12" r="3"/><path d="M7 12H9M15 12H17"/>'

    flask    = '<path d="M9 2H15M10 2V9L3 20Q2 22 5 22H19Q22 22 21 20L14 9V2M6 16H18"/>'

    check    = '<rect x="3" y="3" width="18" height="18" rx="3"/><path d="M7 12L10 15L17 8"/>'

    refresh  = '<path d="M21 10A9 9 0 0 0 5 5L2 8M2 2V8H8M3 14A9 9 0 0 0 19 19L22 16M16 16H22V22"/>'

    bug      = '<rect x="6" y="7" width="12" height="14" rx="6"/><path d="M9 7L6 2M15 7L18 2M2 10H6M18 10H22M2 16H6M18 16H22M12 10V21"/>'

    file     = '<path d="M4 2H15L20 7V22H4ZM15 2V7H20M8 12H16M8 16H16"/>'

    chart    = '<path d="M3 2V22H22M7 18V12M12 18V7M17 18V3"/>'

    mail     = '<rect x="2" y="4" width="20" height="16" rx="2"/><path d="M2 6L12 14L22 6"/>'

    bolt     = '<path d="M13 2L3 14H11L10 22L21 10H13Z"/>'

    settings = '<circle cx="12" cy="12" r="4"/><circle cx="12" cy="12" r="9"/><path d="M12 0V3M12 21V24M0 12H3M21 12H24M3 3L6 6M18 18L21 21M3 21L6 18M18 6L21 3"/>'

    terminal = '<rect x="2" y="3" width="20" height="18" rx="2"/><path d="M6 8L10 12L6 16M13 16H18"/>'

    branch   = '<circle cx="5" cy="4" r="3"/><circle cx="5" cy="20" r="3"/><circle cx="19" cy="4" r="3"/><path d="M5 7V17M19 7C19 14 5 14 5 14"/>'
}

# =========================================================
# 03. Manifest Entry Factory
# =========================================================

function New-IconDefinition {

    param(
        [Parameter(Mandatory)]
        [string]$Name,

        [Parameter(Mandatory)]
        [string]$Title,

        [Parameter(Mandatory)]
        [string]$Symbol,

        [Parameter(Mandatory)]
        [string]$Label
    )

    return [PSCustomObject]@{
        Name   = $Name
        Title  = $Title
        Symbol = $Symbol
        Label  = $Label
    }
}

# =========================================================
# 04. Extended Icon Manifest
# =========================================================

$Manifest = [ordered]@{

    # -----------------------------------------------------
    # Languages
    # -----------------------------------------------------

    languages    = @(

        New-IconDefinition "sql" "SQL" "database" "SQL"

    )

    # -----------------------------------------------------
    # Backend Development
    # -----------------------------------------------------

    backend      = @(

        New-IconDefinition "aspnetcore" "ASP.NET Core" "code" "ASP.NET"

        New-IconDefinition "aspnetmvc" "ASP.NET MVC" "layers" "MVC"

        New-IconDefinition "webapi" "Web API" "network" "API"

        New-IconDefinition "restapi" "REST API" "arrows" "REST"

        New-IconDefinition "signalr" "SignalR" "bolt" "SignalR"

        New-IconDefinition "linq" "LINQ" "code" "LINQ"

        New-IconDefinition "grpc" "gRPC" "arrows" "gRPC"

        New-IconDefinition "adonet" "ADO.NET" "database" "ADO.NET"

    )

    # -----------------------------------------------------
    # Databases & Data Access
    # -----------------------------------------------------

    databases    = @(

        New-IconDefinition "efcore" "Entity Framework Core" "database" "EF Core"

        New-IconDefinition "tsql" "Transact-SQL" "terminal" "T-SQL"

    )

    # -----------------------------------------------------
    # Software Architecture
    # -----------------------------------------------------

    architecture = @(

        New-IconDefinition "clean-architecture" "Clean Architecture" "layers" "Clean Arch"

        New-IconDefinition "cqrs" "CQRS" "arrows" "CQRS"

        New-IconDefinition "mediatr" "MediatR" "network" "MediatR"

        New-IconDefinition "repository-pattern" "Repository Pattern" "database" "Repository"

        New-IconDefinition "unit-of-work" "Unit of Work" "box" "UoW"

        New-IconDefinition "dependency-injection" "Dependency Injection" "network" "DI"

        New-IconDefinition "solid" "SOLID Principles" "blocks" "SOLID"

        New-IconDefinition "oop" "Object-Oriented Programming" "box" "OOP"

        New-IconDefinition "design-patterns" "Design Patterns" "layers" "Patterns"

    )

    # -----------------------------------------------------
    # Security & Identity
    # -----------------------------------------------------

    security     = @(

        New-IconDefinition "identity" "ASP.NET Core Identity" "user" "Identity"

        New-IconDefinition "jwt" "JSON Web Token" "key" "JWT"

        New-IconDefinition "oauth2" "OAuth 2.0" "lock" "OAuth 2"

        New-IconDefinition "rbac" "Role-Based Access Control" "users" "RBAC"

        New-IconDefinition "tenant-isolation" "Tenant Isolation" "shield" "Isolation"

        New-IconDefinition "api-security" "API Security" "shield" "API Sec"

        New-IconDefinition "data-masking" "Data Masking" "eyeoff" "Masking"

        New-IconDefinition "multi-tenant" "Multi-Tenant Authorization" "network" "Tenancy"

    )

    # -----------------------------------------------------
    # Messaging & Integration
    # -----------------------------------------------------

    messaging    = @(

        New-IconDefinition "hangfire" "Hangfire" "clock" "Hangfire"

        New-IconDefinition "fcm" "Firebase Cloud Messaging" "bell" "FCM"

        New-IconDefinition "webhooks" "Webhooks" "link" "Webhooks"

        New-IconDefinition "meta-api" "Meta APIs" "network" "Meta API"

        New-IconDefinition "integration" "Third-Party Integrations" "link" "Integration"

    )

    # -----------------------------------------------------
    # Cloud & DevOps
    # -----------------------------------------------------

    devops       = @(

        New-IconDefinition "azure-app-service" "Azure App Service" "cloud" "App Service"

        New-IconDefinition "azure-pipelines" "Azure Pipelines" "pipeline" "Pipelines"

        New-IconDefinition "azure-repos" "Azure Repos" "branch" "Repos"

        New-IconDefinition "cicd" "Continuous Integration and Delivery" "refresh" "CI/CD"

        New-IconDefinition "iis" "Internet Information Services" "server" "IIS"

    )

    # -----------------------------------------------------
    # Testing & Software Quality
    # -----------------------------------------------------

    testing      = @(

        New-IconDefinition "unit-testing" "Unit Testing" "flask" "Unit Test"

        New-IconDefinition "integration-testing" "Integration Testing" "network" "Integration"

        New-IconDefinition "automated-testing" "Automated Testing" "settings" "Automation"

        New-IconDefinition "regression-testing" "Regression Testing" "refresh" "Regression"

        New-IconDefinition "security-testing" "Security Testing" "shield" "Security"

        New-IconDefinition "debugging" "Debugging" "bug" "Debug"

        New-IconDefinition "code-review" "Code Reviews" "check" "Review"

    )

    # -----------------------------------------------------
    # Business Applications
    # -----------------------------------------------------

    business     = @(

        New-IconDefinition "powerbi" "Microsoft Power BI" "chart" "Power BI"

        New-IconDefinition "dynamics365" "Microsoft Dynamics 365" "blocks" "D365"

    )

    # -----------------------------------------------------
    # Social
    # -----------------------------------------------------

    social       = @(

        New-IconDefinition "email" "Email" "mail" "Email"

    )
}

# =========================================================
# 05. Manifest Validation
# =========================================================

function Test-IconManifest {

    $SeenPaths = @{}

    $TotalEntries = 0

    foreach ($Category in $Manifest.Keys) {

        if ($Category -notmatch '^[a-z0-9-]+$') {
            throw "Invalid category name: '$Category'."
        }

        foreach ($Icon in $Manifest[$Category]) {

            if ($null -eq $Icon) {
                throw "Null icon entry in category '$Category'."
            }

            $RequiredProperties = @(
                "Name"
                "Title"
                "Symbol"
                "Label"
            )

            foreach ($Property in $RequiredProperties) {

                if ($null -eq $Icon.PSObject.Properties[$Property]) {

                    throw "Missing property '$Property' in category '$Category'."
                }

                if ([string]::IsNullOrWhiteSpace(
                        [string]$Icon.$Property
                    )) {

                    throw "Empty property '$Property' in category '$Category'."
                }
            }

            if ($Icon.Name -notmatch '^[a-z0-9-]+$') {

                throw "Invalid icon name: '$($Icon.Name)'."
            }

            if (-not $Symbols.ContainsKey($Icon.Symbol)) {

                throw "Unknown symbol '$($Icon.Symbol)' for '$Category/$($Icon.Name)'."
            }

            $RelativePath = "$Category/$($Icon.Name).svg"

            if ($SeenPaths.ContainsKey($RelativePath)) {

                throw "Duplicate icon path: '$RelativePath'."
            }

            $SeenPaths[$RelativePath] = $true

            $TotalEntries++
        }
    }

    if ($TotalEntries -eq 0) {

        throw "The icon manifest is empty."
    }

    return $TotalEntries
}

# =========================================================
# 06. SVG Validation
# =========================================================

function Test-SvgFile {

    param(
        [Parameter(Mandatory)]
        [string]$Path
    )

    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) {

        return $false
    }

    if ((Get-Item -LiteralPath $Path).Length -eq 0) {

        return $false
    }

    $Reader = $null

    try {

        $Settings = New-Object System.Xml.XmlReaderSettings

        $Settings.DtdProcessing = `
            [System.Xml.DtdProcessing]::Prohibit

        $Settings.XmlResolver = $null

        $Reader = [System.Xml.XmlReader]::Create(
            $Path,
            $Settings
        )

        $Document = New-Object System.Xml.XmlDocument

        $Document.XmlResolver = $null

        $Document.Load($Reader)

        if ($null -eq $Document.DocumentElement) {

            return $false
        }

        return (
            $Document.DocumentElement.LocalName -eq "svg" -and
            $Document.DocumentElement.NamespaceURI -eq "http://www.w3.org/2000/svg"
        )
    }
    catch {

        return $false
    }
    finally {

        if ($null -ne $Reader) {

            $Reader.Dispose()
        }
    }
}

# =========================================================
# 07. SVG Generator
# =========================================================

function New-EngineeringIcon {

    param(
        [Parameter(Mandatory)]
        [string]$Category,

        [Parameter(Mandatory)]
        [string]$Name,

        [Parameter(Mandatory)]
        [string]$Title,

        [Parameter(Mandatory)]
        [string]$Symbol,

        [Parameter(Mandatory)]
        [string]$Label
    )

    $CategoryPath = Join-Path $IconsPath $Category

    New-Item `
        -ItemType Directory `
        -Path $CategoryPath `
        -Force | Out-Null

    $Destination = Join-Path $CategoryPath "$Name.svg"

    $TemporaryFile = "$Destination.$([Guid]::NewGuid().ToString('N')).tmp"

    # Preserve existing valid SVG files.

    if (
        -not $Force -and
        (Test-SvgFile -Path $Destination)
    ) {

        Write-Host "[SKIPPED] $Category/$Name.svg" `
            -ForegroundColor DarkGray

        return "Skipped"
    }

    try {

        # Validate symbol.

        if (-not $Symbols.ContainsKey($Symbol)) {

            throw "Unknown SVG symbol: '$Symbol'."
        }

        # Escape XML content.

        $SafeTitle = [System.Security.SecurityElement]::Escape(
            $Title
        )

        $SafeLabel = [System.Security.SecurityElement]::Escape(
            $Label
        )

        $Shape = $Symbols[$Symbol]

        # Adjust label size.

        $FontSize = 9

        if ($Label.Length -gt 10) {

            $FontSize = 7
        }
        elseif ($Label.Length -gt 8) {

            $FontSize = 8
        }

        # Generate SVG.

        $Svg = @"
<svg xmlns="http://www.w3.org/2000/svg"
     width="64"
     height="64"
     viewBox="0 0 64 64"
     role="img"
     aria-labelledby="title">

  <title id="title">$SafeTitle</title>

  <rect
    x="1"
    y="1"
    width="62"
    height="62"
    rx="12"
    fill="$Background"
    stroke="$Border"
    stroke-width="1.5"
  />

  <g transform="translate(17 9) scale(1.25)"
     fill="none"
     stroke="$Foreground"
     stroke-width="1.6"
     stroke-linecap="round"
     stroke-linejoin="round">

    $Shape

  </g>

  <text
    x="32"
    y="53"
    text-anchor="middle"
    font-family="Segoe UI, Arial, sans-serif"
    font-size="$FontSize"
    font-weight="600"
    fill="$TextColor">$SafeLabel</text>

</svg>
"@

        # Write temporary SVG.

        [System.IO.File]::WriteAllText(
            $TemporaryFile,
            $Svg,
            $Utf8
        )

        # Validate before replacing existing file.

        if (-not (Test-SvgFile -Path $TemporaryFile)) {

            throw "Generated SVG failed XML validation."
        }

        # Replace existing file or create new file.

        if (Test-Path -LiteralPath $Destination -PathType Leaf) {

            [System.IO.File]::Replace(
                $TemporaryFile,
                $Destination,
                $null
            )
        }
        else {

            [System.IO.File]::Move(
                $TemporaryFile,
                $Destination
            )
        }

        Write-Host "[CREATED] $Category/$Name.svg" `
            -ForegroundColor Green

        return "Created"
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
                -Force `
                -ErrorAction SilentlyContinue
        }
    }
}

# =========================================================
# 08. Initialization
# =========================================================

Write-Host ""

Write-Host "============================================" `
    -ForegroundColor Green

Write-Host " MY ENGINEERING JOURNEY" `
    -ForegroundColor Green

Write-Host " Extended Icon Library V$ScriptVersion" `
    -ForegroundColor Green

Write-Host "============================================" `
    -ForegroundColor Green

Write-Host ""

Write-Host "Project : $RootPath"

Write-Host "Mode    : Local SVG Generation"

Write-Host "Force   : $($Force.IsPresent)"

Write-Host ""

# Ensure icon root directory exists.

New-Item `
    -ItemType Directory `
    -Path $IconsPath `
    -Force | Out-Null

# =========================================================
# 09. Validate Manifest
# =========================================================

Write-Host "[VALIDATION] Checking icon manifest..." `
    -ForegroundColor Cyan

$ExpectedTotal = Test-IconManifest

Write-Host "[SUCCESS] Manifest validation passed." `
    -ForegroundColor Green

Write-Host "Expected Icons : $ExpectedTotal"

Write-Host "Categories     : $($Manifest.Count)"

Write-Host ""

# =========================================================
# 10. Generate Icons
# =========================================================

foreach ($Category in $Manifest.Keys) {

    Write-Host ""

    Write-Host "[$($Category.ToUpper())]" `
        -ForegroundColor Cyan

    foreach ($Icon in $Manifest[$Category]) {

        $Status = New-EngineeringIcon `
            -Category $Category `
            -Name $Icon.Name `
            -Title $Icon.Title `
            -Symbol $Icon.Symbol `
            -Label $Icon.Label

        $Results.Add(
            [PSCustomObject]@{
                Category = $Category
                Icon     = $Icon.Name
                Status   = $Status
            }
        )
    }
}

# =========================================================
# 11. Generation Statistics
# =========================================================

$Created = @(
    $Results | Where-Object Status -eq "Created"
).Count

$Skipped = @(
    $Results | Where-Object Status -eq "Skipped"
).Count

$Failed = @(
    $Results | Where-Object Status -eq "Failed"
).Count

$TotalLocalIcons = @(
    Get-ChildItem `
        -Path $IconsPath `
        -Recurse `
        -File `
        -Filter "*.svg"
).Count

$AssetsPath = Join-Path $RootPath "assets"

$TotalSvgAssets = @(
    Get-ChildItem `
        -Path $AssetsPath `
        -Recurse `
        -File `
        -Filter "*.svg"
).Count

# =========================================================
# 12. Category Summary
# =========================================================

Write-Host ""

Write-Host "============================================" `
    -ForegroundColor Green

Write-Host " CATEGORY SUMMARY" `
    -ForegroundColor Green

Write-Host "============================================" `
    -ForegroundColor Green

$CategorySummary = foreach ($Category in $Manifest.Keys) {

    $CategoryResults = @(
        $Results |
        Where-Object Category -eq $Category
    )

    [PSCustomObject]@{

        Category = $Category

        Total    = $CategoryResults.Count

        Created  = @(
            $CategoryResults |
            Where-Object Status -eq "Created"
        ).Count

        Skipped  = @(
            $CategoryResults |
            Where-Object Status -eq "Skipped"
        ).Count

        Failed   = @(
            $CategoryResults |
            Where-Object Status -eq "Failed"
        ).Count
    }
}

$CategorySummary | Format-Table -AutoSize

# =========================================================
# 13. Final Generation Summary
# =========================================================

Write-Host ""

Write-Host "============================================" `
    -ForegroundColor Green

Write-Host " GENERATION SUMMARY" `
    -ForegroundColor Green

Write-Host "============================================" `
    -ForegroundColor Green

Write-Host "Expected Icons  : $ExpectedTotal"

Write-Host "Total Processed : $($Results.Count)"

Write-Host "Created         : $Created" `
    -ForegroundColor Green

Write-Host "Skipped         : $Skipped" `
    -ForegroundColor Yellow

Write-Host "Failed          : $Failed" `
    -ForegroundColor Red

Write-Host "Local SVG Icons : $TotalLocalIcons"

Write-Host "Total SVG Assets: $TotalSvgAssets"

Write-Host ""

# =========================================================
# 14. Final Result Validation
# =========================================================

if ($Results.Count -ne $ExpectedTotal) {

    Write-Warning "Processed icon count does not match the manifest."

    exit 1
}

if (($Created + $Skipped + $Failed) -ne $ExpectedTotal) {

    Write-Warning "Generation statistics are inconsistent."

    exit 1
}

if ($Failed -gt 0) {

    Write-Host "Failed icons:" `
        -ForegroundColor Red

    $Results |
    Where-Object Status -eq "Failed" |
    Format-Table -AutoSize

    Write-Warning "Icon generation completed with errors."

    exit 1
}

Write-Host "All extended icons generated successfully." `
    -ForegroundColor Green

exit 0

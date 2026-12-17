#Requires -Version 7.4

<#
.SYNOPSIS
Imports the kit's runnable folders into a member's own clean repository, under factory/ and the repo root.
.DESCRIPTION
Downloads this kit at -Ref from GitHub (the tarball REST API; no git clone, no auth needed for the
public repo; it needs api.github.com and codeload.github.com through the firewall) and copies scripts/,
infra/, archetype/, app/, db/, templates/, .github/modernization/ and .github/skills/
into <Destination>/factory/, pre-populates factory/evidence/ with the challenge working templates, and copies
app/ContosoUniversity, .github/modernization/, .github/skills/* and .github/instructions/contoso-university.instructions.md
into the repo root so the entire hackathon runs in a single clone on main. It writes .apex/defaults.json and
.github/copilot/settings.json for APEX, optionally creates a minimal runtime-only
.devcontainer/devcontainer.json when -IncludeDevContainer is passed, and imports the archetype's APEX project into
the repo root by running factory/archetype/Import-Archetype.ps1 at the same -Ref (skip with -SkipArchetype).
factory/.gitignore keeps factory/.local/ (your subscription IDs) out of git. It also installs the platform pipeline's
workflows and actions in the repo's .github/ (they run the kit from factory/; set up with Initialize-PlatformPipeline.ps1).
Refuses to overwrite an existing factory/ folder unless -Force. -Force replaces only the imported kit
folders: factory/.local (your settings, suffix and datacenter credentials), .apex/defaults.json, your archetype work in the
repo root (unless -ReplaceArchetype), and your app work in app/ContosoUniversity (unless -ReplaceApp) are kept. The site, docs, backlog and coach
material are not imported.
.PARAMETER Ref
The kit's git ref: a branch or commit. Defaults to main.
.PARAMETER KitRepository
The GitHub repository (owner/name) to download the kit from. Defaults to jonathan-vella/apex-factory-hackathon.
An event copy of the kit passes its own owner/name; it must be readable without signing in. It's passed on to
Import-Archetype.ps1. The VMs' scripts are not affected: Deploy-Datacenter.ps1 has its own -Repository.
.PARAMETER Destination
The clean git repository root to import into. Defaults to the current directory's git root.
.PARAMETER Force
Replace the kit folders in an existing factory/ folder. Keeps factory/.local, .apex/defaults.json, your archetype work, and your app work.
.PARAMETER ReplaceArchetype
With an existing archetype in the repo root (agent-output/university, infra/bicep/university), overwrite
it with the kit's copy. This loses any changes you made to it.
.PARAMETER ReplaceApp
With an existing app/ContosoUniversity in the repo root, overwrite it with the kit's copy. This loses any changes you made to it.
.PARAMETER SkipArchetype
Import factory/ only; don't run the archetype import.
.PARAMETER IncludeDevContainer
Write an optional minimal runtime-only .devcontainer/devcontainer.json (Node 26, Python 3.15 with SQLite FTS5,
Azure CLI, Bicep, Terraform, GitHub Copilot CLI, and postCreateCommand installing all required APEX plugins).
.EXAMPLE
./Import-Kit.ps1
.EXAMPLE
./Import-Kit.ps1 -Ref a1b2c3d -Destination ~/repos/my-apex -Force -IncludeDevContainer
#>

[CmdletBinding(SupportsShouldProcess)]
param(
    [ValidateNotNullOrEmpty()]
    [string] $Ref = 'main',
    [string] $Destination,
    [ValidatePattern('^[A-Za-z0-9._-]+/[A-Za-z0-9._-]+$')]
    [string] $KitRepository = 'jonathan-vella/apex-factory-hackathon',
    [switch] $Force,
    [switch] $ReplaceArchetype,
    [switch] $ReplaceApp,
    [switch] $SkipArchetype,
    [switch] $IncludeDevContainer
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false

$KitOwner, $KitRepo = $KitRepository -split '/'
$ImportItems = @('scripts', 'infra', 'archetype', 'app', 'db', 'templates', '.github/modernization', '.github/skills')

function Merge-CopilotSetting {
    param([Parameter(Mandatory)][string]$Path)

    $settings = if (Test-Path $Path) {
        Get-Content -Path $Path -Raw | ConvertFrom-Json -AsHashtable
    }
    else {
        @{}
    }

    if (-not $settings.ContainsKey('extraKnownMarketplaces')) {
        $settings.extraKnownMarketplaces = @{}
    }
    if ($settings.extraKnownMarketplaces -isnot [System.Collections.IDictionary]) {
        throw "$Path has an invalid extraKnownMarketplaces value; expected a JSON object."
    }

    $marketplaces = [ordered]@{
        'apex-plugins' = 'jonathan-vella/apex-plugins'
        'awesome-copilot' = 'github/awesome-copilot'
    }
    foreach ($name in $marketplaces.Keys) {
        if (-not $settings.extraKnownMarketplaces.Contains($name)) {
            $settings.extraKnownMarketplaces[$name] = @{}
        }
        $marketplace = $settings.extraKnownMarketplaces[$name]
        if ($marketplace -isnot [System.Collections.IDictionary]) {
            throw "$Path has an invalid extraKnownMarketplaces.$name value; expected a JSON object."
        }
        $marketplace.source = 'github'
        $marketplace.repo = $marketplaces[$name]
    }

    if (-not $settings.ContainsKey('enabledPlugins')) {
        $settings.enabledPlugins = @{}
    }
    if ($settings.enabledPlugins -isnot [System.Collections.IDictionary]) {
        throw "$Path has an invalid enabledPlugins value; expected a JSON object."
    }
    foreach ($plugin in @(
        'microsoft-docs@awesome-copilot',
        'azure@awesome-copilot',
        'apex@apex-plugins',
        'apex-diagrams@apex-plugins',
        'apex-rfi-rfp@apex-plugins',
        'apex-ops@apex-plugins'
    )) {
        $settings.enabledPlugins[$plugin] = $true
    }

    New-Item -ItemType Directory -Path (Split-Path $Path -Parent) -Force | Out-Null
    Set-Content -Path $Path -Value "$($settings | ConvertTo-Json -Depth 20)`n" -NoNewline
}

function Add-HookExclusion {
    # If the destination repo already uses lefthook.yml with an iac-security-baseline command (for example after
    # /apex-onboard), keep the lab archetype and app out of that hook's trigger glob idempotently because the
    # archetype carries two accepted lab findings (Key Vault purge protection off, public web app).
    param([Parameter(Mandatory)][string]$Path, [Parameter(Mandatory)][string[]]$Exclude)

    if (-not (Test-Path $Path)) { return }
    $raw = Get-Content -Path $Path -Raw
    $newline = if ($raw -match "`r`n") { "`r`n" } else { "`n" }
    $text = $raw -replace "`r`n", "`n"
    $pattern = '(?m)^(?<indent>[ \t]+)iac-security-baseline:\n(?<body>(?:\k<indent>[ \t]+[^\n]*\n|[ \t]*\n)*)'
    $match = [regex]::Match($text, $pattern)
    if (-not $match.Success) { return }
    $excludeValue = '{' + ($Exclude -join ',') + '}'
    $existingExclude = [regex]::Match($match.Groups['body'].Value, '(?m)^(?<pad>[ \t]+)exclude:\s*(?<val>[^\n]*)\n')
    if ($existingExclude.Success) {
        $currentVal = $existingExclude.Groups['val'].Value.Trim().Trim('"', "'")
        $missing = @($Exclude | Where-Object { $currentVal -notlike "*$_*" })
        if (-not $missing) { return }
        $replaceStart = $match.Groups['body'].Index + $existingExclude.Index
        $text = $text.Remove($replaceStart, $existingExclude.Length).Insert($replaceStart, "$($existingExclude.Groups['pad'].Value)exclude: `"$excludeValue`"`n")
    }
    else {
        $glob = [regex]::Match($match.Groups['body'].Value, '(?m)^(?<pad>[ \t]+)glob:[^\n]*\n')
        if (-not $glob.Success) { return }
        $insertAt = $match.Groups['body'].Index + $glob.Index + $glob.Length
        $text = $text.Insert($insertAt, "$($glob.Groups['pad'].Value)exclude: `"$excludeValue`"`n")
    }
    Set-Content -Path $Path -Value $text.Replace("`n", $newline) -NoNewline
    Write-Information "Excluded $($Exclude -join ', ') from the iac-security-baseline hook in lefthook.yml." -InformationAction Continue
}

if (-not (Get-Command tar -ErrorAction SilentlyContinue)) {
    throw 'tar was not found on PATH. Run the import in Azure Cloud Shell or make tar available on PATH.'
}

if (-not $Destination) {
    $Destination = & git -C (Get-Location) rev-parse --show-toplevel 2>$null
    if (-not $Destination) {
        throw 'Not run inside a git repo and -Destination was not supplied; pass -Destination explicitly.'
    }
}
$Destination = (Resolve-Path $Destination).ProviderPath

if (-not (Test-Path (Join-Path $Destination '.git'))) {
    throw "'$Destination' is not a git repository root (.git not found). Initialize or clone your repository first."
}

$factory = Join-Path $Destination 'factory'
if ((Test-Path $factory) -and -not $Force) {
    throw "'factory/' already exists at '$Destination'. Pass -Force to replace it."
}

$workDir = Join-Path ([System.IO.Path]::GetTempPath()) "import-kit-$([guid]::NewGuid())"
New-Item -ItemType Directory -Path $workDir -Force | Out-Null
try {
    $tarPath = Join-Path $workDir 'kit.tar.gz'
    $extractPath = Join-Path $workDir 'extracted'
    New-Item -ItemType Directory -Path $extractPath -Force | Out-Null

    $uri = "https://api.github.com/repos/$KitOwner/$KitRepo/tarball/$Ref"
    Write-Host "Downloading $KitOwner/$KitRepo@$Ref ..."
    try {
        Invoke-WebRequest -Uri $uri -OutFile $tarPath -UseBasicParsing -Headers @{
            'User-Agent' = 'Import-Kit.ps1'
            'Accept'     = 'application/vnd.github+json'
        }
    }
    catch {
        throw "Could not download $uri (ref '$Ref' may not exist): $($_.Exception.Message)"
    }

    & tar -xzf $tarPath -C $extractPath
    if ($LASTEXITCODE -ne 0) { throw "tar failed to extract $tarPath (exit $LASTEXITCODE)." }

    # The GitHub tarball wraps everything in one top-level <owner>-<repo>-<shortsha>/ directory.
    $kitRoot = (Get-ChildItem -Path $extractPath -Directory | Select-Object -First 1).FullName
    if (-not $kitRoot) { throw "The downloaded archive for ref '$Ref' was empty." }

    foreach ($item in $ImportItems) {
        if (-not (Test-Path (Join-Path $kitRoot $item))) {
            throw "Expected '$item' was not found in $KitOwner/$KitRepo at ref '$Ref'."
        }
    }

    if ($PSCmdlet.ShouldProcess($factory, 'Create factory/ and copy the kit into it')) {
        # Replace only the imported folders, so factory/.local (settings, suffix, datacenter credentials)
        # and anything else you added under factory/ survive a -Force re-import.
        foreach ($item in $ImportItems) {
            $target = Join-Path $factory $item
            if (Test-Path $target) { Remove-Item -Path $target -Recurse -Force }
            New-Item -ItemType Directory -Path (Split-Path $target -Parent) -Force | Out-Null
            Copy-Item -Path (Join-Path $kitRoot $item) -Destination $target -Recurse -Force
        }
        Set-Content -Path (Join-Path $factory '.gitignore') -Value ".local/`n" -NoNewline
        Write-Host "Imported the kit at $Ref into '$factory'."

        # Keep local lab state, azd environment files, and governance scratch output out of git.
        $rootGitIgnore = Join-Path $Destination '.gitignore'
        $gitIgnoreEntries = @('factory/.local/', '.azure/', 'agent-output/*/tmp/')
        if (Test-Path $rootGitIgnore) {
            $existingIgnore = Get-Content -Path $rootGitIgnore -Raw
            $missingIgnoreEntries = @($gitIgnoreEntries | Where-Object { $existingIgnore -notmatch "(?m)^$([regex]::Escape($_))\s*$" })
            if ($missingIgnoreEntries) {
                $lead = if ($existingIgnore.EndsWith("`n")) { '' } else { "`n" }
                Add-Content -Path $rootGitIgnore -Value "${lead}`n# Partner Modernization Factory (Import-Kit.ps1)`n$($missingIgnoreEntries -join "`n")`n" -NoNewline
            }
        }
        else {
            Set-Content -Path $rootGitIgnore -Value "# Partner Modernization Factory (Import-Kit.ps1)`n$($gitIgnoreEntries -join "`n")`n" -NoNewline
        }

        # Write APEX workspace defaults (.apex/defaults.json) if not already present.
        $apexDefaultsPath = Join-Path $Destination '.apex/defaults.json'
        if (-not (Test-Path $apexDefaultsPath)) {
            New-Item -ItemType Directory -Path (Split-Path $apexDefaultsPath -Parent) -Force | Out-Null
            $apexDefaults = @'
{
  "schema_version": 1,
  "iac_tool": "bicep",
  "default_region": "swedencentral",
  "naming_prefix": "university",
  "tags": {
    "environment": "hackathon",
    "workload": "contoso-university",
    "managedBy": "apex"
  }
}
'@
            Set-Content -Path $apexDefaultsPath -Value "$apexDefaults`n" -NoNewline
        }

        # Merge the required marketplaces and plugins without replacing existing repository settings.
        $copilotSettingsPath = Join-Path $Destination '.github/copilot/settings.json'
        Merge-CopilotSetting -Path $copilotSettingsPath

        # Optional minimal runtime-only devcontainer track (Node 26, Python 3.15 with FTS5, az, bicep, terraform,
        # @github/copilot CLI, and required APEX plugins installed in postCreateCommand).
        if ($IncludeDevContainer) {
            $devContainerPath = Join-Path $Destination '.devcontainer/devcontainer.json'
            if (-not (Test-Path $devContainerPath) -or $Force) {
                New-Item -ItemType Directory -Path (Split-Path $devContainerPath -Parent) -Force | Out-Null
                $devContainerJson = @'
{
  "name": "APEX Runtime",
  "image": "mcr.microsoft.com/devcontainers/base:ubuntu",
  "features": {
    "ghcr.io/devcontainers/features/node:1": {
      "version": "26"
    },
    "ghcr.io/devcontainers/features/python:1": {
      "version": "3.15"
    },
    "ghcr.io/devcontainers/features/azure-cli:1": {
      "installBicep": true
    },
    "ghcr.io/devcontainers/features/terraform:1": {},
    "ghcr.io/devcontainers/features/github-cli:1": {}
  },
  "postCreateCommand": "python3 -c \"import sqlite3; c=sqlite3.connect(':memory:'); c.execute('CREATE VIRTUAL TABLE p USING fts5(x)')\" && npm install -g @github/copilot && copilot plugin install microsoft-docs@awesome-copilot && copilot plugin install azure@awesome-copilot && copilot plugin marketplace add jonathan-vella/apex-plugins && copilot plugin install apex@apex-plugins && copilot plugin install apex-diagrams@apex-plugins && copilot plugin install apex-rfi-rfp@apex-plugins && copilot plugin install apex-ops@apex-plugins"
}
'@
                Set-Content -Path $devContainerPath -Value "$devContainerJson`n" -NoNewline
                Write-Information 'Wrote optional runtime-only .devcontainer/devcontainer.json.' -InformationAction Continue
            }
        }

        # Pre-populate factory/evidence/ with the challenge folder structure and streamlined working templates,
        # preserving any existing files that students have already edited.
        $teamEvidenceSource = Join-Path $factory 'templates/team/evidence'
        $evidenceTarget = Join-Path $factory 'evidence'
        if (Test-Path $teamEvidenceSource) {
            New-Item -ItemType Directory -Path $evidenceTarget -Force | Out-Null
            foreach ($evFile in Get-ChildItem -Path $teamEvidenceSource -Recurse -File) {
                $relPath = [IO.Path]::GetRelativePath($teamEvidenceSource, $evFile.FullName)
                $destEvFile = Join-Path $evidenceTarget $relPath
                if (-not (Test-Path $destEvFile)) {
                    New-Item -ItemType Directory -Path (Split-Path $destEvFile -Parent) -Force | Out-Null
                    Copy-Item -Path $evFile.FullName -Destination $destEvFile -Force
                }
            }
        }
        $teamRootReadme = Join-Path $factory 'templates/team/README.md'
        $evidenceRootReadme = Join-Path $evidenceTarget 'README.md'
        if ((Test-Path $teamRootReadme) -and -not (Test-Path $evidenceRootReadme)) {
            Copy-Item -Path $teamRootReadme -Destination $evidenceRootReadme -Force
        }
        $starterTemplates = @(
            @{ Source = 'opportunity-canvas.md'; Target = 'c01/opportunity-canvas.md' }
            @{ Source = 'triage.md'; Target = 'c03/triage.md' }
            @{ Source = 'decisions-and-register.md'; Target = 'c04/decisions-and-register.md' }
            @{ Source = 'cutover-rollback-runbook.md'; Target = 'c07/cutover-rollback-runbook.md' }
            @{ Source = 'handover-and-ai-review.md'; Target = 'c10/handover-and-ai-review.md' }
        )
        foreach ($tpl in $starterTemplates) {
            $tplSource = Join-Path $factory "templates/attendee/$($tpl.Source)"
            $tplDest = Join-Path $evidenceTarget $tpl.Target
            if ((Test-Path $tplSource) -and -not (Test-Path $tplDest)) {
                New-Item -ItemType Directory -Path (Split-Path $tplDest -Parent) -Force | Out-Null
                Copy-Item -Path $tplSource -Destination $tplDest -Force
            }
        }

        # Copy app/ContosoUniversity, .github/modernization/, .github/skills/* and Contoso University instructions
        # into the destination root so the entire hackathon runs in a single clone on main.
        $rootAppTarget = Join-Path $Destination 'app/ContosoUniversity'
        if ((Test-Path $rootAppTarget) -and -not $ReplaceApp) {
            Write-Warning "Kept your existing app/ContosoUniversity. Pass -ReplaceApp to overwrite it with the kit's copy and lose your changes."
        }
        else {
            if (Test-Path $rootAppTarget) { Remove-Item -Path $rootAppTarget -Recurse -Force }
            New-Item -ItemType Directory -Path (Split-Path $rootAppTarget -Parent) -Force | Out-Null
            Copy-Item -Path (Join-Path $kitRoot 'app/ContosoUniversity') -Destination $rootAppTarget -Recurse -Force
        }

        $rootModTarget = Join-Path $Destination '.github/modernization'
        if (Test-Path $rootModTarget) { Remove-Item -Path $rootModTarget -Recurse -Force }
        New-Item -ItemType Directory -Path (Split-Path $rootModTarget -Parent) -Force | Out-Null
        Copy-Item -Path (Join-Path $kitRoot '.github/modernization') -Destination $rootModTarget -Recurse -Force

        $rootSkillsTarget = Join-Path $Destination '.github/skills'
        New-Item -ItemType Directory -Path $rootSkillsTarget -Force | Out-Null
        foreach ($skillDir in Get-ChildItem -Path (Join-Path $kitRoot '.github/skills') -Directory) {
            $destSkillDir = Join-Path $rootSkillsTarget $skillDir.Name
            if (Test-Path $destSkillDir) { Remove-Item -Path $destSkillDir -Recurse -Force }
            Copy-Item -Path $skillDir.FullName -Destination $destSkillDir -Recurse -Force
        }

        $instructionsSource = Join-Path $kitRoot '.github/copilot-instructions.md'
        if (Test-Path $instructionsSource) {
            $instructionsDir = Join-Path $Destination '.github/instructions'
            New-Item -ItemType Directory -Path $instructionsDir -Force | Out-Null
            $rawInstructions = Get-Content -Path $instructionsSource -Raw
            $scopedInstructions = "---`napplyTo: `"app/ContosoUniversity/**`"`n---`n`n$rawInstructions"
            Set-Content -Path (Join-Path $instructionsDir 'contoso-university.instructions.md') -Value $scopedInstructions -NoNewline
        }

        $gitAttributesPath = Join-Path $Destination '.gitattributes'
        if (Test-Path $gitAttributesPath) {
            $attrRaw = Get-Content -Path $gitAttributesPath -Raw
            if ($attrRaw -notmatch '(?m)^\*\.bicepparam\s+text\s+eol=lf\s*$') {
                $attrLead = if ($attrRaw.EndsWith("`n")) { '' } else { "`n" }
                Add-Content -Path $gitAttributesPath -Value "${attrLead}*.bicepparam text eol=lf`n" -NoNewline
            }
        }
        else {
            Set-Content -Path $gitAttributesPath -Value "*.bicepparam text eol=lf`n" -NoNewline
        }

        # The platform pipeline's workflows must sit in the repo root .github/, not in factory/. They run the kit's
        # scripts from factory/ (KIT_DIR).
        $pipelineWorkflows = @(Get-ChildItem -Path (Join-Path $kitRoot '.github/workflows') -Filter 'platform*.yml' -File -ErrorAction SilentlyContinue)
        if ($pipelineWorkflows.Count -gt 0) {
            $workflowsTarget = Join-Path $Destination '.github/workflows'
            New-Item -ItemType Directory -Path $workflowsTarget -Force | Out-Null
            foreach ($workflow in $pipelineWorkflows) {
                $text = (Get-Content -Path $workflow.FullName -Raw) -replace '(?m)^(\s*KIT_DIR:\s*)\.\s*$', '${1}factory'
                # The VMs download their scripts from the public kit, not from the attendee's (possibly private) repo.
                $text = $text -replace '(?m)^(\s*KIT_REPOSITORY:).*$', "`${1} $KitRepository"
                $text = $text -replace '(?m)^(\s*KIT_REF:).*$', "`${1} $Ref"
                Set-Content -Path (Join-Path $workflowsTarget $workflow.Name) -Value $text -NoNewline
            }
            foreach ($action in 'guard', 'platform-session') {
                $actionTarget = Join-Path $Destination ".github/actions/$action"
                if (Test-Path $actionTarget) { Remove-Item -Path $actionTarget -Recurse -Force }
                New-Item -ItemType Directory -Path (Split-Path $actionTarget -Parent) -Force | Out-Null
                Copy-Item -Path (Join-Path $kitRoot ".github/actions/$action") -Destination $actionTarget -Recurse -Force
            }
            Write-Information "Installed the platform pipeline workflows in .github/ (they run the kit from factory/). Set it up with ./scripts/Initialize-PlatformPipeline.ps1." -InformationAction Continue
        }
    }

    if (-not $SkipArchetype) {
        $archetypeImport = Join-Path $factory 'archetype/Import-Archetype.ps1'
        $archetypeExists = (Test-Path (Join-Path $Destination 'agent-output/university')) -or (Test-Path (Join-Path $Destination 'infra/bicep/university'))
        if ($archetypeExists -and -not $ReplaceArchetype) {
            Write-Warning "Kept your existing archetype (agent-output/university and infra/bicep/university). Pass -ReplaceArchetype to overwrite it with the kit's copy and lose your changes."
        }
        elseif ($PSCmdlet.ShouldProcess($Destination, 'Import the archetype into the repo root')) {
            $archetypeArguments = @{ Ref = $Ref; Destination = $Destination; Force = $ReplaceArchetype }
            if ($KitRepository -ne 'jonathan-vella/apex-factory-hackathon') { $archetypeArguments['KitRepository'] = $KitRepository }
            & $archetypeImport @archetypeArguments
        }

        # Runs on a fresh import and on a re-run alike if the repo uses lefthook.yml with iac-security-baseline.
        if ((Test-Path (Join-Path $Destination 'infra/bicep/university')) -and (Test-Path (Join-Path $Destination 'lefthook.yml')) -and $PSCmdlet.ShouldProcess((Join-Path $Destination 'lefthook.yml'), 'Exclude the archetype and app from the iac-security-baseline hook')) {
            Add-HookExclusion -Path (Join-Path $Destination 'lefthook.yml') -Exclude @('infra/bicep/university/**', 'app/**', '.github/upgrades/**')
        }
    }

    Write-Host ''
    Write-Host 'Next, follow Step 1: Repo and preflight in the deployment guide: commit this import to a new branch, merge it into main, then sign in and create settings.'
    Write-Host 'On your workstation, install all required plugins once: copilot plugin install microsoft-docs@awesome-copilot && copilot plugin install azure@awesome-copilot && copilot plugin marketplace add jonathan-vella/apex-plugins && copilot plugin install apex@apex-plugins && copilot plugin install apex-diagrams@apex-plugins && copilot plugin install apex-rfi-rfp@apex-plugins && copilot plugin install apex-ops@apex-plugins'
}
finally {
    Remove-Item -Path $workDir -Recurse -Force -ErrorAction SilentlyContinue
}

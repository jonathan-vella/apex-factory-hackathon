#Requires -Version 7.4

<#
.SYNOPSIS
Runs offline end-to-end tests for Import-Kit.ps1, Initialize-Workstation.ps1, and Prepare-MiLinkSource.ps1 (-RemoveTraceFlags), never touching GitHub or Azure.
.DESCRIPTION
Covers:
1. Import-Kit.ps1 against a local tarball of the kit and a clean repository: verifies factory/,
   .apex/defaults.json, .github/copilot/settings.json, optional .devcontainer/devcontainer.json,
   factory/evidence/ starter templates, root app/ContosoUniversity, .github/modernization, .github/skills/*,
   .github/instructions/contoso-university.instructions.md, .gitattributes (*.bicepparam text eol=lf),
   and -Force vs -ReplaceApp preservation.
2. Initialize-Workstation.ps1 auto-detection (10.10.3.5 -> index 3 and 10.128.1.5 -> index 257), fail-closed
   vnet-datacenter verification (including single-subscription mismatch and duplicate match rejection), missing tool
   installer hook, workflow OAuth scope refresh, private repo creation + kit import + unpushed-commit recovery,
   settings.json + datacenter.json generation, and zero raw GUIDs in output.
3. Prepare-MiLinkSource.ps1 Select-SqlStartupArgument trace-flag filtering (-T1800 and -T9567 removed, other SQLArg*
   parameters preserved in order).
.EXAMPLE
./test/Test-WorkstationAndImport.Tests.ps1
#>

[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path $PSScriptRoot -Parent
$pwsh = Join-Path $PSHOME $(if ($IsWindows) { 'pwsh.exe' } else { 'pwsh' })
$work = Join-Path ([System.IO.Path]::GetTempPath()) "ws-import-test-$([guid]::NewGuid().ToString('N'))"
New-Item -ItemType Directory -Path $work -Force | Out-Null
$passed = 0
$guidRegex = '[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}'

function Assert-True {
    param([bool] $Condition, [string] $Message)
    if (-not $Condition) { throw "FAIL: $Message" }
    $script:passed++
}

function Invoke-GitLocal {
    param([string] $Path, [string[]] $Arguments)
    $output = (& git -C $Path @Arguments 2>&1 | ForEach-Object { "$_" }) -join "`n"
    if ($LASTEXITCODE -ne 0) {
        throw "git $($Arguments -join ' ') failed ($LASTEXITCODE) in ${Path}: $output"
    }
    return $output.Trim()
}

try {
    $env:GIT_AUTHOR_NAME = $env:GIT_COMMITTER_NAME = 'Test User'
    $env:GIT_AUTHOR_EMAIL = $env:GIT_COMMITTER_EMAIL = 'test@example.com'
    $env:GIT_CONFIG_GLOBAL = Join-Path $work 'gitconfig'
    Set-Content -LiteralPath $env:GIT_CONFIG_GLOBAL -Value "[core]`n`tautocrlf = false`n[init]`n`tdefaultBranch = main"
    $env:GIT_CONFIG_NOSYSTEM = '1'

    # Build a local tarball wrapping the current kit working tree under jonathan-vella-apex-factory-hackathon-testsha/
    $tarStage = Join-Path $work 'tar-stage'
    $tarTop = Join-Path $tarStage 'jonathan-vella-apex-factory-hackathon-testsha'
    New-Item -ItemType Directory -Path $tarTop -Force | Out-Null
    foreach ($item in @('scripts', 'infra', 'archetype', 'app', 'db', 'templates', '.github')) {
        $src = Join-Path $repoRoot $item
        $dst = Join-Path $tarTop $item
        New-Item -ItemType Directory -Path (Split-Path $dst -Parent) -Force | Out-Null
        Copy-Item -Path $src -Destination $dst -Recurse -Force
    }
    $kitTarball = Join-Path $work 'kit-local.tar.gz'
    & tar -czf $kitTarball -C $tarStage 'jonathan-vella-apex-factory-hackathon-testsha'
    Assert-True ($LASTEXITCODE -eq 0 -and (Test-Path $kitTarball)) 'Failed to create local kit tarball fixture.'

    # Create a clean git repo (no legacy apex-accelerator .github/agents or weekly-upstream-sync.yml)
    $mockClean = Join-Path $work 'mock-clean'
    New-Item -ItemType Directory -Path $mockClean -Force | Out-Null
    Set-Content -Path (Join-Path $mockClean 'README.md') -Value "# Student repo`n" -NoNewline
    Set-Content -Path (Join-Path $mockClean '.gitattributes') -Value "*.bicep text eol=lf`n" -NoNewline
    Invoke-GitLocal -Path $mockClean -Arguments @('init', '--quiet') | Out-Null
    Invoke-GitLocal -Path $mockClean -Arguments @('add', '-A') | Out-Null
    Invoke-GitLocal -Path $mockClean -Arguments @('commit', '--quiet', '-m', 'initial clean repo') | Out-Null

    # =========================================================================
    # Scenario 1: Import-Kit.ps1 end-to-end against local tarball (clean repo + optional devcontainer)
    # =========================================================================
    $importDest = Join-Path $work 'student-import-test'
    Copy-Item -Path $mockClean -Destination $importDest -Recurse -Force
    $importKitPath = Join-Path $repoRoot 'scripts/Import-Kit.ps1'

    $importRunner = @"
`$ErrorActionPreference = 'Stop'
function global:Invoke-WebRequest {
    param([string] `$Uri, [string] `$OutFile, [switch] `$UseBasicParsing, [hashtable] `$Headers)
    Copy-Item -LiteralPath '$($kitTarball.Replace("'", "''"))' -Destination `$OutFile -Force
}
& '$($importKitPath.Replace("'", "''"))' -Destination '$($importDest.Replace("'", "''"))' -IncludeDevContainer
"@
    $encodedImport = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($importRunner))
    $importOut = & $pwsh -NoProfile -NonInteractive -EncodedCommand $encodedImport 2>&1 | Out-String
    Assert-True ($LASTEXITCODE -eq 0) "Import-Kit.ps1 failed: $importOut"

    # Verify factory/, .apex/defaults.json, .github/copilot/settings.json, .devcontainer/devcontainer.json,
    # and pre-populated factory/evidence/ starter files
    foreach ($expectedRel in @(
        'factory/scripts/Initialize-Settings.ps1',
        'factory/scripts/Initialize-Workstation.ps1',
        'factory/.gitignore',
        '.apex/defaults.json',
        '.github/copilot/settings.json',
        '.devcontainer/devcontainer.json',
        'factory/evidence/README.md',
        'factory/evidence/c01/opportunity-canvas.md',
        'factory/evidence/c03/triage.md',
        'factory/evidence/c04/decisions-and-register.md',
        'factory/evidence/c07/cutover-rollback-runbook.md',
        'factory/evidence/c10/handover-and-ai-review.md',
        'app/ContosoUniversity/ContosoUniversity.csproj',
        '.github/modernization/playbook.md',
        '.github/skills/sdk-container-publish/SKILL.md',
        '.github/instructions/contoso-university.instructions.md',
        'infra/bicep/university/main.bicepparam',
        '.github/workflows/platform.yml'
    )) {
        Assert-True (Test-Path (Join-Path $importDest $expectedRel)) "Import-Kit.ps1 missing expected path: $expectedRel"
    }

    Assert-True (-not (Test-Path (Join-Path $importDest '.github/skills/apex-adapt-archetype'))) 'Import-Kit.ps1 must not copy .github/skills/apex-adapt-archetype (provided by apex-ops@apex-plugins).'
    Assert-True (-not (Test-Path (Join-Path $importDest '.github/workflows/weekly-upstream-sync.yml'))) 'Import-Kit.ps1 must not create legacy weekly-upstream-sync.yml.'
    Assert-True ($importOut -notmatch 'lefthook|weekly-upstream-sync') "Clean repo import should skip missing lefthook/sync files quietly: $importOut"

    $defaultsObj = Get-Content -Raw (Join-Path $importDest '.apex/defaults.json') | ConvertFrom-Json
    Assert-True ($defaultsObj.iac_tool -eq 'bicep' -and $defaultsObj.default_region -eq 'swedencentral') '.apex/defaults.json must set bicep and swedencentral defaults.'

    $copilotSettingsPath = Join-Path $importDest '.github/copilot/settings.json'
    $copilotSettingsObj = Get-Content -Raw $copilotSettingsPath | ConvertFrom-Json
    Assert-True ($copilotSettingsObj.extraKnownMarketplaces.'apex-plugins'.repo -eq 'jonathan-vella/apex-plugins') '.github/copilot/settings.json must register apex-plugins.'
    Assert-True ($copilotSettingsObj.extraKnownMarketplaces.'awesome-copilot'.repo -eq 'github/awesome-copilot') '.github/copilot/settings.json must register awesome-copilot.'
    foreach ($plugin in @(
        'microsoft-docs@awesome-copilot',
        'azure@awesome-copilot',
        'apex@apex-plugins',
        'apex-diagrams@apex-plugins',
        'apex-rfi-rfp@apex-plugins',
        'apex-ops@apex-plugins'
    )) {
        Assert-True ($copilotSettingsObj.enabledPlugins.$plugin -eq $true) ".github/copilot/settings.json must enable $plugin."
    }

    $devContainerObj = Get-Content -Raw (Join-Path $importDest '.devcontainer/devcontainer.json') | ConvertFrom-Json
    Assert-True ($devContainerObj.features.'ghcr.io/devcontainers/features/node:1'.version -eq '26') 'devcontainer.json must pin Node 26.'
    Assert-True ($devContainerObj.features.'ghcr.io/devcontainers/features/python:1'.version -eq '3.15') 'devcontainer.json must pin Python 3.15.'
    foreach ($plugin in @(
        'microsoft-docs@awesome-copilot',
        'azure@awesome-copilot',
        'apex@apex-plugins',
        'apex-diagrams@apex-plugins',
        'apex-rfi-rfp@apex-plugins',
        'apex-ops@apex-plugins'
    )) {
        Assert-True ($devContainerObj.postCreateCommand -match [regex]::Escape("copilot plugin install $plugin")) "devcontainer.json postCreateCommand must install $plugin."
    }

    $instructionsText = Get-Content -Raw (Join-Path $importDest '.github/instructions/contoso-university.instructions.md')
    Assert-True ($instructionsText -match 'applyTo:\s*"app/ContosoUniversity/\*\*"') 'contoso-university.instructions.md must scope applyTo to app/ContosoUniversity/**.'

    $gitAttrText = Get-Content -Raw (Join-Path $importDest '.gitattributes')
    Assert-True ($gitAttrText -match '(?m)^\*\.bicepparam\s+text\s+eol=lf\s*$') '.gitattributes must enforce *.bicepparam text eol=lf.'

    # Verify -Force preserves app/ContosoUniversity, .apex/defaults.json, and factory/evidence/ edits unless -ReplaceApp is passed
    $csprojPath = Join-Path $importDest 'app/ContosoUniversity/ContosoUniversity.csproj'
    Add-Content -Path $csprojPath -Value "`n<!-- student edit -->"
    $canvasPath = Join-Path $importDest 'factory/evidence/c01/opportunity-canvas.md'
    Add-Content -Path $canvasPath -Value "`nStudent ranked outcome 1"
    $defaultsPath = Join-Path $importDest '.apex/defaults.json'
    $customDefaults = (Get-Content -Raw $defaultsPath) -replace 'swedencentral', 'westeurope'
    Set-Content -Path $defaultsPath -Value $customDefaults -NoNewline
    $existingSettings = @'
{
  "customSetting": "keep",
  "extraKnownMarketplaces": {
    "apex-plugins": {
      "source": "github",
      "repo": "legacy/apex-plugins",
      "ref": "keep-ref"
    },
    "custom-marketplace": {
      "source": "github",
      "repo": "owner/custom-plugins"
    }
  },
  "enabledPlugins": {
    "azure@awesome-copilot": false,
    "custom@custom-marketplace": true
  }
}
'@
    Set-Content -Path $copilotSettingsPath -Value "$existingSettings`n" -NoNewline

    $forceRunner = @"
`$ErrorActionPreference = 'Stop'
function global:Invoke-WebRequest {
    param([string] `$Uri, [string] `$OutFile, [switch] `$UseBasicParsing, [hashtable] `$Headers)
    Copy-Item -LiteralPath '$($kitTarball.Replace("'", "''"))' -Destination `$OutFile -Force
}
& '$($importKitPath.Replace("'", "''"))' -Destination '$($importDest.Replace("'", "''"))' -Force
"@
    $encodedForce = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($forceRunner))
    $forceOut = & $pwsh -NoProfile -NonInteractive -EncodedCommand $encodedForce 2>&1 | Out-String
    Assert-True ($LASTEXITCODE -eq 0) "Import-Kit.ps1 -Force failed: $forceOut"
    Assert-True ((Get-Content -Raw $csprojPath) -match 'student edit') 'Import-Kit.ps1 -Force must preserve student edits in app/ContosoUniversity.'
    Assert-True ((Get-Content -Raw $canvasPath) -match 'Student ranked outcome 1') 'Import-Kit.ps1 -Force must preserve student edits in factory/evidence/.'
    Assert-True ((Get-Content -Raw $defaultsPath) -match 'westeurope') 'Import-Kit.ps1 -Force must preserve existing .apex/defaults.json.'
    $mergedSettingsObj = Get-Content -Raw $copilotSettingsPath | ConvertFrom-Json
    Assert-True ($mergedSettingsObj.customSetting -eq 'keep') 'Import-Kit.ps1 must preserve unrelated Copilot settings.'
    Assert-True ($mergedSettingsObj.extraKnownMarketplaces.'custom-marketplace'.repo -eq 'owner/custom-plugins') 'Import-Kit.ps1 must preserve custom marketplaces.'
    Assert-True ($mergedSettingsObj.extraKnownMarketplaces.'apex-plugins'.ref -eq 'keep-ref') 'Import-Kit.ps1 must preserve marketplace metadata.'
    Assert-True ($mergedSettingsObj.enabledPlugins.'custom@custom-marketplace' -eq $true) 'Import-Kit.ps1 must preserve custom plugins.'
    Assert-True ($mergedSettingsObj.extraKnownMarketplaces.'apex-plugins'.repo -eq 'jonathan-vella/apex-plugins') 'Import-Kit.ps1 must migrate apex-plugins marketplace metadata.'
    Assert-True ($mergedSettingsObj.extraKnownMarketplaces.'awesome-copilot'.repo -eq 'github/awesome-copilot') 'Import-Kit.ps1 must add awesome-copilot to existing settings.'
    foreach ($plugin in @(
        'microsoft-docs@awesome-copilot',
        'azure@awesome-copilot',
        'apex@apex-plugins',
        'apex-diagrams@apex-plugins',
        'apex-rfi-rfp@apex-plugins',
        'apex-ops@apex-plugins'
    )) {
        Assert-True ($mergedSettingsObj.enabledPlugins.$plugin -eq $true) "Import-Kit.ps1 must enable $plugin in existing settings."
    }

    $replaceAppRunner = @"
`$ErrorActionPreference = 'Stop'
function global:Invoke-WebRequest {
    param([string] `$Uri, [string] `$OutFile, [switch] `$UseBasicParsing, [hashtable] `$Headers)
    Copy-Item -LiteralPath '$($kitTarball.Replace("'", "''"))' -Destination `$OutFile -Force
}
& '$($importKitPath.Replace("'", "''"))' -Destination '$($importDest.Replace("'", "''"))' -Force -ReplaceApp
"@
    $encodedReplaceApp = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($replaceAppRunner))
    $replaceAppOut = & $pwsh -NoProfile -NonInteractive -EncodedCommand $encodedReplaceApp 2>&1 | Out-String
    Assert-True ($LASTEXITCODE -eq 0) "Import-Kit.ps1 -Force -ReplaceApp failed: $replaceAppOut"
    Assert-True ((Get-Content -Raw $csprojPath) -notmatch 'student edit') 'Import-Kit.ps1 -Force -ReplaceApp must overwrite app/ContosoUniversity.'
    Write-Output 'PASS: Import-Kit.ps1 populates clean APEX layout, .apex/defaults.json, optional devcontainer, evidence templates, and preserves app work on -Force'

    # =========================================================================
    # Scenario 1b: Import-Kit.ps1 against a legacy template repo (.github/agents + lefthook.yml)
    # =========================================================================
    $legacyDest = Join-Path $work 'legacy-import-test'
    Copy-Item -Path $mockClean -Destination $legacyDest -Recurse -Force
    New-Item -ItemType Directory -Path (Join-Path $legacyDest '.github/agents') -Force | Out-Null
    Set-Content -Path (Join-Path $legacyDest '.github/agents/legacy.agent.md') -Value "# Legacy agent`n" -NoNewline
    $legacyLefthook = @"
pre-commit:
  commands:
    iac-security-baseline:
      glob: "*.bicep"
      run: echo ok
"@
    Set-Content -Path (Join-Path $legacyDest 'lefthook.yml') -Value "$legacyLefthook`n" -NoNewline
    Invoke-GitLocal -Path $legacyDest -Arguments @('add', '-A') | Out-Null
    Invoke-GitLocal -Path $legacyDest -Arguments @('commit', '--quiet', '-m', 'add legacy files') | Out-Null

    $legacyRunner = @"
`$ErrorActionPreference = 'Stop'
function global:Invoke-WebRequest {
    param([string] `$Uri, [string] `$OutFile, [switch] `$UseBasicParsing, [hashtable] `$Headers)
    Copy-Item -LiteralPath '$($kitTarball.Replace("'", "''"))' -Destination `$OutFile -Force
}
& '$($importKitPath.Replace("'", "''"))' -Destination '$($legacyDest.Replace("'", "''"))'
"@
    $encodedLegacy = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($legacyRunner))
    $legacyOut = & $pwsh -NoProfile -NonInteractive -EncodedCommand $encodedLegacy 2>&1 | Out-String
    Assert-True ($LASTEXITCODE -eq 0) "Import-Kit.ps1 failed on legacy template repo: $legacyOut"
    Assert-True (Test-Path (Join-Path $legacyDest 'infra/bicep/university/main.bicepparam')) 'Legacy import must populate infra/bicep/university.'
    Assert-True (-not (Test-Path (Join-Path $legacyDest '.github/skills/apex-adapt-archetype'))) 'Legacy import must not copy .github/skills/apex-adapt-archetype; use apex-ops@apex-plugins.'
    $patchedLefthook = Get-Content -Raw (Join-Path $legacyDest 'lefthook.yml')
    Assert-True ($patchedLefthook -match 'exclude:\s*"\{infra/bicep/university/\*\*,app/\*\*,\.github/upgrades/\*\*\}"') "Legacy lefthook.yml must exclude archetype and app paths: $patchedLefthook"
    Write-Output 'PASS: Import-Kit.ps1 supports legacy template repos and patches lefthook.yml exclusions'

    # =========================================================================
    # Scenario 2: Initialize-Workstation.ps1 auto-detection & bootstrap
    # =========================================================================
    $wsScriptPath = Join-Path $repoRoot 'scripts/Initialize-Workstation.ps1'
    $tokens = $null; $parseErrors = $null
    $wsAst = [System.Management.Automation.Language.Parser]::ParseFile($wsScriptPath, [ref] $tokens, [ref] $parseErrors)
    Assert-True ($parseErrors.Count -eq 0) "Initialize-Workstation.ps1 has parse errors: $($parseErrors -join '; ')"

    foreach ($fnName in @('Resolve-MemberIndexFromIp', 'Get-ExpectedDatacenterPrefix', 'Get-InstalledToolVersion', 'Test-UsableNode', 'Test-UsableCopilot', 'Test-UsablePython')) {
        $fnAst = $wsAst.FindAll({ param($n) $n -is [System.Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -eq $fnName }, $true) | Select-Object -First 1
        Assert-True ($null -ne $fnAst) "Missing function $fnName in Initialize-Workstation.ps1"
        . ([scriptblock]::Create($fnAst.Extent.Text))
    }

    Assert-True ((Resolve-MemberIndexFromIp -IpAddresses @('169.254.1.1', '10.10.3.5')) -eq 3) '10.10.3.5 must resolve to MemberIndex 3.'
    Assert-True ((Resolve-MemberIndexFromIp -IpAddresses @('10.128.1.5')) -eq 257) '10.128.1.5 must resolve to MemberIndex 257.'
    Assert-True ((Get-ExpectedDatacenterPrefix -Index 3) -eq '10.10.3.0/24') 'Index 3 prefix must be 10.10.3.0/24.'
    Assert-True ((Get-ExpectedDatacenterPrefix -Index 257) -eq '10.128.1.0/24') 'Index 257 prefix must be 10.128.1.0/24.'
    Assert-True (-not (Test-UsableNode -InstalledVersion ([version]'24.11.0'))) 'Test-UsableNode must reject Node 24.'
    Assert-True (-not (Test-UsableNode -InstalledVersion ([version]'26.13.0'))) 'Test-UsableNode must reject Node <26.13.1.'
    Assert-True (Test-UsableNode -InstalledVersion ([version]'26.13.1')) 'Test-UsableNode must accept Node 26.13.1.'
    Assert-True (-not (Test-UsableCopilot -InstalledVersion ([version]'1.0.114'))) 'Test-UsableCopilot must reject Copilot CLI <1.0.115.'
    Assert-True (Test-UsableCopilot -InstalledVersion ([version]'1.0.115')) 'Test-UsableCopilot must accept Copilot CLI 1.0.115.'
    Assert-True (-not (Test-UsablePython -CommandPath 'C:\Users\labadmin\AppData\Local\Microsoft\WindowsApps\python.exe')) 'Test-UsablePython must reject the WindowsApps Store alias.'
    Assert-True (-not (Test-UsablePython -CommandPath 'C:\Program Files\Python3\python.exe' -InstalledVersion ([version]'3.14.2') -HasFts5 $true)) 'Test-UsablePython must reject Python <3.15.0.'
    Assert-True (-not (Test-UsablePython -CommandPath 'C:\Program Files\Python3\python.exe' -InstalledVersion ([version]'3.15.0') -HasFts5 $false)) 'Test-UsablePython must reject Python without SQLite FTS5.'
    Assert-True (Test-UsablePython -CommandPath 'C:\Program Files\Python3\python.exe' -InstalledVersion ([version]'3.15.0') -HasFts5 $true) 'Test-UsablePython must accept Python >=3.15.0 with SQLite FTS5.'

    # Prepare a bare remote repo to act as the created student repo when git clone/push runs
    $bareRemote = Join-Path $work 'remote-apex-factory-m03.git'
    Invoke-GitLocal -Path $work -Arguments @('clone', '--bare', '--quiet', $mockClean, $bareRemote) | Out-Null
    $wsRoot = Join-Path $work 'ws-src'
    $subGuid = '22222222-3333-4444-5555-666666666666'
    $tenantGuid = '11111111-2222-3333-4444-555555555555'
    $sharedGuid = '99999999-8888-7777-6666-555555555555'
    $realGit = (Get-Command git).Source

    $wsRunner = @"
`$ErrorActionPreference = 'Stop'
function global:Get-LocalIPv4Address { return @('10.10.3.5') }
function global:Invoke-WebRequest {
    param([string] `$Uri, [string] `$OutFile, [switch] `$UseBasicParsing, [hashtable] `$Headers)
    Copy-Item -LiteralPath '$($kitTarball.Replace("'", "''"))' -Destination `$OutFile -Force
}
function global:gh {
    `$global:LASTEXITCODE = 0
    if (`$args[0] -eq 'auth' -and `$args[1] -eq 'status') {
        Write-Output 'Token scopes: repo, workflow'
        return
    }
    if (`$args[0] -eq 'auth' -and `$args[1] -eq 'setup-git') { return }
    if (`$args[0] -eq 'api' -and `$args[1] -eq 'user') {
        Write-Output '{"login":"student03","id":12345,"name":"Student Three"}'
        return
    }
    if (`$args[0] -eq 'api' -and `$args[1] -eq 'repos/student03/apex-factory-m03') {
        `$global:LASTEXITCODE = 1
        Write-Output 'HTTP 404: Not Found'
        return
    }
    if (`$args[0] -eq 'repo' -and `$args[1] -eq 'create') {
        Write-Output 'https://github.com/student03/apex-factory-m03'
        return
    }
    if (`$args[0] -eq 'api' -and `$args[1] -like 'repos/student03/apex-factory-m03/commits*') {
        Write-Output '[{"sha":"abc1234"}]'
        return
    }
}
function global:az {
    `$global:LASTEXITCODE = 0
    `$cmd = `$args -join ' '
    if (`$cmd -like 'account show*') {
        Write-Output '{"id":"$subGuid","tenantId":"$tenantGuid","name":"Workload-03"}'
        return
    }
    if (`$cmd -like 'account list*') {
        Write-Output '[{"id":"$subGuid","tenantId":"$tenantGuid","name":"Workload-03"}]'
        return
    }
    if (`$cmd -like 'network vnet show*') {
        Write-Output '["10.10.3.0/24"]'
        return
    }
    if (`$cmd -like 'account set*') { return }
    if (`$cmd -like 'group show*') {
        Write-Output 'swedencentral'
        return
    }
    if (`$cmd -like 'network vnet peering list*') {
        Write-Output '["/subscriptions/$sharedGuid/resourceGroups/rg-hub/providers/Microsoft.Network/virtualNetworks/vnet-hub"]'
        return
    }
    if (`$cmd -like 'group list*') {
        Write-Output 'rg-university- pre03x'
        return
    }
}
function global:azd {
    `$global:LASTEXITCODE = 0
}
function global:git {
    if (`$args[0] -eq 'clone' -and `$args[1] -eq 'https://github.com/student03/apex-factory-m03.git') {
        & '$($realGit.Replace("'", "''"))' clone --quiet '$($bareRemote.Replace("'", "''"))' `$args[2]
        return
    }
    if (`$args.Count -ge 4 -and `$args[0] -eq '-C' -and `$args[2] -eq 'remote' -and `$args[3] -eq 'get-url') {
        Write-Output 'https://github.com/student03/apex-factory-m03.git'
        `$global:LASTEXITCODE = 0
        return
    }
    & '$($realGit.Replace("'", "''"))' @args
}
& '$($wsScriptPath.Replace("'", "''"))' -WorkspaceRoot '$($wsRoot.Replace("'", "''"))' -Suffix 'ab03cd' -SkipToolInstall -SkipOpenCode *>&1 | ForEach-Object { `$_.ToString() }
"@
    $encodedWs = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($wsRunner))
    $wsOut = & $pwsh -NoProfile -NonInteractive -EncodedCommand $encodedWs 2>&1 | Out-String
    Assert-True ($LASTEXITCODE -eq 0) "Initialize-Workstation.ps1 failed: $wsOut"
    Assert-True ($wsOut -notmatch $guidRegex) "Initialize-Workstation.ps1 leaked a raw GUID in console output: $wsOut"

    $clonedRepo = Join-Path $wsRoot 'apex-factory-m03'
    Assert-True (Test-Path (Join-Path $clonedRepo 'app/ContosoUniversity/ContosoUniversity.csproj')) 'Cloned student repo must contain app/ContosoUniversity.'
    $writtenSettings = Get-Content -Raw (Join-Path $clonedRepo 'factory/.local/settings.json') | ConvertFrom-Json
    Assert-True ($writtenSettings.memberIndex -eq 3) "Expected memberIndex 3, got $($writtenSettings.memberIndex)"
    Assert-True ($writtenSettings.subscriptionId -eq $subGuid) 'settings.json must store auto-detected workload subscriptionId.'
    Assert-True ($writtenSettings.sharedSubscriptionId -eq $sharedGuid) 'settings.json must store auto-detected sharedSubscriptionId from hub peering.'
    Assert-True ($writtenSettings.tenantId -eq $tenantGuid) 'settings.json must store auto-detected tenantId.'
    Assert-True ($writtenSettings.suffix -eq 'ab03cd') "Expected suffix ab03cd, got $($writtenSettings.suffix)"
    Assert-True (Test-Path (Join-Path $clonedRepo "factory/.local/$subGuid/datacenter.json")) 'datacenter.json must be written by Initialize-Workstation.ps1.'

    # Verify fail-closed when single subscription's vnet-datacenter prefix does not match local IP
    $mismatchRunner = @"
`$ErrorActionPreference = 'Stop'
function global:Get-LocalIPv4Address { return @('10.10.3.5') }
function global:gh {
    `$global:LASTEXITCODE = 0
    if (`$args[0] -eq 'auth' -and `$args[1] -eq 'status') { Write-Output 'Token scopes: repo, workflow'; return }
    if (`$args[0] -eq 'auth' -and `$args[1] -eq 'setup-git') { return }
    if (`$args[0] -eq 'api' -and `$args[1] -eq 'user') { Write-Output '{"login":"student03","id":12345}'; return }
}
function global:az {
    `$global:LASTEXITCODE = 0
    `$cmd = `$args -join ' '
    if (`$cmd -like 'account show*') { Write-Output '{"id":"$subGuid","tenantId":"$tenantGuid"}'; return }
    if (`$cmd -like 'account list*') { Write-Output '[{"id":"$subGuid","tenantId":"$tenantGuid"}]'; return }
    if (`$cmd -like 'network vnet show*') { Write-Output '["10.10.9.0/24"]'; return }
}
function global:azd { `$global:LASTEXITCODE = 0 }
& '$($wsScriptPath.Replace("'", "''"))' -WorkspaceRoot '$($wsRoot.Replace("'", "''"))' -SkipToolInstall -SkipOpenCode
"@
    $encodedMismatch = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($mismatchRunner))
    $mismatchOut = & $pwsh -NoProfile -NonInteractive -EncodedCommand $encodedMismatch 2>&1 | Out-String
    Assert-True ($LASTEXITCODE -ne 0 -and $mismatchOut -match 'No accessible subscription contains rg-datacenter/vnet-datacenter') "Expected fail-closed error on prefix mismatch: $mismatchOut"

    # Verify rerun converges when a local commit is ahead of origin/main (unpushed commit recovery)
    Set-Content -Path (Join-Path $clonedRepo 'factory/evidence/c01/extra.txt') -Value 'unpushed'
    Invoke-GitLocal -Path $clonedRepo -Arguments @('add', 'factory/evidence/c01/extra.txt') | Out-Null
    Invoke-GitLocal -Path $clonedRepo -Arguments @('commit', '--quiet', '-m', 'docs: local unpushed commit') | Out-Null
    $aheadBefore = [int](Invoke-GitLocal -Path $clonedRepo -Arguments @('rev-list', '--count', 'origin/main..HEAD'))
    Assert-True ($aheadBefore -eq 1) "Expected 1 unpushed commit before rerun, got $aheadBefore"

    $rerunOut = & $pwsh -NoProfile -NonInteractive -EncodedCommand $encodedWs 2>&1 | Out-String
    Assert-True ($LASTEXITCODE -eq 0) "Initialize-Workstation.ps1 rerun failed: $rerunOut"
    $aheadAfter = [int](Invoke-GitLocal -Path $clonedRepo -Arguments @('rev-list', '--count', 'origin/main..HEAD'))
    Assert-True ($aheadAfter -eq 0) "Initialize-Workstation.ps1 rerun must push previously unpushed commits to origin/main (expected 0 ahead, got $aheadAfter)."
    Write-Output 'PASS: Initialize-Workstation.ps1 auto-detects index/subscriptions/peering, fails closed on mismatch, recovers unpushed commits, and prints zero GUIDs'

    # =========================================================================
    # Scenario 3: Prepare-MiLinkSource.ps1 Select-SqlStartupArgument trace-flag filtering
    # =========================================================================
    $miScriptPath = Join-Path $repoRoot 'infra/datacenter/scripts/Prepare-MiLinkSource.ps1'
    $miTokens = $null; $miErrors = $null
    $miAst = [System.Management.Automation.Language.Parser]::ParseFile($miScriptPath, [ref] $miTokens, [ref] $miErrors)
    Assert-True ($miErrors.Count -eq 0) "Prepare-MiLinkSource.ps1 has parse errors: $($miErrors -join '; ')"
    $selectFn = $miAst.FindAll({ param($n) $n -is [System.Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -eq 'Select-SqlStartupArgument' }, $true) | Select-Object -First 1
    Assert-True ($null -ne $selectFn) 'Select-SqlStartupArgument must exist in Prepare-MiLinkSource.ps1.'
    . ([scriptblock]::Create($selectFn.Extent.Text))

    $resTf = Select-SqlStartupArgument -Arguments @('-dF:\SQLData\master.mdf', '-T1800', '-eF:\SQLLog\ERRORLOG', '-T9567', '-lF:\SQLLog\mastlog.ldf')
    Assert-True (($resTf.KeptArgs -join '|') -eq '-dF:\SQLData\master.mdf|-eF:\SQLLog\ERRORLOG|-lF:\SQLLog\mastlog.ldf') 'Select-SqlStartupArgument must keep -d, -e, -l in order.'
    Assert-True (($resTf.RemovedArgs -join '|') -eq '-T1800|-T9567') 'Select-SqlStartupArgument must remove -T1800 and -T9567.'
    Write-Output 'PASS: Prepare-MiLinkSource.ps1 Select-SqlStartupArgument strips -T1800 and -T9567 while preserving other SQLArg* entries'

    Write-Output "PASS: $passed workstation and import checks (no GitHub or Azure calls)."
}
finally {
    Remove-Item -LiteralPath $work -Recurse -Force -ErrorAction SilentlyContinue
}
exit 0

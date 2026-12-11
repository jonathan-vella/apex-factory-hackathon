#Requires -Version 7.4

<#
.SYNOPSIS
Imports the CoE archetype's APEX project into a member's own repository, in one command.
.DESCRIPTION
Downloads this kit's archetype/ folder at -Ref straight from GitHub (the tarball REST API; no git
clone, no auth needed for the public repo), and copies agent-output/university/,
infra/bicep/university/ and .github/skills/apex-adapt-archetype/ into the matching paths of
-Destination. Refuses to overwrite an existing university project unless -Force. Reports a file count
and a byte-level content hash over the copied infra/bicep/university/ tree so the member can compare
it against the archetype's packaged tree hash -- a mismatch there is a known, already-documented
drift (see archetype/README.md and PR #51), not something this script tries to resolve.
.PARAMETER Ref
The kit's git ref to import archetype/ from: a branch or commit. Defaults to main, like Import-Kit.ps1.
Pass a commit to import a fixed point in time.
.PARAMETER KitRepository
The GitHub repository (owner/name) to download the kit from. Defaults to jonathan-vella/apex-factory-hackathon.
An event copy of the kit passes its own owner/name; it must be readable without signing in.
.PARAMETER Destination
The repository root to import into. Defaults to the current directory's git root.
.PARAMETER Force
Overwrite an existing university project at the destination (agent-output/university/ and/or
infra/bicep/university/ already present). Without it, the script refuses rather than merge trees.
Your changes to those folders are lost.
.EXAMPLE
./factory/archetype/Import-Archetype.ps1
.EXAMPLE
./archetype/Import-Archetype.ps1 -Ref a1b2c3d -Destination C:\repos\my-factory-repo -Force
#>

[CmdletBinding(SupportsShouldProcess)]
param(
    [ValidateNotNullOrEmpty()]
    [string] $Ref = 'main',
    [string] $Destination,
    [ValidatePattern('^[A-Za-z0-9._-]+/[A-Za-z0-9._-]+$')]
    [string] $KitRepository = 'jonathan-vella/apex-factory-hackathon',
    [switch] $Force
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false

$KitOwner, $KitRepo = $KitRepository -split '/'
$ImportItems = @(
    [PSCustomObject]@{ RelativePath = 'agent-output/university'; IsDirectory = $true }
    [PSCustomObject]@{ RelativePath = 'infra/bicep/university'; IsDirectory = $true }
    [PSCustomObject]@{ RelativePath = '.github/skills/apex-adapt-archetype'; IsDirectory = $true }
)

function ConvertTo-NativePath {
    # Joins forward-slash relative paths the same way on every platform.
    param([Parameter(Mandatory)][string]$Root, [Parameter(Mandatory)][string]$RelativePath)
    Join-Path -Path $Root -ChildPath ($RelativePath -replace '/', [IO.Path]::DirectorySeparatorChar)
}

function Get-KitArchetypeArchive {
    # Downloads and extracts this kit's archetype/ folder at $Ref via the GitHub tarball API (no git, no auth).
    [CmdletBinding()]
    param([Parameter(Mandatory)][string]$Ref, [Parameter(Mandatory)][string]$WorkDir)

    if (-not (Get-Command tar -ErrorAction SilentlyContinue)) {
        throw 'tar was not found on PATH. It ships with Windows 10 1803+, macOS, Linux and Azure Cloud Shell; install it or run this script somewhere it is available.'
    }

    $tarPath = Join-Path $WorkDir 'kit.tar.gz'
    $extractPath = Join-Path $WorkDir 'extracted'
    New-Item -ItemType Directory -Path $extractPath -Force | Out-Null

    $uri = "https://api.github.com/repos/$KitOwner/$KitRepo/tarball/$Ref"
    Write-Host "Downloading $KitOwner/$KitRepo@$Ref ..."
    try {
        Invoke-WebRequest -Uri $uri -OutFile $tarPath -UseBasicParsing -Headers @{
            'User-Agent' = 'Import-Archetype.ps1'
            'Accept'     = 'application/vnd.github+json'
        }
    }
    catch {
        throw "Could not download $uri (ref '$Ref' may not exist): $($_.Exception.Message)"
    }

    & tar -xzf $tarPath -C $extractPath
    if ($LASTEXITCODE -ne 0) { throw "tar failed to extract $tarPath (exit $LASTEXITCODE)." }

    # The GitHub tarball wraps everything in a single top-level <owner>-<repo>-<shortsha>/ directory.
    $topLevel = Get-ChildItem -Path $extractPath -Directory | Select-Object -First 1
    if (-not $topLevel) { throw "The downloaded archive for ref '$Ref' was empty." }

    $archetypeRoot = Join-Path $topLevel.FullName 'archetype'
    if (-not (Test-Path $archetypeRoot)) {
        throw "No archetype/ folder found in $KitOwner/$KitRepo at ref '$Ref'."
    }
    return $archetypeRoot
}

function Get-DirectoryContentHash {
    # A byte-level content hash over a directory tree: SHA256 of each file's relative path (forward
    # slashes, sorted) concatenated with its raw bytes. This is this script's own check, not
    # necessarily identical to APEX's own tree_hash algorithm -- it exists so a member can tell
    # whether their copy's bytes match the kit ref they imported, nothing more.
    param([Parameter(Mandatory)][string]$Path)
    $files = Get-ChildItem -Path $Path -Recurse -File | Sort-Object { $_.FullName.Replace('\', '/') }
    $sha256 = [System.Security.Cryptography.SHA256]::Create()
    try {
        $stream = [System.IO.MemoryStream]::new()
        foreach ($file in $files) {
            $relative = [IO.Path]::GetRelativePath($Path, $file.FullName).Replace('\', '/')
            $nameBytes = [System.Text.Encoding]::UTF8.GetBytes($relative)
            $stream.Write($nameBytes, 0, $nameBytes.Length)
            $fileBytes = [System.IO.File]::ReadAllBytes($file.FullName)
            $stream.Write($fileBytes, 0, $fileBytes.Length)
        }
        $hash = $sha256.ComputeHash($stream.ToArray())
        return [PSCustomObject]@{
            FileCount = $files.Count
            Hash      = ([System.BitConverter]::ToString($hash) -replace '-', '').ToLowerInvariant()
        }
    }
    finally {
        $sha256.Dispose()
    }
}

function Copy-ArchetypeItem {
    [CmdletBinding(SupportsShouldProcess)]
    param(
        [Parameter(Mandatory)][string]$SourceRoot,
        [Parameter(Mandatory)][string]$DestinationRoot,
        [Parameter(Mandatory)]$Item,
        [switch]$Force
    )
    $source = ConvertTo-NativePath -Root $SourceRoot -RelativePath $Item.RelativePath
    $destination = ConvertTo-NativePath -Root $DestinationRoot -RelativePath $Item.RelativePath
    if (-not (Test-Path $source)) { throw "Expected '$($Item.RelativePath)' was not found in the downloaded archive." }

    if (Test-Path $destination) {
        if (-not $Force) {
            throw "'$($Item.RelativePath)' already exists at the destination. Pass -Force to overwrite it."
        }
        if ($PSCmdlet.ShouldProcess($destination, 'Remove existing item before overwrite')) {
            Remove-Item -Path $destination -Recurse -Force
        }
    }

    $destinationParent = Split-Path -Path $destination -Parent
    if ($PSCmdlet.ShouldProcess($destinationParent, 'Create parent directory')) {
        New-Item -ItemType Directory -Path $destinationParent -Force | Out-Null
    }
    if ($PSCmdlet.ShouldProcess($destination, 'Copy from downloaded archive')) {
        Copy-Item -Path $source -Destination $destination -Recurse -Force
    }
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

foreach ($item in $ImportItems) {
    $existing = ConvertTo-NativePath -Root $Destination -RelativePath $item.RelativePath
    if ((Test-Path $existing) -and -not $Force) {
        throw "'$($item.RelativePath)' already exists at '$Destination'. Pass -Force to overwrite an existing university project."
    }
}

$workDir = Join-Path ([System.IO.Path]::GetTempPath()) "import-archetype-$([guid]::NewGuid())"
New-Item -ItemType Directory -Path $workDir -Force | Out-Null
try {
    $archetypeRoot = Get-KitArchetypeArchive -Ref $Ref -WorkDir $workDir

    foreach ($item in $ImportItems) {
        Copy-ArchetypeItem -SourceRoot $archetypeRoot -DestinationRoot $Destination -Item $item -Force:$Force
    }

    $destBicepRoot = ConvertTo-NativePath -Root $Destination -RelativePath 'infra/bicep/university'
    $sourceBicepRoot = ConvertTo-NativePath -Root $archetypeRoot -RelativePath 'infra/bicep/university'
    if (Test-Path $destBicepRoot) {
        $sourceCheck = Get-DirectoryContentHash -Path $sourceBicepRoot
        $destCheck = Get-DirectoryContentHash -Path $destBicepRoot
        Write-Host "infra/bicep/university/: $($destCheck.FileCount) files copied (archive had $($sourceCheck.FileCount))."
        if ($destCheck.FileCount -ne $sourceCheck.FileCount) {
            Write-Warning 'File count differs between the archive and the copy -- the copy step above may not have completed.'
        }
        Write-Host "Content hash (this script's own byte check, not APEX's tree_hash): $($destCheck.Hash)"
        Write-Host "Compare this against the packaged value in archetype/README.md -- a mismatch there is a known, already-documented drift, not something this script resolves."
    }

    Write-Host ''
    Write-Host "Imported archetype/ from $KitOwner/$KitRepo@$Ref into '$Destination'."
    Write-Host 'Next: open this repo in VS Code, ensure apex@apex-plugins is installed, choose the built-in Agent mode in Copilot Chat and run /apex-adapt-archetype.'
}
finally {
    Remove-Item -Path $workDir -Recurse -Force -ErrorAction SilentlyContinue
}

<#
.SYNOPSIS
Audit or recycle explicitly selected Windows runtime-package copies.
.DESCRIPTION
Only exact package snapshots whose published Cloudflare assets were audited
are eligible. Only explicit package paths or bounded discovery under explicit roots are
accepted. Without -Recycle, this reports eligibility only.
#>
[CmdletBinding(SupportsShouldProcess=$true, ConfirmImpact='High', DefaultParameterSetName='Explicit')]
param(
    [Parameter(Mandatory=$true, Position=0, ParameterSetName='Explicit')]
    [string[]] $PackageDirectory,
    [Parameter(Mandatory=$true, ParameterSetName='Discover')]
    [string[]] $SearchRoot,
    [Parameter(ParameterSetName='Discover')]
    [ValidateRange(0,12)] [int] $Depth = 4,
    [switch] $Recycle
)

$ErrorActionPreference = 'Stop'
if ($env:OS -ne 'Windows_NT') { throw 'Run this helper on the Windows machine containing the packages.' }

# 2026-12-29 audit: every downloadable asset of both inventories matched its
# published length and SHA-256; _headers is Pages deployment configuration.
$audited = @{
    'D179E880296E9953693F1F3083565E7BEE942EE06461486F7D43688C3B62F591' = 'https://main.bountyforge-runtime.pages.dev/runtime-inventory.json'
    '32D58FB74DDAD3A27B122108948352C6B54F2BE50119A479563D5C7DE1405419' = 'https://c79447ba.bountyforge-runtime.pages.dev/runtime-inventory.json'
}
$verifier = Join-Path $PSScriptRoot 'verify-package.mjs'
$node = (Get-Command node -CommandType Application).Source
if ($Recycle) { Add-Type -AssemblyName Microsoft.VisualBasic }
$receiptRoot = Join-Path $env:LOCALAPPDATA 'BountyCode\verified-runtime-receipts'

# Bounded read-only discovery. Do not follow reparse points or scan dependency,
# OS or recycle-bin trees. Never use a search root as a deletion target.
function Find-RuntimePackage([string] $Root, [int] $Remaining) {
    $entry = Get-Item -LiteralPath $Root -ErrorAction SilentlyContinue
    if (-not $entry -or -not $entry.PSIsContainer -or
        ($entry.Attributes -band [IO.FileAttributes]::ReparsePoint)) { return }
    if (Test-Path -LiteralPath (Join-Path $entry.FullName 'runtime-inventory.json') -PathType Leaf) {
        $entry.FullName
        return
    }
    if ($Remaining -le 0) { return }
    $skip = @('.git','node_modules','Windows','Program Files','Program Files (x86)','$Recycle.Bin','System Volume Information')
    foreach ($child in (Get-ChildItem -LiteralPath $entry.FullName -Directory -ErrorAction SilentlyContinue)) {
        if ($child.Name -notin $skip) { Find-RuntimePackage $child.FullName ($Remaining - 1) }
    }
}
if ($PSCmdlet.ParameterSetName -eq 'Discover') {
    $PackageDirectory = @(foreach ($root in $SearchRoot) { Find-RuntimePackage $root $Depth }) | Sort-Object -Unique
    if (-not $PackageDirectory) { Write-Host 'No runtime inventories found within the bounded search.'; return }
}

foreach ($requested in $PackageDirectory) {
    $temp = $null
    try {
        $folder = Get-Item -LiteralPath $requested
        if (-not $folder.PSIsContainer -or -not $folder.Parent -or
            ($folder.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            throw 'Not a regular package directory.'
        }
        $path = $folder.FullName
        $manifest = Join-Path $path 'runtime-inventory.json'
        $hash = (Get-FileHash -LiteralPath $manifest -Algorithm SHA256).Hash
        if (-not $audited.ContainsKey($hash)) { throw 'Inventory is not one of the exact audited Cloudflare snapshots.' }
        $temp = [IO.Path]::GetTempFileName()
        Invoke-WebRequest -UseBasicParsing -Uri $audited[$hash] -OutFile $temp
        if ((Get-FileHash -LiteralPath $temp -Algorithm SHA256).Hash -ne $hash) {
            throw 'Published inventory has changed. A new audit is required.'
        }
        & $node $verifier $path
        if ($LASTEXITCODE -ne 0) { throw 'Package verification failed, possibly due to extra or changed files.' }
        Write-Host "VERIFIED DUPLICATE: $path"
        if ($Recycle -and ([IO.DriveInfo]::new($folder.PSDrive.Root).DriveType -ne [IO.DriveType]::Fixed)) {
            throw 'Recycling is allowed only on a fixed local Windows disk.'
        }
        if ($Recycle -and $PSCmdlet.ShouldProcess($path, 'Move verified generated package to Windows Recycle Bin')) {
            # Keep the deployment manifest and header policy for reconstruction.
            $receipt = Join-Path $receiptRoot $hash
            New-Item -ItemType Directory -Path $receipt -Force | Out-Null
            Copy-Item -LiteralPath $manifest -Destination $receipt -Force
            Copy-Item -LiteralPath (Join-Path $path '_headers') -Destination $receipt -Force
            [Microsoft.VisualBasic.FileIO.FileSystem]::DeleteDirectory(
                $path,
                [Microsoft.VisualBasic.FileIO.UIOption]::OnlyErrorDialogs,
                [Microsoft.VisualBasic.FileIO.RecycleOption]::SendToRecycleBin,
                [Microsoft.VisualBasic.FileIO.UICancelOption]::ThrowException
            )
            Write-Host "RECYCLED: $path"
        }
    } catch {
        Write-Warning "KEPT: $requested — $($_.Exception.Message)"
    } finally {
        if ($temp) { Remove-Item -LiteralPath $temp -ErrorAction SilentlyContinue }
    }
}

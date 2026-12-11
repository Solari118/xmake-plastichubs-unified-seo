param(
    [Parameter(Mandatory)]
    [ValidatePattern('^[A-Za-z0-9][A-Za-z0-9_-]*$')]
    [string]$ResourceId,
    [Parameter(Mandatory)]
    [string]$SourceRoot,
    [switch]$ValidateOnly
)

$ErrorActionPreference = 'Stop'
$source = Get-Item -LiteralPath $SourceRoot
if (-not $source.PSIsContainer) {
    throw 'SourceRoot must be an existing directory.'
}
if ($ValidateOnly) {
    Write-Output 'PASS: private resource source is available.'
    return
}

$projectRoot = Split-Path -Parent $PSScriptRoot
$privateRoot = Join-Path $projectRoot 'knowledge/private-resources'
$destination = Join-Path $privateRoot $ResourceId
New-Item -ItemType Directory -Path $destination -Force | Out-Null
Get-ChildItem -LiteralPath $source.FullName -Force | ForEach-Object {
    Copy-Item -LiteralPath $_.FullName -Destination $destination -Recurse -Force
}
Write-Output 'PASS: private resource copied to the ignored local directory.'

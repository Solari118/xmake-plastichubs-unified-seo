param([Parameter(Mandatory=$true)][string]$Python)
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$runtimePath = Join-Path $projectRoot '.runtime\writer-nlp'
& $Python -m pip install --disable-pip-version-check --target $runtimePath -r (Join-Path $projectRoot 'config\writer-runtime.lock')
if ($LASTEXITCODE -ne 0) { throw 'Writer dependency installation failed' }
& $Python -m pip install --disable-pip-version-check --no-deps --require-hashes --target $runtimePath -r (Join-Path $projectRoot 'config\writer-model.lock')
if ($LASTEXITCODE -ne 0) { throw 'Pinned language model installation failed' }
Write-Output 'Installed local writer runtime. Run the runtime smoke test before claiming availability.'

<#
.SYNOPSIS
    Test runner that imports the module before running Pester tests.
.DESCRIPTION
    This script is used by CI to run Pester tests. It imports the module
    first so that functions are available in the Pester test context.
.EXAMPLE
    .\tests\run-tests.ps1
#>

$ErrorActionPreference = 'Stop'

# Import module from repo root (parent of tests directory)
$repoRoot = Split-Path $PSScriptRoot -Parent
$modulePath = Join-Path $repoRoot 'src/RegulatedLlmGuard.psm1'
Import-Module $modulePath -Force

# Run Pester tests
$pesterConfig = [PesterConfiguration]::Default
$pesterConfig.Output.Verbosity = 'Minimal'
$pesterConfig.Run.Path = './tests'
$pesterConfig.Run.PassThru = $true

$result = Invoke-Pester -Configuration $pesterConfig

if ($result.FailedCount -gt 0) {
    Write-Error "$($result.FailedCount) tests failed"
    exit 1
}

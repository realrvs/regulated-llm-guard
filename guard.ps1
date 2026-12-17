<#
.SYNOPSIS
    Guard CLI — runtime AI-governance для regulated LLM-доменов.
.DESCRIPTION
    CLI-обёртка над Guard модулем.
    Режимы:
      - online: вызывает HTTP-эндпоинты сервисного guard
      - offline: вызывает модуль напрямую (локальная проверка)
.EXAMPLE
    ./guard.ps1 check -Prompt "Мой ИНН 7707083893" -Response "Ответ модели" -Offline
.EXAMPLE
    ./guard.ps1 policy
#>
param(
    [Parameter(Mandatory)]
    [ValidateSet('check', 'policy', 'report')]
    [string]$Command,

    [string]$Prompt,
    [string]$Response,
    [string]$ServiceUrl = 'http://localhost:5000',
    [switch]$Offline
)

$ErrorActionPreference = 'Stop'

# ============================================================
# Load module
# ============================================================

$modulePath = Join-Path $PSScriptRoot 'src\RegulatedLlmGuard.psm1'
if (Test-Path $modulePath) {
    Import-Module $modulePath -Force
}
else {
    Write-Error "Module not found at $modulePath"
    exit 1
}

# ============================================================
# Commands
# ============================================================

switch ($Command) {
    'check' {
        if (-not $Prompt -or -not $Response) {
            Write-Error "Usage: guard.ps1 check -Prompt '...' -Response '...'"
            exit 1
        }

        if ($Offline) {
            $result = Invoke-GuardCheck -Prompt $Prompt -Response $Response
        }
        else {
            $body = @{ prompt = $Prompt; response = $Response } | ConvertTo-Json
            try {
                $result = Invoke-RestMethod -Uri "$ServiceUrl/check" -Method POST -Body $body -ContentType 'application/json'
            }
            catch {
                Write-Error "Service call failed: $_"
                exit 1
            }
        }

        $result | ConvertTo-Json -Depth 3
    }

    'policy' {
        if ($Offline) {
            $result = Get-GuardPolicy
        }
        else {
            try {
                $result = Invoke-RestMethod -Uri "$ServiceUrl/policy" -Method GET
            }
            catch {
                Write-Error "Service call failed: $_"
                exit 1
            }
        }

        $result | ConvertTo-Json -Depth 3
    }

    'report' {
        if ($Offline) {
            Write-Error "Report command requires online mode (service call)"
            exit 1
        }

        try {
            $result = Invoke-RestMethod -Uri "$ServiceUrl/report" -Method GET
        }
        catch {
            Write-Error "Service call failed: $_"
            exit 1
        }

        $result | ConvertTo-Json -Depth 3
    }
}

<#
.SYNOPSIS
    RegulatedLlmGuard — runtime AI-governance для regulated LLM-доменов.
.DESCRIPTION
    Модуль обеспечивает PII-redaction, prompt-injection filtering,
    judge panel evaluation и audit logging.
    Работает в двух режимах: HTTP-сервис (primary) и CLI (secondary).
#>

#Requires -Version 7.0

$script:ModuleRoot = $PSScriptRoot

# ============================================================
# Config
# ============================================================

$Script:Config = @{
    JudgeProvider      = 'stub'
    InjectionThreshold = 0.7
    LlmInjectionThreshold = 0.5
    AuditRetentionDays = 90
    AuditLogPath       = Join-Path $env:TEMP 'guard-audit.ndjson'
    Mode               = 'shadow'
    # Two-stage injection detection
    EnableLlmJudge     = $false
    # GigaChat settings
    GigaChatApiKey     = $null
    GigaChatModel      = 'gigachat'
    GigaChatJudgeUrl   = 'https://gigachat.devices.sberbank.ru/api/v1/chat/completions'
}

# ============================================================
# Dot-source all public and private functions
# ============================================================

$publicFunctions = Get-ChildItem -Path (Join-Path $script:ModuleRoot 'Public') -Filter '*.ps1' -Recurse
$privateFunctions = Get-ChildItem -Path (Join-Path $script:ModuleRoot 'Private') -Filter '*.ps1' -Recurse

# Sort to ensure deterministic order (Remove-OldAuditEntries before Write-AuditLog)
$privateFunctions = $privateFunctions | Sort-Object Name

foreach ($function in @($publicFunctions) + @($privateFunctions)) {
    try {
        . $function.FullName
    }
    catch {
        Write-Error "Failed to dot-source $($function.FullName): $_"
    }
}

# ============================================================
# Load default policy
# ============================================================

$policyPath = Join-Path $script:ModuleRoot 'Data/default-policy.json'
if (Test-Path $policyPath) {
    $Script:DefaultPolicy = Get-Content $policyPath -Raw | ConvertFrom-Json
}

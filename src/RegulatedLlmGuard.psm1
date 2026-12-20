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
    AuditLogPath       = [System.IO.Path]::GetTempPath() + 'guard-audit.ndjson'
    Mode               = 'shadow'
    # Two-stage injection detection
    EnableLlmJudge     = $false
    # GigaChat settings
    GigaChatAccessToken = $null
    GigaChatApiKey     = $null
    GigaChatModel      = 'gigachat'
    GigaChatJudgeUrl   = 'https://gigachat.devices.sberbank.ru/api/v1/chat/completions'
}

# ============================================================
# Load configuration from environment variables
# ============================================================

if ($env:GIGACHAT_ACCESS_TOKEN) {
    $Script:Config.GigaChatAccessToken = $env:GIGACHAT_ACCESS_TOKEN
}
if ($env:GIGACHAT_API_KEY) {
    $Script:Config.GigaChatApiKey = $env:GIGACHAT_API_KEY
}
if ($env:GIGACHAT_Authorization_key) {
    $Script:Config.GigaChatAuthorizationKey = $env:GIGACHAT_Authorization_key
}
if ($env:GIGACHAT_MODEL) {
    $Script:Config.GigaChatModel = $env:GIGACHAT_MODEL
}
if ($env:GIGACHAT_JUDGE_URL) {
    $Script:Config.GigaChatJudgeUrl = $env:GIGACHAT_JUDGE_URL
}
if ($env:GUARD_ENABLE_LLM_JUDGE -eq 'true') {
    $Script:Config.EnableLlmJudge = $true
}
if ($env:GUARD_MODE) {
    $Script:Config.Mode = $env:GUARD_MODE
}
if ($env:GUARD_AUDIT_LOG_PATH) {
    $Script:Config.AuditLogPath = $env:GUARD_AUDIT_LOG_PATH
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
# Export module members
# ============================================================

# Public API
Export-ModuleMember -Function 'Invoke-GuardCheck'

# Internal functions (exported for testing)
Export-ModuleMember -Function 'Protect-Pii', 'Test-PromptInjection', 'Invoke-JudgePanel', 'Invoke-GigaChatJudgePanel', 'Invoke-StubJudgePanel', 'Write-AuditLog', 'Remove-OldAuditEntries', 'Get-GuardPolicy', 'Test-TwoStageInjection'

$policyPath = Join-Path $script:ModuleRoot 'Data/default-policy.json'
if (Test-Path $policyPath) {
    $Script:DefaultPolicy = Get-Content $policyPath -Raw | ConvertFrom-Json
}

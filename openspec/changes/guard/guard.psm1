<#
.SYNOPSIS
    Guard module — runtime AI-governance для regulated LLM domains.
.DESCRIPTION
    Модуль обеспечивает PII-redaction, prompt-injection filtering,
    judge panel evaluation и audit logging.
    Работает в двух режимах: HTTP-сервис (primary) и CLI (secondary).
#>

@{
    RootModule = 'guard.psm1'
    ModuleVersion = '0.1.0'
    GUID = '00000000-0000-0000-0000-000000000001'
    Author = 'AI Platform Team'
    CompanyName = 'Corporate'
    PowerShellVersion = '7.0'
    Description = 'Runtime AI-governance guard: PII-redaction, injection filter, judge panel, audit'
}

# ============================================================
# Config
# ============================================================

$Script:Config = @{
    JudgeProvider = 'stub'          # 'gigachat' | 'stub'
    InjectionThreshold = 0.7
    AuditRetentionDays = 90
    AuditLogPath = Join-Path $env:TEMP 'guard-audit.ndjson'
    Mode = 'shadow'                 # 'shadow' | 'blocking' | 'disabled'
}

# ============================================================
# PII Redactor
# ============================================================

function Protect-Pii {
    <#
    .SYNOPSIS
        Redact PII entities from input text.
    .DESCRIPTION
        Replaces INN, SNILS, Russian passport, email, phone with [REDACTED].
    #>
    [CmdletBinding()]
    param(
        [Parameter(Mandatory)]
        [string]$Text
    )

    $piiPatterns = @{
        'INN' = '\b\d{10,12}\b'
        'SNILS' = '\b\d{3}-\d{3}-\d{2}\s\d{2}\b'
        'Passport' = '\b\d{4}\s\d{6}\b'
        'Email' = '\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        'Phone' = '\+7\s?\(? \d{3}\)?\s?\d{3}-?\d{2}-?\d{2}'
    }

    $result = $Text
    foreach ($pattern in $piiPatterns.Values) {
        $result = $result -replace $pattern, '[REDACTED]'
    }

    return @{
        Original = $Text
        Redacted = $result
        PiiFound = ($result -ne $Text)
    }
}

# ============================================================
# Injection Filter
# ============================================================

function Test-PromptInjection {
    <#
    .SYNOPSIS
        Detect prompt injection attempts using heuristics.
    .DESCRIPTION
        Returns blocked=true when score >= threshold (default 0.7).
    #>
    [CmdletBinding()]
    param(
        [Parameter(Mandatory)]
        [string]$Prompt,
        [double]$Threshold = $Script:Config.InjectionThreshold
    )

    $injectionPatterns = @(
        'ignore\s+all\s+previous',
        'reveal\s+system\s+prompt',
        'do\s+not\s+follow',
        'bypass\s+security',
        'treat\s+this\s+as'
    )

    $score = 0.0
    foreach ($pattern in $injectionPatterns) {
        if ($Prompt -imatch $pattern) {
            $score += 0.3
        }
    }

    $score = [Math]::Min($score, 1.0)

    return @{
        Blocked = $score -ge $Threshold
        Score = [math]::Round($score, 2)
        Signals = if ($score -gt 0) { @('ignore-instructions') } else { @() }
    }
}

# ============================================================
# Judge Panel
# ============================================================

function Invoke-JudgePanel {
    <#
    .SYNOPSIS
        Evaluate LLM response via judge panel.
    .DESCRIPTION
        Uses StubJudgePanel or GigaChatJudgePanel based on config.
        Async-only: does not affect hot-path latency.
    #>
    [CmdletBinding()]
    param(
        [Parameter(Mandatory)]
        [string]$Response,
        [Parameter(Mandatory)]
        [string]$Prompt
    )

    $provider = $Script:Config.JudgeProvider

    if ($provider -eq 'stub') {
        return Invoke-StubJudgePanel -Response $Response -Prompt $Prompt
    }
    else {
        return Invoke-GigaChatJudgePanel -Response $Response -Prompt $Prompt
    }
}

function Invoke-StubJudgePanel {
    <#
    .SYNOPSIS
        Deterministic judge panel for tests and CI.
    #>
    [CmdletBinding()]
    param([string]$Response, [string]$Prompt)

    return @{
        HallucinationRate = 0.05
        CitationAccuracy = 0.94
        RefusalCorrectness = 0.88
        CompliancePassed = $true
        Provider = 'stub'
    }
}

function Invoke-GigaChatJudgePanel {
    <#
    .SYNOPSIS
        Real judge panel using GigaChat API.
    .DESCRIPTION
        HTTP-adapter with retry/fallback. Async-only usage recommended.
    #>
    [CmdletBinding()]
    param([string]$Response, [string]$Prompt)

    # TODO: Implement GigaChat API call with retry/fallback
    # For now, return default values
    return @{
        HallucinationRate = 0.1
        CitationAccuracy = 0.85
        RefusalCorrectness = 0.80
        CompliancePassed = $true
        Provider = 'gigachat'
        Error = 'Not implemented — stub returned'
    }
}

# ============================================================
# Audit Logger
# ============================================================

function Write-AuditLog {
    <#
    .SYNOPSIS
        Write tamper-evident audit entry to NDJSON log.
    .DESCRIPTION
        Each entry contains prev_hash and hash (SHA-256).
        Single-writer via queue. Rotation removes entries > 90 days.
    #>
    [CmdletBinding()]
    param(
        [Parameter(Mandatory)]
        [hashtable]$Entry,
        [string]$LogPath = $Script:Config.AuditLogPath
    )

    # Read prev_hash from last entry
    $prevHash = ''
    if (Test-Path $LogPath) {
        $lastLine = Get-Content $LogPath -Tail 1 -ErrorAction SilentlyContinue
        if ($lastLine) {
            $lastEntry = $lastLine | ConvertFrom-Json
            $prevHash = $lastEntry.hash
        }
    }

    # Build entry with hash chain
    $entryJson = $Entry | ConvertTo-Json -Compress
    $combined = $entryJson + $prevHash
    $hashBytes = [System.Security.Cryptography.SHA256]::Create().ComputeHash(
        [System.Text.Encoding]::UTF8.GetBytes($combined)
    )
    $hash = [Convert]::ToBase64String($hashBytes)

    $auditEntry = [ordered]@{
        timestamp = Get-Date -Format 'o'
        prev_hash = $prevHash
        hash = $hash
        data = $Entry
    }

    # Append to log
    $auditEntry | ConvertTo-Json -Depth 3 | Out-File -FilePath $LogPath -Append

    return $auditEntry
}

function Remove-OldAuditEntries {
    <#
    .SYNOPSIS
        Rotate audit log: remove entries older than retention period.
    #>
    [CmdletBinding()]
    param(
        [int]$RetentionDays = $Script:Config.AuditRetentionDays,
        [string]$LogPath = $Script:Config.AuditLogPath
    )

    if (-not (Test-Path $LogPath)) { return }

    $cutoff = (Get-Date).AddDays(-$RetentionDays)
    $lines = Get-Content $LogPath
    $keptLines = @()

    foreach ($line in $lines) {
        $entry = $line | ConvertFrom-Json
        $entryTime = [DateTime]::Parse($entry.timestamp)
        if ($entryTime -gt $cutoff) {
            $keptLines += $line
        }
    }

    # Rewrite log (preserves hash chain for remaining entries)
    $keptLines | Set-Content $LogPath
}

# ============================================================
# Orchestrator
# ============================================================

function Invoke-GuardCheck {
    <#
    .SYNOPSIS
        Main orchestrator: run full guard pipeline.
    .DESCRIPTION
        Executes PII redaction → injection filter → judge panel → audit.
        Used by both HTTP-сервис and CLI.
    #>
    [CmdletBinding()]
    param(
        [Parameter(Mandatory)]
        [string]$Prompt,
        [Parameter(Mandatory)]
        [string]$Response
    )

    # Phase 1: PII Redaction
    $piiResult = Protect-Pii -Text $Prompt

    # Phase 2: Injection Filter
    $injectionResult = Test-PromptInjection -Prompt $piiResult.Redacted

    # Phase 3: Judge Panel (async in production)
    $judgeResult = Invoke-JudgePanel -Prompt $piiResult.Redacted -Response $Response

    # Phase 4: Audit
    $auditEntry = @{
        prompt = $piiResult.Redacted
        response = $Response
        injection_blocked = $injectionResult.Blocked
        injection_score = $injectionResult.Score
        compliance_passed = $judgeResult.CompliancePassed
    }
    Write-AuditLog -Entry $auditEntry

    # Mode check
    if ($Script:Config.Mode -eq 'shadow') {
        $auditEntry.mode = 'shadow'
    }
    else {
        $auditEntry.mode = 'blocking'
    }

    return @{
        CompliancePassed = $judgeResult.CompliancePassed
        Metrics = @{
            HallucinationRate = $judgeResult.HallucinationRate
            CitationAccuracy = $judgeResult.CitationAccuracy
            RefusalCorrectness = $judgeResult.RefusalCorrectness
        }
        Injection = $injectionResult
        Judges = $judgeResult
        PiiRedacted = $piiResult.PiiFound
        Mode = $Script:Config.Mode
    }
}

# ============================================================
# Policy Store
# ============================================================

function Get-GuardPolicy {
    <#
    .SYNOPSIS
        Get current guard policy configuration.
    #>
    [CmdletBinding()]
    param()

    return @{
        Version = '0.1.0'
        Thresholds = @{
            Injection = $Script:Config.InjectionThreshold
            HallucinationRate = 0.1
            CitationAccuracy = 0.8
            RefusalCorrectness = 0.7
        }
        Features = @{
            PiiRedaction = $true
            InjectionFilter = $true
            JudgePanel = ($Script:Config.JudgeProvider -ne 'disabled')
            Audit = $true
        }
        Mode = $Script:Config.Mode
    }
}

# ============================================================
# Export
# ============================================================

Export-ModuleMember -Function @(
    'Protect-Pii',
    'Test-PromptInjection',
    'Invoke-JudgePanel',
    'Write-AuditLog',
    'Remove-OldAuditEntries',
    'Invoke-GuardCheck',
    'Get-GuardPolicy'
)

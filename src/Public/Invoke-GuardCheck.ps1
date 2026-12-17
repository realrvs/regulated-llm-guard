<#
.SYNOPSIS
    Main orchestrator: run full guard pipeline.
.DESCRIPTION
    Executes PII redaction -> injection filter -> judge panel -> audit.
    Redacts PII from both prompt and response (152-ФЗ compliance).
    Supports shadow (observe-only) and blocking (reject) modes.
.EXAMPLE
    Invoke-GuardCheck -Prompt "Мой ИНН 7707083893" -Response "Ответ модели"
#>
function Invoke-GuardCheck {
    [CmdletBinding()]
    param(
        [Parameter(Mandatory)]
        [string]$Prompt,
        [Parameter(Mandatory)]
        [string]$Response
    )

    # Phase 1: PII Redaction (both prompt and response — 152-ФЗ)
    $promptPii = Protect-Pii -Text $Prompt
    $responsePii = Protect-Pii -Text $Response

    # Phase 2: Injection Filter
    $injectionResult = Test-PromptInjection -Prompt $promptPii.Redacted

    # Phase 3: Judge Panel (async in production)
    $judgeResult = Invoke-JudgePanel -Prompt $promptPii.Redacted -Response $responsePii.Redacted

    # Phase 4: Audit — write REDACTED data only
    $auditEntry = @{
        prompt            = $promptPii.Redacted
        response          = $responsePii.Redacted
        injection_blocked = $injectionResult.Blocked
        injection_score   = $injectionResult.Score
        compliance_passed = $judgeResult.CompliancePassed
    }
    Write-AuditLog -Entry $auditEntry

    # Phase 5: Mode enforcement
    $mode = $Script:Config.Mode
    if ($mode -eq 'blocking' -and $injectionResult.Blocked) {
        # Explicit blocking: throw to signal rejection
        throw [System.Security.SecurityException]::new(
            "Guard: prompt injection detected (score=$($injectionResult.Score), signals=$($injectionResult.Signals -join ',')). Request blocked."
        )
    }

    return @{
        CompliancePassed = $judgeResult.CompliancePassed
        Metrics = @{
            HallucinationRate  = $judgeResult.HallucinationRate
            CitationAccuracy   = $judgeResult.CitationAccuracy
            RefusalCorrectness = $judgeResult.RefusalCorrectness
        }
        Injection     = $injectionResult
        Judges        = $judgeResult
        PiiRedacted   = $promptPii.PiiFound
        ResponseRedacted = $responsePii.PiiFound
        Mode          = $mode
    }
}

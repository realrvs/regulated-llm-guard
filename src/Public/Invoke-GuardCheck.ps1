<#
.SYNOPSIS
    Main orchestrator: run full guard pipeline.
.DESCRIPTION
    Executes PII redaction -> injection filter -> judge panel -> audit.
    Used by both HTTP-service and CLI.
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

    # Phase 1: PII Redaction
    $piiResult = Protect-Pii -Text $Prompt

    # Phase 2: Injection Filter
    $injectionResult = Test-PromptInjection -Prompt $piiResult.Redacted

    # Phase 3: Judge Panel (async in production)
    $judgeResult = Invoke-JudgePanel -Prompt $piiResult.Redacted -Response $Response

    # Phase 4: Audit
    $auditEntry = @{
        prompt            = $piiResult.Redacted
        response          = $Response
        injection_blocked = $injectionResult.Blocked
        injection_score   = $injectionResult.Score
        compliance_passed = $judgeResult.CompliancePassed
    }
    Write-AuditLog -Entry $auditEntry

    if ($Script:Config.Mode -eq 'shadow') {
        $auditEntry.mode = 'shadow'
    }
    else {
        $auditEntry.mode = 'blocking'
    }

    return @{
        CompliancePassed = $judgeResult.CompliancePassed
        Metrics = @{
            HallucinationRate  = $judgeResult.HallucinationRate
            CitationAccuracy   = $judgeResult.CitationAccuracy
            RefusalCorrectness = $judgeResult.RefusalCorrectness
        }
        Injection  = $injectionResult
        Judges     = $judgeResult
        PiiRedacted = $piiResult.PiiFound
        Mode       = $Script:Config.Mode
    }
}

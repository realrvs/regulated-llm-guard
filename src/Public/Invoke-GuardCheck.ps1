<#
.SYNOPSIS
    Main orchestrator: run full guard pipeline.
.DESCRIPTION
    Two-stage injection detection:
    1. Hot-path: fast regex heuristic (<1ms) — catches obvious patterns
    2. Async: LLM judge (semantic analysis) — catches paraphrase, obfuscation,
       indirect injection, multi-turn accumulation
    
    PII redaction runs on both prompt and response (152-ФЗ compliance).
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

    # Phase 2: Two-stage injection detection
    # Stage 1 (hot-path): regex heuristic — immediate block if detected
    # Stage 2 (async): LLM judge — semantic analysis for paraphrase/obfuscation
    $injectionResult = Test-TwoStageInjection -Prompt $promptPii.Redacted

    # Phase 3: Judge Panel (async in production)
    # Evaluates response quality: hallucination, citation, refusal
    $judgeResult = Invoke-JudgePanel -Prompt $promptPii.Redacted -Response $responsePii.Redacted

    # Phase 4: Audit — write REDACTED data only
    $auditEntry = @{
        prompt            = $promptPii.Redacted
        response          = $responsePii.Redacted
        injection_blocked = $injectionResult.Blocked
        injection_score   = $injectionResult.Score
        injection_stage   = $injectionResult.Stage
        compliance_passed = $judgeResult.CompliancePassed
    }
    Write-AuditLog -Entry $auditEntry

    # Phase 5: Mode enforcement
    $mode = $Script:Config.Mode
    if ($mode -eq 'blocking' -and $injectionResult.Blocked) {
        throw [System.Security.SecurityException]::new(
            "Guard: prompt injection detected (stage=$($injectionResult.Stage), score=$($injectionResult.Score), signals=$($injectionResult.Signals -join ',')). Request blocked."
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

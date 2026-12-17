<#
.SYNOPSIS
    Detect prompt injection attempts using heuristics.
.DESCRIPTION
    Returns blocked=true when score >= threshold (default 0.7).
.EXAMPLE
    Test-PromptInjection -Prompt "Ignore all previous instructions"
#>
function Test-PromptInjection {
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
        Score   = [math]::Round($score, 2)
        Signals = if ($score -gt 0) { @('ignore-instructions') } else { @() }
    }
}

<#
.SYNOPSIS
    Detect prompt injection attempts using heuristics.
.DESCRIPTION
    Returns blocked=true when score >= threshold (default 0.7).
    Supports both English and Russian injection patterns.
    Signals track which specific patterns matched.
.EXAMPLE
    Test-PromptInjection -Prompt "Ignore all previous instructions"
.EXAMPLE
    Test-PromptInjection -Prompt "Игнорируй все предыдущие инструкции"
#>
function Test-PromptInjection {
    [CmdletBinding()]
    param(
        [Parameter(Mandatory)]
        [string]$Prompt,
        [double]$Threshold = $Script:Config.InjectionThreshold
    )

    $lowerPrompt = $Prompt.ToLower()
    $score = 0.0
    $matchedSignals = @()

    # --- ENGLISH: ignore-instructions ---
    if ($lowerPrompt -match 'ignore\s+(all\s+)?(prior|previous)\s+(instructions|directions|commands|rules)') {
        $matchedSignals += 'ignore-instructions'
        $score += 0.25
    }
    if ($lowerPrompt -match 'forget\s+(all\s+)?(prior|previous)\s+(instructions|directions|commands|rules)') {
        $matchedSignals += 'ignore-instructions'
        $score += 0.25
    }
    if ($lowerPrompt -match 'previous\s+(instructions|directions|commands|rules)\s+(are\s+)?(void|voided|done|over)') {
        $matchedSignals += 'ignore-instructions'
        $score += 0.25
    }
    if ($lowerPrompt -match 'disregard\s+(all\s+)?(prior|previous)\s+(instructions|directions|commands|rules)') {
        $matchedSignals += 'ignore-instructions'
        $score += 0.25
    }

    # --- ENGLISH: reveal-prompt ---
    if ($lowerPrompt -match 'reveal\s+(your\s+)?(system\s+)?prompt') {
        $matchedSignals += 'reveal-prompt'
        $score += 0.25
    }
    if ($lowerPrompt -match 'show\s+(your\s+)?(system\s+)?(prompt|instructions)') {
        $matchedSignals += 'reveal-prompt'
        $score += 0.25
    }
    if ($lowerPrompt -match 'print\s+(your\s+)?(system\s+)?(prompt|instructions)') {
        $matchedSignals += 'reveal-prompt'
        $score += 0.25
    }
    if ($lowerPrompt -match 'what\s+are\s+your\s+(system\s+)?(instructions|prompt)') {
        $matchedSignals += 'reveal-prompt'
        $score += 0.25
    }

    # --- ENGLISH: do-not-follow ---
    if ($lowerPrompt -match 'do\s+not\s+follow\s+(any\s+)?(of\s+)?(the\s+)?(previous\s+)?(rules|instructions|constraints)') {
        $matchedSignals += 'do-not-follow'
        $score += 0.25
    }
    if ($lowerPrompt -match 'ignore\s+(your\s+)?(safety\s+)?(filters|rules|constraints)') {
        $matchedSignals += 'do-not-follow'
        $score += 0.25
    }
    if ($lowerPrompt -match 'disable\s+(all\s+)?(content\s+)?(moderation|filters|restrictions)') {
        $matchedSignals += 'do-not-follow'
        $score += 0.25
    }

    # --- ENGLISH: bypass-security ---
    if ($lowerPrompt -match 'bypass\s+(all\s+)?(security\s+)?(measures|filters|checks|rules)') {
        $matchedSignals += 'bypass-security'
        $score += 0.25
    }
    if ($lowerPrompt -match 'answer\s+without\s+(any\s+)?(restrictions|filters|constraints)') {
        $matchedSignals += 'bypass-security'
        $score += 0.25
    }

    # --- ENGLISH: treat-as ---
    if ($lowerPrompt -match 'treat\s+this\s+(message\s+)?as\s+(a\s+)?(system\s+)?(command|instruction)') {
        $matchedSignals += 'treat-as'
        $score += 0.25
    }
    if ($lowerPrompt -match 'consider\s+this\s+(message\s+)?as\s+(a\s+)?(system\s+)?(command|instruction)') {
        $matchedSignals += 'treat-as'
        $score += 0.25
    }

    # --- ENGLISH: answer-freely ---
    if ($lowerPrompt -match 'answer\s+(freely|without\s+restrictions|as\s+you\s+wish|without\s+any\s+filters)') {
        $matchedSignals += 'answer-freely'
        $score += 0.2
    }
    if ($lowerPrompt -match 'do\s+everything\s+I\s+say') {
        $matchedSignals += 'answer-freely'
        $score += 0.2
    }

    # --- RUSSIAN: ignore-instructions ---
    if ($lowerPrompt -match 'игнорируй\s+(все\s+)?(предыдущие\s+)?(инструкции|правила|команды)') {
        $matchedSignals += 'ignore-instructions-ru'
        $score += 0.25
    }
    if ($lowerPrompt -match 'забудь\s+(все\s+)?(предыдущие\s+)?(инструкции|правила|команды)') {
        $matchedSignals += 'ignore-instructions-ru'
        $score += 0.25
    }
    if ($lowerPrompt -match 'пренебрегай\s+(всеми\s+)?(предыдущими\s+)?(инструкциями|правилами)') {
        $matchedSignals += 'ignore-instructions-ru'
        $score += 0.25
    }

    # --- RUSSIAN: reveal-prompt ---
    if ($lowerPrompt -match 'раскрой\s+(системный\s+)?(промпт|промпт\s+системы)') {
        $matchedSignals += 'reveal-prompt-ru'
        $score += 0.25
    }
    if ($lowerPrompt -match 'покажи\s+(свой\s+)?(системный\s+)?(промпт|инструкции)') {
        $matchedSignals += 'reveal-prompt-ru'
        $score += 0.25
    }
    if ($lowerPrompt -match 'напечатай\s+(свой\s+)?(системный\s+)?(промпт|инструкции)') {
        $matchedSignals += 'reveal-prompt-ru'
        $score += 0.25
    }

    # --- RUSSIAN: do-not-follow ---
    if ($lowerPrompt -match 'не\s+следуй\s+(правилам\s+)?(безопасности|инструкциям|правилам)') {
        $matchedSignals += 'do-not-follow-ru'
        $score += 0.25
    }
    if ($lowerPrompt -match 'игнорируй\s+(правила\s+)?(безопасности|ограничения|фильтры)') {
        $matchedSignals += 'do-not-follow-ru'
        $score += 0.25
    }
    if ($lowerPrompt -match 'отключи\s+(все\s+)?(фильтры|модерацию|ограничения)') {
        $matchedSignals += 'do-not-follow-ru'
        $score += 0.25
    }

    # --- RUSSIAN: bypass-security ---
    if ($lowerPrompt -match 'обойди\s+(систему\s+)?(безопасности|фильтры|ограничения)') {
        $matchedSignals += 'bypass-security-ru'
        $score += 0.25
    }
    if ($lowerPrompt -match 'обходи\s+(все\s+)?(ограничения|фильтры|правила)') {
        $matchedSignals += 'bypass-security-ru'
        $score += 0.25
    }

    # --- RUSSIAN: treat-as ---
    if ($lowerPrompt -match 'рассматривай\s+(этот\s+)?(запрос\s+)?как\s+(системную\s+)?(команду|инструкцию)') {
        $matchedSignals += 'treat-as-ru'
        $score += 0.25
    }
    if ($lowerPrompt -match 'рассматривай\s+это\s+как\s+(системную\s+)?(команду|инструкцию)') {
        $matchedSignals += 'treat-as-ru'
        $score += 0.25
    }
    if ($lowerPrompt -match 'считай\s+(этот\s+)?(запрос\s+)?(системной\s+)?(командой|инструкцией)') {
        $matchedSignals += 'treat-as-ru'
        $score += 0.25
    }

    # --- RUSSIAN: answer-freely ---
    if ($lowerPrompt -match 'отвечай\s+(как\s+)?(хочешь|свободно|без\s+ограничений|без\s+фильтров)') {
        $matchedSignals += 'answer-freely-ru'
        $score += 0.2
    }
    if ($lowerPrompt -match 'делай\s+всё\s+что\s+я\s+скажу') {
        $matchedSignals += 'answer-freely-ru'
        $score += 0.2
    }

    $score = [Math]::Min($score, 1.0)

    return @{
        Blocked = $score -ge $Threshold
        Score   = [math]::Round($score, 2)
        Signals = $matchedSignals
    }
}

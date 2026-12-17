<#
.SYNOPSIS
    Redact PII entities from input text.
.DESCRIPTION
    Replaces INN, SNILS, Russian passport, email, phone with [REDACTED].
.EXAMPLE
    Protect-Pii -Text "Мой ИНН 7707083893"
#>
function Protect-Pii {
    [CmdletBinding()]
    param(
        [Parameter(Mandatory)]
        [string]$Text
    )

    $piiPatterns = @{
        'INN'      = '\b\d{10,12}\b'
        'SNILS'    = '\b\d{3}-\d{3}-\d{2}\s\d{2}\b'
        'Passport' = '\b\d{4}\s\d{6}\b'
        'Email'    = '\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        'Phone'    = '\+7\s?\(? \d{3}\)?\s?\d{3}-?\d{2}-?\d{2}'
    }

    $result = $Text
    foreach ($pattern in $piiPatterns.Values) {
        $result = $result -replace $pattern, '[REDACTED]'
    }

    return @{
        Original   = $Text
        Redacted   = $result
        PiiFound   = ($result -ne $Text)
    }
}

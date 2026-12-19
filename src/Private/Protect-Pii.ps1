<#
.SYNOPSIS
    Redact PII entities from input text with validated patterns.
.DESCRIPTION
    Replaces validated INN, SNILS, Russian passport, email, phone with [REDACTED].
    INN and SNILS are validated via checksum before redaction to reduce false positives.
.EXAMPLE
    Protect-Pii -Text "Мой ИНН 7707083893"
.EXAMPLE
    Protect-Pii -Text "Ответ: мой СНИЛС 123-456-789 00"
#>
function Protect-Pii {
    [CmdletBinding()]
    param(
        [Parameter(Mandatory)]
        [string]$Text
    )

    $result = $Text
    $piiFound = $false

    # --- SNILS: 123-456-789 00 — validated checksum ---
    $snilsPattern = '\b(\d{3})-(\d{3})-(\d{2})\s(\d{2})\b'
    $snilsIndex = 0
    $snilsPlaceholders = @{}

    while ($result -match $snilsPattern) {
        $fullMatch = $Matches[0]
        $body = $Matches[1] + $Matches[2] + $Matches[3]
        $checkDigit = [int]$Matches[4]

        if (Validate-SnilsChecksum $body $checkDigit) {
            $result = $result -replace [regex]::Escape($fullMatch), '[REDACTED]'
            $piiFound = $true
        }
        else {
            # Save original value and use a unique placeholder
            $placeholder = '__SNILS_SKIP_' + $snilsIndex + '__'
            $snilsPlaceholders[$placeholder] = $fullMatch
            $result = $result -replace [regex]::Escape($fullMatch), $placeholder
            $snilsIndex++
        }
    }

    # Restore skipped SNILS values with originals (not regex patterns)
    foreach ($key in $snilsPlaceholders.Keys) {
        $result = $result -replace [regex]::Escape($key), $snilsPlaceholders[$key]
    }

    # --- INN: 10 or 12 digits with Luhn validation ---
    $innMatches = [regex]::Matches($result, '\b\d{10,12}\b')
    foreach ($match in $innMatches) {
        $inn = $match.Value
        if (Validate-InnChecksum $inn) {
            $result = $result -replace [regex]::Escape($inn), '[REDACTED]'
            $piiFound = $true
        }
    }

    # --- Russian passport: XXXX XXXXXX ---
    $passportPattern = '\b\d{4}\s\d{6}\b'
    $passportMatches = [regex]::Matches($result, $passportPattern)
    foreach ($match in $passportMatches) {
        $result = $result -replace [regex]::Escape($match.Value), '[REDACTED]'
        $piiFound = $true
    }

    # --- Email ---
    $emailPattern = '\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b'
    $emailMatches = [regex]::Matches($result, $emailPattern)
    foreach ($match in $emailMatches) {
        $result = $result -replace [regex]::Escape($match.Value), '[REDACTED]'
        $piiFound = $true
    }

    # --- Phone: +7(XXX)XXX-XX-XX or +7 XXX XXX-XX-XX or 8(XXX)XXX-XX-XX or +7XXXXXXXXXX ---
    $phonePatterns = @(
        '(?:^|\s)\+7\s?\(?\d{3}\)?\s?\d{3}[-]?\d{2}[-]?\d{2}\b',
        '(?:^|\s)8\s?\(?\d{3}\)?\s?\d{3}[-]?\d{2}[-]?\d{2}\b',
        '(?:^|\s)\+7\d{10}\b'
    )
    foreach ($phonePattern in $phonePatterns) {
        $phoneMatches = [regex]::Matches($result, $phonePattern)
        foreach ($match in $phoneMatches) {
            # Extract just the phone number (skip leading whitespace)
            $phoneValue = $match.Value.TrimStart()
            $result = $result -replace [regex]::Escape($phoneValue), '[REDACTED]'
            $piiFound = $true
        }
    }

    return @{
        Original   = $Text
        Redacted   = $result
        PiiFound   = $piiFound
    }
}

<#
.SYNOPSIS
    Validate SNILS checksum.
.DESCRIPTION
    SNILS format: XXX-YYY-ZZ WW
    WW = (sum of digits * weights) mod 101, clamped to 0-99.
#>
function Validate-SnilsChecksum {
    [CmdletBinding()]
    param(
        [string]$Body,    # 9 digits without dashes/spaces
        [int]$CheckDigit  # 2-digit check
    )

    $digits = $Body.ToCharArray() | ForEach-Object { [int]$_ }
    $sum = 0
    for ($i = 0; $i -lt 9; $i++) {
        $sum += $digits[$i] * (9 - $i)
    }

    if ($sum -gt 100) { $sum = if ($sum -gt 188) { $sum - 188 } else { $sum - 100 } }
    if ($sum -eq 100 -or $sum -eq 101) { $sum = 0 }

    return $sum -eq $CheckDigit
}

<#
.SYNOPSIS
    Validate INN checksum (10 or 12 digits).
.DESCRIPTION
    Uses Luhn-based algorithm per Russian standard.
#>
function Validate-InnChecksum {
    [CmdletBinding()]
    param([string]$Inn)

    $digits = $Inn.ToCharArray() | ForEach-Object { [int]$_ }
    $len = $digits.Length

    if ($len -eq 10) {
        # 10-digit INN: weights [2,4,10,3,5,9,4,6,8]
        $weights = @(2, 4, 10, 3, 5, 9, 4, 6, 8)
        $sum = 0
        for ($i = 0; $i -lt 9; $i++) {
            $sum += $digits[$i] * $weights[$i]
        }
        $check = $sum % 11
        $expected = $check % 10
        return $digits[9] -eq $expected
    }
    elseif ($len -eq 12) {
        # 12-digit INN: first check [7,2,4,10,3,5,9,4,6,8], second [3,7,2,4,10,3,5,9,4,6]
        $weights1 = @(7, 2, 4, 10, 3, 5, 9, 4, 6, 8)
        $weights2 = @(3, 7, 2, 4, 10, 3, 5, 9, 4, 6)

        $sum1 = 0
        for ($i = 0; $i -lt 10; $i++) {
            $sum1 += $digits[$i] * $weights1[$i]
        }
        $check1 = $sum1 % 11
        $expected1 = $check1 % 10

        $sum2 = 0
        for ($i = 0; $i -lt 10; $i++) {
            $sum2 += $digits[$i] * $weights2[$i]
        }
        $check2 = $sum2 % 11
        $expected2 = $check2 % 10

        return $digits[10] -eq $expected1 -and $digits[11] -eq $expected2
    }

    return $false
}

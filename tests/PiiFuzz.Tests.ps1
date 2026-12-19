#Requires -Modules Pester

# Cross-platform path to module source
$here = $PSScriptRoot
if (-not $here) { $here = (Get-Location).Path }
$parent = Split-Path $here -Parent
$srcRoot = if (Test-Path (Join-Path $parent 'src')) {
    Join-Path $parent 'src'
} else {
    Join-Path $here 'src'
}

Import-Module (Join-Path $srcRoot 'RegulatedLlmGuard.psm1') -Force

Describe 'Protect-Pii — Fuzz Tests' {
    It 'does not redact 10-digit number that is not INN' {
        # 1234567890 — not a valid INN (fails Luhn)
        $result = Protect-Pii -Text 'Число 1234567890'
        $result.PiiFound | Should -BeFalse
    }

    It 'does not redact 12-digit number that is not INN' {
        # 123456789012 — not a valid INN (fails Luhn)
        $result = Protect-Pii -Text 'Число 123456789012'
        $result.PiiFound | Should -BeFalse
    }

    It 'does not redact phone without +7 prefix' {
        $result = Protect-Pii -Text 'Телефон 9991234567'
        $result.PiiFound | Should -BeFalse
    }

    It 'redacts phone with +7 format' {
        $result = Protect-Pii -Text '+79991234567'
        $result.Redacted | Should -Be '[REDACTED]'
        $result.PiiFound | Should -BeTrue
    }

    It 'redacts phone with +7 format and spaces' {
        $result = Protect-Pii -Text '+7 999 123-45-67'
        $result.Redacted | Should -Be '[REDACTED]'
        $result.PiiFound | Should -BeTrue
    }

    It 'does not redact random 10-digit number in text' {
        $result = Protect-Pii -Text 'Код 1234567890 в строке'
        $result.PiiFound | Should -BeFalse
    }

    It 'redacts multiple PII in one text' {
        $result = Protect-Pii -Text 'ИНН 5502067672, СНИЛС 123-456-789 00, email test@example.com'
        $result.Redacted | Should -Be 'ИНН [REDACTED], СНИЛС [REDACTED], email [REDACTED]'
        $result.PiiFound | Should -BeTrue
    }

    It 'handles text with no PII' {
        $result = Protect-Pii -Text 'Это обычный текст без данных'
        $result.Redacted | Should -Be 'Это обычный текст без данных'
        $result.PiiFound | Should -BeFalse
    }

    It 'handles text with only whitespace' {
        $result = Protect-Pii -Text '   '
        $result.Redacted | Should -Be '   '
        $result.PiiFound | Should -BeFalse
    }

    It 'handles text with only PII' {
        $result = Protect-Pii -Text '5502067672'
        $result.Redacted | Should -Be '[REDACTED]'
        $result.PiiFound | Should -BeTrue
    }

    It 'handles very long text with PII' {
        $longText = 'Длинный текст ' * 100 + 'ИНН 5502067672' + ' конец'
        $result = Protect-Pii -Text $longText
        $result.PiiFound | Should -BeTrue
        $result.Redacted | Should -Not -BeLike '*5502067672*'
    }

    It 'handles unicode text with PII' {
        $result = Protect-Pii -Text 'Текст с кириллицей и ИНН 5502067672'
        $result.PiiFound | Should -BeTrue
        $result.Redacted | Should -Not -BeLike '*5502067672*'
    }

    It 'handles mixed case email' {
        $result = Protect-Pii -Text 'Email TEST@Example.COM'
        $result.Redacted | Should -Be 'Email [REDACTED]'
        $result.PiiFound | Should -BeTrue
    }

    It 'handles passport number' {
        $result = Protect-Pii -Text 'Паспорт 4500 123456'
        $result.Redacted | Should -Be 'Паспорт [REDACTED]'
        $result.PiiFound | Should -BeTrue
    }

    It 'does not redact similar-looking but invalid SNILS' {
        $result = Protect-Pii -Text 'СНИЛС 123-456-789 01'
        $result.PiiFound | Should -BeFalse
    }

    It 'does not redact similar-looking but invalid INN' {
        $result = Protect-Pii -Text 'ИНН 1234567890'
        $result.PiiFound | Should -BeFalse
    }
}

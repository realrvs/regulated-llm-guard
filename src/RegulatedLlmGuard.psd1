@{
    # Script module or binary module file associated with this manifest.
    RootModule = 'RegulatedLlmGuard.psm1'

    # Version number of this module.
    ModuleVersion = '0.2.1'

    # Supported PSEditions
    CompatiblePSEditions = @('Core')

    # ID used to uniquely identify this module
    GUID = 'a3f8c7b1-4d2e-4a9b-8c1f-6e5d3a2b1c0d'

    # Author of this module
    Author = 'Roman Sokolov'

    # Company or vendor of this module
    CompanyName = 'realrvs'

    # Copyright statement for this module
    Copyright = '(c) 2026 Roman Sokolov. All rights reserved.'

    # Description of the functionality provided by this module
    Description = 'Runtime AI-governance guard: PII-redaction, prompt-injection filter, judge panel, audit logging for regulated LLM domains. Compliant with 152-ФЗ.'

    # Minimum version of the PowerShell engine required by this module
    PowerShellVersion = '7.0'

    # Name of the PowerShell host required by this module
    PowerShellHostName = ''

    # Minimum version of the PowerShell host required by this module
    PowerShellHostVersion = ''

    # Minimum version of Microsoft .NET Framework required by this module. This prerequisite is valid for the PowerShell Desktop edition only.
    DotNetFrameworkVersion = ''

    # Minimum version of the common language runtime (CLR) required by this module. This prerequisite is valid for the PowerShell Desktop edition only.
    CLRVersion = ''

    # Processor architecture (None, X86, Amd64, Arm64) required by this module
    ProcessorArchitecture = 'None'

    # Modules that must be imported into the global environment prior to importing this module
    RequiredModules = @()

    # Assemblies that must be loaded prior to importing this module
    RequiredAssemblies = @()

    # Script files that should be run on session open
    ScriptsToProcess = @()

    # Modules to import as nested modules of the module specified in RootModule/ModuleToProcess
    NestedModules = @()

    # Functions to export from module
    FunctionsToExport = @(
        'Invoke-GuardCheck',
        'Get-GuardPolicy',
        'Protect-Pii',
        'Test-PromptInjection',
        'Invoke-JudgePanel',
        'Write-AuditLog',
        'Remove-OldAuditEntries'
    )

    # Cmdlets to export from this module
    CmdletsToExport = @()

    # Variables to export from this module
    VariablesToExport = @()

    # Aliases to export from this module
    AliasesToExport = @()

    # List of all modules packaged with this module
    ModuleList = @()

    # List of all files packaged with this module
    FileList = @()

    # Private data to pass to the module specified in RequiredModules
    PrivateData = @{
        PSData = @{
            # Tags applied to this module.
            Tags = @('guard', 'llm', 'security', 'pii', 'compliance', '152-ФЗ', 'ai-governance')

            # A URL to the license for this module.
            LicenseUri = 'https://github.com/realrvs/regulated-llm-guard/blob/master/LICENSE'

            # A URL to the main website of this project.
            ProjectUri = 'https://github.com/realrvs/regulated-llm-guard'

            # A URL to an icon representing this module.
            IconUri = ''

            # ReleaseNotes of this module
            ReleaseNotes = @'
## [0.2.1] - 2026-12-17

### Fixed
- PII-redaction теперь для Prompt И Response (152-ФЗ compliance)
- Валидация контрольных сумм ИНН (Luhn) и СНИЛС — меньше ложных срабатываний
- Hash-chain при ротации: checkpoint entry сохраняет целостность цепочки
- Blocking-режим: явная SecurityException при injection blocked
- GigaChatJudgePanel: реальный HTTP-адаптер с retry/fallback (3 попытки, exponential backoff)
- PII-regex: улучшен патрон телефона (+7(XXX)XXX-XX-XX, 8(XXX)XXX-XX-XX)
- T-001: 8 тестов на PII (валидация ИНН/СНИЛС, false positives, мульти-PII)
- T-008: тест на blocking-режим (SecurityException)

## [0.2.0] - 2026-12-17

### Added
- Working MVP: PII-redaction, prompt-injection filter, judge panel stub, audit logger
- PowerShell module structure: src/Public, src/Private, tests/
- CLI wrapper: guard.ps1 (check, policy, report commands)
- C4 Container Diagram with CI rendering
- MIT License, CHANGELOG
- OpenSpec specification: proposal, design, threat-model, ADR, API contract

## [0.1.0] - 2026-12-17

### Added
- OpenSpec specification scaffolding
- Skeleton guard.psm1 in openspec/changes/guard/
- CI workflow for C4 diagram rendering
'@
        }
    }

    # HelpInfo URI of this module
    HelpInfoURI = ''

    # Default prefix for commands exported from this module.
    DefaultCommandPrefix = ''
}

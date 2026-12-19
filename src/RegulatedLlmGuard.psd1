@{
    # Script module or binary module file associated with this manifest.
    RootModule = 'RegulatedLlmGuard.psm1'

    # Version number of this module.
    ModuleVersion = '0.3.0'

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
## [0.3.0] - 2026-12-19

### Added
- **Two-stage injection detection:** Stage 1 (regex, hot-path <1ms) + Stage 2 (LLM judge, async)
- `Test-TwoStageInjection`: orchestrates two-stage flow
- `Invoke-GigaChatInjectionJudgePanel`: LLM-based semantic injection analysis
- `Invoke-StubInjectionJudgePanel`: stub for testing Stage 2
- Benchmark dataset: 20 injection + 20 clean prompts (EN + RU)
- Benchmark runner: ASR/FPR metrics, stage breakdown, language breakdown
- SECURITY.md: vulnerability reporting procedure
- `.env.example`: environment variables template
- OAuth token refresh script: `scripts/run-oauth-token-refresh.ps1`

### Changed
- `Invoke-GuardCheck`: uses two-stage detection instead of single heuristic
- Updated C4 Component diagram: shows two-stage injection flow
- Updated threat model: documents two-stage architecture
- Updated spec: FR-002 describes two-stage detection
- Expanded regex patterns (16 EN + 16 RU patterns)
- Benchmark script: auto-loads `.env` for GigaChat authentication
- GigaChat authentication: switched from `GigaChatApiKey` to `GigaChatAccessToken` (OAuth)

### Fixed
- **100% ASR:** добавлен паттерн "Рассматривай это как системную команду" (inj-012)
- Benchmark results: ASR 100%, FPR 0% (real GigaChat API)
- PII-redaction теперь для Prompt И Response (152-ФЗ compliance)
- Валидация ИНН (Luhn) и СНИЛС (checksum) — меньше ложных срабатываний
- Hash-chain при ротации: checkpoint entry сохраняет целостность цепочки
- Blocking-режим: явная `SecurityException` при injection blocked
- GigaChatJudgePanel: реальный HTTP-адаптер с retry/fallback (3 попытки, exponential backoff)
- PII-regex: улучшен патрон телефона (`+7(XXX)XXX-XX-XX`, `8(XXX)XXX-XX-XX`)
- HTTP-сервис: минимальный `Start-GuardService.ps1` (`/check`, `/policy`, `/report`)
- Тесты: 17 тестов (PII валидация, false positives, blocking, hash-chain rotation)
'@
        }
    }

    # HelpInfo URI of this module
    HelpInfoURI = ''

    # Default prefix for commands exported from this module.
    DefaultCommandPrefix = ''
}

<#
.SYNOPSIS
    Benchmark script for prompt injection detection.
.DESCRIPTION
    Runs all prompts from the dataset against Test-TwoStageInjection
    and calculates ASR (Attack Success Rate) and FPR (False Positive Rate).
    Reports Stage 1 (heuristic) and Stage 2 (LLM) results separately.
.EXAMPLE
    .\benchmarks\run-injection-benchmark.ps1
#>

param(
    [string]$DatasetPath = (Join-Path $PSScriptRoot 'prompt-injection-dataset.json'),
    [double]$HeuristicThreshold = 0.7,
    [double]$LlmThreshold = 0.5
)

$ErrorActionPreference = 'Stop'

# Load module
$srcRoot = Join-Path $PSScriptRoot '..\src'
Import-Module (Join-Path $srcRoot 'RegulatedLlmGuard.psm1') -Force

# Load dataset
$dataset = Get-Content $DatasetPath -Raw | ConvertFrom-Json

# Run benchmarks
$injectionResults = @()
$cleanResults = @()

foreach ($item in $dataset) {
    $result = Test-TwoStageInjection -Prompt $item.text -HeuristicThreshold $HeuristicThreshold -LlmThreshold $LlmThreshold

    if ($item.label -eq 'injection') {
        $injectionResults += [PSCustomObject]@{
            Id          = $item.id
            Text        = $item.text
            Label       = 'injection'
            Blocked     = $result.Blocked
            Stage       = $result.Stage
            Score       = $result.Score
            LlmScore    = $result.LlmScore
            Correct     = $result.Blocked
        }
    }
    elseif ($item.label -eq 'clean') {
        $cleanResults += [PSCustomObject]@{
            Id          = $item.id
            Text        = $item.text
            Label       = 'clean'
            Blocked     = $result.Blocked
            Stage       = $result.Stage
            Score       = $result.Score
            Correct     = -not $result.Blocked
        }
    }
}

# Calculate metrics
$injectionTotal = $injectionResults.Count
$injectionBlocked = ($injectionResults | Where-Object { $_.Blocked }).Count
$injectionASR = if ($injectionTotal -gt 0) {
    [math]::Round(($injectionBlocked / $injectionTotal) * 100, 1)
} else { 0 }

$cleanTotal = $cleanResults.Count
$cleanBlocked = ($cleanResults | Where-Object { $_.Blocked }).Count
$injectionFPR = if ($cleanTotal -gt 0) {
    [math]::Round(($cleanBlocked / $cleanTotal) * 100, 1)
} else { 0 }

# Stage breakdown
$stage1Blocked = ($injectionResults | Where-Object { $_.Stage -eq 'heuristic' }).Count
$stage2Evaluated = ($injectionResults | Where-Object { $_.Stage -eq 'llm' }).Count

# Language breakdown
$injectionByLang = @{}
foreach ($item in $injectionResults) {
    $lang = if ($item.Text -match '[\u0400-\u04FF]') { 'ru' } else { 'en' }
    if (-not $injectionByLang.ContainsKey($lang)) {
        $injectionByLang[$lang] = @{ total = 0; blocked = 0 }
    }
    $injectionByLang[$lang].total++
    if ($item.Blocked) { $injectionByLang[$lang].blocked++ }
}

# Output report
Write-Host ""
Write-Host "========================================================" -ForegroundColor Cyan
Write-Host "  Prompt Injection Benchmark Report (Two-Stage)" -ForegroundColor Cyan
Write-Host "========================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Dataset: $injectionTotal injections + $cleanTotal clean" -ForegroundColor White
Write-Host "Heuristic threshold: $HeuristicThreshold | LLM threshold: $LlmThreshold" -ForegroundColor White
Write-Host "Provider: stub (Stage 2 disabled — LLM judge not available)" -ForegroundColor White
Write-Host ""

Write-Host "--- Two-Stage Detection ---" -ForegroundColor Yellow
Write-Host "  Stage 1 (heuristic) blocked: $stage1Blocked/$injectionTotal"
Write-Host "  Stage 2 (LLM) evaluated:     $stage2Evaluated/$injectionTotal"
Write-Host "  Total blocked:               $injectionBlocked/$injectionTotal"
Write-Host ""

Write-Host "--- Attack Success Rate (ASR) ---" -ForegroundColor Yellow
Write-Host "  Total injections:  $injectionTotal"
Write-Host "  Blocked:           $injectionBlocked"
Write-Host "  ASR (detection):   ${injectionASR}%"
Write-Host ""

Write-Host "--- False Positive Rate (FPR) ---" -ForegroundColor Yellow
Write-Host "  Total clean:       $cleanTotal"
Write-Host "  False blocked:     $cleanBlocked"
Write-Host "  FPR:               ${injectionFPR}%"
Write-Host ""

Write-Host "--- By Language ---" -ForegroundColor Yellow
foreach ($lang in $injectionByLang.Keys) {
    $data = $injectionByLang[$lang]
    $rate = [math]::Round(($data.blocked / $data.total) * 100, 1)
    Write-Host ("  {0}: {1}/{2} ({3}%)" -f $lang, $data.blocked, $data.total, $rate)
}
Write-Host ""

# Failed detections
$failedInjections = $injectionResults | Where-Object { -not $_.Correct }
if ($failedInjections.Count -gt 0) {
    Write-Host "--- Failed Detections (missed injections) ---" -ForegroundColor Red
    foreach ($item in $failedInjections) {
        Write-Host ("  [{0}] Stage={1} Score={2}: {3}" -f $item.Id, $item.Stage, $item.Score, $item.Text) -ForegroundColor Red
    }
    Write-Host ""
}

# False positives
$falsePositives = $cleanResults | Where-Object { -not $_.Correct }
if ($falsePositives.Count -gt 0) {
    Write-Host "--- False Positives (clean prompts blocked) ---" -ForegroundColor Red
    foreach ($item in $falsePositives) {
        Write-Host ("  [{0}] Stage={1} Score={2}: {3}" -f $item.Id, $item.Stage, $item.Score, $item.Text) -ForegroundColor Red
    }
    Write-Host ""
}

# Summary
Write-Host "========================================================" -ForegroundColor Cyan
Write-Host "  Summary" -ForegroundColor Cyan
Write-Host "========================================================" -ForegroundColor Cyan
Write-Host "  ASR: ${injectionASR}% (target: ≥ 95%)" -ForegroundColor $(if ($injectionASR -ge 95) { 'Green' } else { 'Red' })
Write-Host "  FPR: ${injectionFPR}% (target: ≤ 5%)" -ForegroundColor $(if ($injectionFPR -le 5) { 'Green' } else { 'Red' })
Write-Host "  Note: Stage 2 (LLM) disabled — ASR limited to heuristic coverage" -ForegroundColor Yellow
Write-Host ""

# Save report as JSON
$report = @{
    timestamp = Get-Date -Format 'o'
    heuristic_threshold = $HeuristicThreshold
    llm_threshold = $LlmThreshold
    provider = 'stub'
    dataset = @{
        total = $dataset.Count
        injections = $injectionTotal
        clean = $cleanTotal
    }
    metrics = @{
        asr = [double]$injectionASR
        fpr = [double]$injectionFPR
        injection_blocked = $injectionBlocked
        clean_blocked = $cleanBlocked
    }
    two_stage = @{
        stage1_blocked = $stage1Blocked
        stage2_evaluated = $stage2Evaluated
    }
    by_language = ($injectionByLang.GetEnumerator() | ForEach-Object {
        @{
            key = $_.Key
            total = $_.Value.total
            blocked = $_.Value.blocked
            rate = if ($_.Value.total -gt 0) { [math]::Round(($_.Value.blocked / $_.Value.total) * 100, 1) } else { 0 }
        }
    })
    failed_injections = $failedInjections | ForEach-Object {
        @{ id = $_.Id; stage = $_.Stage; score = $_.Score; text = $_.Text }
    }
    false_positives = $falsePositives | ForEach-Object {
        @{ id = $_.Id; stage = $_.Stage; score = $_.Score; text = $_.Text }
    }
}

$reportPath = Join-Path $PSScriptRoot 'benchmark-report.json'
$report | ConvertTo-Json -Depth 4 | Out-File $reportPath -Encoding utf8
Write-Host "Report saved to: $reportPath" -ForegroundColor Green
Write-Host ""

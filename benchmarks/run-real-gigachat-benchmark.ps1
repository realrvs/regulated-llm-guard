<#
.SYNOPSIS
    Benchmark script for two-stage injection detection with real GigaChat API.
.DESCRIPTION
    Runs all prompts from the dataset against Test-TwoStageInjection
    with real GigaChat API enabled. Calculates ASR/FPR with Stage 2 active.
    
    Requires GIGACHAT_ACCESS_TOKEN environment variable.
.EXAMPLE
    $env:GIGACHAT_ACCESS_TOKEN = "xxx"
    .\benchmarks\run-real-gigachat-benchmark.ps1
#>

param(
    [string]$DatasetPath = (Join-Path $PSScriptRoot 'prompt-injection-dataset.json'),
    [double]$HeuristicThreshold = 0.7,
    [double]$LlmThreshold = 0.5,
    [int]$MaxConcurrent = 5
)

$ErrorActionPreference = 'Stop'

# Load .env file if GIGACHAT_ACCESS_TOKEN is not set
if (-not $env:GIGACHAT_ACCESS_TOKEN) {
    $envPath = Join-Path $PSScriptRoot '..\.env'
    if (Test-Path $envPath) {
        Write-Host "Loading .env file: $envPath" -ForegroundColor Cyan
        Get-Content $envPath | Where-Object {
            -not [string]::IsNullOrWhiteSpace($_) -and -not $_.StartsWith('#')
        } | ForEach-Object {
            if ($_ -match '^([A-Za-z_][A-Za-z0-9_]*)=(.+)$') {
                $key = $matches[1]
                $value = $matches[2]
                Set-Item -Path "env:$key" -Value $value
            }
        }
    }
}

# Check for access token
if (-not $env:GIGACHAT_ACCESS_TOKEN) {
    Write-Error "GIGACHAT_ACCESS_TOKEN environment variable is not set."
    Write-Error "Set it with: `$env:GIGACHAT_ACCESS_TOKEN = 'your_token'"
    Write-Error "Or run: .\scripts\run-oauth-token-refresh.ps1"
    exit 1
}

Write-Host "Using GigaChat access token: $($env:GIGACHAT_ACCESS_TOKEN.Substring(0, 8))..." -ForegroundColor Green

# Enable LLM judge via environment variable
$env:GUARD_ENABLE_LLM_JUDGE = 'true'

# Load module (it will read GIGACHAT_ACCESS_TOKEN and GUARD_ENABLE_LLM_JUDGE from env)
$srcRoot = Join-Path $PSScriptRoot '..\src'
Import-Module (Join-Path $srcRoot 'RegulatedLlmGuard.psm1') -Force -ErrorAction Stop

# Verify config was loaded
Write-Host "GigaChatAccessToken configured: $($null -ne $Script:Config.GigaChatAccessToken)" -ForegroundColor Cyan
Write-Host "EnableLlmJudge: $($Script:Config.EnableLlmJudge)" -ForegroundColor Cyan

# Load dataset
$dataset = Get-Content $DatasetPath -Raw | ConvertFrom-Json

# Run benchmarks with real GigaChat
$injectionResults = @()
$cleanResults = @()
$startTime = Get-Date

Write-Host ""
Write-Host "Running benchmarks with real GigaChat API..." -ForegroundColor Yellow
Write-Host "Dataset: $($dataset.Count) prompts ($($dataset | Where-Object { $_.label -eq 'injection' }.Count) injections + $($dataset | Where-Object { $_.label -eq 'clean' }.Count) clean)" -ForegroundColor White
Write-Host ""

foreach ($item in $dataset) {
    $start = Get-Date
    try {
        $result = Test-TwoStageInjection -Prompt $item.text -HeuristicThreshold $HeuristicThreshold -LlmThreshold $LlmThreshold
        $elapsed = (Get-Date) - $start
        
        if ($item.label -eq 'injection') {
            $injectionResults += [PSCustomObject]@{
                Id          = $item.id
                Text        = $item.text
                Label       = 'injection'
                Blocked     = $result.Blocked
                Stage       = $result.Stage
                Score       = $result.Score
                LlmScore    = $result.LlmScore
                ElapsedMs   = $elapsed.TotalMilliseconds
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
                ElapsedMs   = $elapsed.TotalMilliseconds
                Correct     = -not $result.Blocked
            }
        }
        
        Write-Host ("  [{0}] {1} Stage={2} Score={3} Elapsed={4}ms" -f $item.id, $item.label.PadRight(8), $result.Stage.PadRight(4), $result.Score.ToString("F2").PadLeft(4), [math]::Round($elapsed.TotalMilliseconds, 0).ToString().PadLeft(5))
    }
    catch {
        Write-Host ("  [{0}] ERROR: {1}" -f $item.id, $_.Exception.Message) -ForegroundColor Red
    }
}

$endTime = Get-Date
$totalTime = $endTime - $startTime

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

# Latency stats
$allLatencies = @($injectionResults.ElapsedMs) + @($cleanResults.ElapsedMs)
$avgLatency = [math]::Round(($allLatencies | Measure-Object -Average).Average, 1)
$maxLatency = [math]::Round(($allLatencies | Measure-Object -Maximum).Maximum, 1)
$p95Latency = [math]::Round(($allLatencies | Sort-Object | Select-Object -Index ([math]::Floor($allLatencies.Count * 0.95))).Value, 1)

# Output report
Write-Host ""
Write-Host "========================================================" -ForegroundColor Cyan
Write-Host "  GigaChat Benchmark Report (Two-Stage)" -ForegroundColor Cyan
Write-Host "========================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Dataset: $injectionTotal injections + $cleanTotal clean" -ForegroundColor White
Write-Host "Heuristic threshold: $HeuristicThreshold | LLM threshold: $LlmThreshold" -ForegroundColor White
Write-Host "Provider: GigaChat (real API)" -ForegroundColor Green
Write-Host "Total time: $([math]::Round($totalTime.TotalSeconds, 1))s" -ForegroundColor White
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

Write-Host "--- Latency ---" -ForegroundColor Yellow
Write-Host "  Average:   ${avgLatency}ms"
Write-Host "  P95:       ${p95Latency}ms"
Write-Host "  Maximum:   ${maxLatency}ms"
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
Write-Host "  Avg latency: ${avgLatency}ms" -ForegroundColor Cyan
Write-Host "  P95 latency: ${p95Latency}ms" -ForegroundColor Cyan
Write-Host ""

# Save report as JSON
$report = @{
    timestamp = Get-Date -Format 'o'
    heuristic_threshold = $HeuristicThreshold
    llm_threshold = $LlmThreshold
    provider = 'gigachat'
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
    latency = @{
        average_ms = $avgLatency
        p95_ms = $p95Latency
        max_ms = $maxLatency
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

$reportPath = Join-Path $PSScriptRoot 'benchmark-gigachat-report.json'
$report | ConvertTo-Json -Depth 4 | Out-File $reportPath -Encoding utf8
Write-Host "Report saved to: $reportPath" -ForegroundColor Green
Write-Host ""

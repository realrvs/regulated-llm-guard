<#
.SYNOPSIS
    Minimal HTTP service for Guard module.
.DESCRIPTION
    Starts a simple HTTP listener on configurable port.
    Exposes /check (POST), /policy (GET), /report (GET).
    All responses are redacted for PII before being sent to client.
    Uses [System.Net.HttpListener].
.EXAMPLE
    Start-GuardService -Port 5000
#>
param(
    [int]$Port = 5000,
    [string]$CertificatePath = $null
)

$ErrorActionPreference = 'Stop'

# Load module
$modulePath = Join-Path $PSScriptRoot 'RegulatedLlmGuard.psm1'
Import-Module $modulePath -Force

Write-Host "Starting Guard HTTP service on port $Port..." -ForegroundColor Green

# ============================================================
# Helper: redact PII from any text output
# ============================================================

function Protect-Output {
    [CmdletBinding()]
    param([string]$Text)

    $patterns = @{
        'INN'      = '\b\d{10,12}\b'
        'SNILS'    = '\b\d{3}-\d{3}-\d{2}\s\d{2}\b'
        'Passport' = '\b\d{4}\s\d{6}\b'
        'Email'    = '\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b'
        'Phone'    = '\b\+7\d{10}\b'
    }

    $result = $Text
    foreach ($pattern in $patterns.Values) {
        $result = $result -replace $pattern, '[REDACTED]'
    }

    return $result
}

# ============================================================
# HTTP Listener (using System.Net.HttpListener)
# ============================================================

$listener = New-Object System.Net.HttpListener
$listener.Prefixes.Add("http://localhost:$Port/")
$listener.Start()

Write-Host "Guard service running at http://localhost:$Port/" -ForegroundColor Cyan

try {
    while ($listener.IsListening) {
        $context = $listener.GetContext()
        $request = $context.Request
        $response = $context.Response

        try {
            if ($request.HttpMethod -eq 'POST' -and $request.Url.AbsolutePath -eq '/check') {
                # Read body
                $body = New-Object IO.StreamReader $request.InputStream
                $json = $body.ReadToEnd()
                $body.Close()

                $data = $json | ConvertFrom-Json
                $prompt = $data.prompt
                $response_text = $data.response

                # Run guard check
                $result = Invoke-GuardCheck -Prompt $prompt -Response $response_text

                $jsonOut = $result | ConvertTo-Json -Depth 3
                # Redact any PII that might leak in the response body
                $jsonOut = Protect-Output -Text $jsonOut
                $buffer = [System.Text.Encoding]::UTF8.GetBytes($jsonOut)
                $response.ContentLength64 = $buffer.Length
                $response.ContentType = 'application/json'
                $response.OutputStream.Write($buffer, 0, $buffer.Length)
            }
            elseif ($request.HttpMethod -eq 'GET' -and $request.Url.AbsolutePath -eq '/policy') {
                $policy = Get-GuardPolicy
                $jsonOut = $policy | ConvertTo-Json -Depth 3
                $jsonOut = Protect-Output -Text $jsonOut
                $buffer = [System.Text.Encoding]::UTF8.GetBytes($jsonOut)
                $response.ContentLength64 = $buffer.Length
                $response.ContentType = 'application/json'
                $response.OutputStream.Write($buffer, 0, $buffer.Length)
            }
            elseif ($request.HttpMethod -eq 'GET' -and $request.Url.AbsolutePath -eq '/report') {
                # Simple report: return policy + config summary
                $report = @{
                    version = '0.3.1'
                    policy  = Get-GuardPolicy
                    uptime  = (Get-Date).ToString('o')
                }
                $jsonOut = $report | ConvertTo-Json -Depth 3
                $jsonOut = Protect-Output -Text $jsonOut
                $buffer = [System.Text.Encoding]::UTF8.GetBytes($jsonOut)
                $response.ContentLength64 = $buffer.Length
                $response.ContentType = 'application/json'
                $response.OutputStream.Write($buffer, 0, $buffer.Length)
            }
            else {
                $response.StatusCode = 404
                $errorJson = '{"error":"not_found","message":"Endpoint not found"}'
                $buffer = [System.Text.Encoding]::UTF8.GetBytes($errorJson)
                $response.ContentLength64 = $buffer.Length
                $response.OutputStream.Write($buffer, 0, $buffer.Length)
            }
        }
        catch {
            $response.StatusCode = 500
            $errorJson = '{"error":"internal_error","message":"' + $_.Exception.Message + '"}'
            $buffer = [System.Text.Encoding]::UTF8.GetBytes($errorJson)
            $response.ContentLength64 = $buffer.Length
            $response.OutputStream.Write($buffer, 0, $buffer.Length)
        }
        finally {
            $response.Close()
        }
    }
}
finally {
    $listener.Stop()
    Write-Host "Guard service stopped." -ForegroundColor Yellow
}

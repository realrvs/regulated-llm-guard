<#
.SYNOPSIS
    Refresh GigaChat access token via OAuth flow.
.DESCRIPTION
    Reads GIGACHAT_Authorization_key from .env, obtains new access token,
    and updates .env file with the new token.
.EXAMPLE
    .\scripts\run-oauth-token-refresh.ps1
#>

param(
    [string]$EnvPath = (Join-Path $PSScriptRoot '..\.env')
)

$ErrorActionPreference = 'Stop'

# Read .env
$envContent = Get-Content $EnvPath -Raw
$authKey = ($envContent | Select-String "^GIGACHAT_Authorization_key=(.+)$").Matches[0].Groups[1].Value

if (-not $authKey) {
    Write-Error "GIGACHAT_Authorization_key not found in .env"
    exit 1
}

Write-Host "Refreshing GigaChat access token..." -ForegroundColor Green
$uid = [guid]::NewGuid().ToString()

try {
    $response = Invoke-RestMethod -Uri "https://ngw.devices.sberbank.ru:9443/api/v2/oauth" -Method Post -Headers @{
        "Authorization" = "Basic $authKey"
        "Content-Type" = "application/x-www-form-urlencoded"
        "Accept" = "application/json"
        "RqUID" = $uid
    } -Body "scope=GIGACHAT_API_PERS"
    
    $accessToken = $response.access_token
    $expiresAt = $response.expires_at
    $expiresDate = [datetime]::FromFileTimeUtc($expiresAt)
    
    Write-Host "Token refreshed successfully!" -ForegroundColor Green
    Write-Host "Expires at: $expiresDate" -ForegroundColor Cyan
    
    # Update .env file
    $newContent = $envContent -replace "^GIGACHAT_ACCESS_TOKEN=.*", "GIGACHAT_ACCESS_TOKEN=$accessToken"
    Set-Content $EnvPath -Value $newContent -Encoding utf8
    
    Write-Host "Updated .env with new access token" -ForegroundColor Green
}
catch {
    Write-Error "Failed to refresh token: $_"
    exit 1
}

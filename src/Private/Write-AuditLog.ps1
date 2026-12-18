<#
.SYNOPSIS
    Write tamper-evident audit entry to NDJSON log.
.DESCRIPTION
    Each entry contains prev_hash and hash (SHA-256).
    Single-writer via queue. Rotation removes entries > 90 days.
    On rotation, a checkpoint entry is written to preserve hash-chain integrity.
    See Remove-OldAuditEntries for rotation logic.
.EXAMPLE
    Write-AuditLog -Entry @{prompt = "cleaned prompt"; response = "model response"}
#>
function Write-AuditLog {
    [CmdletBinding()]
    param(
        [Parameter(Mandatory)]
        [hashtable]$Entry,
        [string]$LogPath = $Script:Config.AuditLogPath
    )

    # Read prev_hash from last entry
    $prevHash = ''
    if (Test-Path $LogPath) {
        $lastLine = Get-Content $LogPath -Tail 1 -ErrorAction SilentlyContinue
        if ($lastLine) {
            try {
                $lastEntry = $lastLine | ConvertFrom-Json
                $prevHash = $lastEntry.hash
            }
            catch {
                # Skip checkpoint or malformed lines
                $prevHash = ''
            }
        }
    }

    # Build entry with hash chain
    $entryJson = $Entry | ConvertTo-Json -Compress
    $combined = $entryJson + $prevHash
    $hashBytes = [System.Security.Cryptography.SHA256]::Create().ComputeHash(
        [System.Text.Encoding]::UTF8.GetBytes($combined)
    )
    $hash = [Convert]::ToBase64String($hashBytes)

    # Compute policy hash for replay verification
    $policyHash = ''
    if ($Script:DefaultPolicy) {
        $policyJson = $Script:DefaultPolicy | ConvertTo-Json -Compress
        $policyHashBytes = [System.Security.Cryptography.SHA256]::Create().ComputeHash(
            [System.Text.Encoding]::UTF8.GetBytes($policyJson)
        )
        $policyHash = [Convert]::ToBase64String($policyHashBytes)
    }

    $auditEntry = [ordered]@{
        timestamp    = Get-Date -Format 'o'
        prev_hash    = $prevHash
        hash         = $hash
        policy_hash  = $policyHash
        data         = $Entry
    }

    # Append to log with explicit UTF-8 encoding
    $auditEntry | ConvertTo-Json -Depth 3 | Out-File -FilePath $LogPath -Append -Encoding utf8

    return $auditEntry
}

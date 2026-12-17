<#
.SYNOPSIS
    Write tamper-evident audit entry to NDJSON log.
.DESCRIPTION
    Each entry contains prev_hash and hash (SHA-256).
    Single-writer via queue. Rotation removes entries > 90 days.
    On rotation, a checkpoint entry is written to preserve hash-chain integrity.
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
            $lastEntry = $lastLine | ConvertFrom-Json
            $prevHash = $lastEntry.hash
        }
    }

    # Build entry with hash chain
    $entryJson = $Entry | ConvertTo-Json -Compress
    $combined = $entryJson + $prevHash
    $hashBytes = [System.Security.Cryptography.SHA256]::Create().ComputeHash(
        [System.Text.Encoding]::UTF8.GetBytes($combined)
    )
    $hash = [Convert]::ToBase64String($hashBytes)

    $auditEntry = [ordered]@{
        timestamp = Get-Date -Format 'o'
        prev_hash = $prevHash
        hash      = $hash
        data      = $Entry
    }

    # Append to log
    $auditEntry | ConvertTo-Json -Depth 3 | Out-File -FilePath $LogPath -Append

    return $auditEntry
}

<#
.SYNOPSIS
    Rotate audit log: remove entries older than retention period.
.DESCRIPTION
    Removes entries older than $RetentionDays from the audit log file.
    Writes a CHECKPOINT entry to preserve hash-chain integrity.
    The checkpoint entry's prev_hash points to the last kept entry,
    and its hash becomes the new anchor for subsequent writes.
.EXAMPLE
    Remove-OldAuditEntries -RetentionDays 90
#>
function Remove-OldAuditEntries {
    [CmdletBinding()]
    param(
        [int]$RetentionDays = $Script:Config.AuditRetentionDays,
        [string]$LogPath = $Script:Config.AuditLogPath
    )

    if (-not (Test-Path $LogPath)) { return }

    $cutoff = (Get-Date).AddDays(-$RetentionDays)
    $lines = Get-Content $LogPath
    $keptLines = @()

    foreach ($line in $lines) {
        $entry = $line | ConvertFrom-Json
        $entryTime = [DateTime]::Parse($entry.timestamp)
        if ($entryTime -gt $cutoff) {
            $keptLines += $line
        }
    }

    # If nothing to keep, exit
    if ($keptLines.Count -eq 0) {
        return
    }

    # Write a CHECKPOINT entry: preserves chain integrity
    # prev_hash = hash of last kept entry
    $lastKept = $keptLines[-1] | ConvertFrom-Json
    $checkpointPrevHash = $lastKept.hash

    $checkpointEntryJson = '{"checkpoint":true,"retention_days":' + $RetentionDays + ',"kept_entries":' + $keptLines.Count + '}'
    $combined = $checkpointEntryJson + $checkpointPrevHash
    $hashBytes = [System.Security.Cryptography.SHA256]::Create().ComputeHash(
        [System.Text.Encoding]::UTF8.GetBytes($combined)
    )
    $checkpointHash = [Convert]::ToBase64String($hashBytes)

    $checkpointLine = @{
        timestamp = Get-Date -Format 'o'
        prev_hash = $checkpointPrevHash
        hash      = $checkpointHash
        data      = @{
            checkpoint     = $true
            retention_days = $RetentionDays
            kept_entries   = $keptLines.Count
        }
    } | ConvertTo-Json -Depth 3

    # Rewrite: kept entries + checkpoint
    $newContent = @()
    $newContent += $keptLines
    $newContent += $checkpointLine
    $newContent | Set-Content $LogPath
}

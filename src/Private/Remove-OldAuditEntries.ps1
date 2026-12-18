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
        try {
            $entry = $line | ConvertFrom-Json
            # Skip checkpoint entries (they have no timestamp in data)
            if ($entry.data.checkpoint) { continue }

            $entryTime = [DateTime]::Parse($entry.timestamp)
            if ($entryTime -gt $cutoff) {
                $keptLines += $line
            }
        }
        catch {
            # Skip malformed lines
            continue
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
    $newContent | Set-Content $LogPath -Encoding utf8
}

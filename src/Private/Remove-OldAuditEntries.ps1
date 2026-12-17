<#
.SYNOPSIS
    Rotate audit log: remove entries older than retention period.
.DESCRIPTION
    Removes entries older than $RetentionDays from the audit log file.
    Preserves hash chain for remaining entries.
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

    # Rewrite log (preserves hash chain for remaining entries)
    $keptLines | Set-Content $LogPath
}

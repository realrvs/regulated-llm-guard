<#
.SYNOPSIS
    Get current guard policy configuration.
.DESCRIPTION
    Returns the current policy including thresholds, features, and mode.
.EXAMPLE
    Get-GuardPolicy
#>
function Get-GuardPolicy {
    [CmdletBinding()]
    param()

    return @{
        Version   = '0.2.0'
        Thresholds = @{
            Injection        = $Script:Config.InjectionThreshold
            HallucinationRate = 0.1
            CitationAccuracy = 0.8
            RefusalCorrectness = 0.7
        }
        Features  = @{
            PiiRedaction    = $true
            InjectionFilter = $true
            JudgePanel      = ($Script:Config.JudgeProvider -ne 'disabled')
            Audit           = $true
        }
        Mode      = $Script:Config.Mode
    }
}

# Retired by Core #260: unrestricted source viewer probe
# Historical implementation remains in the pre-#260 Git revision.
# Do not inspect or hash a caller-supplied path before a reviewed Lab guard.
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string] $TargetPath,
    [string] $PythonExe = 'python'
)

$ErrorActionPreference = 'Stop'
throw 'Retired: arbitrary-path viewer qualification is prohibited. Use a reviewed synthetic-only Lab fixture and isolated profile; see docs/synthetic_lab_adoption.md.'

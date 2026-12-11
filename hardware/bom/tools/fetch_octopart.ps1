# Fetch Octopart search pages for a list of MPNs (raw HTML only; no parsing).
# Parsing and all computation run on builder.mi in Docker (octopart_parse.py).
# Octopart serves a captcha to builder.mi, so this plain GET runs wherever
# a browser-like client is accepted.
#   pwsh hardware/bom/tools/fetch_octopart.ps1 -MpnFile mpns.txt -OutDir <dir>
param(
    [Parameter(Mandatory)] [string] $MpnFile,
    [Parameter(Mandatory)] [string] $OutDir,
    # octopart (default) or findchips (fallback when Octopart rate-limits)
    [ValidateSet('octopart', 'findchips')] [string] $Source = 'octopart'
)
$ErrorActionPreference = 'Stop'
New-Item -ItemType Directory -Force $OutDir | Out-Null
$h = @{ 'User-Agent' = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36' }
foreach ($mpn in Get-Content $MpnFile | Where-Object { $_ -and -not $_.StartsWith('#') }) {
    $mpn = $mpn.Trim()
    $ext = if ($Source -eq 'findchips') { '.fc.html' } else { '.html' }
    $file = Join-Path $OutDir (($mpn -replace '/', '__') + $ext)
    if (Test-Path $file) { continue }
    $q = [uri]::EscapeDataString($mpn)
    $url = if ($Source -eq 'findchips') { "https://www.findchips.com/search/$q" } else { "https://octopart.com/search?q=$q" }
    try {
        Invoke-WebRequest -UseBasicParsing -Uri $url -Headers $h -OutFile $file -TimeoutSec 60
        Write-Output "$mpn ok"
    } catch {
        Write-Output "$mpn FAIL $($_.Exception.Message)"
    }
    Start-Sleep -Seconds 6
}

# run_dashboard.ps1 -- Streamlit dashboard launcher for intranet (LAN) access.
#
# Method 1: exposes the dashboard via runtime flags (--server.address=<LAN IP>).
# It does NOT create a .streamlit/config.toml. Run from anywhere; the script
# resolves the project root itself.
#
# Usage (from ownership_dashboard/ or anywhere):
#   powershell -File scripts/run_dashboard.ps1
#
# INV-006: stdout is ASCII only (no emoji).

$ErrorActionPreference = 'Stop'

# Resolve project root (parent of this scripts/ dir) so streamlit finds src/dashboard/app.py.
$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $ProjectRoot

$Port = 8501
$RuleName = 'Streamlit-8501'

# Bind ONLY to the intranet (LAN) interface -- not localhost, not all interfaces.
# Same-LAN colleagues can reach it; this PC's localhost is NOT served.
# DHCP may reassign this IP; if the server refuses to start, run 'ipconfig',
# find the current 192.168.x.x address, and update the value below.
$BindAddress = '192.168.199.121'

# --- Firewall check (advisory only; adding a rule needs admin, so we never auto-run it) ---
$rule = Get-NetFirewallRule -DisplayName $RuleName -ErrorAction SilentlyContinue
if (-not $rule) {
    Write-Host "[firewall] Inbound rule '$RuleName' not found." -ForegroundColor Yellow
    Write-Host "[firewall] If other PCs cannot connect, run this ONCE in an ADMIN PowerShell:" -ForegroundColor Yellow
    Write-Host "  New-NetFirewallRule -DisplayName `"$RuleName`" -Direction Inbound -LocalPort $Port -Protocol TCP -Action Allow"
}
else {
    Write-Host "[firewall] Inbound rule '$RuleName' present." -ForegroundColor Green
}

# --- Security notice (no auth on the dashboard) ---
Write-Host ""
Write-Host "[security] The dashboard has NO authentication. Anyone on the same LAN reaching $BindAddress can view it." -ForegroundColor Yellow
Write-Host "[security] localhost is NOT served; only same-LAN colleagues can connect. Stop the server with Ctrl+C." -ForegroundColor Yellow
Write-Host ""
Write-Host "[run] Starting Streamlit. Share a URL below with colleagues on the same LAN:"
Write-Host "        http://$($env:COMPUTERNAME):$Port   (by PC name -- survives IP changes; preferred)"
Write-Host "        http://${BindAddress}:$Port   (by IP -- fallback if the name does not resolve)"
Write-Host "[run] Port $Port in use? Re-run with a different --server.port value."
Write-Host ""

# Fail early with a clear message if streamlit is missing (deps not yet installed).
if (-not (Get-Command streamlit -ErrorAction SilentlyContinue)) {
    Write-Host "[error] streamlit is not on PATH. Install dependencies first:" -ForegroundColor Red
    Write-Host "  pip install -r requirements.txt"
    exit 1
}

# Verify the bind IP still exists on this PC (DHCP may have reassigned it);
# otherwise streamlit fails with a cryptic 'cannot assign requested address'.
if (-not (Get-NetIPAddress -IPAddress $BindAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue)) {
    Write-Host "[error] No interface on this PC has IP $BindAddress (DHCP may have changed it)." -ForegroundColor Red
    Write-Host "[error] Run 'ipconfig', find the current 192.168.x.x address, then update `$BindAddress at the top of this script."
    exit 1
}

streamlit run src/dashboard/app.py --server.address=$BindAddress --server.port=$Port --server.headless=true

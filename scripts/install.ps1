<# 
ai-cloudscraper-mcp one-line installer (run: irm https://raw.githubusercontent.com/ZICKOr/ai-cloudscraper-mcp/main/scripts/install.ps1 | iex)
Installs Python package and configures MCP servers for detected agents.
#>

$ErrorActionPreference = 'Stop'

function Run([string]$exe, [string[]]$cmdArgs, [string]$workdir, [switch]$Quiet) {
    $orig = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    Push-Location $workdir
    try {
        $out = & $exe @cmdArgs 2>&1 | Where-Object { $_ -isnot [System.Management.Automation.ErrorRecord] }
        $code = $LASTEXITCODE
    } finally { Pop-Location; $ErrorActionPreference = $orig }
    $script:LastNative = @($out)
    if (-not $Quiet) { $out | ForEach-Object { Write-Host ("  " + $_) } }
    $code
}

function Fail([string]$m) {
    if ($script:LastNative) {
        Write-Host "---- last native output ----" -ForegroundColor Yellow
        $script:LastNative | ForEach-Object { Write-Host ("  " + $_) }
        Write-Host "---------------------------" -ForegroundColor Yellow
    }
    throw "[ai-cloudscraper-mcp] $m"
}

# --- preflight ---------------------------------------------------------------
Write-Host "[ai-cloudscraper-mcp] Checking prerequisites..."

# Check Python
$python = Get-Command python -ErrorAction SilentlyContinue
if (-not $python) { $python = Get-Command python3 -ErrorAction SilentlyContinue }
if (-not $python) { Fail "Python not found. Install Python 3.10+ (https://python.org) and re-run." }

$pyVer = [version](( & $python.Source --version 2>&1 ) -replace '^Python\s+' -replace '[^0-9.]')
if ($pyVer -lt [version]'3.10.0') { Fail "Python $pyVer too old (need 3.10+)." }
Write-Host "[ai-cloudscraper-mcp] Python $pyVer found at $($python.Source)" -ForegroundColor Green

# Check pip
$pip = Get-Command pip -ErrorAction SilentlyContinue
if (-not $pip) { $pip = Get-Command pip3 -ErrorAction SilentlyContinue }
if (-not $pip) { Fail "pip not found. Ensure Python includes pip." }
Write-Host "[ai-cloudscraper-mcp] pip found" -ForegroundColor Green

# --- install package ---------------------------------------------------------
Write-Host "[ai-cloudscraper-mcp] Installing package via pip from GitHub..."
$installArgs = @('install', '--upgrade', 'git+https://github.com/ZICKOr/ai-cloudscraper-mcp.git')
if ((Run $pip.Source $installArgs (Get-Location) -Quiet) -ne 0) { Fail "pip install failed." }

# Verify installation
$verify = & $python.Source -c "import mcp_server; print('OK')" 2>&1
if ($LASTEXITCODE -ne 0) { Fail "Installation verification failed: $verify" }
Write-Host "[ai-cloudscraper-mcp] Package installed successfully" -ForegroundColor Green

# --- configure MCP for detected agents ---------------------------------------
Write-Host "[ai-cloudscraper-mcp] Detecting and configuring agents..."

$configured = @()

# OpenCode
$opencodeConfig = "$env:USERPROFILE\.config\opencode\opencode.json"
if (Test-Path $opencodeConfig) {
    Write-Host "[ai-cloudscraper-mcp] Found OpenCode config at $opencodeConfig"
    $json = Get-Content $opencodeConfig -Raw | ConvertFrom-Json
    if (-not $json.mcp) { $json.mcp = @{} }
    # OpenCode stores servers directly under mcp, not mcp.servers
    # Convert PSObject to hashtable
    $mcp = @{}
    if ($json.mcp -is [System.Collections.Hashtable]) {
        $mcp = $json.mcp
    } elseif ($json.mcp) {
        foreach ($prop in $json.mcp.PSObject.Properties) {
            $mcp[$prop.Name] = $prop.Value
        }
    }
    $mcp["ai-cloudscraper"] = @{
        type = "local"
        command = @("ai-cloudscraper-mcp")
        enabled = $true
    }
    $json.mcp = $mcp
    $json | ConvertTo-Json -Depth 10 | Set-Content $opencodeConfig
    $configured += "OpenCode"
    Write-Host "[ai-cloudscraper-mcp] Configured OpenCode" -ForegroundColor Green
}

# Claude Desktop
$claudeConfigWin = "$env:APPDATA\Claude\claude_desktop_config.json"
$claudeConfigMac = "$env:HOME/Library/Application Support/Claude/claude_desktop_config.json"
$claudeConfig = if (Test-Path $claudeConfigWin) { $claudeConfigWin } elseif (Test-Path $claudeConfigMac) { $claudeConfigMac } else { $null }
if ($claudeConfig) {
    Write-Host "[ai-cloudscraper-mcp] Found Claude Desktop config at $claudeConfig"
    $json = if (Test-Path $claudeConfig) { Get-Content $claudeConfig -Raw | ConvertFrom-Json } else { @{} }
    if (-not $json.mcpServers) { $json.mcpServers = @{} }
    $json.mcpServers["ai-cloudscraper"] = @{
        command = "ai-cloudscraper-mcp"
    }
    $json | ConvertTo-Json -Depth 10 | Set-Content $claudeConfig
    $configured += "Claude Desktop"
    Write-Host "[ai-cloudscraper-mcp] Configured Claude Desktop" -ForegroundColor Green
}

# Cursor
$cursorConfig = "$env:USERPROFILE\.cursor\mcp.json"
if (Test-Path $cursorConfig) {
    Write-Host "[ai-cloudscraper-mcp] Found Cursor config at $cursorConfig"
    $json = Get-Content $cursorConfig -Raw | ConvertFrom-Json
    if (-not $json.mcpServers) { $json.mcpServers = @{} }
    $json.mcpServers["ai-cloudscraper"] = @{
        command = "ai-cloudscraper-mcp"
    }
    $json | ConvertTo-Json -Depth 10 | Set-Content $cursorConfig
    $configured += "Cursor"
    Write-Host "[ai-cloudscraper-mcp] Configured Cursor" -ForegroundColor Green
}

# Continue.dev
$continueConfig = "$env:USERPROFILE\.continue\config.json"
if (Test-Path $continueConfig) {
    Write-Host "[ai-cloudscraper-mcp] Found Continue config at $continueConfig"
    $json = Get-Content $continueConfig -Raw | ConvertFrom-Json
    if (-not $json.mcpServers) { $json.mcpServers = @{} }
    $json.mcpServers["ai-cloudscraper"] = @{
        command = "ai-cloudscraper-mcp"
    }
    $json | ConvertTo-Json -Depth 10 | Set-Content $continueConfig
    $configured += "Continue.dev"
    Write-Host "[ai-cloudscraper-mcp] Configured Continue.dev" -ForegroundColor Green
}

# VS Code (if using MCP extension)
$vscodeConfig = "$env:USERPROFILE\.vscode\mcp.json"
if (Test-Path $vscodeConfig) {
    Write-Host "[ai-cloudscraper-mcp] Found VS Code config at $vscodeConfig"
    $json = Get-Content $vscodeConfig -Raw | ConvertFrom-Json
    if (-not $json.mcpServers) { $json.mcpServers = @{} }
    $json.mcpServers["ai-cloudscraper"] = @{
        command = "ai-cloudscraper-mcp"
    }
    $json | ConvertTo-Json -Depth 10 | Set-Content $vscodeConfig
    $configured += "VS Code"
    Write-Host "[ai-cloudscraper-mcp] Configured VS Code" -ForegroundColor Green
}

# --- summary -----------------------------------------------------------------
Write-Host ""
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "ai-cloudscraper-mcp installed successfully!" -ForegroundColor Green
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Package: ai-cloudscraper-mcp (12 MCP tools)"
Write-Host "Command: ai-cloudscraper-mcp"
Write-Host ""
if ($configured.Count -gt 0) {
    Write-Host "Auto-configured agents: $($configured -join ', ')" -ForegroundColor Green
    Write-Host "Restart your agents to activate the MCP server."
} else {
    Write-Host "No supported agents detected. Configure manually:" -ForegroundColor Yellow
    Write-Host "  OpenCode:     Add to ~/.config/opencode/opencode.json"
    Write-Host "  Claude:       Add to claude_desktop_config.json"
    Write-Host "  Cursor:       Add to ~/.cursor/mcp.json"
    Write-Host "  Continue:     Add to ~/.continue/config.json"
}
Write-Host ""
Write-Host "Test: ai-cloudscraper-mcp" -ForegroundColor Cyan
Write-Host "Docs: https://github.com/ZICKOr/ai-cloudscraper-mcp" -ForegroundColor Cyan
# Install forjia (the forjia toolkit) and link the skills into every detected AI agent.
#
#   From a checkout (works for private repositories):   .\install.ps1 -Local
#   From the repository URL (uses your git credentials): .\install.ps1
#   Another fork or branch:  $env:FORJIA_REPO = "https://github.com/you/forjia"
#
# Other arguments are passed to `forjia install`, e.g. --agents claude-code,codex --copy.
# Needs network access: it installs uv when missing, then forjia with `uv tool install`.
param(
    [switch]$Local,
    [Parameter(ValueFromRemainingArguments = $true)][string[]]$Rest = @()
)
$ErrorActionPreference = 'Stop'

$RepoUrl = if ($env:FORJIA_REPO) { $env:FORJIA_REPO } else { 'https://github.com/acpdk/forjia' }
$Extras = 'mcp,images,land'
$UvInstaller = 'https://astral.sh/uv/install.ps1'

function Say([string]$Message) { Write-Host "forjia-install: $Message" }

function Ensure-Uv {
    if (Get-Command uv -ErrorAction SilentlyContinue) { return }
    Say "uv not found; installing it from $UvInstaller"
    powershell -NoProfile -ExecutionPolicy ByPass -Command "irm $UvInstaller | iex"
    $env:Path = "$env:USERPROFILE\.local\bin;$env:Path"
}

function Install-Forjia {
    if ($Local) {
        $uri = ([System.Uri]$PSScriptRoot).AbsoluteUri
        Say "installing forjia from the checkout at $PSScriptRoot (editable)"
        uv tool install --force --editable "forjia[$Extras] @ $uri"
    } else {
        Say "installing forjia from $RepoUrl"
        uv tool install --force "forjia[$Extras] @ git+$RepoUrl"
    }
    if ($LASTEXITCODE -ne 0) { throw "uv tool install failed" }
    uv tool update-shell | Out-Null
}

Ensure-Uv
Install-Forjia
$ForjiaBin = Join-Path (uv tool dir --bin) 'forjia.exe'
$InstallArgs = @('install')
# Windows symlinks need Developer Mode or admin rights; forjia copies the folders when they fail.
if ($Local) { $InstallArgs += @('--source', $PSScriptRoot) }
& $ForjiaBin @($InstallArgs + $Rest)
if ($LASTEXITCODE -ne 0) { Say 'forjia install failed; see the JSON above'; exit $LASTEXITCODE }
& $ForjiaBin doctor
if ($LASTEXITCODE -ne 0) { Say 'doctor reported problems; see the JSON above' }
Say 'done. Restart your AI agent so it loads the skills and the forjia MCP server.'

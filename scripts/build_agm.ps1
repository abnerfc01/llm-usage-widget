<#
.SYNOPSIS
  Compila o shyim/agm (commit fixo auditado) com o nosso subcomando `json`.

.DESCRIPTION
  - Clona (ou reaproveita) https://github.com/shyim/agm em %LOCALAPPDATA%\LLMUsageWidget\agm\src
  - Faz checkout do commit fixo e ABORTA se HEAD for diferente
  - Copia tools\agm\json_cmd.go (nosso) para cmd\ do clone (nada do agm entra neste repositório)
  - Compila: go build -mod=readonly -trimpath -o %LOCALAPPDATA%\LLMUsageWidget\agm\bin\agm.exe
  - Imprime o SHA-256 do binário e o hash do commit
  Idempotente: pode ser executado várias vezes. Não executa o agm.
#>
[CmdletBinding()]
param(
    [string]$RepoUrl = 'https://github.com/shyim/agm',
    [string]$BaseDir = (Join-Path $env:LOCALAPPDATA 'LLMUsageWidget\agm')
)
$ErrorActionPreference = 'Stop'

$PinnedCommit = '064861a1e26088fe8ac914188fe883e0fc11b982'
$MinGo = [version]'1.22'
$SrcDir = Join-Path $BaseDir 'src'
$BinDir = Join-Path $BaseDir 'bin'
$Exe = Join-Path $BinDir 'agm.exe'
$OurFile = Join-Path (Split-Path $PSScriptRoot -Parent) 'tools\agm\json_cmd.go'

function Fail($m) { Write-Error $m; exit 1 }
function Run-Git { & git @args; if ($LASTEXITCODE -ne 0) { Fail "git $($args -join ' ') falhou" } }

if (-not (Test-Path $OurFile)) { Fail "Arquivo nao encontrado: $OurFile" }
foreach ($t in 'git', 'go') {
    if (-not (Get-Command $t -ErrorAction SilentlyContinue)) { Fail "'$t' nao encontrado no PATH." }
}

# --- Go >= 1.22 ---------------------------------------------------------
$goVer = (& go version) -join ' '
if ($goVer -notmatch 'go(\d+\.\d+)') { Fail "Nao consegui ler a versao do Go: $goVer" }
if ([version]$Matches[1] -lt $MinGo) { Fail "Go $($Matches[1]) < $MinGo. Instale um Go mais novo." }
Write-Host "Go local: $goVer"

# --- clone / checkout ---------------------------------------------------
New-Item -ItemType Directory -Force -Path $BaseDir, $BinDir | Out-Null
if (-not (Test-Path (Join-Path $SrcDir '.git'))) {
    Write-Host "Clonando $RepoUrl ..."
    Run-Git clone --quiet $RepoUrl $SrcDir
}
Push-Location $SrcDir
try {
    # Restaura o clone ao estado limpo do commit (remove nosso json_cmd.go antigo e qualquer alteracao).
    Run-Git reset --hard --quiet
    Run-Git clean -fdq
    & git cat-file -e "$PinnedCommit^{commit}" 2>$null
    if ($LASTEXITCODE -ne 0) { Run-Git fetch --quiet origin }
    Run-Git checkout --quiet $PinnedCommit
    $head = (& git rev-parse HEAD).Trim()
    if ($head -ne $PinnedCommit) { Fail "HEAD ($head) difere do commit fixo ($PinnedCommit). Abortando." }

    # --- nosso comando -------------------------------------------------
    Copy-Item -Force $OurFile (Join-Path $SrcDir 'cmd\json_cmd.go')

    # --- build reproduzivel -------------------------------------------
    # Se o go.mod exigir um Go mais novo que o local, o Go baixa o toolchain (GOTOOLCHAIN=auto).
    $env:GOFLAGS = '-mod=readonly'
    $env:CGO_ENABLED = '0'
    Write-Host "Verificando checksums (go mod verify) ..."
    & go mod verify
    if ($LASTEXITCODE -ne 0) { Fail "go mod verify falhou: divergencia de checksum. Abortando." }
    Write-Host "Compilando ..."
    & go build -mod=readonly -trimpath -o $Exe .
    if ($LASTEXITCODE -ne 0) { Fail "go build falhou." }
}
finally { Pop-Location }

$sha = (Get-FileHash -Algorithm SHA256 $Exe).Hash.ToLower()
Write-Host ""
Write-Host "agm.exe:  $Exe"
Write-Host "SHA-256:  $sha"
Write-Host "commit:   $PinnedCommit"
Write-Host "Pronto. Proximo passo: veja docs\agm-integracao.md (agm login para cada conta)."

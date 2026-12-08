#Requires -Version 5.1
<#
.SYNOPSIS
    Grava o firmware ideaspark-114-v11 (Muse Gadget SDK) na placa ESP32 1,14".

.DESCRIPTION
    Grava os 4 binarios da Release (tag v11) nos enderecos da tabela de
    particao de 4 MB, app unico, sem OTA:
        0x1000  bootloader.bin
        0x10000 partition-table.bin
        0x17000 phy_init_data.bin
        0x20000 muse-gadget.bin
    com --flash-size 4MB, --flash-mode dio, --flash-freq 80m.

    Os binarios NAO estao neste repositorio: baixe-os da Release do GitHub
    (steeweklein96/muse-gadget-sdk, tag v11, arquivo
    muse-gadget-ideaspark-114-v11.zip) e extraia os 4 .bin para uma pasta.

    ATENCAO: grave SOMENTE a variante v11 numa placa com chip rev v1.1.
    Nunca grave o build v3.0 (REV_MIN 3.0 + Secure Boot v2) numa placa
    v1.1. Cada regravacao apaga o pareamento e o Wi-Fi.

.PARAMETER Port
    Porta serial da placa (ponte CH340). Padrao: COM3.

.PARAMETER BinDir
    Pasta com os 4 binarios da Release. Padrao: a pasta deste script.

.EXAMPLE
    .\flash-ideaspark-114-v11.ps1
    .\flash-ideaspark-114-v11.ps1 -Port COM3 -BinDir C:\ideaspark-114-v11
#>
[CmdletBinding()]
param(
    [string]$Port = 'COM3',
    [string]$BinDir = $PSScriptRoot
)

$ErrorActionPreference = 'Stop'

$Files = @(
    @{ Name = 'bootloader.bin';      Address = '0x1000'  }
    @{ Name = 'partition-table.bin'; Address = '0x10000' }
    @{ Name = 'phy_init_data.bin';   Address = '0x17000' }
    @{ Name = 'muse-gadget.bin';     Address = '0x20000' }
)

$Missing = @()
foreach ($File in $Files) {
    $Path = Join-Path $BinDir $File.Name
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) {
        $Missing += $File.Name
    }
}
if ($Missing.Count -gt 0) {
    Write-Error ("Faltam binarios em '{0}': {1}. Baixe-os da Release do GitHub (tag v11) e extraia os 4 .bin para essa pasta." -f $BinDir, ($Missing -join ', '))
    exit 1
}

try {
    python -m esptool version | Out-Null
} catch {
    Write-Error 'esptool nao encontrado. Instale com: py -m pip install esptool'
    exit 1
}

$Args = @(
    '--chip', 'esp32',
    '--port', $Port,
    '-b', '460800',
    '--before', 'default-reset',
    '--after', 'hard-reset',
    'write-flash',
    '--flash-mode', 'dio',
    '--flash-size', '4MB',
    '--flash-freq', '80m'
)
foreach ($File in $Files) {
    $Args += $File.Address
    $Args += (Join-Path $BinDir $File.Name)
}

Write-Host "Gravando ideaspark-114-v11 em $Port (binarios de $BinDir)..."
python -m esptool @Args
if ($LASTEXITCODE -ne 0) {
    Write-Error "Falha na gravacao (esptool saiu com codigo $LASTEXITCODE)."
    exit $LASTEXITCODE
}
Write-Host 'Gravacao OK. Verifique o boot com: python -m serial.tools.miniterm COM3 115200'

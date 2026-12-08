#!/usr/bin/env bash
# Grava o firmware ideaspark-114-v11 (Muse Gadget SDK) na placa ESP32 1,14".
#
# Grava os 4 binarios da Release (tag v11) nos enderecos da tabela de
# particao de 4 MB, app unico, sem OTA:
#     0x1000  bootloader.bin
#     0x10000 partition-table.bin
#     0x17000 phy_init_data.bin
#     0x20000 muse-gadget.bin
# com --flash-size 4MB, --flash-mode dio, --flash-freq 80m.
#
# Os binarios NAO estao neste repositorio: baixe-os da Release do GitHub
# (steeweklein96/muse-gadget-sdk, tag v11, arquivo
# muse-gadget-ideaspark-114-v11.zip) e extraia os 4 .bin para uma pasta.
#
# ATENCAO: grave SOMENTE a variante v11 numa placa com chip rev v1.1.
# Nunca grave o build v3.0 (REV_MIN 3.0 + Secure Boot v2) numa placa
# v1.1. Cada regravacao apaga o pareamento e o Wi-Fi.
#
# Uso:
#     ./flash-ideaspark-114-v11.sh [/dev/ttyUSB0] [pasta-dos-binarios]
# Porta padrao: /dev/ttyUSB0. Pasta padrao: a pasta deste script.
# Requer: python3 -m esptool (vem com o ESP-IDF; fora dele:
# python3 -m pip install esptool).
set -euo pipefail

PORT="${1:-/dev/ttyUSB0}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BIN_DIR="${2:-$SCRIPT_DIR}"

FILES=(
    "bootloader.bin:0x1000"
    "partition-table.bin:0x10000"
    "phy_init_data.bin:0x17000"
    "muse-gadget.bin:0x20000"
)

missing=()
for entry in "${FILES[@]}"; do
    name="${entry%%:*}"
    if [ ! -f "$BIN_DIR/$name" ]; then
        missing+=("$name")
    fi
done
if [ "${#missing[@]}" -gt 0 ]; then
    echo "ERRO: faltam binarios em '$BIN_DIR': ${missing[*]}." >&2
    echo "Baixe-os da Release do GitHub (tag v11) e extraia os 4 .bin para essa pasta." >&2
    exit 1
fi

if ! python3 -m esptool version >/dev/null 2>&1; then
    echo "ERRO: esptool nao encontrado. Instale com: python3 -m pip install esptool" >&2
    echo "(ou carregue o ambiente do ESP-IDF: . ~/esp/esp-idf-v6.0.3/export.sh)" >&2
    exit 1
fi

flash_args=()
for entry in "${FILES[@]}"; do
    name="${entry%%:*}"
    addr="${entry##*:}"
    flash_args+=("$addr" "$BIN_DIR/$name")
done

echo "Gravando ideaspark-114-v11 em $PORT (binarios de $BIN_DIR)..."
python3 -m esptool --chip esp32 --port "$PORT" -b 460800 \
    --before default-reset --after hard-reset write-flash \
    --flash-mode dio --flash-size 4MB --flash-freq 80m \
    "${flash_args[@]}"
echo "Gravacao OK. Verifique o boot com: python3 -m serial.tools.miniterm $PORT 115200"

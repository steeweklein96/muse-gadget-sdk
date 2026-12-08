<!--
Copyright (c) Meta Platforms, Inc. and affiliates.

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.
-->

# Instalação — ideaspark ESP32 1,14" (variante v11)

> Todos os comandos abaixo vêm do build v11 verificado
> (`esp32/logs/build-ideaspark-114-v11.log` no zip da Release),
> de [REVISAO_V11.md](REVISAO_V11.md) e do `esp32/README.md` do SDK.
> **Use sempre a variante v11 nesta placa v1.1 — nunca o build v3.0**
> (ver o aviso em [README.md](README.md)).

Dois caminhos: **só gravar** (binários prontos da Release, sem compilar)
ou **compilar do código-fonte**. A gravação é a mesma nos dois.

Pré-requisitos comuns:

- Placa ideaspark ESP32 1,14" com chip **rev v1.1** e flash 4 MB,
  conectada por USB (ponte CH340 — no Windows ela aparece como `COM3`;
  no Linux, como `/dev/ttyUSB0`).
- Conta no Muse com Developer mode ligado
  (**Settings > Devices > Developer mode**) e um
  [SDK token](https://gadgets.muse.ai/settings/sdk-tokens) — sem ele o
  gadget para de parear. **Nunca cole o token no chat nem o commite.**
- Cabo USB de dados (não só de carga).

## A. Só gravar (sem compilar)

### A1. Windows (PowerShell)

```powershell
# 1. Python 3.12 + esptool 5.7.0 (o pyserial vem junto, é dependência do esptool)
py -m pip install esptool
py -m esptool version
```

Sinal de sucesso: `esptool.py v5.7.0` (ou mais recente).

```powershell
# 2. Baixe os 4 binários da Release (tag v11) para uma pasta, ex. C:\ideaspark-114-v11
#    bootloader.bin, partition-table.bin, phy_init_data.bin, muse-gadget.bin
#    Ou rode o script pronto (ele confere os arquivos e grava tudo):
.\scripts\flash-ideaspark-114-v11.ps1 -Port COM3 -BinDir C:\ideaspark-114-v11
```

Sem o script, o comando é (na pasta com os 4 binários):

```powershell
python -m esptool --chip esp32 --port COM3 -b 460800 --before default-reset --after hard-reset write-flash --flash-mode dio --flash-size 4MB --flash-freq 80m 0x1000 bootloader.bin 0x10000 partition-table.bin 0x17000 phy_init_data.bin 0x20000 muse-gadget.bin
```

Sinal de sucesso: `Hash of data verified.` para os 4 arquivos e
`Leaving... Hard resetting via RTS pin...`.

### A1. Linux (bash)

```bash
# 1. Python 3 + esptool (no ambiente do ESP-IDF o esptool já vem instalado;
#    fora dele: python3 -m pip install esptool)
python3 -m esptool version
```

```bash
# 2. Baixe os 4 binários da Release (tag v11) para uma pasta, ex. ~/ideaspark-114-v11
#    Ou rode o script pronto (ele confere os arquivos e grava tudo):
./scripts/flash-ideaspark-114-v11.sh /dev/ttyUSB0 ~/ideaspark-114-v11
```

Sem o script, o comando é (na pasta com os 4 binários):

```bash
python3 -m esptool --chip esp32 --port /dev/ttyUSB0 -b 460800 --before default-reset --after hard-reset write-flash --flash-mode dio --flash-size 4MB --flash-freq 80m 0x1000 bootloader.bin 0x10000 partition-table.bin 0x17000 phy_init_data.bin 0x20000 muse-gadget.bin
```

Sinal de sucesso: o mesmo do Windows. Se der `Permission denied` na
porta, seu usuário precisa estar no grupo `dialout`
(`sudo usermod -aG dialout $USER`, depois faça login novamente).

## B. Compilar do código-fonte

### B1. Pré-requisitos

- **ESP-IDF v6.0.3** — outras versões não são suportadas. O build v11
  foi feito com o ESP-IDF em `/home/hatch/esp/esp-idf-v6.0.3`
  (Python 3.12.3, `install.sh` com alvo `esp32`).
- `git`, `cmake`, `ninja`, Python 3.12.

No Linux:

```bash
git clone -b v6.0.3 --recursive https://github.com/espressif/esp-idf.git ~/esp/esp-idf-v6.0.3
~/esp/esp-idf-v6.0.3/install.sh esp32
. ~/esp/esp-idf-v6.0.3/export.sh
```

Rode a última linha (`. .../export.sh`) em cada terminal novo que for
compilar. Sinal de sucesso: `idf.py --version` mostra `ESP-IDF v6.0.3`.

No Windows, instale o ESP-IDF v6.0.3 pelo instalador oficial da
Espressif, ou use o WSL com os passos de Linux acima. O `board.sh` é um
script bash: no Windows, rode-o no **Git Bash** (vem com o Git para
Windows) com o ambiente do ESP-IDF carregado. **O build v11 foi
verificado em Linux; o build no Windows com os mesmos comandos ainda
não foi verificado.**

Clone o fork com o porte:

```bash
git clone https://github.com/steeweklein96/muse-gadget-sdk
cd muse-gadget-sdk/esp32
```

### B2. Build

```bash
./tools/board.sh ideaspark-114-v11 build
```

O comando usa `sdkconfig.defaults` + `devices/sdkconfig.ideaspark-114-v11`
e gera `build-ideaspark-114-v11/` (app `muse-gadget.bin`, bootloader,
tabela de partição e `phy_init_data.bin`).

Sinal de sucesso, no fim do log:

```
Project build complete. To flash, run:
  idf.py flash
```

E na linha de tamanho: `muse-gadget.bin binary size 0x190f00 bytes.
Smallest app partition is 0x3e0000 bytes. 0x24f100 bytes (60%) free.`
(app 1.642.240 bytes, 60% livre). Um aviso de **SDK token ausente** no
build é esperado — o token pode ir depois, pela serial (passo D).

Para embutir o token já no build:

```bash
idf.py menuconfig   # ESP32 Device SDK > Muse Gadgets SDK token
./tools/board.sh ideaspark-114-v11 build
```

### B3. Backup do flash original (antes da primeira gravação)

```powershell
# Windows (PowerShell), na pasta onde quer guardar o backup:
python -m esptool --chip esp32 --port COM3 -b 460800 read-flash 0x0 0x400000 ideaspark-114-antes.bin
```

```bash
# Linux (bash):
python3 -m esptool --chip esp32 --port /dev/ttyUSB0 -b 460800 read-flash 0x0 0x400000 ideaspark-114-antes.bin
```

Sinal de sucesso: o arquivo `ideaspark-114-antes.bin` com
**4.194.304 bytes** (0x400000 = flash inteira de 4 MB). Guarde esse
arquivo — ele é a volta do flash original. (O backup da placa validada
foi feito assim em 2026-12-07, em 103,2 s.)

### B4. Gravação do build próprio

Na pasta `esp32/build-ideaspark-114-v11/`:

```powershell
# Windows (PowerShell):
python -m esptool --chip esp32 --port COM3 -b 460800 --before default-reset --after hard-reset write-flash --flash-mode dio --flash-size 4MB --flash-freq 80m 0x1000 bootloader\bootloader.bin 0x10000 partition_table\partition-table.bin 0x17000 phy_init_data.bin 0x20000 muse-gadget.bin
```

```bash
# Linux (bash):
python3 -m esptool --chip esp32 --port /dev/ttyUSB0 -b 460800 --before default-reset --after hard-reset write-flash --flash-mode dio --flash-size 4MB --flash-freq 80m 0x1000 bootloader/bootloader.bin 0x10000 partition_table/partition-table.bin 0x17000 phy_init_data.bin 0x20000 muse-gadget.bin
```

Sinal de sucesso: `Hash of data verified.` nos 4 arquivos. Se a
gravação não conectar, segure **BOOT**, toque em **RESET**, solte
**BOOT** e tente de novo.

## C. Verificar o boot

```powershell
# Windows (PowerShell):
python -m serial.tools.miniterm COM3 115200
```

```bash
# Linux (bash):
python -m serial.tools.miniterm /dev/ttyUSB0 115200
```

Sinais de boot saudável:

- `Muse Gadget starting`, sem reboot em loop, e **sem** a mensagem
  `Image requires chip rev >= v3.0` (ela significa que você gravou o
  build v3.0 errado — regrave a v11).
- `LED status ready: ideaspark 1.14 ST7789 135x240 display (BL=32)`.
- A tela mostra o status em barrinhas; um scan BLE mostra
  `MuseGadget-Disp-XXXXXX`.

Saia do monitor com `Ctrl-]`.

## D. Token SDK (se o build foi feito sem ele)

Com o gadget ligado e o monitor serial aberto, envie a linha (o `>`
faz parte da linha):

```
>sdk_token=SEU_TOKEN
```

Resposta esperada: `@sdk_token ok`, e o gadget reinicia com o token.
O token vem de [gadgets.muse.ai](https://gadgets.muse.ai) (Account >
SDK tokens). Se trocar o token de um gadget já pareado, pareie de
novo: segure o botão por 5 segundos e pareie no app.

## E. Pareamento

1. No app do Muse, ligue **Settings > Devices > Developer mode**.
2. **Settings > Devices > Add Device** (o **+** no canto superior
   direito). O gadget aparece como `MuseGadget-Disp-XXXXXX`.
3. Quando o app pedir confirmação, aperte o **BOOT** rapidinho.

Sinal de sucesso: o app mostra o gadget conectado; na tela aparece o
nome do agente (ex. `Voxel`) com o ponto verde de conectado no canto
superior direito.

## Depois

- **Cada regravação apaga o pareamento e o Wi-Fi** (partição de app
  único, sem OTA). Depois de regravar, repita os passos D (se o token
  não estava no build) e E.
- Para voltar ao flash original, grave o backup com
  `esptool ... write-flash --flash-size 4MB 0x0 ideaspark-114-antes.bin`
  (mesmos `--chip`, `--port` e `-b 460800` dos passos acima).

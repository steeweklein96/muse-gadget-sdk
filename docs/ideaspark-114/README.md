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

# ideaspark ESP32 com display de 1,14" — porte do Muse Gadget SDK

> **English summary:** This is a community port of the Muse Gadget SDK to
> the ideaspark ESP32 board with a 1.14" 135×240 ST7789 display. It targets
> the classic ESP32 (no PSRAM, 4 MB flash) and the v11 variant is built for
> chip revision v1.1, unsigned (no Secure Boot v2 signing). Validated on
> real hardware: boots, shows status on screen, pairs over BLE and connects
> to the Muse app. No animated avatar, no "hey Muse"/Bluetooth audio, no
> home-network tunnel, no OTA. **Never flash the v3.0 build (REV_MIN 3.0 +
> Secure Boot v2) onto a v1.1 chip.** Binaries are not in this repo; get
> them from the GitHub Release (see [INSTALL.md](INSTALL.md)).

## O que é

Porte do firmware ESP32 do Muse Gadget SDK para a placa **ideaspark ESP32
com display IPS ST7789 de 1,14" (135×240)**. O gadget conecta o Muse ao
Wi-Fi da casa, mostra o status em barrinhas na tela e o nome do agente, e
recebe notas de voz pelo app (o texto aparece na tela).

São dois perfis de build (`esp32/tools/board.sh`):

| Perfil | Quando usar |
|---|---|
| `ideaspark-114` | Placa com chip ESP32 revisão **v3.0 ou mais recente**. Build assinado (RSA-3072, Secure Boot v2), como o perfil da 1,9". |
| `ideaspark-114-v11` | **Placa do usuário: chip ESP32-D0WD revisão v1.1.** Build **unsigned** (sem assinatura), o único que boota num chip v1.1. |

## Hardware

- Placa: ideaspark ESP32 com display ST7789 de 1,14", 135×240, SPI.
- Chip: ESP32-D0WD **rev v1.1** (a placa validada), flash **4 MB
  CONFIRMADO**, **sem PSRAM**, ponte USB-UART CH340.
- Display (SPI2, 40 MHz, sem MISO no display):

  | Sinal | GPIO |
  |---|---|
  | MOSI | 23 |
  | SCLK | 18 |
  | CS | 15 |
  | DC | 2 |
  | RST | 4 |
  | BL (backlight, ativo em nível alto) | 32 |

- Botão: **BOOT (GPIO0)**, ativo em nível baixo — confirma pareamento e
  fala (push-to-talk).
- Painel: gaps (X=52, Y=40) no `esp32/main/led_status.c`. Eram uma
  hipótese (padrão TFT_eSPI para ST7789 135×240); o vídeo do boot
  validado na placa mostrou a imagem inteira, sem corte nem
  deslocamento visível — medição exata em pixels não foi feita.
- Partição: tabela própria de 4 MB, app único (`factory` em 0x20000,
  0x3E0000), **sem OTA** (`esp32/partitions_ideaspark_114_4mb.csv`).

## O que funciona

- Boot do firmware v11 na placa v1.1, sem reboot em loop.
- Tela: status em barrinhas nas bordas, animação e nome do agente
  (`Voxel`, centralizado), ponto verde no canto superior direito quando
  conectado.
- BLE: anuncia como `MuseGadget-Disp-XXXXXX` (na placa validada,
  `MuseGadget-Disp-210274`).
- Pareamento com o app do Muse e Wi-Fi.
- Voz pelo app: nota de voz com o texto na tela; botão BOOT para falar.
- Botão BOOT para confirmar o pareamento.

## O que NÃO funciona / não tem

- Avatar animado (a tela é só status: barrinhas, texto e ícones).
- "Hey Muse" / áudio por Bluetooth.
- Túnel de rede doméstica (`CONFIG_HOMEHUB_TUNNEL=n`: sem PSRAM não cabe
  junto com a sessão de controle).
- OTA: cada atualização é uma regravação completa, que **apaga o
  pareamento e o Wi-Fi**.

## Estado: VALIDADO NA PLACA

Validado em 2026-12-07/08 na placa do usuário (COM3, MAC
fc:b4:67:21:02:74, flash 4 MB):

- Build v11: `Project build complete`, app 1.642.240 bytes, 60% livre na
  partição factory; `Minimal chip revision: v1.1` no app e no bootloader
  (`esptool image_info`).
- Gravação v11 OK (4 arquivos, hash verificado), boot sem erro de
  revisão, `Muse Gadget starting`, `LED status ready: ideaspark 1.14
  ST7789 135x240 display (BL=32)`, scan Wi-Fi com 14 APs / 12 SSIDs,
  heartbeat estável até 51 s sem reboot/panic.
- Tela validada em vídeo: backlight aceso, animação rodando no centro,
  sem corte, barrinhas laranja nas bordas (anunciando BLE, sem parear).
- **Pareado e conectado** em 2026-12-08: o app conectou por BLE,
  `pairing_confirmed` após aperto no BOOT; nome `Voxel` legível e
  centralizado na tela, ponto verde de conectado.
- Host tests do backend SPI/display: 4/4 OK
  (`esp32/tests/test_link_spi_display_backends.py`).

Detalhes com evidência em [REVISAO_V11.md](REVISAO_V11.md).

## ⚠️ AVISO: nunca grave o build v3.0 numa placa v1.1

O perfil `ideaspark-114` (v3.0) exige chip rev ≥ 3.0
(`CONFIG_ESP32_REV_MIN_3=y`) e assina o app com o esquema RSA do Secure
Boot v2, que o ESP32 só suporta a partir da revisão 3.0. Num chip v1.1 o
bootloader recusa a imagem (`Image requires chip rev >= v3.0, but chip
is v1.1`). A variante v11 (`CONFIG_ESP32_REV_MIN_1_1=y`, sem assinatura)
existe exatamente para isso — e é a única que boota na placa v1.1. Se a
sua placa tem chip v1.1 (leia a revisão no log do `esptool` ao conectar),
use **sempre** `ideaspark-114-v11`.

## Binários e instalação

**Os binários (.bin) e o zip NÃO estão neste repositório.** Eles vão numa
[Release do GitHub](https://github.com/steeweklein96/muse-gadget-sdk/releases):

- Tag sugerida: `v11`
- Título sugerido: `ideaspark-114-v11`
- Arquivos da Release: `muse-gadget-ideaspark-114-v11.zip` (com os 4
  binários) ou os 4 binários soltos: `bootloader.bin`,
  `partition-table.bin`, `phy_init_data.bin`, `muse-gadget.bin`.

Passo a passo para subir o zip pela interface web:

1. No repositório `steeweklein96/muse-gadget-sdk`, abra
   **Releases** (na barra lateral direita) → **Draft a new release**.
2. Em **Choose a tag**, digite `v11` e clique em **Create new tag**.
3. Em **Release title**, digite `ideaspark-114-v11`.
4. Em **Describe this release**, cole um resumo curto (o que é, placa
   v1.1, aviso de nunca gravar o v3.0, link para
   `docs/ideaspark-114/README.md`).
5. Arraste `muse-gadget-ideaspark-114-v11.zip` para a área de arquivos
   (ou clique para escolher o arquivo). Aguarde o upload terminar.
6. Clique em **Publish release**.
7. Para instalar, siga [INSTALL.md](INSTALL.md) — ele baixa os binários
   da Release e grava com o `esptool`.

Para compilar do código-fonte, veja também [INSTALL.md](INSTALL.md).

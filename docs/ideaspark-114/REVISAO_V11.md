# REVISÃO V11 — muse-gadget na IdeaSpark 1,14" para chip ESP32-D0WD rev v1.1

> Variante da adaptação 1,14" para a placa do usuário, cujo chip é
> **ESP32-D0WD revisão v1.1** (COM3, MAC fc:b4:67:21:02:74, flash 4 MB
> CONFIRMADO, backup do flash original feito pelo usuário em 2026-12-07:
> 4.194.304 bytes em 103,2 s).
>
> O build v3.0 original (`esp32/build-ideaspark-114/muse-gadget.bin`,
> 1.708.032 bytes) **NÃO pode ser gravado nessa placa**: ele exige chip
> rev ≥ 3.0 (`CONFIG_ESP32_REV_MIN_3=y`) e o bootloader do ESP-IDF
> reinicia quando a imagem exige uma revisão maior que a do chip
> (`Image requires chip rev >= v3.0, but chip is v1.1`). Esta variante
> v11 resolve isso. **Nada foi gravado na placa nesta tarefa.**

## 1. O que mudou vs. o build v3.0

### Arquivos novos/alterados

| Arquivo | Mudança |
|---|---|
| `esp32/devices/sdkconfig.ideaspark-114-v11` (NOVO) | Overlay da variante v1.1, cópia do `sdkconfig.ideaspark-114` com só as mudanças abaixo. O overlay original não foi tocado. |
| `esp32/tools/board.sh` | Novo case `ideaspark-114-v11` (TARGET=esp32, overlay v11, mesmos PORTS CH340) + 3 linhas no comentário de uso; range do `sed` em `usage()`: `16,64p` → `16,67p`. |
| `esp32/build-ideaspark-114-v11/` (NOVO) | Diretório de build próprio da variante; o `build-ideaspark-114/` original está intacto (md5 do app v3.0: `c4ff4c27f2f73e52f47780be3ada39b9`). |
| `esp32/logs/build-ideaspark-114-v11.log` (NOVO) | Log completo do build v11. |
| `REVISAO_V11.md` (este arquivo, NOVO) | Documentação da variante. |

### Mudanças no overlay v11 (só estas)

- `CONFIG_MUSE_DEVICE_MODEL_ID="muse-gadget-ideaspark-114-v11"` e
  `CONFIG_MUSE_DEVICE_MODEL_NAME="ideaspark ESP32 with 1.14-inch display (rev 1.1, unsigned)"`.
- `CONFIG_ESP32_REV_MIN_3=y` → **`CONFIG_ESP32_REV_MIN_1_1=y`**
  (choice em `components/esp_hw_support/port/esp32/Kconfig.hw_support` do
  ESP-IDF v6.0.3; `ESP32_REV_MIN_FULL=101`). É a revisão exata do chip do
  usuário.
- Assinatura desligada:
  `CONFIG_SECURE_SIGNED_APPS_NO_SECURE_BOOT=n`,
  `CONFIG_SECURE_SIGNED_ON_UPDATE_NO_SECURE_BOOT=n`,
  `CONFIG_SECURE_BOOT_BUILD_SIGNED_BINARIES=n`.
  Nenhuma linha `CONFIG_SECURE_SIGNED_APPS_RSA_SCHEME` (símbolo
  indisponível com REV_MIN 101).
- Cabeçalho: flash 4 MB agora **CONFIRMADO** (antes PENDENTE); anotado que
  a variante é unsigned, sem OTA assinada.
- **Todo o resto idêntico ao v3.0:** 135x240, gaps 52/40 (HIPÓTESE, não
  mudados), pinos MOSI 23 / SCLK 18 / CS 15 / DC 2 / RST 4 / BL 32,
  partição 4 MB single-app sem OTA, sem PSRAM, sem túnel, BLE
  `MuseGadget-Disp-XXXXXX`, botão BOOT GPIO0.

### Por que a assinatura RSA saiu

O `sdkconfig.defaults` do SDK assina o app com RSA-3072
(`CONFIG_SECURE_SIGNED_APPS_NO_SECURE_BOOT=y`,
`CONFIG_SECURE_SIGNED_APPS_RSA_SCHEME=y`,
`CONFIG_SECURE_BOOT_BUILD_SIGNED_BINARIES=y`), que é o esquema do
Secure Boot v2. No Kconfig do ESP-IDF v6.0.3
(`components/bootloader/Kconfig.projbuild`), o esquema RSA depende de
`SECURE_BOOT_V2_RSA_SUPPORTED`, que por sua vez depende de
`ESP32_REV_MIN_FULL >= 300` — ou seja, só existe a partir da revisão
3.0 do chip. Com REV_MIN 1.1 o símbolo RSA nem é visível ao Kconfig.

A alternativa seria usar o esquema ECDSA do Secure Boot v1 (suportado
no ESP32 desde a rev 0), mas ele exigiria gerar outra chave, embutir a
chave pública de verificação no bootloader e mudar o fluxo de
assinatura — um desvio maior, sem ganho prático aqui: a partição desta
placa já é single-app sem OTA, então não há atualização por rede para
proteger com assinatura, e o Secure Boot por hardware **não** está
habilitado (nenhum eFuse é queimado; a placa continua regravável).
Por isso a variante v11 é **unsigned**: o app é verificado só por
SHA-256/checksum, como um build comum do ESP-IDF.

Consequência conhecida: `main/ota.c` valida a assinatura "when
enabled" (`esp_https_ota_finish`); com a assinatura desligada, essa
verificação simplesmente não acontece. Como não há slot OTA nesta
partição, isso não muda o comportamento prático. **Nenhum código-fonte
foi alterado** — o build passou na 1ª tentativa, sem nenhuma correção.

## 2. O que foi verificado (com evidência)

Build: `./tools/board.sh ideaspark-114-v11 build` a partir de `esp32/`,
ESP-IDF v6.0.3, diretório de build criado do zero. Log:
`esp32/logs/build-ideaspark-114-v11.log`.

- (a) `Project build complete` presente no log (1 ocorrência).
- (b) Verificação do overlay (script do passo 8 de
  `esp32/devices/AGENTS.md`): **zero linhas "not applied"**. No
  sdkconfig gerado: `CONFIG_ESP32_REV_MIN_1_1=y`,
  `CONFIG_ESP32_REV_MIN_FULL=101`, `CONFIG_ESP32_REV_MIN=1`,
  `# CONFIG_SECURE_SIGNED_APPS_NO_SECURE_BOOT is not set`,
  `CONFIG_MUSE_DEVICE_MODEL_ID="muse-gadget-ideaspark-114-v11"`.
  Notas do kconfgen no log: `SECURE_SIGNED_ON_UPDATE_NO_SECURE_BOOT`,
  `SECURE_BOOT_BUILD_SIGNED_BINARIES` e `SECURE_BOOT_SIGNING_KEY`
  "has user-set value … but is not visible (disabled dependency)" —
  esperado e inofensivo (símbolos invisíveis com a assinatura desligada).
- (c) Tamanho do app (linha `check_sizes` do log):
  `muse-gadget.bin binary size 0x190f00 bytes. Smallest app partition is
  0x3e0000 bytes. 0x24f100 bytes (60%) free.`
  App: **1.642.240 bytes (0x190F00)**; partição factory 0x3E0000
  (4.128.768 bytes); livre **0x24F100 (2.421.248 bytes), 60%** — acima
  do limite de 10% do passo 8. O app v11 é 65.792 bytes menor que o
  v3.0 (1.708.032 bytes), consistente com a ausência do bloco de
  assinatura RSA. Bootloader: 26.272 bytes.
- (d) `esptool image_info` (esptool v5.7.0 do ambiente IDF), conferido
  pelo coordenador além do executor:

  App — `build-ideaspark-114-v11/muse-gadget.bin`:
  ```
  Image size: 1642240 bytes
  Chip ID: 0 (ESP32)
  Minimal chip revision: v1.1, (legacy min_rev = 1)
  Maximal chip revision: v3.99
  Validation hash: c94278eae7400cfc4e63e42208f49bc1956b8cddd80cdd6b0d8361a8e4e5a511 (valid)
  Project name: muse-gadget
  Compile time: Dec  8 2026 01:13:20
  ESP-IDF: v6.0.3
  ```
  Sem bloco de assinatura no app (unsigned, como esperado).

  Bootloader — `build-ideaspark-114-v11/bootloader/bootloader.bin`:
  ```
  Image size: 26272 bytes
  Chip ID: 0 (ESP32)
  Minimal chip revision: v1.1, (legacy min_rev = 1)
  Maximal chip revision: v3.99
  Validation hash: 8cda61437a2aafa597598729e02921abc1bfce155e380a0403d46669f9b14354 (valid)
  Bootloader version: 1
  ```

  Contraste com o v3.0 original (mesmo comando): app 1.708.032 bytes,
  `Minimal chip revision: v3.0, (legacy min_rev = 3)`; bootloader
  26.304 bytes, min rev v3.0. **A v11 é a única que o bootloader
  aceitaria num chip v1.1.**
- (e) Endereços do `flash_args` gerado
  (`build-ideaspark-114-v11/flash_args`), exatamente como esperado:
  ```
  --flash-mode dio --flash-freq 80m --flash-size 4MB
  0x1000 bootloader/bootloader.bin
  0x10000 partition_table/partition-table.bin
  0x17000 phy_init_data.bin
  0x20000 muse-gadget.bin
  ```
- (f) Host tests — backend SPI/display:
  `python3 -m unittest discover -s tests -p 'test_link_spi_display_backends.py'`
  a partir de `esp32/` → **4 tests, OK (0,328 s)**, conferido pelo
  coordenador.
- (g) Suíte completa de host tests (`python3 -m unittest discover -s tests
  -p 'test_*.py'`): rodada em segundo plano com log em
  `logs/host-tests-v11.log`; **não concluída até o fechamento deste
  arquivo** (a suíte é lenta — na versão anterior levou ~30 min e teve
  151 erros ambientais: UDP bloqueado, /tmp cheio, Pillow, FreeInk, sem
  Ninja — nenhum em código da adaptação). O resultado final fica no
  log; ver `logs/host-tests-v11.log` antes de considerar a suíte
  fechada. Os testes relevantes para esta variante (backend SPI/display)
  já passaram em (f).

Warnings no log do build, todos benignos/pré-existentes: "Missing
kconfig option" (primeira configuração), 3× private include dir
mbedtls/noise_core, e o aviso de **SDK token ausente** (o build foi
feito sem token; o pareamento vai exigir um — ver §4).

## 3. Comando de gravação no Windows (COM3)

> **Só gravar a variante v11 nesta placa v1.1. Nunca o binário v3.0.**
> O backup do flash original já foi feito pelo usuário; guardar o
> arquivo `*-antes.bin` antes de gravar.

Na pasta `C:\muse-gadget-ideaspark-114-v11\esp32\build-ideaspark-114-v11`
(extrair o zip `muse-gadget-ideaspark-114-v11.zip` para
`C:\muse-gadget-ideaspark-114-v11`):

```powershell
python -m esptool --chip esp32 --port COM3 -b 460800 --before default-reset --after hard-reset write-flash --flash-mode dio --flash-size 4MB --flash-freq 80m 0x1000 bootloader\bootloader.bin 0x10000 partition_table\partition-table.bin 0x17000 phy_init_data.bin 0x20000 muse-gadget.bin
```

Depois, monitorar o boot:

```powershell
python -m serial.tools.miniterm COM3 115200
```

Sinais de boot saudável: `link.main: Muse Gadget starting`, sem reboot
em loop e sem a mensagem `Image requires chip rev >= v3.0`. A tela deve
mostrar o status em barrinhas; um scan BLE deve mostrar
`MuseGadget-Disp-XXXXXX`.

Se o token SDK ainda não estiver no firmware, mandar pela serial após
o boot (sem colar o token no chat):

```
>sdk_token=SEU_TOKEN
```

Resposta esperada: `@sdk_token ok`, e o gadget reinicia. Aí parear no
app do Muse, apertando o BOOT rapidinho quando ele pedir.

## 4. O que segue NÃO VALIDADO NA PLACA

- Boot físico na placa v1.1 (só provado pelo `image_info`: min rev
  v1.1 no app e no bootloader).
- Tela 135x240: gaps 52/40 seguem **HIPÓTESE**; primeiro teste físico
  mínimo: cores sólidas, borda nos 4 lados, texto nos cantos. Se a
  imagem sair deslocada/cortada, parar e reportar — não regravar outro
  firmware por conta própria.
- Backlight GPIO32 (ativo em nível alto, como no firmware funcional do
  usuário — não presumir outra polaridade).
- Pareamento BLE / Wi-Fi / sessão com a VM.
- SDK token: o build v11 foi feito **sem token** (o aviso está no log);
  sem ele o gadget para de parear quando o Muse exigir tokens. O token
  vem de gadgets.muse.ai (Account > SDK tokens) e pode ser enviado
  depois pela serial, como no §3.
- Cada regravação apaga pareamento e Wi-Fi (sem OTA nesta partição).
- Suíte completa de host tests: ver `logs/host-tests-v11.log` (§2g).

## 5. Resumo

| Item | v3.0 (original) | v11 (esta variante) |
|---|---|---|
| Chip mínimo | v3.0 | **v1.1** |
| App | 1.708.032 bytes | **1.642.240 bytes** |
| Livre na factory 0x3E0000 | 58% | **60%** |
| Assinatura | RSA-3072 (Secure Boot v2) | **nenhuma (unsigned)** |
| Bootloader | 26.304 bytes, min rev v3.0 | 26.272 bytes, min rev v1.1 |
| Serve na placa do usuário (v1.1) | **não** | **sim (a gravar e testar)** |

# REVISÃO V12 — textos/avisos + comando próprio + imagem pequena na IdeaSpark 1,14"

> Variante v12 sobre a v11, para a mesma placa do usuário
> (**ESP32-D0WD revisão v1.1**, COM3, MAC fc:b4:67:21:02:74, flash 4 MB,
> BLE `MuseGadget-Disp-210274`, pareada e conectada, nome `Voxel` na tela).
> **Nada foi gravado na placa nesta tarefa** — não há hardware aqui.
>
> O que a v12 entrega: um comando próprio de texto/aviso
> (`display.show_text`) com retorno automático à animação, clima e lembrete
> como textos por esse comando, e o caminho de imagem pequena já existente
> documentado e testado com um JPEG 135x240 gerado para isso.
> Pinos, gaps 52/40, geometria 135x240, partição, REV_MIN_1_1, app unsigned,
> sem PSRAM e sem túnel: **tudo igual à v11**.

## 1. O que já existia (v11, sem mudança) vs. o que foi adicionado

### Já existia — e continua igual

| Recurso | Onde |
|---|---|
| `display.draw_file` (imagem de um arquivo na VM) e `display.draw_url` (imagem de URL http/https), registrados e tratados no firmware | `esp32/main/noise_control.cpp:2167` (`draw_url`), `:2192`/`:2194` (`draw_file`); `esp32/main/app.c:3448-3492` |
| `display.show_animation` (limpa a imagem e volta a animação + nome) | `esp32/main/noise_control.cpp:2225`; `esp32/main/app.c:3493` |
| Título de 1 linha (nome do agente), máx. 11 caracteres, fonte pixel 5x8 escala 2, só ASCII 0x20–0x7E | `esp32/main/led_status.c:904-941` (a função é `led_hw_set_title`), buffer `s_title[48]` |
| Formatos de imagem aceitos: só JPEG baseline ou RGB565 cru (`esp32/main/image_fetch.c:879-890`); PNG/WebP/base64 **não** existem; JPEG com downscale 1/2, 1/4, 1/8; a imagem fica na tela até `display.show_animation` | `esp32/main/image_fetch.c`, `esp32/main/app.c:3493` |
| Gerador de JPEG certo para a tela | `esp32/tools/image_for_display.py --width 135 --height 240 foto.png out.jpg` |
| Sem `display.show_image` nesta variante (só com `CONFIG_MUSE_SESSION_IMAGE`, ausente na v11/v12), sem `app.run`/`muse_apps` (exige PSRAM), sem `weather.*`/`reminder.*`/`notify`/`alarm`, sem voz/túnel | — (ausência confirmada por busca no código antes de codar) |

### Adicionado na v12

| Arquivo | Mudança |
|---|---|
| `esp32/main/led_status.h:86-102` (NOVO) | Declaração de `led_status_show_text()` e do resultado `led_show_text_result_t` (`lines`, `chars`, `truncated`). |
| `esp32/main/led_status.c:349-364` (NOVO) | Layout do aviso em `#define`s (`SHOW_TEXT_TITLE_*`, `SHOW_TEXT_BODY_*`) + 2 `_Static_assert`s (a faixa de texto cabe no buffer de animação; cabe ao menos 1 linha do corpo). |
| `esp32/main/led_status.c:1828-1879` (NOVO) | `show_text_next_line()`: quebra de linha pura (sem estado de display), testada no host — quebra no último espaço que cabe, quebra dura em palavra maior que a linha, `\n` força quebra, linha vazia para `\n` solto, espaços no início da linha seguinte descartados. |
| `esp32/main/led_status.c:1888-1916` (NOVO) | `lcd_show_text_stripe()`: desenha 1 faixa de 8 linhas de texto (título escala 2 em 2 faixas, corpo escala 1) com a fonte pixel existente, sem fonte nova e sem LVGL; barras de status e ponto verde continuam por cima (`lcd_overlay_rect`). |
| `esp32/main/led_status.c:1919-1960` (NOVO) | `lcd_show_text()`: limpa a tela, liga o modo imagem (a tarefa de animação pula o desenho enquanto ele está ligado, como já fazia para `draw_file`), desenha título + corpo e devolve linhas/caracteres/corte. |
| `esp32/main/led_status.c:1982-1997` (NOVO) | `led_status_show_text()` público: chama o renderizador quando há display, senão devolve `false`. |
| `esp32/main/epaper_status.c:635-642` e `esp32/main/matrix_status.c:244-251` (NOVO) | Stubs que devolvem `false` (aviso de texto não implementado no e-paper nem na matriz) — só para todos os builds continuarem linkando; nenhum comportamento dessas placas muda. |
| `esp32/main/app.c:2838-2861` (NOVO) | `s_show_text_generation` + `show_text_expire_task()`: a expiração só volta à animação se nenhum aviso, imagem ou `show_animation` mais novo tiver passado desde então. |
| `esp32/main/app.c:2870` (NOVO) | `draw_url_done()` soma 1 à geração — uma imagem desenhada cancela a expiração pendente de um aviso antigo (senão ela apagaria a imagem). |
| `esp32/main/app.c:3494-3495` (NOVO) | `display.show_animation` soma 1 à geração — cancela a expiração pendente (a animação já voltou). |
| `esp32/main/app.c:3501-3555` (NOVO) | Handler de `display.show_text`: valida `text` (obrigatório), `title` (opcional) e `duration_ms` (opcional, 0–600000, padrão 10000); chama `led_status_show_text()`; agenda a expiração quando `duration_ms > 0`; devolve `{"ok":true,"lines":N,"chars_shown":N,"truncated":bool,"duration_ms":N,"expires":bool}`. |
| `esp32/main/noise_control.cpp:2227-2262` (NOVO) | Registro de `display.show_text` no `link.register` (a lista de comandos que o Muse vê), com descrição que diz que clima e lembrete chegam por ele, que só ASCII imprimível é desenhado e como funciona a duração. |
| `esp32/tests/test_show_text_wrap.py` (NOVO) | Host test: 7 casos de quebra de linha com a função real do firmware + geometria do aviso na 1,14" (11 / 22 / 19). **8 testes, OK** (ver §6). |
| `esp32/devices/sdkconfig.ideaspark-114-v12` (NOVO) | Overlay da v12: cópia do v11 com só `MODEL_ID` → `muse-gadget-ideaspark-114-v12`, o nome, e o cabeçalho atualizado (adiciona o `show_text` e corrige a afirmação sobre regravação — ver §5). |
| `esp32/tools/board.sh:28-30,113-118` | Novo case `ideaspark-114-v12` (TARGET=esp32, overlay v12, mesmos PORTS CH340) + 3 linhas no comentário de uso; range do `sed` em `usage()`: `16,67p` → `16,70p`. |
| `esp32/partitions_ideaspark_114_4mb.csv` | **Só um comentário corrigido** (layout intacto): a regravação comum não apaga pareamento/Wi-Fi — ver §5. |
| `esp32/build-ideaspark-114-v12/` (NOVO) | Diretório de build próprio da v12; `build-ideaspark-114-v11/` intacto. |
| `esp32/logs/build-ideaspark-114-v12.log` (NOVO) | Log completo do build v12, do zero. |
| `teste-imagem-135x240.jpg` (NOVO, na raiz do projeto e no zip) | JPEG de teste 135x240 gerado para validar o caminho de imagem (ver §6). |
| `REVISAO_V12.md` (este arquivo, NOVO) | Documentação da variante. |

Nenhum outro arquivo foi tocado. Em particular: nada em timer/stopwatch
de `muse_apps` (exigem touch/PSRAM — fora do escopo), nada no relógio
(não há RTC/NTP no firmware; a hora fica para outra tarefa — um aviso pode
citar o uptime, mas o firmware não mostra hora nenhuma sozinho).

## 2. Comandos — formato exato, prontos para copiar no app do Muse

O comando próprio da v12 é **`display.show_text`**. Não há comando
`weather.*`, `reminder.*` ou `show_notice`: clima e lembrete **são** textos
por `display.show_text`.

### 2.1 `display.show_text` — aviso de texto

```json
{"command": "display.show_text", "params": {"title": "AVISO", "text": "Portao aberto ha 10 minutos.", "duration_ms": 15000}}
```

| Parâmetro | Obrigatório | Regra |
|---|---|---|
| `text` | sim | Corpo do aviso. Quebra de linha automática; `\n` força quebra. Só ASCII imprimível (0x20–0x7E); qualquer outro byte (acentos, emoji, UTF-8) aparece como `?` — escrever sem acento. |
| `title` | não | Título curto na própria linha, em letras maiores (escala 2). Cortado após **11 caracteres** na 135x240. Sem `title`, o corpo começa mais acima e cabem 21 linhas em vez de 19. |
| `duration_ms` | não | Tempo na tela em ms: **0 a 600000, padrão 10000**. `0` = fica até ser substituído (outro texto, imagem ou `display.show_animation`). Ao expirar, volta sozinho à animação + nome. |

Resposta do gadget:

```json
{"ok": true, "lines": 2, "chars_shown": 29, "truncated": false, "duration_ms": 15000, "expires": true}
```

- `lines`: linhas desenhadas; `chars_shown`: caracteres do corpo mostrados;
  `truncated`: `true` se o corpo foi cortado (não coube nas linhas);
  `expires`: `false` só se `duration_ms` era 0 ou se a tarefa de expiração
  não pôde ser criada (nesse caso o aviso fica até ser substituído).
- Erros: `missing_param` (sem `text` ou `text` vazio), `invalid_params`
  (`title` não é string, ou `duration_ms` fora de 0–600000 / não inteiro),
  `no_display` (placa sem display — não é o caso desta variante).

Layout na 135x240: barras de status de 10 linhas no topo e embaixo (como
sempre); título em creme (a mesma cor do nome do agente) logo abaixo da
barra superior; corpo em branco, escala 1, **22 colunas por linha**,
passo de 10 px por linha, **19 linhas com título (21 sem título)**. O ponto
verde de conectado continua no canto superior direito, por cima do aviso.

Exemplo mínimo (só o corpo, 10 s na tela):

```json
{"command": "display.show_text", "params": {"text": "Lembrete: regar as plantas."}}
```

Exemplo que fica até ser substituído:

```json
{"command": "display.show_text", "params": {"title": "PLACAR", "text": "Time A 2 x 1 Time B", "duration_ms": 0}}
```

### 2.2 Clima de Parnamirim — como texto (não há `weather.*`)

O Muse busca o clima onde já busca (não é o gadget que busca) e mostra o
resumo com `display.show_text`. Exemplo pronto:

```json
{"command": "display.show_text", "params": {"title": "PARNAMIRIM", "text": "Agora 29C, sol com nuvens. Max 31C, min 24C. Vento 18 km/h. Chuva 10%.", "duration_ms": 30000}}
```

Sem acento no texto (vira `?`): escrever `Max`, `min`, `Chuva` como acima.
Se precisar da hora no aviso, usar o uptime do firmware — o gadget não tem
relógio (sem RTC/NTP); o relógio na tela fica para outra tarefa.

### 2.3 Lembrete — como texto (não há `reminder.*`)

```json
{"command": "display.show_text", "params": {"title": "LEMBRETE", "text": "Ligar para o suporte as 15h. Protocolo 12345.", "duration_ms": 60000}}
```

### 2.4 Voltar à animação antes da hora

```json
{"command": "display.show_animation", "params": {}}
```

Também cancela a expiração pendente de um aviso. Um novo `display.show_text`
ou uma imagem (`draw_file`/`draw_url`) substitui o aviso na hora e cancela
a expiração dele.

### 2.5 Imagem pequena — caminho existente, sem reimplementar

Nada mudou no caminho de imagem; só foi documentado e testado (ver §6).
Gerar o JPEG certo no PC:

```powershell
python esp32/tools/image_for_display.py --width 135 --height 240 foto.png out.jpg
```

E mostrar (o arquivo precisa estar na VM do Muse; `draw_file` lê por essa
conexão — sem Wi-Fi no gadget, ambos os `draw` falham):

```json
{"command": "display.draw_file", "params": {"path": "workspace/picture.jpg", "row": 0}}
```

ou, de uma URL (preferir `http://`: usa menos RAM que `https://`):

```json
{"command": "display.draw_url", "params": {"url": "http://exemplo.com/picture.jpg", "row": 0}}
```

Limites da imagem: **JPEG baseline até 135x240** (maior é reduzido só por
1/2, 1/4 ou 1/8 no aparelho — melhor gerar já em 135x240); **sem PNG,
sem WebP, sem base64**; RGB565 cru também é aceito (2 bytes por pixel,
byte alto primeiro). A imagem fica na tela até `display.show_animation`.
O arquivo `teste-imagem-135x240.jpg` (na raiz do projeto e do zip) é um
JPEG 135x240 válido para testar: copiar para a VM como
`workspace/teste-imagem-135x240.jpg` e chamar `display.draw_file` com
esse `path`.

## 3. Limites da v12 (resumo)

- Texto: só ASCII imprimível; acento/emoji vira `?`. Título: 11 caracteres.
  Corpo: 22 colunas/linha, 19 linhas com título, 21 sem; o resto é cortado
  e a resposta avisa (`truncated: true`). Duração: 0–600000 ms, padrão
  10000 ms; `0` = até substituir.
- Imagem: JPEG baseline ≤135x240 (ou RGB565 cru); sem PNG/WebP/base64.
- Sem Wi-Fi no gadget, `draw_file`/`draw_url` falham (o `draw_file` usa a
  conexão com a VM; o `draw_url` precisa de rede no aparelho).
- Sem RTC/NTP: nenhum comando mostra a hora; o relógio fica para outra
  tarefa. Sem token SDK no build (aviso no log, como na v11): o token pode
  ser enviado depois pela serial (`>sdk_token=...`, sem colar no chat).
- Sem PSRAM, sem OTA, sem túnel, sem voz — igual à v11.

## 4. O que foi verificado (com evidência)

Build: `./tools/board.sh ideaspark-114-v12 build` a partir de `esp32/`,
ESP-IDF v6.0.3, diretório de build criado do zero (`rm -rf` antes).
Log: `esp32/logs/build-ideaspark-114-v12.log`.

- (a) `Project build complete` presente no log. Tentativas (máx. 3 por
  problema, 1 usada): a 1ª tentativa falhou em 96% com
  `app.c:3516: error: implicit declaration of function 'int_param'` —
  hipótese: `int_param()` só existe no bloco `CONFIG_HOMEHUB_NET_FORWARD`,
  desligado nesta variante sem túnel (confirmado: a definição está sob
  `#if CONFIG_HOMEHUB_NET_FORWARD` em `main/app.c`) — mudança: validar
  `duration_ms` inline com `cJSON_IsNumber` + faixa, no mesmo estilo da
  validação de `row` do `draw_file` — resultado: build passou na 2ª
  tentativa; depois o build foi refeito do zero (`rm -rf`) para o log
  final ficar limpo, e passou de novo.
- (b) Verificação do overlay (script do passo 8 de
  `esp32/devices/AGENTS.md`): **zero linhas "not applied"**. No sdkconfig
  gerado: `CONFIG_MUSE_DEVICE_MODEL_ID="muse-gadget-ideaspark-114-v12"`,
  `CONFIG_ESP32_REV_MIN_1_1=y`, `CONFIG_ESP32_REV_MIN_FULL=101`,
  `# CONFIG_SECURE_SIGNED_APPS_NO_SECURE_BOOT is not set`.
- (c) Tamanho do app (linha `check_sizes` do log):
  `muse-gadget.bin binary size 0x191b10 bytes. Smallest app partition is
  0x3e0000 bytes. 0x24e4f0 bytes (60%) free.`
  App: **1.645.328 bytes (0x191B10)**; partição factory 0x3E0000
  (4.128.768 bytes); livre **0x24E4F0 (2.417.904 bytes), 60%** — acima
  do limite de 10% do passo 8. O app v12 é 3.088 bytes maior que o v11
  (1.642.240 bytes). Bootloader: 26.272 bytes, 57% livre.
- (d) `esptool image_info` (esptool v5.7.0 do ambiente IDF):

  App — `build-ideaspark-114-v12/muse-gadget.bin`:
  ```
  Image size: 1645328 bytes
  Chip ID: 0 (ESP32)
  Minimal chip revision: v1.1, (legacy min_rev = 1)
  Maximal chip revision: v3.99
  Validation hash: f378ef822d6029a8db7127a94045245b2feb45665fc762780f7bf1f82ac12512 (valid)
  Project name: muse-gadget
  Compile time: Dec  8 2026 04:15:20
  ESP-IDF: v6.0.3
  ```
  Sem bloco de assinatura no app (unsigned, como esperado).

  Bootloader — `build-ideaspark-114-v12/bootloader/bootloader.bin`:
  ```
  Image size: 26272 bytes
  Chip ID: 0 (ESP32)
  Minimal chip revision: v1.1, (legacy min_rev = 1)
  Maximal chip revision: v3.99
  Validation hash: 0a7ec3fd062addef48d47a946b29157134ec9a147bfd0a5c00d5937192011f96 (valid)
  Bootloader version: 1
  ```
- (e) Endereços do `flash_args` gerado
  (`build-ideaspark-114-v12/flash_args`), iguais aos da v11:
  ```
  --flash-mode dio --flash-freq 80m --flash-size 4MB
  0x1000 bootloader/bootloader.bin
  0x10000 partition_table/partition-table.bin
  0x17000 phy_init_data.bin
  0x20000 muse-gadget.bin
  ```
- (f) Host tests:
  - `python3 -m unittest discover -s tests -p 'test_show_text_wrap.py'`
    → **8 tests, OK** (quebra de linha + geometria 11/22/19).
  - `python3 -m unittest discover -s tests -p 'test_link_spi_display_backends.py'`
    → **4 tests, OK** (backend SPI/display, como na v11).
  - `python3 -m unittest discover -s tests -p 'test_link_image_fetch.py'`
    → **2 tests, OK** (fetch de imagem com e sem PSRAM).
  - A suíte completa de host tests não foi rodada (lenta e com erros
    ambientais pré-existentes na v11); só os testes relevantes a esta
    mudança foram rodados.
- (g) Imagem de teste: `teste-imagem-135x240.jpg` gerado com
  `tools/image_for_display.py --width 135 --height 240` a partir de um PNG
  400x300 — **135x240, JPEG baseline (marcador SOF0 0xC0, sem SOF2
  progressivo), 4.233 bytes**. O caminho de fetch/desenho em bandas é o
  mesmo da v11 e está coberto pelo host test de `image_fetch` (f); o
  teste físico na placa fica pendente (ver §8).
- Warnings no log do build: só os pré-existentes (avisos CMake de
  configuração e o aviso de **SDK token ausente**, como na v11); nenhum
  warning nos arquivos alterados.

## 5. Regravação: pareamento, Wi-Fi e token — CORREÇÃO da v11

> **A REVISAO_V11.md §4 e o overlay v11 diziam que "cada regravação apaga
> pareamento e Wi-Fi". Isso estava errado.** Verificado agora no
> `flash_args` e na tabela de partição **gerados pela v12** (e iguais aos
> da v11):

- O `write-flash "@flash_args"` da v12 escreve só 4 arquivos:
  bootloader em `0x1000`, tabela de partição em `0x10000`, `phy_init`
  em `0x17000` e app em `0x20000` (§4e).
- A tabela de partição gerada (`build-ideaspark-114-v12/partition_table/
  partition-table.bin`, lida byte a byte) é:
  ```
  nvs        offset=0x11000 size=0x6000 end=0x17000
  phy_init   offset=0x17000 size=0x1000 end=0x18000
  factory    offset=0x20000 size=0x3e0000 end=0x400000
  ```
- A tabela de partição ocupa `0x10000–0x11000` (0x1000 bytes): termina
  **exatamente** onde a NVS começa. O bootloader (`0x1000`, 26.272 bytes)
  termina em `0x76A0`, antes de `0x10000`. Nenhum dos 4 arquivos toca
  `0x11000–0x17000`.

**Conclusão: uma regravação comum com o comando do §7 preserva pareamento,
Wi-Fi e o token SDK guardado em NVS** (o token enviado pela serial fica em
NVS, como o pareamento e o Wi-Fi). O que apaga tudo é
`idf.py erase-flash` (ou um apagamento explícito da NVS) — só usar quando
quiser começar do zero. O comentário errado foi corrigido no
`partitions_ideaspark_114_4mb.csv` e no overlay v12; a REVISAO_V11.md foi
deixada como estava (documento histórico), e a correção fica registrada
aqui.

## 6. Comando de gravação no Windows (COM3)

> **Só gravar a variante v12 nesta placa v1.1. Nunca os binários v3.0
> (exigem rev ≥ 3.0) nem v11 (esta v12 é a atual).**
> O backup do flash original já foi feito pelo usuário; guardar o arquivo
> `*-antes.bin` antes de gravar. A regravação comum **não** apaga
> pareamento/Wi-Fi/token (§5) — não é preciso parear de novo; se o gadget
> pedir, parear no app do Muse apertando o BOOT rapidinho quando ele pedir.

Na pasta `C:\muse-gadget-ideaspark-114-v12\esp32\build-ideaspark-114-v12`
(extrair o zip `muse-gadget-ideaspark-114-v12.zip` para
`C:\muse-gadget-ideaspark-114-v12`):

```powershell
python -m esptool --chip esp32 --port COM3 -b 460800 --before default-reset --after hard-reset write-flash --flash-mode dio --flash-size keep --flash-freq 80m 0x1000 bootloader\bootloader.bin 0x10000 partition_table\partition-table.bin 0x17000 phy_init_data.bin 0x20000 muse-gadget.bin
```

Depois, monitorar o boot:

```powershell
python -m serial.tools.miniterm COM3 115200
```

Sinais de boot saudável: `link.main: Muse Gadget starting`, sem reboot
em loop e sem a mensagem `Image requires chip rev >= v3.0`. A tela deve
mostrar o status em barrinhas; um scan BLE deve mostrar
`MuseGadget-Disp-XXXXXX`.

Para testar o aviso na placa (depois de pareado e conectado, pelo app do
Muse, com o JSON do §2.1): o texto aparece na tela e, ao fim da duração,
a animação e o nome `Voxel` voltam sozinhos. Para testar a imagem:
copiar `teste-imagem-135x240.jpg` para a VM como
`workspace/teste-imagem-135x240.jpg` e chamar `display.draw_file`
(§2.5); a imagem fica na tela até `display.show_animation`.

## 7. Resumo

| Item | v11 | v12 (esta variante) |
|---|---|---|
| Chip mínimo | v1.1 | **v1.1** |
| App | 1.642.240 bytes | **1.645.328 bytes (+3.088)** |
| Livre na factory 0x3E0000 | 60% | **60%** |
| Assinatura | nenhuma (unsigned) | **nenhuma (unsigned)** |
| Bootloader | 26.272 bytes, min rev v1.1 | 26.272 bytes, min rev v1.1 |
| Comando de texto | não existia | **`display.show_text`** |
| Clima / lembrete | não existia | **via `display.show_text`** |
| Imagem pequena | `draw_file`/`draw_url` | igual, + JPEG 135x240 de teste |
| Regravação apaga pareamento? | dizia que sim (errado) | **não — NVS preservada (§5)** |

## 8. O que segue NÃO VALIDADO NA PLACA

- Boot físico da v12 na placa v1.1 (só provado pelo `image_info`: min rev
  v1.1 no app e no bootloader, §4d).
- `display.show_text` na tela física: quebra de linha, título, cores e
  retorno automático à animação só foram verificados no host test (§4f);
  o comportamento na placa depende do teste do §6.
- Imagem `draw_file` com o JPEG de teste na placa física (o formato e o
  caminho de fetch/desenho foram verificados no host, §4f–g).
- Tela 135x240: gaps 52/40 seguem **HIPÓTESE** (como na v11); primeiro
  teste físico mínimo continua valendo: cores sólidas, borda nos 4 lados,
  texto nos cantos.
- Pareamento BLE / Wi-Fi / sessão com a VM após a regravação (a NVS
  preservada é evidência de que sobrevivem, §5 — mas só o teste físico
  confirma que o gadget reconecta sem parear de novo).
- SDK token: o build v12 foi feito **sem token** (o aviso está no log);
  sem ele o gadget para de parear quando o Muse exigir tokens. O token
  vem de gadgets.muse.ai (Account > SDK tokens) e pode ser enviado depois
  pela serial, como na v11 — e, por ficar em NVS, sobrevive a regravação
  (§5).
- Suíte completa de host tests: não rodada (ver §4f).

## 9. Fechamento

- **O que mudou:** novo comando `display.show_text` (título + corpo com
  quebra automática, duração com retorno à animação), clima e lembrete
  definidos como textos por esse comando, caminho de imagem pequena
  documentado e testado com JPEG 135x240, e correção documentada com
  evidência de que a regravação comum preserva pareamento/Wi-Fi/token.
  Variante v12 compilada do zero, overlay + case no `board.sh`, host tests
  8/8 + 4/4 + 2/2, zip v12 empacotado.
- **Evidência disponível:** `esp32/logs/build-ideaspark-114-v12.log`
  (`Project build complete`, app 1.645.328 bytes, 60% livre); `image_info`
  com min rev v1.1 no app e no bootloader (§4d); overlay check 0 "not
  applied"; host tests (§4f); JPEG de teste baseline 135x240 (§4g);
  `flash_args` + tabela de partição gerados (§5); zip verificado por
  listagem (§10).
- **O que falta:** gravar a v12 na placa (COM3, §6) e testar na placa:
  `display.show_text` (texto, título, expiração), clima e lembrete como
  textos, `draw_file` com o JPEG de teste, e confirmar que o gadget
  reconecta sem parear de novo.
- **Próxima ação:** no Windows, extrair o zip v12, gravar com o comando
  do §6, monitorar o boot e mandar o trecho do log + uma foto da tela com
  um aviso de teste (§2.1).

## 10. Pacote

`muse-gadget-ideaspark-114-v12.zip` em
`goals/muse-gadget-sdk-adaptation-for-ideaspark-1-14-inch/files/` (os zips
v3.0 e v11 não foram tocados). Conteúdo, verificado por listagem:

- Árvore-fonte completa do projeto (como no zip v11), com a variante v12,
  o `REVISAO_V12.md`, o host test novo e o `teste-imagem-135x240.jpg`.
- `esp32/logs/build-ideaspark-114-v12.log` (log do build v12).
- Só os binários de gravação v12, em `esp32/build-ideaspark-114-v12/`:
  `bootloader/bootloader.bin` (26.272 bytes),
  `partition_table/partition-table.bin` (3.072 bytes),
  `phy_init_data.bin` (144 bytes), `muse-gadget.bin` (1.645.328 bytes,
  md5 `6666a20d36a825c29301bc4850976820`), mais `flash_args` e
  `app-flash_args`.
- Sem diretório de build inteiro, sem `.pyc`/`__pycache__`, sem `.git`,
  sem binários v3.0 nem v11.

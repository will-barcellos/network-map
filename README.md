# network-map

Mapa L2 (LLDP) estático + interface interativa gerado a partir das saídas LLDP em 2 arquivos:

- `raw_lldp.txt`: `JVE-TOR-Q9` (Huawei VRP, `display lldp neighbor`), `JVE-DC-M13-TOR-STK-01` e `JVE-DC-Q13-TOR-STK-01` (HPE Comware, verbose).
- `novos_lldp.txt` (coleta atual): `JVE-DC-Q02-TOR-STK-01`/`-02` (HPE Comware verbose), `JVE-DC-J02-TOR-01` (Datacom, `show lldp neighbor detail`), `JVE-DC-M13-TOR-STK-01` e `JVE-DC-Q13-TOR-STK-01` (recoleta Comware verbose), `JVE-DC-T28-DM4270-A1`/`-A2`, `JVE-DC-T25-DM4270-B1`/`-B2`, `JVE-DC-T28-DM4100-A` e `JVE-DC-T25-DM4100-B` (Datacom, `show lldp neighbors detail`) e `JVE-DC-J11-TOR-STK-01` (Huawei `display lldp neighbor`).
- Os dados de coletas anteriores (`F13`, `PE01`, `P01`, `EDGE01-A`, `Q12` e vizinhos externos) foram preservados em `out/topology.json` e no diagrama; o `novos_lldp.txt` atual não os contém mais.

## Imagem principal

**`out/map_all.png`** (5203 × 2469 px) ou **`out/map_all.svg`** (vetorial, zoom sem perda).

A posição dos nós é apenas visual: o mapa não representa hierarquia, VLANs, rotas ou direção de fluxo.

- **Rede principal:** `EDGE01-A`, `EDGE02-B`, `PE01`, `M13`, `Q9`, `Q13`, `F13`, `Q12`, `P01`, `SW5520`, `SW-FARM`, `T28`, `T25`, `T28-A2`, `T25-B2`, `Q02-01/02`, `J02`, `J11`, `AVT-DC-BECOMEX-JVE`, `T28-DM4100`, `T25-DM4100`, `ARUBA-STK-DC`, `FORTIGATE_A/B`, `FortiGate-100F`, `FGT200F-MASTER/SLAVE`, `SWAG-JVE45`, `sw01.jve.w8telecom`, `FW-FORTIGATE-VPN`, `sw-core-jve_dc-avato`, `CTSVS0003M` e os 6 pares externos do PE01.
- **Grupo EDD (Endpoints de clientes):** 65 equipamentos de cliente vistos de um lado só (`EDD-*`, `DM4100-*`, `DM4370-*`, `DmSwitch 2104G2`, `HOTEL-*`, `SW2104-*`, `SW2301-*` e um vizinho sem System name). Ficam resumidos em um único nó **EDD** por padrão; os dados individuais continuam em `topology.json`, `devices.csv`, `links.csv`, `REPORT.md` e podem ser expandidos na interface.
- **Endpoints (50 grupos):**
  - `SRV01`–`SRV21` (Q9): 40 portas NIC em 21 grupos (19 dual-port + 2 avulsas).
  - `SRV22`–`SRV26` (Q12): 5 NICs Broadcom em 5 grupos avulsos.
  - `SRV27`–`SRV28` (T25): 2 NICs Mellanox ConnectX-6 Dx avulsas.
  - `EP01`–`EP06` (F13): 8 portas em 6 grupos (iLO/ALOM, NICs DCBX, Emulex, AP).
  - `EP07`–`EP22` (J11): 16 servidores HPE ProLiant (iLO/ALOM, 1 porta por grupo).

Convenções do diagrama:

- Linha **sólida** = enlace visto nos dois lados (confirmado); são 21 pares confirmados (ex.: PE01↔Q9, Q9↔M13, M13↔Q13/F13/T28/T25, PE01↔EDGE01-A/P01/T28/T25, Q12↔Q13, Q02-01↔Q02-02/T28/T25, T28↔T28-A2/J02/DM4100, T25↔T25-B2/DM4100, J11↔T28-A2). IRF/stack internos também são confirmados.
- Linha **tracejada** = visto em apenas um lado (o outro equipamento não estava na amostra ou é externo).
- Portas nos rótulos: **nó de cima ↔ nó de baixo**.
- `LAG: <equipamento> id <n>` = ID de agregador anunciado por aquele equipamento no LLDP.
- Sem `· velocidade` = velocidade não informada no LLDP (PE01 resumido, DCN `show lldp neighbor detail`, MikroTik etc.).
- `Subif VLAN` / 2º vizinho = mais de um vizinho LLDP na mesma porta física (ex.: PE01 `XGE0/0/3`, J11 `100GE2/0/8`); é anotado no enlace, não é um enlace físico extra.
- Cores dos nós = fabricante; cores dos cartões = modelo/tipo do endpoint.
- `10GE` = Ten-GigabitEthernet, `XGE` = XGigabitEthernet, `GE` = GigabitEthernet, `100GE` = hundred-gigabit-ethernet, `Eth` = Ethernet (DCN/Datacom).

## Mapa interativo

**`out/index.html`** — arquivo único e autocontido (CSS, JS e dados embutidos, sem CDN): funciona aberto direto
(`file://`) ou servido localmente:

```bash
python3 -m http.server 8000 --directory out   # depois abra http://localhost:8000/
# ou simplesmente: open out/index.html
```

O que dá para fazer na interface:

- **Navegação no grafo:** arrastar o fundo (pan), roda do mouse / botões para zoom, ajustar à tela, tela cheia,
  arrastar nós, duplo clique no fundo reajusta a visão.
- **Busca** por dispositivo, IP, MAC, modelo de NIC, grupo (`SRV07`, `EP07`, `EDD`) ou porta do switch
  (`10GE1/0/6`, `XGE0/0/30`): os resultados aparecem numa lista, o grafo destaca os acertos e Enter/duplo clique abre o item.
- **Painel de detalhes** ao clicar em qualquer nó, enlace ou agrupamento: fabricante/modelo/IP, tipo
  (Switch/Roteador/Firewall), enlaces IRF, conexões porta a porta com velocidade/LAG/confirmado-ou-um-lado, MACs etc.
- **Grupo EDD:** 65 endpoints de clientes agrupados no nó **EDD** por padrão. Clique no nó para ver o resumo
  (equipamentos, modelos e conexões) e usar **Expandir EDD**; também há o filtro **EDD: Agrupado / Individuais / Ocultar**.
  Buscar ou escolher um equipamento EDD expande o grupo automaticamente; dentro do painel do equipamento há **Recolher no grupo EDD**.
- **Modo Caminho:** escolha DE e PARA (ou clique nos nós) e trace o caminho L2 de menor número de saltos;
  caminhos múltiplos com o mesmo número de saltos aparecem como “Caminho N”. Escolher um equipamento EDD expande o grupo automaticamente.
- **Modo Filtros e destaque:** endpoints agrupados/individuais/ocultos, externos como nós/resumidos/ocultos,
  EDD agrupado/individual/oculto, ligar/desligar enlaces vistos de um lado só e rótulos; layout **Organizado** (fixo) ou **Força**.
- **Tabelas** (barra inferior): Enlaces (223), Dispositivos (104), Endpoints (50), Nomes e Observações; clicar numa linha
  seleciona o item no grafo.
- **Nomes visíveis (De → Para):** a tabela **Nomes** (barra superior ou aba inferior) permite dar um nome de exibição
  a qualquer host, por exemplo `PE01 → Roteador Principal`. O nome aparece no grafo, painéis, busca, caminhos e tabelas,
  fica salvo no navegador (`localStorage`) até ser alterado ou restaurado, e não muda IDs, caminhos nem os dados.
  Buscar pelo hostname original continua funcionando.
- **Tema claro / escuro:** seletor **Claro · Escuro** no canto superior direito (ou a tecla `T`); a escolha fica salva no navegador (`localStorage`).
- **Links diretos** por hash: `index.html#mode=paths&from=SRV07&to=EP06&endpoints=expanded&theme=dark`
  (`mode=overview|paths|filters`, `layout=ordered|force`, `endpoints=grouped|expanded|hidden`,
  `externos=nodes|collapsed|hidden`, `edd=grouped|expanded|hidden`, `theme=light|dark`,
  `labels=0`, `onesided=0`, `legend=1`, `drawer=links|devices|endpoints|names|about`,
  `sel=node:ID|edge:l2:pN|cluster:CLUSTER:Q9`).

Nada é inventado: a interface usa exatamente o mesmo modelo de `topology.json` (pares L2 agregados, 50 grupos de
endpoint, IRF dentro do cartão do nó e o grupo EDD). Agrupamentos SRV/EP/EDD são referências locais do mapa — o próprio
painel e a aba Observações repetem essas ressalvas.

## Como reproduzir

```bash
python3 parse_lldp.py raw_lldp.txt novos_lldp.txt --outdir out
```

A partir desta versão o pipeline faz **merge não destrutivo**: se `out/topology.json` já existir, os dados
novos são **combinados** com os existentes (dispositivos, enlaces e entradas que não vieram na execução atual são
preservados). Cada dispositivo/enlace/entrada guarda `last_seen`/`collected_at` com o timestamp da última coleta em
que foi visto; o timestamp da execução fica em `collected_at` no `topology.json` e aparece no painel e no
filtro **“Só vistos na última coleta”** (modo Filtros da interface). Flags úteis:

- `--fresh` — ignora o `topology.json` existente e regera do zero (destrutivo).
- `--collected-at 'AAAA-MM-DD HH:MM:SS'` — fixa o timestamp da execução (padrão: agora).
- `--allow-empty` — não falha quando um bloco/entrada não produz vizinhos (padrão: falha com exit 1).

O merge garante que nenhum dispositivo/entrada/enlace existente seja removido; um parse inválido aborta com exit 1
sem alterar o `topology.json` (escrita atômica). Testes: `python3 -m unittest discover -s tests`.

## Mapa Zabbix 7.0 (exportação v1)

O exportador gera um mapa **novo** (`Mapa L2 LLDP JVE`) em YAML do Zabbix 7.0 a partir de
`out/topology.json`, **sem usar API do Zabbix** e sem alterar `out/topology.json` nem o mapa `DC-JVE`:

```bash
python3 export_zabbix_map.py
# valida o YAML gerado (offline):
python3 export_zabbix_map.py --check-only
```

Saída padrão: `out/zbx_map_lldp_core.yaml` (`--out` recusa sobrescrever `topology.json` ou o template).
O template `zbx_export_sysmaps.yaml` é usado somente como referência de schema. Na v1 todos os elementos usam
exclusivamente o ícone `Switch_48` (imagem + label, `elementtype '4'`), sem macros de host, sem alterar
`DC-JVE` e com escrita atômica. A seção `images` do YAML contém apenas `Switch_48`, com o PNG oficial embutido
de `assets/zbx_switch_48.png`, para o importador resolver o ícone pelo nome no banco do Zabbix; ao importar,
se o ícone `Switch_48` já existir na instância, deixe as regras de **Images** desmarcadas (importe apenas as
regras de **Maps**) para não sobrescrever o ícone existente.

Padrão: **45 elementos / 55 links** — 39 dispositivos de rede não-EDD, 65 equipamentos EDD colapsados em um
nó, 50 grupos de endpoints colapsados em 5 clusters e links cluster→par; 21 links confirmados (`2E7D32`) e 34
vistos de um lado (`00FFFF`), `drawtype '2'`, 15 labels marcados com `(?)` (`last_seen` vazio), mapa 4000×2400.
Flags úteis:

- `--confirmed-only` — só links confirmados e remove elementos isolados (18 elementos / 21 links).
- `--hide-one-sided` — oculta links não confirmados mantendo os elementos (45 elementos / 21 links).
- `--exclude-stale` — remove elementos/links com `last_seen` vazio (30 elementos / 38 links).
- `--include-nic` — expande os 69 NICs individuais no lugar dos clusters de endpoint (109 / 119; mapa 8000×6000).
- `--include-all` — expande EDD e NICs individualmente (173 / 185; mapa 8000×6000).
- `--link-ports` — inclui resumo de enlaces/velocidade no label dos links.
- `--size LARGURAxALTURA`, `--map-name NOME`, `--topology`, `--template`, `--out`, `--check-only`.

O YAML deve ser importado manualmente no Zabbix 7.0.32 em **Data collection → Maps → Import**; a importação
na UI/instância 7.0.32 não é automatizada (sem API). A validação offline cobre versão, schema, imagens PNG
reembutidas, ids únicos, ícones resolvidos, grid/limites/sobreposição, links e labels sem macros de host.
Elementos de host (`elementtype '0'`) e nomeação explícita de hosts (`--hosts`/`--host-map`) ficam para a
próxima fase; a v1 não infere hosts automaticamente.

Requisitos: Python 3.9+, PyYAML (para `export_zabbix_map.py`) e (opcional, para renderizar o `.dot`) Graphviz
(`dot`). O `index.html` é gerado pelo próprio `parse_lldp.py`; para regerar só a interface a partir de um
`topology.json` existente:

```bash
python3 build_web.py out/topology.json --out out/index.html
```

Os fontes da interface ficam em `web/` (`template.html`, `app.css`, `app_01_core.js`, `app_02_render.js`,
`app_03_panel.js`, `app_04_ui.js`), inlinados pelo `build_web.py`.

## Arquivos gerados

| Arquivo | Conteúdo |
|---|---|
| `out/index.html` | **Mapa interativo** (arquivo único, offline) — abra no navegador |
| `out/map_all.png` / `out/map_all.svg` | **Mapa único L2 (LLDP)** com a rede principal, grupo EDD resumido e endpoints |
| `out/map_all.dot` | Fonte Graphviz do mapa (editável) |
| `out/REPORT.md` | Relatório em Markdown: dispositivos, enlaces, IRF, endpoints e EDD |
| `out/topology.json` | Topologia completa (dispositivos, enlaces, `servers_guess`, `collected_at` e `last_seen` por item) |
| `out/devices.csv` / `out/links.csv` | Tabelas para Excel / planilha |
| `out/zbx_map_lldp_core.yaml` | Mapa Zabbix 7.0 novo (`Mapa L2 LLDP JVE`), gerado por `export_zabbix_map.py` |

## Observações sobre a amostra

- Saídas da coleta atual: Q9, M13 e Q13 (`raw_lldp.txt`) + Q02-01/02, J02, M13/Q13 (recoleta), T28/T25 A1/B1/A2/B2, J11, T28-DM4100 e T25-DM4100 (`novos_lldp.txt`). Coletas anteriores (P01, EDGE01-A, Q12, F13, PE01 e vizinhos externos) estão preservadas em `out/topology.json`; o merge não destrutivo mantém esses coletores antigos (com `last_seen` anterior) mesmo rodando o pipeline só com os dois arquivos atuais.
- O PE01 foi coletado com `display lldp neighbor` (resumido): não traz descrição dos vizinhos nem velocidade das portas.
- O Q12 aparece na recoleta do Q13 como Datacom DM4270 (`70cd-9156-43aa`); os 2 links Q12↔Q13 ficaram confirmados.
- A coleta usa 4 formatos: Huawei resumido (`display lldp neighbor`), Comware verbose, Comware `show lldp neighbors detail` (`lldp neighbors <porta>`) e Datacom/DCN `show lldp neighbor detail` (`Ethernet 1/x list of N neighbor(s)`).
- O grupo **EDD** reúne os 65 equipamentos de cliente vistos de um lado só (`EDD-*`, `DM4100-*`, `DM4370-*`, `DmSwitch 2104G2`, `HOTEL-*`, `SW2104-*`, `SW2301-*`, `unknown:f8b1-566d-f142`). Eles estão resumidos no diagrama por padrão e completos nas tabelas/CSV/JSON.
- `sw-dm-ciser_avato` não tem System description no LLDP: aparece como equipamento identificado sem modelo/fabricante.
- Agrupamentos: `SRV01`–`SRV21` (Q9, NICs Broadcom), `SRV22`–`SRV26` (Q12, NICs Broadcom), `SRV27`–`SRV28` (T25, ConnectX-6 Dx), `EP01`–`EP06` (F13: iLO/ALOM, DCBX, Emulex, AP) e `EP07`–`EP22` (J11: 16 HPE ProLiant Server). Confirme no inventário antes de usar como verdade.
- `raw_lldp.txt` e `novos_lldp.txt` preservam o texto original colado, incluindo prompts `<HOST>` / `<HOST>#`.

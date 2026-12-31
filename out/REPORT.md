# Mapa da rede — LLDP

Fonte: `raw_lldp.txt + novos_lldp.txt`

Mapa interativo (HTML único, funciona offline): `index.html` — abra no navegador ou sirva a pasta com `python3 -m http.server 8000 --directory out`.

Mapa único estático: `map_all.svg` (vetorial) / `map_all.png`.

Última coleta (execução): `2026-12-30 16:17:53`. Campos `last_seen` em `topology.json` indicam quando cada dispositivo/enlace foi visto pela última vez.

Grupo **EDD (endpoints de clientes)**: 65 equipamentos resumidos no diagrama; detalhes completos nas tabelas abaixo e em `devices.csv`.

## Entradas processadas

| Dispositivo (prompt) | Formato detectado | Registros | Coletado em |
|---|---|---|---|
| JVE-TOR-Q9 | huawei-short | 46 | 2026-12-30 16:17:53 |
| JVE-DC-M13-TOR-STK-01 | comware-verbose | 36 | 2026-12-30 16:17:53 |
| JVE-DC-Q13-TOR-STK-01 | comware-verbose | 16 | 2026-12-30 16:17:53 |
| JVE-DC-F13-TOR-STK-01 | comware-verbose | 20 | — |
| JVE-DC-HUAWEI-PE01 | huawei-short | 21 | — |
| JVE-DC-HUAWEI-P01 | huawei-short | 8 | — |
| JVE-DC-HUAWEI-EDGE01-A | huawei-short | 3 | — |
| JVE-DC-Q12-TOR-01 | comware-detail | 7 | — |
| JVE-DC-Q02-TOR-STK-02 | comware-verbose | 4 | 2026-12-30 16:17:53 |
| JVE-DC-Q02-TOR-STK-01 | comware-verbose | 6 | 2026-12-30 16:17:53 |
| JVE-DC-J02-TOR-01 | dcn-detail | 5 | 2026-12-30 16:17:53 |
| JVE-DC-T28-DM4270-A1 | comware-detail | 10 | 2026-12-30 16:17:53 |
| JVE-DC-T25-DM4270-B1 | comware-detail | 10 | 2026-12-30 16:17:53 |
| JVE-DC-T28-DM4270-A2 | comware-detail | 36 | 2026-12-30 16:17:53 |
| JVE-DC-T25-DM4270-B2 | comware-detail | 35 | 2026-12-30 16:17:53 |
| JVE-DC-J11-TOR-STK-01 | huawei-short | 20 | 2026-12-30 16:17:53 |
| JVE-DC-T28-DM4100-A | dcn-detail | 6 | 2026-12-30 16:17:53 |
| JVE-DC-T25-DM4100-B | dcn-detail | 2 | 2026-12-30 16:17:53 |

## Dispositivos de rede

| Dispositivo | Tipo | Vendor | Modelo | IP(s) gerência | Chassis ID | Visto no LLDP de | Última coleta |
|---|---|---|---|---|---|---|---|
| JVE-TOR-Q9 | switch | Huawei | S6730-H48X6C | 192.168.1.253 | 5cc0-a0da-db50 | PE01, M13 | 2026-12-30 16:17:53 |
| JVE-DC-M13-TOR-STK-01 | switch | HPE | FF 5700-32XGT-8XG-2QSFP+ | 10.17.0.250, 172.17.0.205 | 943f-c207-12ed | F13, Q13, T25, T28, Q9 | 2026-12-30 16:17:53 |
| JVE-DC-Q13-TOR-STK-01 | switch | HPE | FF 5700-32XGT-8XG-2QSFP+ | 10.17.0.251, 172.17.0.204 | 4cae-a3b3-3cfb, 4c:ae:a3:b3:3c:fb | M13, Q12 | 2026-12-30 16:17:53 |
| JVE-DC-F13-TOR-STK-01 | switch | HPE | FF 5700-32XGT-8XG-2QSFP+ | 10.17.0.249 | ec9b-8bf7-27c3 | M13 | 2026-12-30 16:17:53 |
| JVE-DC-HUAWEI-PE01 | switch | Huawei | S6720-54C-EI-48S-DC | 168.227.238.1 | e0cc-7a33-4d20 | EDGE01-A, P01, T25, T28, Q9 | 2026-12-30 16:17:53 |
| FortiGate-100F-cPanel | firewall | Fortinet | FortiGate-100F | 168.227.239.18 | 38c0-eae9-b8dc | Q9 | 2026-12-30 16:17:53 |
| SW-HPE5520HI-IRF | switch | HPE | 5520 24G 4SFP+ HI Swch R8M25A | 10.17.0.120 | 303f-bb36-8420 | M13 | 2026-12-30 16:17:53 |
| JVE-DC-T28-DM4270-A1 | switch | Datacom | DM4270 | — | 70cd-912c-7317 | PE01, J02, M13, Q02-01, T25, T28-DM4100, T28-A2 | 2026-12-30 16:17:53 |
| JVE-DC-T25-DM4270-B1 | switch | Datacom | DM4270 | — | 70cd-912c-8e61 | PE01, M13, Q02-01, T25-DM4100, T25-B2, T28 | 2026-12-30 16:17:53 |
| SW-FARM | switch | HPE | A5500-24G EI | 10.17.0.1 | 7848-5916-afa0 | F13 | — |
| JVE-DC-HUAWEI-EDGE01-A | router | Huawei | NetEngine 8000 F1A-8H20Q | 10.180.59.1 | 6881-e0f4-d04c | PE01, T28-DM4100 | 2026-12-30 16:17:53 |
| ij-router-avato | router | MikroTik | RB5009UG+S+ (RouterOS 7.18.2) | — | 789a-18e9-d58f | PE01 | — |
| sw-dm-ciser_avato | unknown |  |  | — | 1881-ed04-4f7e | PE01 | — |
| FGT200F-APPLICATION-JVE-MASTER.brasiltecpar.com.br | firewall | Fortinet | FortiGate-200F | — | 38c0-ea4e-574c | PE01 | — |
| CORE_NEOGRID | switch | HPE | 5130 24G 4SFP+ EI BR | — | 6451-06d3-1fba | PE01 | — |
| JVE-DC-HUAWEI-P01 | switch | Huawei | S6730-H48X6C | 10.69.69.1 | a4bd-c429-8510 | PE01 | — |
| JVE-DC-HUAWEI-EDGE02-B | router | Huawei | NetEngine 8000 F1A-8H20Q | 177.67.88.64 | c89f-1a55-11ec | EDGE01-A, PE01 | — |
| JSPSA250211 | switch | Datacom | DM4270 | — | 1881-ed35-a647 | PE01 | — |
| JSPSA250210 | switch | Datacom | DM4270 | — | 1881-ed2d-c94f | PE01 | — |
| CISSWDELL02 | switch | Dell | S5224F-ON | 169.254.100.2 | c45a-b183-5405 | PE01 | — |
| FGT200F-APPLICATION-JVE-SLAVE.brasiltecpar.com.br | firewall | Fortinet | FortiGate-200F | — | 38c0-ea4e-4a2c | PE01 | — |
| JVE-DC-Q12-TOR-01 | switch | Datacom | DM4270 | — | 70cd-9156-43aa | Q13 | 2026-12-30 16:17:53 |
| SWAG-JVE45 | switch | Datacom | DM4100 | — | 0004-dfc2-349f | P01 | — |
| sw01.jve.w8telecom | switch | Huawei | S6730-H48X6C | 10.201.1.63 | 642c-ac86-8cd0 | P01 | — |
| FW-FORTIGATE-JVE-VPN.brasiltecpar.com.br | firewall | Fortinet | FortiGate-400E | 172.20.71.34, 192.168.200.135 | e023-ffae-cdc7 | P01 | — |
| sw-core-jve_dc-avato | switch | Huawei | S6730-H48X6C | 172.23.64.250 | c444-7dc8-0d20 | P01 | — |
| JVE-DC-T28-DM4100-A | switch | Datacom | DM4100 | — | 0004-df66-9770 | EDGE01-A, T28 | 2026-12-30 16:17:53 |
| JVE-DC-Q02-TOR-STK-02 | switch | HPE | 5130-24G-4SFP+ EI Brazil | 10.180.57.18, 172.31.192.15 | 480f-cfd3-1b31 | Q02-01 | 2026-12-30 16:17:53 |
| JVE-DC-Q02-TOR-STK-01 | switch | HPE | 5130-24G-4SFP+ EI Brazil | 10.180.57.13, 172.31.192.14 | 480f-cfd3-c8a1 | Q02-02, T25, T28 | 2026-12-30 16:17:53 |
| JVE-DC-J02-TOR-01 | switch | Datacom | DM4100 | — | 0004-df69-841a | T28 | 2026-12-30 16:17:53 |
| JVE-DC-T28-DM4270-A2 | switch | Datacom | DM4270 | — | 70cd-91e2-c960 | J11, T28 | 2026-12-30 16:17:53 |
| JVE-DC-T25-DM4270-B2 | switch | Datacom | DM4270 | — | 70cd-91e2-e60d | T25 | 2026-12-30 16:17:53 |
| JVE-DC-J11-TOR-STK-01 | switch | Huawei | CloudEngine S6750-H | — | 9490-10a6-e541 | T28-A2 | 2026-12-30 16:17:53 |
| JVE-DC-T25-DM4100-B | switch | Datacom | DM4100 | — | 0004-df64-cbd4 | T25 | 2026-12-30 16:17:53 |
| FORTIGATE_A | firewall | Fortinet | FortiGate-60F | 177.67.90.122, 192.168.254.1 | 0401-a1eb-7e6a | J02 | 2026-12-30 16:17:53 |
| FORTIGATE_B | firewall | Fortinet | FortiGate-60F | — | 0401-a1eb-3522 | J02 | 2026-12-30 16:17:53 |
| AVT-DC-BECOMEX-JVE | switch | Huawei | S6730-H48X6C | 10.18.0.14 | 7cd9-a037-ed60 | T25-DM4100, T25, T28-DM4100, T28 | 2026-12-30 16:17:53 |
| EDD-MILIUM-000.613 | switch | Datacom | DmSwitch 2104G2 | — | 0004-dfc5-a382 | T25-B2, T28-A2 | 2026-12-30 16:17:53 |
| EDD-ASCENSUS-MATRIZ-000.323 | switch | Datacom | DmSwitch 2104G2 | — | 0004-dfc8-ad4d | T28-A2 | 2026-12-30 16:17:53 |
| EDD-AYMORE_PALHARES-000.505 | switch | Datacom | DmSwitch 2104G2 | — | 0004-dfb7-65a2 | T28-A2 | 2026-12-30 16:17:53 |
| EDD-TELEBRAS-000.000 | switch | Datacom | DmSwitch 2104G2 | — | 0004-df1f-a289 | T28-A2 | 2026-12-30 16:17:53 |
| EDD-CMDI-000.289 | switch | Datacom | DmSwitch 2104G2 | — | 70cd-9168-9faf | T28-A2 | 2026-12-30 16:17:53 |
| EDD-SARDAGNA-000.651 | switch | Datacom | DmSwitch 2104G2 | — | 70cd-9129-ceb6 | T28-A2 | 2026-12-30 16:17:53 |
| DM4370-NG-INFO | switch | Datacom | DM4370 | — | 0004-df2f-2163 | T28-A2 | 2026-12-30 16:17:53 |
| EDD-ABP_CONTABIL-TAG4GK2IYX56 | switch | Datacom | DM4370 | — | 0004-df2f-30dd | T28-A2 | 2026-12-30 16:17:53 |
| EDD-NEODC-DEPOSITO-000.055 | switch | Datacom | DmSwitch 2104G2 | — | 70cd-91a1-1e9b | T28-A2 | 2026-12-30 16:17:53 |
| EDD-UNIMED-ANITTA-000.058 | switch | Datacom | DmSwitch 2104G2 | — | 0004-df1f-a262 | T28-A2 | 2026-12-30 16:17:53 |
| EDD-DIMEDPANVEL_GARTEN-000.211 | switch | Datacom | DmSwitch 2104G2 | — | 0004-df6e-e904 | T28-A2 | 2026-12-30 16:17:53 |
| EDD-EMBRACO-000.634 | switch | Datacom | DmSwitch 2104G2 | — | 0004-df6e-e945 | T25-B2, T28-A2 | 2026-12-30 16:17:53 |
| EDD-CLAMED1GB-000.611 | switch | Datacom | DmSwitch 2104G2 | — | 70cd-9107-cb54 | T28-A2 | 2026-12-30 16:17:53 |
| EDD-URBANO-000.000 | switch | Datacom | DmSwitch 2104G2 | — | 70cd-91a1-1b74 | T28-A2 | 2026-12-30 16:17:53 |
| DM4100-TMT2-000.002 | switch | Datacom | DM4100 | — | 70cd-91ce-7f3f | T28-A2 | 2026-12-30 16:17:53 |
| DM4370-KRONA-000-116 | switch | Datacom | DM4370 | — | 0004-df2f-2867 | T28-A2 | 2026-12-30 16:17:53 |
| DM4100-OPENTECH-011 | switch | Datacom | DM4100 | — | 70cd-91e7-2d03 | T28-A2 | 2026-12-30 16:17:53 |
| DM4370-ALT-TAGUPFWE018D | switch | Datacom | DM4370 | — | 0004-df2f-22ad | T28-A2 | 2026-12-30 16:17:53 |
| EDD-DIMEDPANVEL_OTTO-TAG4DULS73FT-000.054 | switch | Datacom | DmSwitch 2104G2 | — | 0004-df1f-a22e | T28-A2 | 2026-12-30 16:17:53 |
| EDD-IBRASCAN_NEOGRID-000.000 | switch | Datacom | DmSwitch 2104G2 | — | 0004-df1f-b852 | T28-A2 | 2026-12-30 16:17:53 |
| SW2104-KRESS-StANTONIO-003 | switch | Datacom | DmSwitch 2104G2 | — | 0004-dfc5-9ed6 | T28-A2 | 2026-12-30 16:17:53 |
| EDD-ALT_CELESC-000.000 | switch | Datacom | DmSwitch 2104G2 | — | 0004-dfc7-7a17 | T28-A2 | 2026-12-30 16:17:53 |
| DM4370-ALT-CINDACTA-TAG9I05HLQ1V | switch | Datacom | DM4370 | — | 0004-df2f-2701 | T28-A2 | 2026-12-30 16:17:53 |
| EDD-GLOBAL-FILIAL-000.356 | switch | Datacom | DmSwitch 2104G2 | — | 0004-dfca-c815 | T28-A2 | 2026-12-30 16:17:53 |
| SW2301-SERCOMPE-000388 | switch | Datacom | DM2301 | — | 0004-dfca-8fe8 | T25-B2, T28-A2 | 2026-12-30 16:17:53 |
| EDD-PANVEL_ALBANO_SCHMIDT-000.000 | switch | Datacom | DmSwitch 2104G2 | — | 0004-df28-df72 | T28-A2 | 2026-12-30 16:17:53 |
| EDD-NEUROVIE_ATVMED-000.717 | switch | Datacom | DmSwitch 2104G2 | — | 70cd-91a1-03c4 | T28-A2 | 2026-12-30 16:17:53 |
| EDD-TESTE-14426047 | switch | Datacom | DmSwitch 2104G2 | — | 0004-dfc7-5c49 | T28-A2 | 2026-12-30 16:17:53 |
| EDD-BOMBEIROS-DONAFRANCISCA-000.301 | switch | Datacom | DmSwitch 2104G2 | — | 0004-dfc7-3600 | T28-A2 | 2026-12-30 16:17:53 |
| EDD-QUIMIDROL-JOAOCOLIN-000.254 | switch | Datacom | DmSwitch 2104G2 | — | 0004-dfc2-4ae1 | T28-A2 | 2026-12-30 16:17:53 |
| EDD-QUIMIDROL-DF-000.041 | switch | Datacom | DmSwitch 2104G2 | — | 0004-df1f-a1b9 | T28-A2 | 2026-12-30 16:17:53 |
| EDD-LEVEL3-WHIRLPOOL-000.561 | switch | Datacom | DmSwitch 2104G2 | — | 0004-df28-dd93 | T28-A2 | 2026-12-30 16:17:53 |
| EDD-SADALLA-FILIAL-619 | switch | Datacom | DmSwitch 2104G2 | — | 70cd-9107-cff9 | T28-A2 | 2026-12-30 16:17:53 |
| EDD-KRONA-VIQUA-000.000 | switch | Datacom | DM4100 | — | 70cd-91e7-2cc7 | T25-B2, T28-A2 | 2026-12-30 16:17:53 |
| EDD-ASCENSUS-MISSISSIPPI-000.257 | switch | Datacom | DM2106 | — | 0004-dfc2-5eb1 | T25-B2 | 2026-12-30 16:17:53 |
| EDD-LEPPER-MATRIZ-000.612 | switch | Datacom | DmSwitch 2104G2 | — | 70cd-9107-cac5 | T25-B2 | 2026-12-30 16:17:53 |
| EDD-EXPOVILLE-000.094 | switch | Datacom | DmSwitch 2104G2 | — | 0004-df1f-b5e2 | T25-B2 | 2026-12-30 16:17:53 |
| EDD-ARMAZEN-000.073 | switch | Datacom | DmSwitch 2104G2 | — | 0004-df1f-a3a7 | T25-B2 | 2026-12-30 16:17:53 |
| EDD-ANAGE-BLUMENAU-000.071 | switch | Datacom | DmSwitch 2104G2 | — | 70cd-91a1-1bcf | T25-B2 | 2026-12-30 16:17:53 |
| HOTEL-ALVEN-TAGPG8QSEO5X | switch | Datacom | DM4370 | — | 0004-df2f-2cc5 | T25-B2 | 2026-12-30 16:17:53 |
| DM4370-ITAPOA-TAGI0GKOCYS7 | switch | Datacom | DM4370 | — | 0004-df2f-27d7 | T25-B2 | 2026-12-30 16:17:53 |
| EDD-SUPERMERCADOPOVO-JARIVATUBA-000.506 | switch | Datacom | DmSwitch 2104G2 | — | 0004-dfb7-6b04 | T25-B2 | 2026-12-30 16:17:53 |
| EDD-HACASA-SANSCLUB-000 | switch | Datacom | DmSwitch 2104G2 | — | 0004-dfc7-644c | T25-B2 | 2026-12-30 16:17:53 |
| EDD-DIMEDPANVEL_PARANA-000.190 | switch | Datacom | DmSwitch 2104G2 | — | 0004-df6d-13d5 | T25-B2 | 2026-12-30 16:17:53 |
| EDD-DOHLER-1-000.229 | switch | Datacom | DmSwitch 2104G2 | — | 0004-dfc1-0217 | T25-B2 | 2026-12-30 16:17:53 |
| EDD-CLAMED-000.610 | switch | Datacom | DmSwitch 2104G2 | — | 70cd-9107-cb6e | T25-B2 | 2026-12-30 16:17:53 |
| EDD-UNIMED_GERMANO_STEIN-TAG6N15Z49X0 | switch | Datacom | DmSwitch 2104G2 | — | 0004-df1f-9555 | T25-B2 | 2026-12-30 16:17:53 |
| DM4100-TMT-000.110 | switch | Datacom | DM4100 | — | 0004-df62-daed | T25-B2 | 2026-12-30 16:17:53 |
| DM4370_KRONA_000-115 | switch | Datacom | DM4370 | — | 0004-df2f-27ed | T25-B2 | 2026-12-30 16:17:53 |
| DM4100-OPENTECH-000-153 | switch | Datacom | DM4100 | — | 0004-df63-7673 | T25-B2 | 2026-12-30 16:17:53 |
| DM4370-CLAMED-LOG-TAGPI46QE8T5 | switch | Datacom | DM4370 | — | 70cd-910a-b6ee | T25-B2 | 2026-12-30 16:17:53 |
| EDD-PETROCUYO-000.318 | switch | Datacom | DmSwitch 2104G2 | — | 0004-dfc8-5236 | T25-B2 | 2026-12-30 16:17:53 |
| EDD-MAP-EDNEOGRID-000.644 | switch | Datacom | DmSwitch 2104G2 | — | 70cd-9129-cf11 | T25-B2 | 2026-12-30 16:17:53 |
| EDD-JAV1-000.329 | switch | Datacom | DmSwitch 2104G2 | — | 0004-dfc7-d4a4 | T25-B2 | 2026-12-30 16:17:53 |
| EDD-ASAAS-000.308 | switch | Datacom | DmSwitch 2104G2 | — | 0004-dfc7-5b86 | T25-B2 | 2026-12-30 16:17:53 |
| DM4370-CMDI-IOT-TAG2NTIH813Z | switch | Datacom | DM4370 | — | 0004-df2f-21d1 | T25-B2 | 2026-12-30 16:17:53 |
| EDD-GLOBAL-QUINTINO-000.302 | switch | Datacom | DmSwitch 2104G2 | — | 0004-df6e-e8dd | T25-B2 | 2026-12-30 16:17:53 |
| EDD-METRONORTE-TENENTE-000.207 | switch | Datacom | DmSwitch 2104G2 | — | 0004-df6e-ea22 | T25-B2 | 2026-12-30 16:17:53 |
| EDD-KGMOTOS-000.362 | switch | Datacom | DM2106 | — | 0004-dfc8-699c | T25-B2 | 2026-12-30 16:17:53 |
| EDD-TIMKEN-FILIAL-000.709 | switch | Datacom | DmSwitch 2104G2 | — | 70cd-91a1-1d2f | T25-B2 | 2026-12-30 16:17:53 |
| EDD-TOYOVILLENOVO-000.000 | switch | Datacom | DmSwitch 2104G2 | — | 0004-df1f-a332 | T25-B2 | 2026-12-30 16:17:53 |
| EDD-CLAMED-PERINI-000.042 | switch | Datacom | DmSwitch 2104G2 | — | 0004-df1f-a1e0 | T25-B2 | 2026-12-30 16:17:53 |
| EDD-TRJ-000.361 | switch | Datacom | DmSwitch 2104G2 | — | 70cd-9108-8c38 | T25-B2 | 2026-12-30 16:17:53 |
| EDD-SCHEMES-000.648 | switch | Datacom | DmSwitch 2104G2 | — | 70cd-9129-c961 | T25-B2 | 2026-12-30 16:17:53 |
| CTSVS0003M | router | MikroTik | RouterOS (RouterOS 6.49.18) | 10.100.33.254, 131.161.43.190, 192.168.254.254 | 0050-5601-001c | J11 | 2026-12-30 16:17:53 |
| unknown:f8b1-566d-f142 | unknown |  |  | — | f8b1-566d-f142 | T28-DM4100 | 2026-12-30 16:17:53 |
| ARUBA-STK-DC | switch | HPE | JL075A 3810M-16SFP | 10.254.254.2 | b8d4-e751-79e5 | T28-DM4100 | 2026-12-30 16:17:53 |

## Enlaces entre dispositivos de rede

| A | B | Portas (A ↔ B) | Vel. | Status | LAG |
|---|---|---|---|---|---|
| PE01 | Q9 | XGE1/0/30 ↔ XGE0/0/10 · 10G<br>XGE1/0/31 ↔ XGE0/0/11 · 10G<br>XGE0/0/30 ↔ XGE1/0/10 · 10G<br>XGE0/0/31 ↔ XGE1/0/11 · 10G | 10G | bidirecional | LAG: PE01 id 60 · Q9 id 60 |
| FortiGate-100F | Q9 | CPANEL-MAIL-02 ↔ XGE1/0/3 | — | um lado | — |
| M13 | Q9 | 10GE1/0/34 ↔ XGE1/0/12 · 10G | 10G | bidirecional | — |
| M13 | SW5520 | 10GE1/0/29 ↔ GE2/0/24 · 1G<br>10GE2/0/31 ↔ GE1/0/24 · 1G | 1G | um lado | LAG: SW5520 id 637 |
| M13 | Q13 | 10GE1/0/33 ↔ 10GE2/0/33 · 10G<br>10GE2/0/33 ↔ 10GE1/0/33 · 10G<br>10GE2/0/34 ↔ 10GE2/0/34 · 10G | 10G | bidirecional | LAG: Q13 id 26767 · M13 id 26770 |
| M13 | T28 | 10GE1/0/35 ↔ 10GE1/1/2<br>10GE2/0/35 ↔ 10GE1/1/4 | — | bidirecional | — |
| M13 | T25 | 10GE1/0/36 ↔ 10GE1/1/2<br>10GE2/0/36 ↔ 10GE1/1/4 | — | bidirecional | — |
| F13 | M13 | 10GE1/0/37 ↔ 10GE1/0/37 · 10G<br>10GE1/0/38 ↔ 10GE1/0/38 · 10G<br>10GE2/0/37 ↔ 10GE2/0/37 · 10G<br>10GE2/0/38 ↔ 10GE2/0/38 · 10G | 10G | bidirecional | LAG: F13 id 26775 · M13 id 26775 |
| F13 | SW-FARM | 10GE1/0/9 ↔ GE1/0/25 · 1G<br>10GE1/0/10 ↔ GE1/0/26 · 1G<br>10GE2/0/9 ↔ GE2/0/25 · 1G<br>10GE2/0/10 ↔ GE2/0/26 · 1G | 1G | um lado | LAG: SW-FARM id 25/26/56/57 |
| EDGE01-A | PE01 | GE0/1/0 ↔ XGE0/0/1 · 10G | 10G | bidirecional | LAG: EDGE01-A id 2 · PE01 id 1 |
| PE01 | ij-router-avato | XGE0/0/3 ↔ sfp-sfpplus1-AVATO<br>XGE0/0/3 ↔ vlan2249-Jave | — | um lado | — |
| PE01 | sw-dm-ciser_avato | XGE0/0/6 ↔ Ethernet1/0/26 | — | um lado | — |
| FGT200F-MASTER | PE01 | x3 ↔ XGE0/0/13<br>x4 ↔ XGE0/0/14 | — | um lado | LAG: FGT200F-MASTER id 13/14 |
| CORE_NEOGRID | PE01 | GE2/0/17 ↔ XGE0/0/39 · 1G | 1G | um lado | — |
| P01 | PE01 | XGE0/0/43 ↔ XGE0/0/44 · 10G<br>XGE0/0/42 ↔ XGE1/0/44 · 10G | 10G | bidirecional | LAG: P01 id 30 · PE01 id 30 |
| PE01 | T28 | 40GE0/0/2 ↔ 100GE1/1/4 | — | bidirecional | — |
| EDGE02-B | PE01 | GE0/1/0 ↔ XGE1/0/1 · 10G | 10G | um lado | LAG: EDGE02-B id 2 |
| JSPSA250211 | PE01 | 10GE-1/1/37 ↔ XGE1/0/4 | — | um lado | — |
| JSPSA250210 | PE01 | 10GE-1/1/38 ↔ XGE1/0/6 | — | um lado | — |
| CISSWDELL02 | PE01 | ethernet1/1/22:1 ↔ XGE1/0/7 · 40G | 40G | um lado | — |
| FGT200F-SLAVE | PE01 | x3 ↔ XGE1/0/13<br>x4 ↔ XGE1/0/14 | — | um lado | LAG: FGT200F-SLAVE id 13/14 |
| PE01 | T25 | 40GE1/0/2 ↔ 100GE1/1/4 | — | bidirecional | — |
| P01 | SWAG-JVE45 | XGE0/0/10 ↔ eth-1/7 · 1G | 1G | um lado | — |
| P01 | sw01.jve.w8telecom | XGE0/0/16 ↔ XGE0/0/16 · 10G | 10G | um lado | — |
| FW-FORTIGATE-VPN | P01 | port24 ↔ XGE0/0/20<br>port26 ↔ XGE0/0/35 | — | um lado | LAG: FW-FORTIGATE-VPN id 26/28 |
| P01 | sw-core-jve_dc-avato | XGE0/0/48 ↔ XGE0/0/15 · 10G<br>40GE0/0/6 ↔ 100GE0/0/6 · 40G | 10G/40G | um lado | LAG: sw-core-jve_dc-avato id 0 |
| EDGE01-A | T28-DM4100 | GE0/0/0 ↔ Port12 · 1G<br>GE0/0/0 ↔ Eth1/13 | 1G | um lado | — |
| EDGE01-A | EDGE02-B | GE0/1/2 ↔ GE0/1/2 · 10G | 10G | um lado | LAG: EDGE02-B id 1 |
| Q12 | Q13 | 10GE1/1/1 ↔ 10GE2/0/39<br>10GE1/1/2 ↔ 10GE2/0/38 | — | bidirecional | — |
| Q02-01 | Q02-02 | 10GE1/0/25 ↔ 10GE1/0/25 · 10G<br>10GE2/0/25 ↔ 10GE2/0/25 · 10G | 10G | bidirecional | LAG: Q02-01 id 25/90 · Q02-02 id 25/90 |
| Q02-01 | T28 | 10GE1/0/27 ↔ 10GE1/1/1 | — | bidirecional | — |
| Q02-01 | T25 | 10GE2/0/27 ↔ 10GE1/1/1 | — | bidirecional | — |
| FORTIGATE_A | J02 | Link-Avato ↔ Eth1/17<br>LAN ↔ Eth1/19 | — | um lado | — |
| FORTIGATE_B | J02 | Link-Avato ↔ Eth1/23<br>LAN ↔ Eth1/24 | — | um lado | — |
| J02 | T28 | Eth1/27 ↔ 10GE1/1/13 | — | bidirecional | — |
| T28 | T28-A2 | 100GE1/1/1 ↔ 100GE1/1/1 | — | bidirecional | — |
| T25 | T28 | 100GE1/1/2 ↔ 100GE1/1/2 | — | bidirecional | — |
| T28-DM4100 | T28 | Eth1/26 ↔ 10GE1/1/14<br>Eth2/26 ↔ 10GE1/1/6 | — | bidirecional | — |
| AVT-DC-BECOMEX-JVE | T28 | XGE1/0/10 ↔ 10GE1/1/5 | — | um lado | — |
| T25 | T25-B2 | 100GE1/1/1 ↔ 100GE1/1/1 | — | bidirecional | — |
| AVT-DC-BECOMEX-JVE | T25 | XGE0/0/10 ↔ 10GE1/1/5 | — | um lado | — |
| T25-DM4100 | T25 | Eth1/26 ↔ 10GE1/1/6 | — | bidirecional | — |
| J11 | T28-A2 | 100GE1/0/1 ↔ 100GE1/1/6 | — | bidirecional | — |
| EDD-MILIUM-000.613 | T28-A2 | Port4 ↔ 10GE1/1/1 | — | um lado | — |
| EDD-ASCENSUS-MATRIZ-000.323 | T28-A2 | Port4 ↔ 10GE1/1/10 | — | um lado | — |
| EDD-AYMORE_PALHARES-000.505 | T28-A2 | Port4 ↔ 10GE1/1/11 | — | um lado | — |
| EDD-TELEBRAS-000.000 | T28-A2 | Port2 ↔ 10GE1/1/12 | — | um lado | — |
| EDD-CMDI-000.289 | T28-A2 | Port4 ↔ 10GE1/1/13 | — | um lado | — |
| EDD-SARDAGNA-000.651 | T28-A2 | Port4 ↔ 10GE1/1/14 | — | um lado | — |
| DM4370-NG-INFO | T28-A2 | 10GE1/1/4 ↔ 10GE1/1/15 | — | um lado | — |
| EDD-ABP_CONTABIL-TAG4GK2IYX56 | T28-A2 | 10GE1/1/2 ↔ 10GE1/1/16 | — | um lado | — |
| EDD-NEODC-DEPOSITO-000.055 | T28-A2 | Port4 ↔ 10GE1/1/19 | — | um lado | — |
| EDD-UNIMED-ANITTA-000.058 | T28-A2 | Port4 ↔ 10GE1/1/2 | — | um lado | — |
| EDD-DIMEDPANVEL_GARTEN-000.211 | T28-A2 | Port4 ↔ 10GE1/1/21 | — | um lado | — |
| EDD-EMBRACO-000.634 | T28-A2 | Port4 ↔ 10GE1/1/22 | — | um lado | — |
| EDD-CLAMED1GB-000.611 | T28-A2 | Port4 ↔ 10GE1/1/23 | — | um lado | — |
| EDD-URBANO-000.000 | T28-A2 | Port4 ↔ 10GE1/1/24 | — | um lado | — |
| DM4100-TMT2-000.002 | T28-A2 | eth-1/28 ↔ 10GE1/1/25 | — | um lado | — |
| DM4370-KRONA-000-116 | T28-A2 | 10GE1/1/2 ↔ 10GE1/1/27 | — | um lado | — |
| DM4100-OPENTECH-011 | T28-A2 | eth-1/28 ↔ 10GE1/1/28 | — | um lado | — |
| DM4370-ALT-TAGUPFWE018D | T28-A2 | 10GE1/1/2 ↔ 10GE1/1/3 | — | um lado | — |
| EDD-DIMEDPANVEL_OTTO-TAG4DULS73FT-000.054 | T28-A2 | Port4 ↔ 10GE1/1/31 | — | um lado | — |
| EDD-IBRASCAN_NEOGRID-000.000 | T28-A2 | Port4 ↔ 10GE1/1/32 | — | um lado | — |
| T28-A2 | SW2104-KRESS-StANTONIO-003 | 10GE1/1/33 ↔ Port4 | — | um lado | — |
| EDD-ALT_CELESC-000.000 | T28-A2 | Port4 ↔ 10GE1/1/34 | — | um lado | — |
| DM4370-ALT-CINDACTA-TAG9I05HLQ1V | T28-A2 | 10GE1/1/2 ↔ 10GE1/1/36 | — | um lado | — |
| EDD-GLOBAL-FILIAL-000.356 | T28-A2 | Port4 ↔ 10GE1/1/37 | — | um lado | — |
| T28-A2 | SW2301-SERCOMPE-000388 | 10GE1/1/39 ↔ 6 | — | um lado | — |
| EDD-PANVEL_ALBANO_SCHMIDT-000.000 | T28-A2 | Port4 ↔ 10GE1/1/4 | — | um lado | — |
| EDD-NEUROVIE_ATVMED-000.717 | T28-A2 | Port4 ↔ 10GE1/1/40 | — | um lado | — |
| EDD-TESTE-14426047 | T28-A2 | Port4 ↔ 10GE1/1/43 | — | um lado | — |
| EDD-BOMBEIROS-DONAFRANCISCA-000.301 | T28-A2 | Port4 ↔ 10GE1/1/44 | — | um lado | — |
| EDD-QUIMIDROL-JOAOCOLIN-000.254 | T28-A2 | Port4 ↔ 10GE1/1/5 | — | um lado | — |
| EDD-QUIMIDROL-DF-000.041 | T28-A2 | Port4 ↔ 10GE1/1/6 | — | um lado | — |
| EDD-LEVEL3-WHIRLPOOL-000.561 | T28-A2 | Port4 ↔ 10GE1/1/7 | — | um lado | — |
| EDD-SADALLA-FILIAL-619 | T28-A2 | Port4 ↔ 10GE1/1/8 | — | um lado | — |
| EDD-KRONA-VIQUA-000.000 | T28-A2 | eth-1/27 ↔ 10GE1/1/9 | — | um lado | — |
| EDD-MILIUM-000.613 | T25-B2 | Port2 ↔ 10GE1/1/1 | — | um lado | — |
| EDD-ASCENSUS-MISSISSIPPI-000.257 | T25-B2 | Port2 ↔ 10GE1/1/10 | — | um lado | — |
| EDD-LEPPER-MATRIZ-000.612 | T25-B2 | Port2 ↔ 10GE1/1/11 | — | um lado | — |
| EDD-EXPOVILLE-000.094 | T25-B2 | Port2 ↔ 10GE1/1/12 | — | um lado | — |
| EDD-ARMAZEN-000.073 | T25-B2 | Port2 ↔ 10GE1/1/13 | — | um lado | — |
| EDD-ANAGE-BLUMENAU-000.071 | T25-B2 | Port2 ↔ 10GE1/1/14 | — | um lado | — |
| HOTEL-ALVEN-TAGPG8QSEO5X | T25-B2 | 10GE1/1/2 ↔ 10GE1/1/15 | — | um lado | — |
| DM4370-ITAPOA-TAGI0GKOCYS7 | T25-B2 | 10GE1/1/4 ↔ 10GE1/1/16 | — | um lado | — |
| EDD-SUPERMERCADOPOVO-JARIVATUBA-000.506 | T25-B2 | Port2 ↔ 10GE1/1/17 | — | um lado | — |
| EDD-HACASA-SANSCLUB-000 | T25-B2 | Port2 ↔ 10GE1/1/19 | — | um lado | — |
| EDD-DIMEDPANVEL_PARANA-000.190 | T25-B2 | Port2 ↔ 10GE1/1/2 | — | um lado | — |
| EDD-DOHLER-1-000.229 | T25-B2 | Port2 ↔ 10GE1/1/21 | — | um lado | — |
| EDD-EMBRACO-000.634 | T25-B2 | Port2 ↔ 10GE1/1/22 | — | um lado | — |
| EDD-CLAMED-000.610 | T25-B2 | Port2 ↔ 10GE1/1/23 | — | um lado | — |
| EDD-UNIMED_GERMANO_STEIN-TAG6N15Z49X0 | T25-B2 | Port2 ↔ 10GE1/1/24 | — | um lado | — |
| DM4100-TMT-000.110 | T25-B2 | eth-1/27 ↔ 10GE1/1/25 | — | um lado | — |
| DM4370_KRONA_000-115 | T25-B2 | 10GE1/1/4 ↔ 10GE1/1/27 | — | um lado | — |
| DM4100-OPENTECH-000-153 | T25-B2 | Port26 ↔ 10GE1/1/28 | — | um lado | — |
| DM4370-CLAMED-LOG-TAGPI46QE8T5 | T25-B2 | 10GE1/1/4 ↔ 10GE1/1/3 | — | um lado | — |
| EDD-PETROCUYO-000.318 | T25-B2 | Port2 ↔ 10GE1/1/31 | — | um lado | — |
| EDD-MAP-EDNEOGRID-000.644 | T25-B2 | Port2 ↔ 10GE1/1/32 | — | um lado | — |
| EDD-JAV1-000.329 | T25-B2 | Port2 ↔ 10GE1/1/33 | — | um lado | — |
| EDD-ASAAS-000.308 | T25-B2 | Port2 ↔ 10GE1/1/34 | — | um lado | — |
| DM4370-CMDI-IOT-TAG2NTIH813Z | T25-B2 | 10GE1/1/4 ↔ 10GE1/1/36 | — | um lado | — |
| EDD-GLOBAL-QUINTINO-000.302 | T25-B2 | Port2 ↔ 10GE1/1/37 | — | um lado | — |
| T25-B2 | SW2301-SERCOMPE-000388 | 10GE1/1/39 ↔ 5 | — | um lado | — |
| EDD-METRONORTE-TENENTE-000.207 | T25-B2 | Port2 ↔ 10GE1/1/4 | — | um lado | — |
| EDD-KGMOTOS-000.362 | T25-B2 | Port2 ↔ 10GE1/1/40 | — | um lado | — |
| EDD-TIMKEN-FILIAL-000.709 | T25-B2 | Port2 ↔ 10GE1/1/44 | — | um lado | — |
| EDD-TOYOVILLENOVO-000.000 | T25-B2 | Port2 ↔ 10GE1/1/5 | — | um lado | — |
| EDD-CLAMED-PERINI-000.042 | T25-B2 | Port2 ↔ 10GE1/1/6 | — | um lado | — |
| EDD-TRJ-000.361 | T25-B2 | Port2 ↔ 10GE1/1/7 | — | um lado | — |
| EDD-SCHEMES-000.648 | T25-B2 | Port2 ↔ 10GE1/1/8 | — | um lado | — |
| EDD-KRONA-VIQUA-000.000 | T25-B2 | eth-1/28 ↔ 10GE1/1/9 | — | um lado | — |
| CTSVS0003M | J11 | ether1 ↔ 100GE2/0/8<br>ether2 ↔ 100GE2/0/8<br>ether3 ↔ 100GE2/0/8 | — | um lado | — |
| AVT-DC-BECOMEX-JVE | T28-DM4100 | XGE1/0/11 ↔ Eth1/4 | — | um lado | — |
| T28-DM4100 | Desc. f8b1-566d-f142 | Eth1/23 ↔ gi1/0/21 | — | um lado | — |
| ARUBA-STK-DC | T28-DM4100 | 111 ↔ Eth2/12 | — | um lado | — |
| AVT-DC-BECOMEX-JVE | T25-DM4100 | XGE0/0/11 ↔ Eth1/9 | — | um lado | — |

## Enlaces de stack / IRF (mesmo hostname)

| Dispositivo | Porta A | Porta B | Status |
|---|---|---|---|
| M13 | FortyGigE1/0/41 | FortyGigE2/0/41 | bidirecional |
| M13 | FortyGigE1/0/42 | FortyGigE2/0/42 | bidirecional |
| Q13 | FortyGigE1/0/41 | FortyGigE2/0/42 | bidirecional |
| Q13 | FortyGigE1/0/42 | FortyGigE2/0/41 | bidirecional |
| F13 | FortyGigE1/0/41 | FortyGigE2/0/42 | bidirecional |
| F13 | FortyGigE1/0/42 | FortyGigE2/0/41 | bidirecional |
| Q02-02 | Ten-GigabitEthernet1/0/28 | Ten-GigabitEthernet2/0/27 | bidirecional |
| Q02-01 | Ten-GigabitEthernet1/0/28 | Ten-GigabitEthernet2/0/28 | bidirecional |

## Endpoints (NICs, iLO/ALOM, NICs DCBX, Emulex e APs)

Total de portas de endpoint: **71**

| Subtipo | Modelo | Portas |
|---|---|---|
| nic | Broadcom M225p | 25 |
| alom | ProLiant Server | 16 |
| nic | Broadcom BCM57412 | 10 |
| nic | Broadcom BCM57412 OCP3 | 8 |
| alom | ProLiant DL360 Gen10 | 4 |
| dcbx |  | 2 |
| nic | Broadcom P225p | 2 |
| nic | ConnectX-6 Dx | 2 |
| ap | UAP-AC-Lite | 1 |
| emulex | OneConnect 10Gb | 1 |

Agrupamento heurístico em `topology.json` -> `servers_guess`:
NIC com MACs consecutivos (XOR 1) + mesmo modelo + mesmo peer = 1 grupo dual-port;
iLO/ALOM agrupado pelo Chassis ID (mesmo equipamento); demais = 1 porta cada.

| Ref. (peer) | Subtipo | MACs | Modelo | Portas no switch |
|---|---|---|---|---|
| SRV01 (Q9) [dual-port] | nic | 1423-f205-3918 + 1423-f205-3919 | Broadcom M225p | Q9:XGE1/0/17, Q9:XGE0/0/17 |
| SRV02 (Q9) [1 porta] | nic | 1423-f3f4-6ba0 | Broadcom P225p | Q9:XGE0/0/23 |
| SRV03 (Q9) [dual-port] | nic | 405b-7f6e-b900 + 405b-7f6e-b901 | Broadcom BCM57412 | Q9:XGE0/0/45, Q9:XGE0/0/46 |
| SRV04 (Q9) [dual-port] | nic | 405b-7f6f-47a0 + 405b-7f6f-47a1 | Broadcom BCM57412 | Q9:XGE1/0/45, Q9:XGE1/0/46 |
| SRV05 (Q9) [dual-port] | nic | 5c6f-69a1-2d48 + 5c6f-69a1-2d49 | Broadcom M225p | Q9:XGE0/0/20, Q9:XGE1/0/20 |
| SRV06 (Q9) [dual-port] | nic | 5c6f-69a1-2d7e + 5c6f-69a1-2d7f | Broadcom M225p | Q9:XGE0/0/21, Q9:XGE1/0/21 |
| SRV07 (Q9) [dual-port] | nic | 5c6f-69a1-3990 + 5c6f-69a1-3991 | Broadcom M225p | Q9:XGE0/0/22, Q9:XGE1/0/22 |
| SRV08 (Q9) [dual-port] | nic | 8416-0c15-805c + 8416-0c15-805d | Broadcom M225p | Q9:XGE0/0/30, Q9:XGE1/0/30 |
| SRV09 (Q9) [1 porta] | nic | 8416-0c16-00ae | Broadcom M225p | Q9:XGE1/0/23 |
| SRV10 (Q9) [dual-port] | nic | 8416-0c16-03ea + 8416-0c16-03eb | Broadcom M225p | Q9:XGE1/0/40, Q9:XGE0/0/40 |
| SRV11 (Q9) [dual-port] | nic | 8416-0c16-2310 + 8416-0c16-2311 | Broadcom M225p | Q9:XGE1/0/2, Q9:XGE0/0/2 |
| SRV12 (Q9) [dual-port] | nic | 8416-0c16-2b4a + 8416-0c16-2b4b | Broadcom M225p | Q9:XGE0/0/33, Q9:XGE1/0/33 |
| SRV13 (Q9) [dual-port] | nic | 8416-0c16-2b5c + 8416-0c16-2b5d | Broadcom M225p | Q9:XGE1/0/25, Q9:XGE1/0/24 |
| SRV14 (Q9) [dual-port] | nic | 8416-0c16-2dc0 + 8416-0c16-2dc1 | Broadcom M225p | Q9:XGE0/0/13, Q9:XGE1/0/13 |
| SRV15 (Q9) [dual-port] | nic | 8c84-741c-b0e0 + 8c84-741c-b0e1 | Broadcom BCM57412 | Q9:XGE0/0/28, Q9:XGE1/0/28 |
| SRV16 (Q9) [dual-port] | nic | 8c84-741d-6370 + 8c84-741d-6371 | Broadcom BCM57412 | Q9:XGE0/0/26, Q9:XGE1/0/26 |
| SRV17 (Q9) [dual-port] | nic | 8c84-741d-d680 + 8c84-741d-d681 | Broadcom BCM57412 | Q9:XGE0/0/27, Q9:XGE1/0/27 |
| SRV18 (Q9) [dual-port] | nic | 8c84-747e-b3b6 + 8c84-747e-b3b7 | Broadcom BCM57412 OCP3 | Q9:XGE1/0/5, Q9:XGE0/0/5 |
| SRV19 (Q9) [dual-port] | nic | 8c84-747e-c352 + 8c84-747e-c353 | Broadcom BCM57412 OCP3 | Q9:XGE1/0/6, Q9:XGE0/0/6 |
| SRV20 (Q9) [dual-port] | nic | 8c84-747e-c646 + 8c84-747e-c647 | Broadcom BCM57412 OCP3 | Q9:XGE1/0/7, Q9:XGE0/0/7 |
| SRV21 (Q9) [dual-port] | nic | 8c84-74a0-a626 + 8c84-74a0-a627 | Broadcom BCM57412 OCP3 | Q9:XGE1/0/47, Q9:XGE0/0/47 |
| EP01 (F13) [dual-port] | alom | 2067-7c05-a980 + 2067-7c05-a984 | ProLiant DL360 Gen10 | F13:10GE1/0/6, F13:10GE2/0/5 |
| EP02 (F13) [dual-port] | alom | 2067-7c05-aa00 + 2067-7c05-aa04 | ProLiant DL360 Gen10 | F13:10GE1/0/5, F13:10GE2/0/7 |
| EP03 (F13) [1 porta] | dcbx | 5ced-8c1d-c3d0 |  | F13:10GE1/0/8 |
| EP04 (F13) [1 porta] | dcbx | 5ced-8c1d-c3d4 |  | F13:10GE2/0/6 |
| EP05 (F13) [1 porta] | emulex | d4c9-ef75-27f1 | OneConnect 10Gb | F13:10GE2/0/21 |
| EP06 (F13) [1 porta] | ap | 245a-4c29-b827 | UAP-AC-Lite | F13:10GE1/0/11 |
| EP07 (J11) [1 porta] | alom | 88e9-a454-0324 | ProLiant Server | J11:100GE2/0/11 |
| EP08 (J11) [1 porta] | alom | 88e9-a454-2304 | ProLiant Server | J11:100GE2/0/8 |
| EP09 (J11) [1 porta] | alom | 88e9-a454-233c | ProLiant Server | J11:100GE2/0/26 |
| EP10 (J11) [1 porta] | alom | 88e9-a454-2350 | ProLiant Server | J11:100GE1/0/8 |
| EP11 (J11) [1 porta] | alom | 88e9-a454-235c | ProLiant Server | J11:100GE1/0/11 |
| EP12 (J11) [1 porta] | alom | 88e9-a454-2398 | ProLiant Server | J11:100GE1/0/20 |
| EP13 (J11) [1 porta] | alom | 88e9-a454-23a4 | ProLiant Server | J11:100GE2/0/5 |
| EP14 (J11) [1 porta] | alom | 88e9-a454-23e8 | ProLiant Server | J11:100GE2/0/14 |
| EP15 (J11) [1 porta] | alom | 88e9-a454-23f0 | ProLiant Server | J11:100GE1/0/23 |
| EP16 (J11) [1 porta] | alom | 88e9-a454-330c | ProLiant Server | J11:100GE2/0/20 |
| EP17 (J11) [1 porta] | alom | 88e9-a454-3334 | ProLiant Server | J11:100GE2/0/17 |
| EP18 (J11) [1 porta] | alom | 88e9-a454-33b0 | ProLiant Server | J11:100GE1/0/14 |
| EP19 (J11) [1 porta] | alom | 88e9-a454-33c4 | ProLiant Server | J11:100GE1/0/5 |
| EP20 (J11) [1 porta] | alom | 88e9-a454-33c8 | ProLiant Server | J11:100GE2/0/23 |
| EP21 (J11) [1 porta] | alom | 88e9-a454-33cc | ProLiant Server | J11:100GE1/0/17 |
| EP22 (J11) [1 porta] | alom | 88e9-a454-f2d8 | ProLiant Server | J11:100GE1/0/26 |
| SRV22 (Q12) [1 porta] | nic | 14:23:f3:f4:6b:51 | Broadcom P225p | Q12:25GE1/1/11 |
| SRV23 (Q12) [1 porta] | nic | 84:16:0c:15:89:92 | Broadcom M225p | Q12:25GE1/1/8 |
| SRV24 (Q12) [1 porta] | nic | 84:16:0c:15:d2:46 | Broadcom M225p | Q12:25GE1/1/7 |
| SRV25 (Q12) [1 porta] | nic | 84:16:0c:16:39:00 | Broadcom M225p | Q12:25GE1/1/9 |
| SRV26 (Q12) [1 porta] | nic | 84:16:0c:16:42:a3 | Broadcom M225p | Q12:25GE1/1/10 |
| SRV27 (T25) [1 porta] | nic | 5000-e641-1f82 | ConnectX-6 Dx | T25:100GE1/1/6 |
| SRV28 (T25) [1 porta] | nic | e09d-7335-8859 | ConnectX-6 Dx | T25:100GE1/1/5 |

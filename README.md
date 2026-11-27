# Análise de Campanhas Digitais — VittaClínica

Projeto de portfólio end-to-end simulando a operação de marketing digital e conversão em CRM de uma rede de clínicas de saúde preventiva e check-ups (**VittaClínica**) durante 90 dias (agosto a outubro de 2026).

## 🎯 Objetivo de Negócio

Avaliar a eficiência de aquisição e conversão dos canais pagos (**Google Search**, **Meta Ads** e **TikTok Ads**) indo além de métricas de topo de funil (impressões, CTR e CPC), conectando mídia ao funil real da clínica (**leads → agendamentos → comparecimento → receita**) para calcular:

* **CPL** (Custo por Lead)
* **CAC Real** (Custo por paciente que efetivamente compareceu à consulta)
* **ROAS** (Retorno sobre o Investimento em Anúncios)
* **Anomalias de tracking e gargalos por dispositivo**

## 🗂️ Estrutura do Projeto

```text
vitta-clinica/
├── data/
│   ├── raw/                        # CSVs brutos gerados sinteticamente
│   └── processed/                  # Base consolidada por campanha
├── scripts/
│   ├── gerar_dados.py              # Gerador reproduzível do dataset (90 dias)
│   └── executar_analise.py         # Saneamento via SQLite, métricas e gráficos
├── sql/
│   ├── 01_schema_e_carga.sql       # DDL e view saneada de mídia
│   └── 02_analise_funil.sql        # Queries analíticas (CTEs, JOINs, RANK)
├── outputs/                        # Gráficos exportados da análise
└── README.md
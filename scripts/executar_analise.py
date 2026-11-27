import os
import sqlite3
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

os.makedirs("data/processed", exist_ok=True)
os.makedirs("outputs", exist_ok=True)

df_campanhas = pd.read_csv("data/raw/dim_campanhas.csv")
df_midia = pd.read_csv("data/raw/fato_midia_diaria.csv")
df_crm = pd.read_csv("data/raw/fato_crm_conversoes.csv")

conn = sqlite3.connect(":memory:")
df_campanhas.to_sql("dim_campanhas", conn, index=False, if_exists="replace")
df_midia.to_sql("fato_midia_diaria", conn, index=False, if_exists="replace")
df_crm.to_sql("fato_crm_conversoes", conn, index=False, if_exists="replace")

conn.execute("""
CREATE VIEW vw_midia_saneada AS
WITH midia_dedup AS (
    SELECT DISTINCT
        data,
        campanha_id,
        COALESCE(NULLIF(TRIM(dispositivo), ''), 'Nao_Informado') AS dispositivo,
        impressoes,
        cliques,
        investimento_brl
    FROM fato_midia_diaria
)
SELECT
    data,
    campanha_id,
    dispositivo,
    impressoes,
    cliques,
    investimento_brl,
    CASE
        WHEN investimento_brl > 0 AND impressoes = 0 THEN 'Falha_Tracking_Zero_Imp'
        WHEN cliques > impressoes THEN 'Cliques_Maior_Que_Imp'
        ELSE 'OK'
    END AS status_qualidade_dado
FROM midia_dedup;
""")

query_canal = """
WITH midia_canal AS (
    SELECT
        c.canal,
        SUM(m.impressoes)       AS impressoes,
        SUM(m.cliques)          AS cliques,
        SUM(m.investimento_brl) AS investimento_brl
    FROM vw_midia_saneada m
    JOIN dim_campanhas c ON m.campanha_id = c.campanha_id
    GROUP BY c.canal
),
crm_canal AS (
    SELECT
        c.canal,
        COUNT(*)                         AS leads,
        SUM(crm.agendamento_realizado)   AS agendamentos,
        SUM(crm.compareceu_consulta)     AS comparecimentos,
        SUM(crm.receita_brl)             AS receita_brl
    FROM fato_crm_conversoes crm
    JOIN dim_campanhas c ON crm.campanha_id = c.campanha_id
    GROUP BY c.canal
)
SELECT
    mc.canal,
    mc.investimento_brl,
    mc.cliques,
    ROUND(100.0 * mc.cliques / NULLIF(mc.impressoes, 0), 2) AS ctr_pct,
    ROUND(mc.investimento_brl / NULLIF(mc.cliques, 0), 2) AS cpc_brl,
    COALESCE(cc.leads, 0) AS leads,
    COALESCE(cc.comparecimentos, 0) AS comparecimentos,
    ROUND(100.0 * COALESCE(cc.comparecimentos, 0) / NULLIF(cc.leads, 0), 1) AS taxa_comp_pct,
    ROUND(mc.investimento_brl / NULLIF(cc.comparecimentos, 0), 2) AS cac_real_brl,
    COALESCE(cc.receita_brl, 0) AS receita_brl,
    ROUND(COALESCE(cc.receita_brl, 0) / NULLIF(mc.investimento_brl, 0), 2) AS roas
FROM midia_canal mc
LEFT JOIN crm_canal cc ON mc.canal = cc.canal
ORDER BY roas DESC;
"""
df_resumo_canal = pd.read_sql_query(query_canal, conn)
print("\n=== RESUMO POR CANAL ===")
print(df_resumo_canal.to_string(index=False))

query_campanha = """
WITH midia_cmp AS (
    SELECT
        campanha_id,
        SUM(cliques)          AS cliques,
        SUM(investimento_brl) AS investimento_brl
    FROM vw_midia_saneada
    GROUP BY campanha_id
),
crm_cmp AS (
    SELECT
        campanha_id,
        COUNT(*)                 AS leads,
        SUM(compareceu_consulta) AS comparecimentos,
        SUM(receita_brl)         AS receita_brl
    FROM fato_crm_conversoes
    GROUP BY campanha_id
)
SELECT
    c.campanha_id,
    c.nome_campanha,
    c.canal,
    c.especialidade,
    m.investimento_brl,
    m.cliques,
    COALESCE(cr.leads, 0) AS leads,
    COALESCE(cr.comparecimentos, 0) AS comparecimentos,
    ROUND(100.0 * COALESCE(cr.leads, 0) / NULLIF(m.cliques, 0), 2) AS tx_clique_lead_pct,
    ROUND(m.investimento_brl / NULLIF(cr.comparecimentos, 0), 2) AS cac_real_brl,
    COALESCE(cr.receita_brl, 0) AS receita_brl,
    ROUND(COALESCE(cr.receita_brl, 0) / NULLIF(m.investimento_brl, 0), 2) AS roas
FROM dim_campanhas c
JOIN midia_cmp m ON c.campanha_id = m.campanha_id
LEFT JOIN crm_cmp cr ON c.campanha_id = cr.campanha_id
ORDER BY roas DESC;
"""
df_resumo_cmp = pd.read_sql_query(query_campanha, conn)
df_resumo_cmp.to_csv("data/processed/resumo_campanhas.csv", index=False)

anomalias = pd.read_sql_query("""
SELECT COUNT(*) AS qtd_anomalias, SUM(investimento_brl) AS inv_afetado
FROM vw_midia_saneada
WHERE status_qualidade_dado <> 'OK';
""", conn)
print("\n=== ANOMALIAS DETECTADAS ===")
print(anomalias.to_string(index=False))

plt.style.use("seaborn-v0_8-whitegrid")

# Gráfico 1: ROAS e CAC Real por Canal
fig, axes = plt.subplots(1, 2, figsize=(12, 4.8))
fig.suptitle("VittaClínica (Ago–Out/2026): Eficiência Financeira por Canal", fontsize=13, fontweight="bold")

axes[0].bar(df_resumo_canal["canal"], df_resumo_canal["roas"], color=["#1f77b4", "#2ca02c", "#d62728"])
axes[0].set_title("ROAS por Canal (Receita / Investimento)")
axes[0].set_ylabel("ROAS (x)")
axes[0].axhline(1.0, color="gray", linestyle="--", linewidth=1, label="Ponto de equilíbrio (1.0x)")
axes[0].legend()
for i, v in enumerate(df_resumo_canal["roas"]):
    axes[0].text(i, v + 0.08, f"{v:.2f}x", ha="center", fontweight="bold")

axes[1].bar(df_resumo_canal["canal"], df_resumo_canal["cac_real_brl"], color=["#1f77b4", "#2ca02c", "#d62728"])
axes[1].set_title("CAC Real por Paciente que Compareceu (R$)")
axes[1].set_ylabel("Custo por Comparecimento (R$)")
for i, v in enumerate(df_resumo_canal["cac_real_brl"]):
    axes[1].text(i, v + 5, f"R$ {v:.0f}", ha="center", fontweight="bold")

plt.tight_layout()
plt.savefig("outputs/01_roas_e_cac_por_canal.png", dpi=300)
plt.close()

df_plot_cmp = df_resumo_cmp.sort_values("roas", ascending=True)
plt.figure(figsize=(10, 5))
cores = ["#d62728" if r < 1 else "#2ca02c" if r >= 2 else "#1f77b4" for r in df_plot_cmp["roas"]]
plt.barh(df_plot_cmp["nome_campanha"], df_plot_cmp["roas"], color=cores)
plt.axvline(1.0, color="black", linestyle="--", linewidth=1, label="Breakeven (1.0x)")
plt.title("ROAS por Campanha — Identificando Escala vs. Desperdício", fontsize=12, fontweight="bold")
plt.xlabel("ROAS (x)")
plt.legend()
for i, v in enumerate(df_plot_cmp["roas"]):
    plt.text(v + 0.05, i, f"{v:.2f}x", va="center", fontsize=9, fontweight="bold")
plt.tight_layout()
plt.savefig("outputs/02_eficiencia_campanhas.png", dpi=300)
plt.close()

df_midia_clean = pd.read_sql_query("SELECT * FROM vw_midia_saneada WHERE status_qualidade_dado = 'OK'", conn)
df_crm["data_lead"] = pd.to_datetime(df_crm["data_lead"])
df_midia_clean["data"] = pd.to_datetime(df_midia_clean["data"])

leads_cardio_mob = (
    df_crm[(df_crm["campanha_id"] == "CMP_004") & (df_crm["dispositivo"] == "Mobile")]
    .groupby("data_lead")
    .size()
    .reset_index(name="leads")
)
cliques_cardio_mob = (
    df_midia_clean[(df_midia_clean["campanha_id"] == "CMP_004") & (df_midia_clean["dispositivo"] == "Mobile")]
    .groupby("data")[["cliques"]]
    .sum()
    .reset_index()
)
df_cardio_trend = pd.merge(cliques_cardio_mob, leads_cardio_mob, left_on="data", right_on="data_lead", how="left").fillna({"leads": 0})
df_cardio_trend["tx_conv_pct"] = np.where(df_cardio_trend["cliques"] > 0, 100 * df_cardio_trend["leads"] / df_cardio_trend["cliques"], 0)
df_cardio_trend["media_movel_7d"] = df_cardio_trend["tx_conv_pct"].rolling(7, min_periods=1).mean()

plt.figure(figsize=(10, 4.5))
plt.plot(df_cardio_trend["data"], df_cardio_trend["media_movel_7d"], color="#d62728", linewidth=2.2, label="Taxa Clique → Lead (Média Móvel 7d)")
plt.axvline(pd.to_datetime("2026-09-15"), color="#333333", linestyle="--", linewidth=1.2, label="Queda acentuada no Mobile (15/09)")
plt.title("Meta_Leads_Checkup_Cardio (Mobile): Gargalo de Conversão Após 15/09", fontsize=12, fontweight="bold")
plt.ylabel("Taxa de Conversão (%)")
plt.xlabel("Data")
plt.legend()
plt.tight_layout()
plt.savefig("outputs/03_queda_mobile_meta_cardio.png", dpi=300)
plt.close()

print("\nAnálise concluída! Arquivos salvos em data/processed/ e outputs/.")
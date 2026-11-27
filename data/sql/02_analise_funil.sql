WITH midia_canal AS (
    SELECT
        c.canal,
        SUM(m.impressoes)     AS impressoes,
        SUM(m.cliques)        AS cliques,
        SUM(m.investimento_brl) AS investimento_brl
    FROM vw_midia_saneada m
    JOIN dim_campanhas c ON m.campanha_id = c.campanha_id
    GROUP BY c.canal
),
crm_canal AS (
    SELECT
        c.canal,
        COUNT(*)                         AS total_leads,
        SUM(crm.agendamento_realizado)   AS total_agendamentos,
        SUM(crm.compareceu_consulta)     AS total_comparecimentos,
        SUM(crm.receita_brl)             AS receita_brl
    FROM fato_crm_conversoes crm
    JOIN dim_campanhas c ON crm.campanha_id = c.campanha_id
    GROUP BY c.canal
)
SELECT
    mc.canal,
    mc.impressoes,
    mc.cliques,
    ROUND(100.0 * mc.cliques / NULLIF(mc.impressoes, 0), 2)          AS ctr_pct,
    ROUND(mc.investimento_brl / NULLIF(mc.cliques, 0), 2)           AS cpc_brl,
    mc.investimento_brl,
    COALESCE(cc.total_leads, 0)                                     AS leads,
    COALESCE(cc.total_agendamentos, 0)                              AS agendamentos,
    COALESCE(cc.total_comparecimentos, 0)                           AS comparecimentos,
    ROUND(100.0 * COALESCE(cc.total_comparecimentos, 0)
          / NULLIF(cc.total_leads, 0), 1)                           AS taxa_lead_para_consulta_pct,
    ROUND(mc.investimento_brl / NULLIF(cc.total_leads, 0), 2)       AS cpl_brl,
    ROUND(mc.investimento_brl
          / NULLIF(cc.total_comparecimentos, 0), 2)                 AS cac_real_consulta_brl,
    COALESCE(cc.receita_brl, 0)                                     AS receita_brl,
    ROUND(COALESCE(cc.receita_brl, 0)
          / NULLIF(mc.investimento_brl, 0), 2)                      AS roas
FROM midia_canal mc
LEFT JOIN crm_canal cc ON mc.canal = cc.canal
ORDER BY roas DESC;

WITH midia_cmp AS (
    SELECT
        campanha_id,
        SUM(cliques)         AS cliques,
        SUM(investimento_brl) AS investimento_brl
    FROM vw_midia_saneada
    GROUP BY campanha_id
),
crm_cmp AS (
    SELECT
        campanha_id,
        COUNT(*)                      AS leads,
        SUM(compareceu_consulta)      AS comparecimentos,
        SUM(receita_brl)              AS receita_brl
    FROM fato_crm_conversoes
    GROUP BY campanha_id
)
SELECT
    RANK() OVER (ORDER BY COALESCE(cr.receita_brl, 0) / NULLIF(m.investimento_brl, 0) DESC) AS rank_roas,
    c.campanha_id,
    c.nome_campanha,
    c.canal,
    c.especialidade,
    m.investimento_brl,
    COALESCE(cr.leads, 0) AS leads,
    COALESCE(cr.comparecimentos, 0) AS comparecimentos,
    ROUND(m.investimento_brl / NULLIF(cr.comparecimentos, 0), 2) AS cac_real_brl,
    COALESCE(cr.receita_brl, 0) AS receita_brl,
    ROUND(COALESCE(cr.receita_brl, 0) / NULLIF(m.investimento_brl, 0), 2) AS roas
FROM dim_campanhas c
JOIN midia_cmp m ON c.campanha_id = m.campanha_id
LEFT JOIN crm_cmp cr ON c.campanha_id = cr.campanha_id
ORDER BY rank_roas;

WITH midia_disp AS (
    SELECT
        campanha_id,
        dispositivo,
        SUM(cliques)          AS cliques,
        SUM(investimento_brl) AS investimento_brl
    FROM vw_midia_saneada
    GROUP BY campanha_id, dispositivo
),
crm_disp AS (
    SELECT
        campanha_id,
        COALESCE(NULLIF(TRIM(dispositivo), ''), 'Nao_Informado') AS dispositivo,
        COUNT(*)                 AS leads,
        SUM(compareceu_consulta) AS comparecimentos,
        SUM(receita_brl)         AS receita_brl
    FROM fato_crm_conversoes
    GROUP BY campanha_id, COALESCE(NULLIF(TRIM(dispositivo), ''), 'Nao_Informado')
)
SELECT
    c.nome_campanha,
    c.canal,
    m.dispositivo,
    m.cliques,
    m.investimento_brl,
    COALESCE(cr.leads, 0) AS leads,
    ROUND(100.0 * COALESCE(cr.leads, 0) / NULLIF(m.cliques, 0), 2) AS tx_clique_lead_pct,
    COALESCE(cr.comparecimentos, 0) AS comparecimentos,
    COALESCE(cr.receita_brl, 0) AS receita_brl
FROM midia_disp m
JOIN dim_campanhas c ON m.campanha_id = c.campanha_id
LEFT JOIN crm_disp cr
       ON m.campanha_id = cr.campanha_id
      AND m.dispositivo = cr.dispositivo
ORDER BY c.nome_campanha, m.dispositivo;

SELECT
    m.data,
    c.nome_campanha,
    m.dispositivo,
    m.impressoes,
    m.cliques,
    m.investimento_brl,
    m.status_qualidade_dado
FROM vw_midia_saneada m
JOIN dim_campanhas c ON m.campanha_id = c.campanha_id
WHERE m.status_qualidade_dado <> 'OK'
ORDER BY m.data, c.nome_campanha;
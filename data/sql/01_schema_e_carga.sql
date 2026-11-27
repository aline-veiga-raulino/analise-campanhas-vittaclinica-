CREATE TABLE IF NOT EXISTS dim_campanhas (
    campanha_id   VARCHAR(20) PRIMARY KEY,
    nome_campanha VARCHAR(120) NOT NULL,
    canal         VARCHAR(50)  NOT NULL,
    objetivo      VARCHAR(50)  NOT NULL,
    especialidade VARCHAR(50)  NOT NULL,
    data_inicio   DATE         NOT NULL
);

CREATE TABLE IF NOT EXISTS fato_midia_diaria (
    data             DATE        NOT NULL,
    campanha_id      VARCHAR(20) NOT NULL REFERENCES dim_campanhas(campanha_id),
    dispositivo      VARCHAR(30),
    impressoes       INTEGER     NOT NULL,
    cliques          INTEGER     NOT NULL,
    investimento_brl NUMERIC(12,2) NOT NULL
);

CREATE TABLE IF NOT EXISTS fato_crm_conversoes (
    conversao_id          VARCHAR(30) PRIMARY KEY,
    data_lead             DATE        NOT NULL,
    campanha_id           VARCHAR(20) NOT NULL REFERENCES dim_campanhas(campanha_id),
    dispositivo           VARCHAR(30),
    agendamento_realizado INTEGER     NOT NULL,
    compareceu_consulta   INTEGER     NOT NULL,
    receita_brl           NUMERIC(12,2) NOT NULL
);

CREATE OR REPLACE VIEW vw_midia_saneada AS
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
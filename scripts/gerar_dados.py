import os
import numpy as np
import pandas as pd

np.random.seed(42)

os.makedirs("data/raw", exist_ok=True)
os.makedirs("data/processed", exist_ok=True)
os.makedirs("outputs", exist_ok=True)

campanhas = [
    {"campanha_id": "CMP_001", "nome_campanha": "Search_Checkup_Geral_2026", "canal": "Google Search", "objetivo": "Conversão", "especialidade": "Check-up Geral", "data_inicio": "2026-08-01"},
    {"campanha_id": "CMP_002", "nome_campanha": "Search_Cardiologia_Urgente", "canal": "Google Search", "objetivo": "Conversão", "especialidade": "Cardiologia", "data_inicio": "2026-08-01"},
    {"campanha_id": "CMP_003", "nome_campanha": "Search_Dermatologia_Estetica", "canal": "Google Search", "objetivo": "Conversão", "especialidade": "Dermatologia", "data_inicio": "2026-08-10"},
    {"campanha_id": "CMP_004", "nome_campanha": "Meta_Leads_Checkup_Cardio", "canal": "Meta Ads", "objetivo": "Geração de Leads", "especialidade": "Cardiologia", "data_inicio": "2026-08-01"},
    {"campanha_id": "CMP_005", "nome_campanha": "Meta_Remarketing_Agendamento", "canal": "Meta Ads", "objetivo": "Remarketing", "especialidade": "Check-up Geral", "data_inicio": "2026-08-05"},
    {"campanha_id": "CMP_006", "nome_campanha": "Meta_Carrossel_Saude_Mulher", "canal": "Meta Ads", "objetivo": "Geração de Leads", "especialidade": "Ginecologia", "data_inicio": "2026-08-15"},
    {"campanha_id": "CMP_007", "nome_campanha": "TikTok_Video_Prevencao_Jovem", "canal": "TikTok Ads", "objetivo": "Tráfego", "especialidade": "Check-up Geral", "data_inicio": "2026-08-01"},
    {"campanha_id": "CMP_008", "nome_campanha": "TikTok_Influencer_Dermato", "canal": "TikTok Ads", "objetivo": "Tráfego", "especialidade": "Dermatologia", "data_inicio": "2026-09-01"},
]
df_campanhas = pd.DataFrame(campanhas)
df_campanhas.to_csv("data/raw/dim_campanhas.csv", index=False)

datas = pd.date_range(start="2026-08-01", end="2026-10-29", freq="D")
dispositivos = ["Mobile", "Desktop"]

registros_midia = []
registros_crm = []
conv_counter = 1

params_canal = {
    "Google Search": {"imp": (1800, 4500), "ctr": (0.065, 0.11), "cpc": (3.20, 5.80), "tx_lead": 0.14, "tx_comp": 0.72, "ticket": (420, 780)},
    "Meta Ads":      {"imp": (8000, 22000), "ctr": (0.015, 0.032), "cpc": (1.10, 2.40), "tx_lead": 0.08, "tx_comp": 0.52, "ticket": (350, 620)},
    "TikTok Ads":    {"imp": (15000, 45000), "ctr": (0.025, 0.048), "cpc": (0.45, 1.15), "tx_lead": 0.035, "tx_comp": 0.22, "ticket": (280, 450)},
}

for dt in datas:
    fim_de_semana = dt.weekday() >= 5
    fator_fds = 0.75 if fim_de_semana else 1.0

    for _, cmp in df_campanhas.iterrows():
        if dt < pd.to_datetime(cmp["data_inicio"]):
            continue

        canal = cmp["canal"]
        p = params_canal[canal]

        for disp in dispositivos:
            peso_disp = 0.68 if disp == "Mobile" else 0.32
            if canal == "TikTok Ads" and disp == "Desktop":
                peso_disp = 0.08  

            imp = int(np.random.randint(p["imp"][0], p["imp"][1]) * peso_disp * fator_fds)
            ctr = np.random.uniform(p["ctr"][0], p["ctr"][1])
            cliques = max(1, int(imp * ctr))
            cpc = np.random.uniform(p["cpc"][0], p["cpc"][1])
            investimento = round(cliques * cpc, 2)

            if np.random.rand() < 0.015:
                imp = 0

            registros_midia.append({
                "data": dt.strftime("%Y-%m-%d"),
                "campanha_id": cmp["campanha_id"],
                "dispositivo": disp if np.random.rand() > 0.02 else np.nan,  
                "impressoes": imp,
                "cliques": cliques,
                "investimento_brl": investimento
            })

            tx_lead = p["tx_lead"]

            if cmp["campanha_id"] == "CMP_004" and disp == "Mobile" and dt >= pd.to_datetime("2026-09-15"):
                tx_lead *= 0.22

            if cmp["objetivo"] == "Remarketing":
                tx_lead *= 1.55

            num_leads = np.random.binomial(cliques, min(tx_lead, 0.95))

            for _ in range(num_leads):
                agendou = 1 if np.random.rand() < 0.85 else 0
                compareceu = 1 if (agendou == 1 and np.random.rand() < p["tx_comp"]) else 0
                receita = round(np.random.uniform(p["ticket"][0], p["ticket"][1]), 2) if compareceu == 1 else 0.0

                registros_crm.append({
                    "conversao_id": f"CONV_{conv_counter:06d}",
                    "data_lead": dt.strftime("%Y-%m-%d"),
                    "campanha_id": cmp["campanha_id"],
                    "dispositivo": disp,
                    "agendamento_realizado": agendou,
                    "compareceu_consulta": compareceu,
                    "receita_brl": receita
                })
                conv_counter += 1

df_midia = pd.DataFrame(registros_midia)
df_midia = pd.concat([df_midia, df_midia.sample(15, random_state=42)], ignore_index=True)
df_midia.to_csv("data/raw/fato_midia_diaria.csv", index=False)

df_crm = pd.DataFrame(registros_crm)
df_crm.to_csv("data/raw/fato_crm_conversoes.csv", index=False)

print("Arquivos gerados com sucesso em data/raw/:")
print(f"- dim_campanhas.csv: {len(df_campanhas)} linhas")
print(f"- fato_midia_diaria.csv: {len(df_midia)} linhas")
print(f"- fato_crm_conversoes.csv: {len(df_crm)} linhas")
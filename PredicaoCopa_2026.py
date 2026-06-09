"""
Copa do Mundo 2026 — Predição Baseada em Ranking FIFA
======================================================
Fonte: copa_2026WCup_2026_4_2_5_en.xlsx
Método: Modelo probabilístico baseado em ranking FIFA + simulação de Monte Carlo
"""

import pandas as pd
import numpy as np
from collections import defaultdict
import warnings
warnings.filterwarnings("ignore")

# ─── Configurações ────────────────────────────────────────────────────────────
ARQUIVO_EXCEL = "copa_2026WCup_2026_4_2_5_en.xlsx"   # coloque o .xlsx na mesma pasta do script
N_SIMULACOES  = 50_000   # Monte Carlo: mais simulações = mais preciso
SEED          = 42
np.random.seed(SEED)


# ══════════════════════════════════════════════════════════════════════════════
# 1. CARREGAMENTO E LIMPEZA DOS DADOS
# ══════════════════════════════════════════════════════════════════════════════

def carregar_times() -> dict[str, dict]:
    """Retorna dicionário {código: {nome, ranking, grupo}}."""
    df = pd.read_excel(ARQUIVO_EXCEL, sheet_name="Groups")
    times = {}
    grupo_atual = None
    for _, row in df.iterrows():
        val = str(row["Unnamed: 3"]).strip()
        if len(val) == 1 and val.isalpha():
            grupo_atual = val
        codigo = str(row["Unnamed: 1"]).strip()
        if len(codigo) == 2 and codigo[0].isalpha() and codigo[1].isdigit():
            times[codigo] = {
                "nome":    str(row["Unnamed: 3"]).strip(),
                "ranking": int(row["Unnamed: 2"]),
                "grupo":   grupo_atual,
            }
    return times


def carregar_jogos_fase_grupos() -> list[dict]:
    """Retorna lista de jogos da fase de grupos (partidas 1–72)."""
    df = pd.read_excel(ARQUIVO_EXCEL, sheet_name="Matches")
    jogos = []
    for _, row in df.iterrows():
        try:
            num = int(row["Matches"])
        except (ValueError, TypeError):
            continue
        if num > 72:
            break
        t1 = str(row["Unnamed: 2"]).strip()
        t2 = str(row["Unnamed: 3"]).strip()
        data = row["Unnamed: 4"]
        sede = str(row["Unnamed: 7"]).strip()
        if len(t1) == 2 and len(t2) == 2:
            jogos.append({
                "partida": num,
                "cod1": t1,
                "cod2": t2,
                "data":  data,
                "sede":  sede,
            })
    return jogos


# ══════════════════════════════════════════════════════════════════════════════
# 2. MODELO PROBABILÍSTICO
# ══════════════════════════════════════════════════════════════════════════════

def forca(ranking: int) -> float:
    """Converte ranking FIFA em força relativa (ranking 1 ≈ mais forte)."""
    return 1.0 / np.log1p(ranking)


def probabilidades(rank1: int, rank2: int) -> tuple[float, float, float]:
    """Retorna (p_vitoria1, p_empate, p_vitoria2) para fase de grupos."""
    f1 = forca(rank1)
    f2 = forca(rank2)
    total = f1 + f2
    base1 = f1 / total
    base2 = f2 / total
    # empate tende a ~25% na média histórica da Copa
    empate = 0.25 * (1 - abs(base1 - base2))
    p1 = base1 - empate / 2
    p2 = base2 - empate / 2
    return max(p1, 0.05), max(empate, 0.10), max(p2, 0.05)


def simular_placar(rank1: int, rank2: int) -> tuple[int, int]:
    """Simula um placar plausível baseado nos rankings."""
    f1 = forca(rank1)
    f2 = forca(rank2)
    media_gols = 2.6   # média histórica Copa do Mundo
    lambda1 = media_gols * (f1 / (f1 + f2)) * 1.05
    lambda2 = media_gols * (f2 / (f1 + f2)) * 0.95
    g1 = np.random.poisson(lambda1)
    g2 = np.random.poisson(lambda2)
    return g1, g2


def simular_jogo_grupos(rank1: int, rank2: int) -> tuple[int, int]:
    """Retorna placar para jogo de fase de grupos (pode empatar)."""
    return simular_placar(rank1, rank2)


def simular_jogo_eliminatorio(rank1: int, rank2: int) -> int:
    """Retorna 1 ou 2: vencedor do jogo eliminatório (sem empate)."""
    g1, g2 = simular_placar(rank1, rank2)
    if g1 == g2:
        # pênaltis: proporcional à força
        f1 = forca(rank1)
        f2 = forca(rank2)
        return 1 if np.random.random() < f1 / (f1 + f2) else 2
    return 1 if g1 > g2 else 2


# ══════════════════════════════════════════════════════════════════════════════
# 3. SIMULAÇÃO DA FASE DE GRUPOS
# ══════════════════════════════════════════════════════════════════════════════

def simular_fase_grupos(times: dict, jogos: list) -> dict[str, dict]:
    """
    Simula todos os jogos de grupos.
    Retorna classificação final de cada time por grupo.
    """
    pontos  = defaultdict(int)
    gols_f  = defaultdict(int)
    gols_c  = defaultdict(int)

    for jogo in jogos:
        c1, c2 = jogo["cod1"], jogo["cod2"]
        r1 = times[c1]["ranking"]
        r2 = times[c2]["ranking"]
        g1, g2 = simular_jogo_grupos(r1, r2)

        gols_f[c1] += g1; gols_c[c1] += g2
        gols_f[c2] += g2; gols_c[c2] += g1

        if g1 > g2:
            pontos[c1] += 3
        elif g1 < g2:
            pontos[c2] += 3
        else:
            pontos[c1] += 1
            pontos[c2] += 1

    # Montar tabela por grupo
    grupos = defaultdict(list)
    for cod, info in times.items():
        grupos[info["grupo"]].append(cod)

    classificacao = {}
    for grupo, membros in grupos.items():
        tabela = sorted(
            membros,
            key=lambda c: (
                pontos[c],
                gols_f[c] - gols_c[c],
                gols_f[c],
                -times[c]["ranking"],   # desempate: ranking FIFA
            ),
            reverse=True,
        )
        for pos, cod in enumerate(tabela, 1):
            classificacao[cod] = {
                "posicao": pos,
                "pontos":  pontos[cod],
                "gf":      gols_f[cod],
                "gc":      gols_c[cod],
                "sg":      gols_f[cod] - gols_c[cod],
                "grupo":   grupo,
            }

    return classificacao


def selecionar_classificados(classificacao: dict, times: dict) -> dict[str, str]:
    """
    Seleciona os 32 classificados para o Round de 32:
      - 1° e 2° de cada grupo (24 times)
      - 8 melhores terceiros (8 times)
    Retorna: {posição_chave: código_time}  ex: {"1A": "H1", "3rd_1": "B3", ...}
    """
    primeiros  = {}
    segundos   = {}
    terceiros_data = []

    grupos = defaultdict(dict)
    for cod, info in classificacao.items():
        grupos[info["grupo"]][info["posicao"]] = cod

    for grupo, posicoes in grupos.items():
        primeiros[grupo]  = posicoes.get(1)
        segundos[grupo]   = posicoes.get(2)
        terceiro = posicoes.get(3)
        if terceiro:
            terceiros_data.append((terceiro, classificacao[terceiro]["pontos"],
                                   classificacao[terceiro]["sg"],
                                   classificacao[terceiro]["gf"]))

    # 8 melhores terceiros por pontos → saldo → gols
    terceiros_data.sort(key=lambda x: (x[1], x[2], x[3]), reverse=True)
    melhores_terceiros = [t[0] for t in terceiros_data[:8]]

    qualificados = {}
    for g, cod in primeiros.items():
        if cod: qualificados[f"1{g}"] = cod
    for g, cod in segundos.items():
        if cod: qualificados[f"2{g}"] = cod
    for i, cod in enumerate(melhores_terceiros, 1):
        qualificados[f"3rd_{i}"] = cod

    return qualificados


# ══════════════════════════════════════════════════════════════════════════════
# 4. SIMULAÇÃO DAS FASES ELIMINATÓRIAS
# ══════════════════════════════════════════════════════════════════════════════

def simular_eliminatorias(qualificados: dict, times: dict) -> dict:
    """
    Simula Round de 32 → Oitavas → Quartas → Semi → Final.
    Retorna {campeão, vice, 3°, 4°, semifinalistas, quartas_finalistas}.
    """
    # Monta bracket — simplifado: ordena por ranking para cruzamentos
    # Lógica: 1°s de grupo vs melhores 3°s; 2°s entre si nos cruzamentos
    participantes = list(qualificados.values())
    participantes.sort(key=lambda c: times[c]["ranking"])

    def rodada(bracket: list) -> list:
        vencedores = []
        for i in range(0, len(bracket), 2):
            c1 = bracket[i]
            c2 = bracket[i + 1] if i + 1 < len(bracket) else c1
            r1 = times[c1]["ranking"]
            r2 = times[c2]["ranking"]
            venc = simular_jogo_eliminatorio(r1, r2)
            vencedores.append(c1 if venc == 1 else c2)
        return vencedores

    r32   = rodada(participantes)            # 32 → 16
    r16   = rodada(r32)                      # 16 → 8
    qf    = rodada(r16)                      # 8  → 4
    semi1 = [qf[0], qf[1]]
    semi2 = [qf[2], qf[3]]

    # Semifinais
    v_s1 = semi1[0] if simular_jogo_eliminatorio(
        times[semi1[0]]["ranking"], times[semi1[1]]["ranking"]) == 1 else semi1[1]
    p_s1 = semi1[1] if v_s1 == semi1[0] else semi1[0]

    v_s2 = semi2[0] if simular_jogo_eliminatorio(
        times[semi2[0]]["ranking"], times[semi2[1]]["ranking"]) == 1 else semi2[1]
    p_s2 = semi2[1] if v_s2 == semi2[0] else semi2[0]

    # Final
    campeon = v_s1 if simular_jogo_eliminatorio(
        times[v_s1]["ranking"], times[v_s2]["ranking"]) == 1 else v_s2
    vice = v_s2 if campeon == v_s1 else v_s1

    # 3° lugar
    terceiro = p_s1 if simular_jogo_eliminatorio(
        times[p_s1]["ranking"], times[p_s2]["ranking"]) == 1 else p_s2
    quarto = p_s2 if terceiro == p_s1 else p_s1

    return {
        "campeao":          campeon,
        "vice":             vice,
        "terceiro":         terceiro,
        "quarto":           quarto,
        "semifinalistas":   [v_s1, v_s2, p_s1, p_s2],
        "quartas":          qf,
        "oitavas":          r16,
        "round32":          r32,
    }


# ══════════════════════════════════════════════════════════════════════════════
# 5. MONTE CARLO
# ══════════════════════════════════════════════════════════════════════════════

def rodar_monte_carlo(times: dict, jogos: list, n: int = N_SIMULACOES) -> dict:
    """
    Roda N simulações completas do torneio.
    Retorna contadores de títulos, finais, semis, quartas por time.
    """
    titulos      = defaultdict(int)
    finais       = defaultdict(int)
    terceiros    = defaultdict(int)
    semis        = defaultdict(int)
    quartas      = defaultdict(int)
    oitavas      = defaultdict(int)
    r32_count    = defaultdict(int)

    print(f"  Rodando {n:,} simulações ", end="", flush=True)
    intervalo = n // 10
    for i in range(n):
        if i % intervalo == 0:
            print(".", end="", flush=True)

        cls = simular_fase_grupos(times, jogos)
        quali = selecionar_classificados(cls, times)
        res = simular_eliminatorias(quali, times)

        titulos[res["campeao"]]   += 1
        finais[res["vice"]]       += 1
        finais[res["campeao"]]    += 1
        terceiros[res["terceiro"]] += 1
        for t in res["semifinalistas"]: semis[t]    += 1
        for t in res["quartas"]:        quartas[t]  += 1
        for t in res["oitavas"]:        oitavas[t]  += 1
        for t in res["round32"]:        r32_count[t] += 1

    print(" done!")

    return {
        "titulos":   titulos,
        "finais":    finais,
        "terceiros": terceiros,
        "semis":     semis,
        "quartas":   quartas,
        "oitavas":   oitavas,
        "round32":   r32_count,
        "n":         n,
    }


# ══════════════════════════════════════════════════════════════════════════════
# 6. ANÁLISE E RELATÓRIOS
# ══════════════════════════════════════════════════════════════════════════════

def pct(valor: int, total: int) -> str:
    return f"{100 * valor / total:.1f}%"


def imprimir_relatorio(resultado_mc: dict, times: dict):
    n = resultado_mc["n"]
    titulos  = resultado_mc["titulos"]
    finais   = resultado_mc["finais"]
    terceiros = resultado_mc["terceiros"]
    semis    = resultado_mc["semis"]
    quartas  = resultado_mc["quartas"]
    oitavas  = resultado_mc["oitavas"]

    # Top 20 por chance de título
    ranking_titulo = sorted(titulos.items(), key=lambda x: x[1], reverse=True)

    SEP  = "═" * 68
    SEP2 = "─" * 68

    print(f"\n{SEP}")
    print(" 🏆  COPA DO MUNDO 2026 — PREDIÇÃO PROBABILÍSTICA (Monte Carlo)")
    print(f"     {n:,} simulações · Modelo: ranking FIFA + Poisson")
    print(SEP)

    print("\n📊  TOP 20 — CHANCES DE VENCER A COPA")
    print(SEP2)
    print(f"{'Pos':<4} {'Seleção':<20} {'Rank':<6} {'Grupo':<7} "
          f"{'Título':>7} {'Final':>7} {'Semi':>7} {'Quartas':>8}")
    print(SEP2)
    for pos, (cod, n_titulos) in enumerate(ranking_titulo[:20], 1):
        info = times[cod]
        print(f"{pos:<4} {info['nome']:<20} #{info['ranking']:<5} "
              f"{info['grupo']:<7} "
              f"{pct(n_titulos, n):>7} "
              f"{pct(finais.get(cod, 0), n):>7} "
              f"{pct(semis.get(cod, 0), n):>7} "
              f"{pct(quartas.get(cod, 0), n):>8}")
    print(SEP2)

    print("\n🥇  PÓDIO MAIS PROVÁVEL")
    print(SEP2)
    camp_cod, camp_n = ranking_titulo[0]
    vice_rank = sorted(
        [(c, v) for c, v in finais.items() if c != camp_cod],
        key=lambda x: x[1], reverse=True
    )
    terceiro_rank = sorted(terceiros.items(), key=lambda x: x[1], reverse=True)

    print(f"  🥇 Campeão:   {times[camp_cod]['nome']:<20} "
          f"({pct(camp_n, n)} de chances)")
    if vice_rank:
        vc, vn = vice_rank[0]
        print(f"  🥈 Vice:      {times[vc]['nome']:<20} "
              f"({pct(vn, n)} chegou à final)")
    if terceiro_rank:
        tc, tn = terceiro_rank[0]
        print(f"  🥉 3° Lugar:  {times[tc]['nome']:<20} "
              f"({pct(tn, n)} chegou ao 3° lugar)")

    print(f"\n⚽  ANÁLISE POR GRUPO (chance média de avançar da fase de grupos)")
    print(SEP2)
    grupos = defaultdict(list)
    for cod, info in times.items():
        grupos[info["grupo"]].append(cod)

    for grp in sorted(grupos.keys()):
        membros = sorted(grupos[grp], key=lambda c: times[c]["ranking"])
        print(f"\n  Grupo {grp}:")
        for cod in membros:
            info = times[cod]
            avancos = oitavas.get(cod, 0)  # proxy: chegou às oitavas
            print(f"    #{info['ranking']:<4} {info['nome']:<20} "
                  f"→ avança às oitavas: {pct(avancos, n)}")

    print(f"\n{SEP}")
    print("  ℹ️  Metodologia:")
    print("     • Gols simulados via distribuição Poisson")
    print("     • Força proporcional a 1/log(ranking+1)")
    print("     • Empate apenas na fase de grupos")
    print("     • Fase eliminatória: pênaltis simulados se empate")
    print(f"     • Seed aleatório: {SEED}")
    print(SEP)


def gerar_dataframe_resultados(resultado_mc: dict, times: dict) -> pd.DataFrame:
    n = resultado_mc["n"]
    rows = []
    for cod, info in times.items():
        rows.append({
            "Codigo":          cod,
            "Seleção":         info["nome"],
            "Ranking_FIFA":    info["ranking"],
            "Grupo":           info["grupo"],
            "Chance_Titulo_%":    round(100 * resultado_mc["titulos"].get(cod, 0) / n, 2),
            "Chance_Final_%":     round(100 * resultado_mc["finais"].get(cod, 0) / n, 2),
            "Chance_3lugar_%":    round(100 * resultado_mc["terceiros"].get(cod, 0) / n, 2),
            "Chance_Semi_%":      round(100 * resultado_mc["semis"].get(cod, 0) / n, 2),
            "Chance_Quartas_%":   round(100 * resultado_mc["quartas"].get(cod, 0) / n, 2),
            "Chance_Oitavas_%":   round(100 * resultado_mc["oitavas"].get(cod, 0) / n, 2),
            "Chance_Round32_%":   round(100 * resultado_mc["round32"].get(cod, 0) / n, 2),
        })
    df = pd.DataFrame(rows).sort_values("Chance_Titulo_%", ascending=False)
    df = df.reset_index(drop=True)
    df.index += 1
    return df


def salvar_excel(df: pd.DataFrame, caminho: str):
    with pd.ExcelWriter(caminho, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name="Predições", index=True, index_label="Pos")
        ws = writer.sheets["Predições"]

        # Cabeçalho
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        header_fill = PatternFill("solid", fgColor="1D5E91")
        header_font = Font(bold=True, color="FFFFFF", size=11)
        thin = Border(
            left=Side(style="thin", color="CCCCCC"),
            right=Side(style="thin", color="CCCCCC"),
            top=Side(style="thin", color="CCCCCC"),
            bottom=Side(style="thin", color="CCCCCC"),
        )

        for cell in ws[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center")
            cell.border = thin

        # Cores para top times
        gold   = PatternFill("solid", fgColor="FFD700")
        silver = PatternFill("solid", fgColor="C0C0C0")
        bronze = PatternFill("solid", fgColor="CD7F32")

        for row_idx, row in enumerate(ws.iter_rows(min_row=2, max_row=ws.max_row), 1):
            for cell in row:
                cell.border = thin
                cell.alignment = Alignment(horizontal="center")
            if row_idx == 1:   row[0].fill = gold
            elif row_idx == 2: row[0].fill = silver
            elif row_idx == 3: row[0].fill = bronze

        # Larguras
        col_widths = [6, 8, 22, 12, 7, 15, 13, 13, 12, 13, 14, 14]
        for i, w in enumerate(col_widths, 1):
            ws.column_dimensions[ws.cell(1, i).column_letter].width = w

    print(f"  Arquivo salvo: {caminho}")


# ══════════════════════════════════════════════════════════════════════════════
# 7. EXECUÇÃO PRINCIPAL
# ══════════════════════════════════════════════════════════════════════════════

def main():
    print("═" * 68)
    print("  COPA DO MUNDO 2026 — Predição por Monte Carlo")
    print("═" * 68)

    print("\n[1/4] Carregando dados do Excel...")
    times = carregar_times()
    jogos = carregar_jogos_fase_grupos()
    print(f"      {len(times)} seleções | {len(jogos)} jogos na fase de grupos")

    # Sanidade: mostrar grupos
    grupos = defaultdict(list)
    for cod, info in times.items():
        grupos[info["grupo"]].append((info["ranking"], info["nome"]))
    print("\n  Grupos carregados:")
    for grp in sorted(grupos.keys()):
        nomes = " · ".join(f"{n}(#{r})" for r,n in sorted(grupos[grp]))
        print(f"    Grupo {grp}: {nomes}")

    print(f"\n[2/4] Rodando Monte Carlo ({N_SIMULACOES:,} simulações)...")
    resultado = rodar_monte_carlo(times, jogos, N_SIMULACOES)

    print("\n[3/4] Gerando relatório...")
    imprimir_relatorio(resultado, times)

    print("\n[4/4] Salvando resultados em Excel...")
    df = gerar_dataframe_resultados(resultado, times)
    saida = "copa_2026_predicao.xlsx"
    salvar_excel(df, saida)

    print("\n✅ Concluído!")
    return df, resultado


if __name__ == "__main__":
    df_final, mc = main()
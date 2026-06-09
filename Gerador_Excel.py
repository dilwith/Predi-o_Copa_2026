"""
Gera o arquivo Excel copa_2026WCup_2026_4_2_5_en.xlsx
com os dados das 48 seleções e 72 jogos da fase de grupos da Copa 2026.
"""

import pandas as pd
from openpyxl import Workbook
from datetime import date

SAIDA = "copa_2026WCup_2026_4_2_5_en.xlsx"

# 48 seleções: (código, nome, ranking FIFA, grupo)
TIMES = [
    # Grupo A
    ("A1", "Argentina",    1,  "A"),
    ("A2", "Venezuela",   36,  "A"),
    ("A3", "Australia",   26,  "A"),
    ("A4", "Iraq",        50,  "A"),
    # Grupo B
    ("B1", "France",       2,  "B"),
    ("B2", "Denmark",     17,  "B"),
    ("B3", "Ghana",       39,  "B"),
    ("B4", "Costa Rica",  42,  "B"),
    # Grupo C
    ("C1", "Spain",        3,  "C"),
    ("C2", "Austria",     22,  "C"),
    ("C3", "South Korea", 21,  "C"),
    ("C4", "Bolivia",     43,  "C"),
    # Grupo D
    ("D1", "England",      4,  "D"),
    ("D2", "Romania",     28,  "D"),
    ("D3", "Senegal",     20,  "D"),
    ("D4", "Honduras",    45,  "D"),
    # Grupo E
    ("E1", "Brazil",       5,  "E"),
    ("E2", "Ukraine",     23,  "E"),
    ("E3", "Japan",       18,  "E"),
    ("E4", "New Zealand", 98,  "E"),
    # Grupo F
    ("F1", "Portugal",     6,  "F"),
    ("F2", "Serbia",      24,  "F"),
    ("F3", "Panama",      47,  "F"),
    ("F4", "Saudi Arabia",56,  "F"),
    # Grupo G
    ("G1", "Netherlands",  7,  "G"),
    ("G2", "Hungary",     30,  "G"),
    ("G3", "Algeria",     38,  "G"),
    ("G4", "Paraguay",    60,  "G"),
    # Grupo H
    ("H1", "Belgium",      8,  "H"),
    ("H2", "Turkey",      27,  "H"),
    ("H3", "Uruguay",     19,  "H"),
    ("H4", "Nigeria",     40,  "H"),
    # Grupo I
    ("I1", "Colombia",     9,  "I"),
    ("I2", "Poland",      32,  "I"),
    ("I3", "Iran",        29,  "I"),
    ("I4", "Cameroon",    33,  "I"),
    # Grupo J
    ("J1", "Germany",     11,  "J"),
    ("J2", "Scotland",    31,  "J"),
    ("J3", "Mexico",      15,  "J"),
    ("J4", "DR Congo",    49,  "J"),
    # Grupo K
    ("K1", "Croatia",     12,  "K"),
    ("K2", "Slovakia",    34,  "K"),
    ("K3", "USA",         14,  "K"),
    ("K4", "Jamaica",     44,  "K"),
    # Grupo L
    ("L1", "Morocco",     13,  "L"),
    ("L2", "Switzerland", 16,  "L"),
    ("L3", "Canada",      41,  "L"),
    ("L4", "Ecuador",     25,  "L"),
]

# Sedes (Copa 2026 – EUA, Canadá e México)
SEDES = [
    "New York/New Jersey", "Los Angeles", "Dallas", "San Francisco",
    "Seattle", "Atlanta", "Miami", "Kansas City", "Philadelphia",
    "Houston", "Boston", "Toronto", "Vancouver",
    "Mexico City", "Guadalajara", "Monterrey",
]

# Datas do grupo: 11 jun – 26 jun 2026
DATAS_GRUPOS = [
    date(2026, 6, 11), date(2026, 6, 12), date(2026, 6, 13),
    date(2026, 6, 14), date(2026, 6, 15), date(2026, 6, 16),
    date(2026, 6, 17), date(2026, 6, 18), date(2026, 6, 19),
    date(2026, 6, 20), date(2026, 6, 21), date(2026, 6, 22),
    date(2026, 6, 23), date(2026, 6, 24), date(2026, 6, 25),
    date(2026, 6, 26),
]


def gerar_jogos_grupo(grupo: str, cod1: str, cod2: str, cod3: str, cod4: str,
                      num_base: int) -> list:
    """
    Retorna os 6 jogos de um grupo no formato (num, cod_a, cod_b, data, sede).
    Combinações: 12, 34, 13, 24, 14, 23
    """
    pares = [(cod1, cod2), (cod3, cod4), (cod1, cod3),
             (cod2, cod4), (cod1, cod4), (cod2, cod3)]
    jogos = []
    for i, (a, b) in enumerate(pares):
        num = num_base + i
        data = DATAS_GRUPOS[(num - 1) % len(DATAS_GRUPOS)]
        sede = SEDES[(num - 1) % len(SEDES)]
        jogos.append((num, a, b, data, sede))
    return jogos


def main():
    wb = Workbook()

    # ── Aba Groups ──────────────────────────────────────────────────────────
    ws_g = wb.active
    ws_g.title = "Groups"

    # Cabeçalho em branco (para que pandas leia como Unnamed: 0..3)
    ws_g.append(["", "", "", ""])

    grupos_vistos = {}
    for cod, nome, ranking, grupo in TIMES:
        if grupo not in grupos_vistos:
            grupos_vistos[grupo] = True
            ws_g.append(["", "", "", grupo])   # linha de cabeçalho do grupo
        ws_g.append(["", cod, ranking, nome])

    # ── Aba Matches ──────────────────────────────────────────────────────────
    ws_m = wb.create_sheet("Matches")

    # Cabeçalho: "Matches" na col 0, resto em branco → Unnamed: 1..7
    ws_m.append(["Matches", "", "", "", "", "", "", ""])

    # Organizar times por grupo
    por_grupo: dict[str, list] = {}
    for cod, nome, ranking, grupo in TIMES:
        por_grupo.setdefault(grupo, []).append(cod)

    num_jogo = 1
    for grupo in sorted(por_grupo.keys()):
        membros = por_grupo[grupo]
        jogos = gerar_jogos_grupo(grupo, *membros, num_jogo)
        for num, a, b, data, sede in jogos:
            # Col layout: Matches | blank | team1 | team2 | date | blank | blank | venue
            ws_m.append([num, "", a, b, data, "", "", sede])
        num_jogo += len(jogos)

    wb.save(SAIDA)
    print(f"Arquivo gerado: {SAIDA}")
    print(f"  Grupos: {len(grupos_vistos)}")
    print(f"  Seleções: {len(TIMES)}")
    print(f"  Jogos fase de grupos: {num_jogo - 1}")


if __name__ == "__main__":
    main()

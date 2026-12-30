"""
Flamengo em Números
===================

Analisa todas as partidas do Flamengo no Campeonato Brasileiro Série A
(2012-2026) a partir dos resultados abertos do football-data.co.uk.

Gera:
  - data/processed/flamengo_temporadas.csv
  - data/processed/confrontos.csv
  - data/processed/rivais.csv
  - charts/*.png
  - docs/data.json
  - index.html (dashboard autocontido, Chart.js via CDN)

Uso:
  pip install pandas matplotlib
  python src/analysis.py
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "bra.csv"
OUT = ROOT / "data" / "processed"
CHARTS = ROOT / "charts"
DOCS = ROOT / "docs"

TEAM = "Flamengo RJ"
RIVAIS = [
    "Palmeiras",
    "Corinthians",
    "São Paulo",
    "Fluminense",
    "Vasco",
    "Botafogo RJ",
    "Grêmio",
    "Internacional",
    "Atlético Mineiro",
]

VERMELHO = "#E30613"
PRETO = "#111111"
CINZA = "#8a8a8a"
FUNDO = "#0d0d0d"


def load() -> pd.DataFrame:
    df = pd.read_csv(DATA)
    df = df[["Season", "Date", "Home", "Away", "HG", "AG", "Res"]].copy()
    df = df.dropna(subset=["Home", "Away", "HG", "AG"])
    df["Date"] = pd.to_datetime(df["Date"], format="%d/%m/%Y", errors="coerce")
    df["HG"] = df["HG"].astype(int)
    df["AG"] = df["AG"].astype(int)
    df = df.dropna(subset=["Date"]).sort_values("Date").reset_index(drop=True)
    return df


def tabela_temporada(df: pd.DataFrame, season: int) -> pd.DataFrame:
    jogos = df[df.Season == season]
    times = sorted(set(jogos.Home) | set(jogos.Away))
    linhas = []
    for t in times:
        casa = jogos[jogos.Home == t]
        fora = jogos[jogos.Away == t]
        v = int((casa.HG > casa.AG).sum() + (fora.AG > fora.HG).sum())
        e = int((casa.HG == casa.AG).sum() + (fora.AG == fora.HG).sum())
        d = int((casa.HG < casa.AG).sum() + (fora.AG < fora.HG).sum())
        gp = int(casa.HG.sum() + fora.AG.sum())
        gc = int(casa.AG.sum() + fora.HG.sum())
        linhas.append(
            dict(time=t, P=v + e + d, V=v, E=e, D=d, GP=gp, GC=gc, SG=gp - gc,
                 Pts=3 * v + e)
        )
    tab = pd.DataFrame(linhas).sort_values(
        ["Pts", "V", "SG", "GP"], ascending=False
    ).reset_index(drop=True)
    tab["Pos"] = tab.index + 1
    return tab


def temporadas(df: pd.DataFrame) -> pd.DataFrame:
    linhas = []
    for season in sorted(df.Season.unique()):
        tab = tabela_temporada(df, int(season))
        fla = tab[tab.time == TEAM].iloc[0]
        linhas.append(
            dict(
                temporada=int(season),
                posicao=int(fla.Pos),
                times=int(len(tab)),
                pontos=int(fla.Pts),
                jogos=int(fla.P),
                vitorias=int(fla.V),
                empates=int(fla.E),
                derrotas=int(fla.D),
                gols_pro=int(fla.GP),
                gols_contra=int(fla.GC),
                saldo=int(fla.SG),
                aproveitamento=round(100 * fla.Pts / (3 * fla.P), 1),
                media_liga=round(tab.Pts.mean(), 1),
            )
        )
    return pd.DataFrame(linhas)


def confrontos(df: pd.DataFrame) -> pd.DataFrame:
    jogos = df[(df.Home == TEAM) | (df.Away == TEAM)].copy()
    jogos["adv"] = jogos.apply(lambda r: r.Away if r.Home == TEAM else r.Home, axis=1)
    jogos["gp"] = jogos.apply(lambda r: r.HG if r.Home == TEAM else r.AG, axis=1)
    jogos["gc"] = jogos.apply(lambda r: r.AG if r.Home == TEAM else r.HG, axis=1)
    linhas = []
    for adv, g in jogos.groupby("adv"):
        v = int((g.gp > g.gc).sum())
        e = int((g.gp == g.gc).sum())
        d = int((g.gp < g.gc).sum())
        linhas.append(
            dict(adversario=adv, jogos=len(g), vitorias=v, empates=e, derrotas=d,
                 gols_pro=int(g.gp.sum()), gols_contra=int(g.gc.sum()),
                 aproveitamento=round(100 * (3 * v + e) / (3 * len(g)), 1))
        )
    return pd.DataFrame(linhas).sort_values(
        ["aproveitamento", "jogos"], ascending=False
    ).reset_index(drop=True)


def rivais(df: pd.DataFrame) -> pd.DataFrame:
    linhas = []
    for season in sorted(df.Season.unique()):
        tab = tabela_temporada(df, int(season)).set_index("time")
        for r in RIVAIS + [TEAM]:
            if r in tab.index:
                linhas.append(dict(temporada=int(season), time=r,
                                   pontos=int(tab.loc[r, "Pts"])))
    return pd.DataFrame(linhas)


def sequencias(df: pd.DataFrame) -> dict:
    jogos = df[(df.Home == TEAM) | (df.Away == TEAM)].copy()
    jogos["gp"] = jogos.apply(lambda r: r.HG if r.Home == TEAM else r.AG, axis=1)
    jogos["gc"] = jogos.apply(lambda r: r.AG if r.Home == TEAM else r.HG, axis=1)
    res = []
    for _, r in jogos.iterrows():
        res.append("V" if r.gp > r.gc else ("E" if r.gp == r.gc else "D"))

    def maior(cond):
        melhor = atual = 0
        ini = melhor_ini = 0
        for i, x in enumerate(cond):
            if x:
                if atual == 0:
                    ini = i
                atual += 1
                if atual > melhor:
                    melhor, melhor_ini = atual, ini
            else:
                atual = 0
        if melhor == 0:
            return None
        fim = melhor_ini + melhor - 1
        return dict(tamanho=melhor,
                    inicio=str(jogos.iloc[melhor_ini].Date.date()),
                    fim=str(jogos.iloc[fim].Date.date()))

    invicto = [x != "D" for x in res]
    vitorias = [x == "V" for x in res]
    derrotas = [x == "D" for x in res]

    jogos["margem"] = jogos.gp - jogos.gc
    maior_goleada = jogos.loc[jogos.margem.idxmax()]
    pior_derrota = jogos.loc[jogos.margem.idxmin()]

    return dict(
        invicto=maior(invicto),
        vitorias=maior(vitorias),
        derrotas=maior(derrotas),
        maior_goleada=dict(
            data=str(maior_goleada.Date.date()),
            mandante=maior_goleada.Home,
            visitante=maior_goleada.Away,
            placar=f"{maior_goleada.HG}x{maior_goleada.AG}",
        ),
        pior_derrota=dict(
            data=str(pior_derrota.Date.date()),
            mandante=pior_derrota.Home,
            visitante=pior_derrota.Away,
            placar=f"{pior_derrota.HG}x{pior_derrota.AG}",
        ),
    )


def casa_fora(df: pd.DataFrame) -> dict:
    jogos = df[(df.Home == TEAM) | (df.Away == TEAM)].copy()
    saida = {}
    for rotulo, g in (("casa", jogos[jogos.Home == TEAM]), ("fora", jogos[jogos.Away == TEAM])):
        gp = g.HG if rotulo == "casa" else g.AG
        gc = g.AG if rotulo == "casa" else g.HG
        v = int((gp > gc).sum()); e = int((gp == gc).sum()); d = int((gp < gc).sum())
        saida[rotulo] = dict(jogos=len(g), vitorias=v, empates=e, derrotas=d,
                             gols_pro=int(gp.sum()), gols_contra=int(gc.sum()),
                             aproveitamento=round(100 * (3 * v + e) / (3 * len(g)), 1))
    return saida


def forma_movel(df: pd.DataFrame, janela: int = 10) -> pd.DataFrame:
    jogos = df[(df.Home == TEAM) | (df.Away == TEAM)].copy().reset_index(drop=True)
    pts = []
    for _, r in jogos.iterrows():
        gp = r.HG if r.Home == TEAM else r.AG
        gc = r.AG if r.Home == TEAM else r.HG
        pts.append(3 if gp > gc else (1 if gp == gc else 0))
    jogos["pts"] = pts
    jogos["pts10"] = jogos.pts.rolling(janela).sum()
    jogos["n"] = jogos.index + 1
    return jogos[["n", "Season", "Date", "pts10"]].dropna()


def graficos(tab_temp: pd.DataFrame, conf: pd.DataFrame, riv: pd.DataFrame,
             movel: pd.DataFrame) -> None:
    CHARTS.mkdir(exist_ok=True)
    plt.rcParams.update({
        "figure.facecolor": FUNDO, "axes.facecolor": FUNDO,
        "axes.edgecolor": "#333", "text.color": "#eee",
        "axes.labelcolor": "#eee", "xtick.color": "#bbb", "ytick.color": "#bbb",
        "grid.color": "#242424", "font.size": 11,
    })

    # 1. Pontos por temporada
    fig, ax = plt.subplots(figsize=(11, 5))
    barras = ax.bar(tab_temp.temporada.astype(str), tab_temp.pontos, color=VERMELHO)
    for b, (_, r) in zip(barras, tab_temp.iterrows()):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 1.5,
                f"{r.pontos}\n{r.posicao}º", ha="center", va="bottom",
                fontsize=8.5, color="#ddd")
    ax.plot(range(len(tab_temp)), tab_temp.media_liga, color=CINZA, lw=1.6,
            ls="--", marker="o", ms=3, label="Média da liga")
    ax.set_title("Flamengo: pontos por temporada no Brasileirão (2012-2026)",
                 color="white", fontsize=13, loc="left")
    ax.set_ylim(0, max(tab_temp.pontos) + 18)
    ax.grid(axis="y", alpha=0.4)
    ax.legend(frameon=False, loc="upper left")
    fig.tight_layout()
    fig.savefig(CHARTS / "pontos_por_temporada.png", dpi=150)
    plt.close(fig)

    # 2. Confrontos: top 12 adversários
    top = conf.sort_values("jogos", ascending=False).head(12).iloc[::-1]
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.barh(top.adversario, top.vitorias, color=VERMELHO, label="Vitórias")
    ax.barh(top.adversario, top.empates, left=top.vitorias, color="#555", label="Empates")
    ax.barh(top.adversario, top.derrotas, left=top.vitorias + top.empates,
            color="#2a2a2a", label="Derrotas")
    ax.set_title("Retrospecto contra os adversários mais frequentes",
                 color="white", fontsize=13, loc="left")
    ax.legend(frameon=False, loc="lower right")
    ax.grid(axis="x", alpha=0.3)
    fig.tight_layout()
    fig.savefig(CHARTS / "confrontos.png", dpi=150)
    plt.close(fig)

    # 3. Rivais: pontos por temporada
    fig, ax = plt.subplots(figsize=(11, 5.5))
    for time, g in riv.groupby("time"):
        destaque = time == TEAM
        ax.plot(g.temporada, g.pontos, marker="o", ms=3,
                color=VERMELHO if destaque else "#666",
                lw=3 if destaque else 1.1,
                alpha=1 if destaque else 0.75,
                label=time, zorder=3 if destaque else 2)
        if destaque:
            ax.annotate("Flamengo", (g.temporada.iloc[-1], g.pontos.iloc[-1]),
                        xytext=(6, 0), textcoords="offset points",
                        color=VERMELHO, fontsize=10, va="center")
    ax.set_title("Flamengo x rivais: pontos conquistados por temporada",
                 color="white", fontsize=13, loc="left")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(CHARTS / "rivais.png", dpi=150)
    plt.close(fig)

    # 4. Forma móvel
    fig, ax = plt.subplots(figsize=(11, 4.5))
    ax.plot(movel.n, movel.pts10, color=VERMELHO, lw=1.4)
    ax.fill_between(movel.n, movel.pts10, color=VERMELHO, alpha=0.18)
    ax.axhline(15, color=CINZA, ls="--", lw=1)
    ax.text(2, 15.6, "15 pts = 50% de aproveitamento", color=CINZA, fontsize=8)
    for season in sorted(movel.Season.unique()):
        n0 = movel[movel.Season == season].n.min()
        ax.axvline(n0, color="#2c2c2c", lw=0.8)
        ax.text(n0 + 1, ax.get_ylim()[1] * 0.96, str(int(season)), color="#777",
                fontsize=7.5, va="top")
    ax.set_ylim(0, 30)
    ax.set_title("Forma: pontos nos últimos 10 jogos, ao longo de 570 partidas",
                 color="white", fontsize=13, loc="left")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(CHARTS / "forma_movel.png", dpi=150)
    plt.close(fig)


def dashboard(dados: dict) -> None:
    DOCS.mkdir(exist_ok=True)
    (DOCS / "data.json").write_text(json.dumps(dados, ensure_ascii=False, indent=1),
                                    encoding="utf-8")
    (ROOT / "index.html").write_text(_HTML.replace("__DADOS__",
                                                   json.dumps(dados, ensure_ascii=False)),
                                     encoding="utf-8")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    df = load()
    tab_temp = temporadas(df)
    conf = confrontos(df)
    riv = rivais(df)
    seq = sequencias(df)
    cf = casa_fora(df)
    movel = forma_movel(df)

    tab_temp.to_csv(OUT / "flamengo_temporadas.csv", index=False)
    conf.to_csv(OUT / "confrontos.csv", index=False)
    riv.to_csv(OUT / "rivais.csv", index=False)

    jogos = df[(df.Home == TEAM) | (df.Away == TEAM)]
    v = int(((jogos.Home == TEAM) & (jogos.HG > jogos.AG)).sum() +
            ((jogos.Away == TEAM) & (jogos.AG > jogos.HG)).sum())
    e = int(((jogos.Home == TEAM) & (jogos.HG == jogos.AG)).sum() +
            ((jogos.Away == TEAM) & (jogos.AG == jogos.HG)).sum())
    d = len(jogos) - v - e
    gf = int(jogos[jogos.Home == TEAM].HG.sum() + jogos[jogos.Away == TEAM].AG.sum())
    ga = int(jogos[jogos.Home == TEAM].AG.sum() + jogos[jogos.Away == TEAM].HG.sum())

    dados = dict(
        meta=dict(
            clube="Flamengo",
            competicao="Campeonato Brasileiro Série A",
            temporadas=[int(t) for t in tab_temp.temporada],
            partidas=int(len(jogos)),
            fonte="football-data.co.uk (resultados abertos)",
            atualizado="2026-12-29",
        ),
        total=dict(jogos=len(jogos), vitorias=v, empates=e, derrotas=d,
                   gols_pro=gf, gols_contra=ga, saldo=gf - ga,
                   aproveitamento=round(100 * (3 * v + e) / (3 * len(jogos)), 1),
                   pontos=3 * v + e),
        temporadas=tab_temp.to_dict(orient="records"),
        casa_fora=cf,
        confrontos=conf.sort_values("jogos", ascending=False).head(12).to_dict(orient="records"),
        melhores=[r for r in conf[conf.jogos >= 8].head(5).to_dict(orient="records")],
        piores=[r for r in conf[conf.jogos >= 8].tail(5).to_dict(orient="records")],
        rivais=[dict(time=t, serie=g[["temporada", "pontos"]].to_dict(orient="records"))
                for t, g in riv.groupby("time")],
        sequencias=seq,
        forma_movel=[dict(n=int(r.n), t=int(r.Season), pts10=float(r.pts10))
                     for r in movel.itertuples()],
    )

    graficos(tab_temp, conf, riv, movel)
    dashboard(dados)

    melhor = tab_temp.loc[tab_temp.pontos.idxmax()]
    pior = tab_temp.loc[tab_temp.pontos.idxmin()]
    print(f"Partidas: {len(jogos)} | {v}V {e}E {d}D | {gf} gols pró, {ga} contra")
    print(f"Melhor temporada: {int(melhor.temporada)} - {int(melhor.pontos)} pts "
          f"({int(melhor.posicao)}º)")
    print(f"Pior temporada: {int(pior.temporada)} - {int(pior.pontos)} pts "
          f"({int(pior.posicao)}º)")
    print(f"Títulos (1º lugar): "
          f"{sorted(int(t) for t in tab_temp[tab_temp.posicao == 1].temporada)}")
    print("Arquivos gerados em data/processed, charts, docs/data.json e index.html")


_HTML = r"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Flamengo em Números · 2012-2026</title>
<script src="assets/chart.umd.min.js"></script>
<style>
  :root{--bg:#0e0e10;--bg2:#131316;--card:#17171a;--line:#2a2a30;--ink:#f4f4f6;--ink2:#c8c8ce;
        --muted:#8f8f98;--faint:#6d6d76;--vermelho:#e30613;--vermelho2:#ff3b46;
        --shadow:0 1px 2px rgba(0,0,0,.5);}
  *{box-sizing:border-box}
  html,body{margin:0;background:var(--bg);color:var(--ink)}
  body{font-family:"Segoe UI",-apple-system,BlinkMacSystemFont,Roboto,Helvetica,Arial,sans-serif;font-size:14px;line-height:1.5;-webkit-font-smoothing:antialiased}
  header{background:var(--bg2);border-bottom:1px solid var(--line);border-top:3px solid var(--vermelho);padding:18px 22px 16px}
  .wrap{max-width:1380px;margin:0 auto}
  h1{font-family:inherit;font-size:24px;font-weight:660;letter-spacing:-.02em;margin:0 0 6px;line-height:1.2}
  h1 span{color:var(--vermelho2);font-style:normal}
  .sub{color:var(--ink2);max-width:920px;font-size:13.5px;line-height:1.55;margin:0 0 12px}
  .meta{display:flex;flex-wrap:wrap;gap:8px;font-size:11.5px;color:var(--ink2)}
  .meta>span{border:1px solid var(--line);border-radius:6px;padding:5px 9px;background:#191a1e}
  .meta b{color:var(--ink);font-weight:600}
  main{padding:18px 22px 40px}
  .cards{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin:0 0 16px}
  .card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px 15px 13px;box-shadow:var(--shadow)}
  .card:nth-child(-n+2){grid-column:span 2;border-top:3px solid var(--vermelho)}
  .card .n{font-family:inherit;font-size:24px;font-weight:660;line-height:1.1;letter-spacing:-.02em}
  .card:nth-child(-n+2) .n{font-size:34px}
  .card .l{color:var(--muted);font-size:10.5px;margin-top:6px;line-height:1.4;text-transform:uppercase;letter-spacing:.06em}
  section{margin:0 0 16px;padding:0;border-top:0}
  h2{font-family:inherit;font-size:15px;font-weight:650;margin:0 0 2px;letter-spacing:-.005em}
  .nota{color:var(--muted);font-size:12px;margin:0 0 10px;line-height:1.5;max-width:920px}
  .grafico{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:15px 16px 13px;box-shadow:var(--shadow)}
  canvas{max-height:340px}
  table{width:100%;border-collapse:collapse;font-size:12px;font-variant-numeric:tabular-nums}
  th,td{text-align:right;padding:7px 10px 7px 0;border-bottom:1px solid #24242a;white-space:nowrap}
  th:first-child,td:first-child{text-align:left}
  th{color:var(--muted);font-weight:650;font-size:10px;text-transform:uppercase;letter-spacing:.06em;border-bottom:1px solid var(--line)}
  tbody tr:hover{background:#1d1d22}
  .destaque{color:var(--vermelho2);font-weight:600}
  .duas{display:grid;grid-template-columns:1fr 1fr;gap:14px}
  .duas h3{font-size:10.5px;margin:0 0 8px;color:var(--muted);text-transform:uppercase;letter-spacing:.06em;font-weight:650}
  .duas table{font-size:12px}
  footer{border-top:1px solid var(--line);background:var(--bg2);padding:16px 22px;color:var(--faint);font-size:11px}
  a{color:var(--vermelho2);text-decoration:none}
  @media(max-width:1080px){.cards{grid-template-columns:1fr 1fr}.card:nth-child(-n+2){grid-column:span 2}.duas{grid-template-columns:1fr}}
  @media(max-width:640px){.cards{grid-template-columns:1fr}.card:nth-child(-n+2){grid-column:span 1}.card:nth-child(-n+2) .n{font-size:26px}main{padding:14px}}
</style>
</head>
<body>
<header><div class="wrap">
  <h1>Flamengo em <span>Números</span></h1>
  <p class="sub" id="sub"></p>
  <div class="meta" id="meta"></div>
</div></header>

<main class="wrap">
  <div class="cards" id="cards"></div>

  <section>
    <h2>Pontos por temporada</h2>
    <p class="nota">Cada barra é uma temporada da Série A; o número em cima mostra os pontos e a
    posição final. A linha tracejada é a média de pontos da liga naquele ano — a distância entre
    as duas é o tamanho da vantagem do Flamengo sobre o resto da tabela.</p>
    <div class="grafico"><canvas id="c1"></canvas></div>
  </section>

  <section>
    <h2>Retrospecto contra os adversários mais frequentes</h2>
    <p class="nota">Vitórias, empates e derrotas nos 15 anos de Série A, para os adversários
    que o Flamengo mais enfrentou no período.</p>
    <div class="grafico"><canvas id="c2"></canvas></div>
  </section>

  <section>
    <h2>Flamengo x rivais</h2>
    <p class="nota">Pontos por temporada de cada rival que disputou a Série A no mesmo ano.
    Linhas interrompidas são anos em que o clube não estava na primeira divisão.</p>
    <div class="grafico"><canvas id="c3"></canvas></div>
  </section>

  <section>
    <h2>Forma ao longo de 570 partidas</h2>
    <p class="nota">Pontos conquistados nos últimos 10 jogos, partida a partida. As linhas
    verticais marcam a virada de cada temporada; a linha tracejada é 50% de aproveitamento.</p>
    <div class="grafico"><canvas id="c4"></canvas></div>
  </section>

  <section>
    <h2>Temporada a temporada</h2>
    <p class="nota">Tabela completa do período: posição, pontos, aproveitamento e saldo de gols.</p>
    <div class="grafico" style="overflow-x:auto"><table id="tab"></table></div>
  </section>

  <section>
    <h2>Onde o Flamengo manda e onde sofre</h2>
    <p class="nota">Aproveitamento contra cada adversário, considerando só quem enfrentou o
    Flamengo pelo menos 8 vezes na Série A. À esquerda, as melhores campanhas; à direita, as
    pedras no caminho.</p>
    <div class="duas">
      <div class="grafico"><h3>Melhores retrospectos</h3><table id="mel"></table></div>
      <div class="grafico"><h3>Piores retrospectos</h3><table id="pior"></table></div>
    </div>
  </section>

  <section>
    <h2>Recordes do período</h2>
    <div class="cards" id="rec"></div>
  </section>
</main>

<footer><div class="wrap">
  Dados: resultados abertos do Campeonato Brasileiro Série A (football-data.co.uk), 2012-2026.
  Projeto de análise e visualização de dados feito por Pablo Pietro.
</div></footer>

<script>
const D = __DADOS__;
const VERM = '#e30613', CINZA = '#8f8f98';
Chart.defaults.color = '#8f8f98';
Chart.defaults.borderColor = '#2a2a30';
Chart.defaults.font.family = 'ui-sans-serif, system-ui, sans-serif';

const f = (n, d=1) => n.toLocaleString('pt-BR', {minimumFractionDigits:d, maximumFractionDigits:d});
document.getElementById('meta').innerHTML =
  '<span><b>' + D.total.jogos + ' partidas</b> de Série A</span>' +
  '<span><b>' + D.meta.temporadas[0] + '–' + D.meta.temporadas[D.meta.temporadas.length-1] + '</b></span>' +
  '<span>' + D.meta.fonte + '</span>' +
  '<span>Atualizado ' + D.meta.atualizado.split('-').reverse().join('/') + '</span>';
document.getElementById('sub').textContent =
  `Todas as ${D.total.jogos} partidas do Flamengo no ${D.meta.competicao} entre ` +
  `${D.meta.temporadas[0]} e ${D.meta.temporadas[D.meta.temporadas.length-1]}: ` +
  `pontos, posições, confrontos diretos e forma. Dados abertos, análise reproduzível.`;

const cards = [
  [D.total.jogos, 'partidas analisadas'],
  [f(D.total.aproveitamento,1) + '%', 'aproveitamento geral'],
  [`${D.total.vitorias}V ${D.total.empates}E ${D.total.derrotas}D`, 'campanha no período'],
  [D.total.gols_pro, 'gols marcados'],
  [D.total.gols_contra, 'gols sofridos'],
  [(D.total.saldo>0?'+':'') + D.total.saldo, 'saldo de gols'],
  [D.temporadas.filter(t=>t.posicao===1).length, 'títulos brasileiros'],
  [D.temporadas.filter(t=>t.posicao<=4).length, 'temporadas no G4'],
];
document.getElementById('cards').innerHTML = cards.map(([n,l]) =>
  `<div class="card"><div class="n">${n}</div><div class="l">${l}</div></div>`).join('');

const rotulos = {
  id:'rotulos',
  afterDatasetsDraw(chart){
    const {ctx} = chart;
    const ds = chart.data.datasets[0];
    const meta = chart.getDatasetMeta(0);
    ctx.save(); ctx.textAlign='center'; ctx.fillStyle='#eaeaea';
    ctx.font='600 11px ui-sans-serif, system-ui, sans-serif';
    meta.data.forEach((bar,i)=>{
      const t = D.temporadas[i];
      ctx.fillText(t.pontos, bar.x, bar.y - 14);
      ctx.fillStyle='#8a8a8a'; ctx.font='500 10px ui-sans-serif, system-ui, sans-serif';
      ctx.fillText(t.posicao + 'º', bar.x, bar.y - 3);
      ctx.fillStyle='#eaeaea'; ctx.font='600 11px ui-sans-serif, system-ui, sans-serif';
    });
    ctx.restore();
  }
};

new Chart(document.getElementById('c1'), {
  plugins:[rotulos],
  type:'bar',
  data:{ labels:D.temporadas.map(t=>t.temporada),
    datasets:[
      {label:'Pontos do Flamengo', data:D.temporadas.map(t=>t.pontos),
       backgroundColor:VERM, borderRadius:5},
      {label:'Média da liga', data:D.temporadas.map(t=>t.media_liga), type:'line',
       borderColor:CINZA, backgroundColor:CINZA, pointBackgroundColor:CINZA, borderDash:[6,5], pointRadius:3, borderWidth:1.6, tension:.2}
    ]},
  options:{ plugins:{legend:{position:'bottom', labels:{boxWidth:12}},
      tooltip:{callbacks:{afterBody:(i)=>`${D.temporadas[i[0].dataIndex].posicao}º lugar · `+
        `${f(D.temporadas[i[0].dataIndex].aproveitamento)}% de aproveitamento`}}},
    layout:{padding:{top:24}},
    scales:{y:{beginAtZero:true, grid:{color:'#2a2a30'}}, x:{grid:{display:false}}}}
});

const freq = [...D.confrontos].sort((a,b)=>b.jogos-a.jogos).reverse();
new Chart(document.getElementById('c2'), {
  type:'bar',
  data:{ labels:freq.map(c=>c.adversario),
    datasets:[
      {label:'Vitórias', data:freq.map(c=>c.vitorias), backgroundColor:VERM},
      {label:'Empates', data:freq.map(c=>c.empates), backgroundColor:'#8e8f96'},
      {label:'Derrotas', data:freq.map(c=>c.derrotas), backgroundColor:'#4b4c55'}
    ]},
  options:{ indexAxis:'y', plugins:{legend:{labels:{boxWidth:12}},
      tooltip:{callbacks:{afterBody:(i)=>`${freq[i[0].dataIndex].jogos} jogos · `+
        `${f(freq[i[0].dataIndex].aproveitamento)}% de aproveitamento`}}},
    scales:{x:{stacked:true, grid:{color:'#2a2a30'}}, y:{stacked:true, grid:{display:false}}}}
});

const rivais = D.rivais.filter(r=>r.serie.length>0);
new Chart(document.getElementById('c3'), {
  type:'line',
  data:{ labels:D.meta.temporadas,
    datasets:rivais.map(r=>({
      label:r.time,
      data:D.meta.temporadas.map(t=>{
        const p = r.serie.find(s=>s.temporada===t); return p ? p.pontos : null;
      }),
      borderColor: r.time==='Flamengo RJ' ? VERM : '#5c5c5c',
      borderWidth: r.time==='Flamengo RJ' ? 3 : 1.2,
      pointRadius: r.time==='Flamengo RJ' ? 3 : 2,
      tension:.25, spanGaps:false
    }))},
  options:{ plugins:{legend:{labels:{boxWidth:14, usePointStyle:true, pointStyle:'line', filter:(l)=>true}}},
    scales:{y:{grid:{color:'#2a2a30'}}, x:{grid:{display:false}}}}
});

new Chart(document.getElementById('c4'), {
  type:'line',
  data:{ labels:D.forma_movel.map(x=>x.n),
    datasets:[{label:'Pontos nos últimos 10 jogos', data:D.forma_movel.map(x=>x.pts10),
      borderColor:VERM, backgroundColor:'rgba(227,6,19,.16)', fill:true,
      pointRadius:0, borderWidth:1.3, tension:.15}]},
  options:{ plugins:{legend:{display:false},
      tooltip:{callbacks:{title:(i)=>`Partida #${D.forma_movel[i[0].dataIndex].n} · `+
        `${D.forma_movel[i[0].dataIndex].t}`, label:(i)=>`${i.parsed.y} pontos`}}},
    scales:{x:{ticks:{maxTicksLimit:12}, grid:{display:false}},
      y:{beginAtZero:true, max:30, grid:{color:'#2a2a30'}}}}
});

const cols = ['Temporada','Pos.','Pts','J','V','E','D','GP','GC','SG','Aprov.','Média liga'];
document.getElementById('tab').innerHTML =
  `<thead><tr>${cols.map(c=>`<th>${c}</th>`).join('')}</tr></thead><tbody>` +
  [...D.temporadas].sort((a,b)=>b.temporada-a.temporada).map(t=>
    `<tr><td>${t.temporada}</td><td class="${t.posicao===1?'destaque':''}">${t.posicao}º</td>
     <td class="destaque">${t.pontos}</td><td>${t.jogos}</td><td>${t.vitorias}</td>
     <td>${t.empates}</td><td>${t.derrotas}</td><td>${t.gols_pro}</td><td>${t.gols_contra}</td>
     <td>${t.saldo>0?'+':''}${t.saldo}</td><td>${f(t.aproveitamento)}%</td>
     <td>${f(t.media_liga)}</td></tr>`).join('') + '</tbody>';

const linhaRetro = (c) => `<tr><td>${c.adversario}</td><td>${c.jogos}</td>
  <td>${c.vitorias}V ${c.empates}E ${c.derrotas}D</td>
  <td class="${c.aproveitamento>=50?'destaque':''}">${f(c.aproveitamento)}%</td></tr>`;
const cab = `<thead><tr><th>Adversário</th><th>J</th><th>Campanha</th><th>Aprov.</th></tr></thead>`;
document.getElementById('mel').innerHTML = cab + '<tbody>' +
  D.melhores.map(linhaRetro).join('') + '</tbody>';
document.getElementById('pior').innerHTML = cab + '<tbody>' +
  [...D.piores].reverse().map(linhaRetro).join('') + '</tbody>';

const s = D.sequencias;
const rec = [
  [`${s.invicto.tamanho} jogos`, `maior invencibilidade (${s.invicto.inicio} a ${s.invicto.fim})`],
  [`${s.vitorias.tamanho} jogos`, `maior sequência de vitórias (${s.vitorias.inicio} a ${s.vitorias.fim})`],
  [s.maior_goleada.placar, `maior goleada · ${s.maior_goleada.mandante} x ${s.maior_goleada.visitante}`],
  [s.pior_derrota.placar, `pior derrota · ${s.pior_derrota.mandante} x ${s.pior_derrota.visitante}`],
  [`${f(D.casa_fora.casa.aproveitamento)}%`, `aproveitamento em casa (${D.casa_fora.casa.jogos} jogos)`],
  [`${f(D.casa_fora.fora.aproveitamento)}%`, `aproveitamento fora (${D.casa_fora.fora.jogos} jogos)`],
];
document.getElementById('rec').innerHTML = rec.map(([n,l]) =>
  `<div class="card"><div class="n">${n}</div><div class="l">${l}</div></div>`).join('');
</script>
</body>
</html>
"""


if __name__ == "__main__":
    main()

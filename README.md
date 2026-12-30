# Flamengo em Números

**Todas as 570 partidas do Flamengo no Campeonato Brasileiro Série A entre 2012 e 2026, transformadas em análise: pontos, posições, confrontos diretos, forma e recordes.**

Dashboard: **https://pablopietro-data.github.io/flamengo-em-numeros/** (ou [abra o index.html](index.html) localmente)

![Pontos por temporada](charts/pontos_por_temporada.png)

## O que este projeto responde

- Como o Flamengo pontuou em cada uma das 15 temporadas, comparado com a média da liga?
- Qual é o retrospecto contra cada adversário, e contra quem o time manda e contra quem sofre?
- Como o Flamengo se compara aos rivais ano a ano?
- Qual foi a maior invencibilidade, a maior sequência de vitórias, a maior goleada e a pior derrota?
- Como a forma oscilou ao longo de 570 partidas?

## Principais números (2012-2026)

| Métrica | Valor |
| --- | --- |
| Partidas | 570 |
| Campanha | 283V · 141E · 146D |
| Aproveitamento | 57,9% |
| Gols | 887 marcados · 598 sofridos (+289) |
| Títulos | 2019, 2020, 2025, 2026 |
| Melhor temporada | 2019 — 90 pontos (1º) |
| Pior temporada | 2013 — 49 pontos (11º) |
| Maior invencibilidade | 24 jogos (out/2018 a jul/2019) |
| Maior goleada | Flamengo 8x0 Vasco |
| Aproveitamento em casa | 67,6% |
| Aproveitamento fora | 48,2% |

## O que tem aqui

```
.
├── data/
│   ├── bra.csv                  # resultados brutos da Série A (fonte aberta)
│   └── processed/               # tabelas geradas: temporadas, confrontos, rivais
├── src/
│   └── analysis.py              # coleta, limpeza, métricas, gráficos e dashboard
├── charts/                      # gráficos em PNG gerados pelo script
├── docs/data.json               # os números do dashboard em JSON
├── assets/chart.umd.min.js      # Chart.js local, sem depender de CDN
└── index.html                   # dashboard (autocontido, abre no navegador)
```

## Como rodar

```bash
pip install pandas matplotlib
python src/analysis.py
```

O script lê `data/bra.csv`, calcula as tabelas de cada temporada, escreve os CSVs em
`data/processed/`, gera os gráficos em `charts/`, o `docs/data.json` e reescreve o
`index.html` com os números atualizados.

## Fonte dos dados

Resultados abertos do Campeonato Brasileiro Série A, publicados por
[football-data.co.uk](https://www.football-data.co.uk/brazil.php). O arquivo `data/bra.csv`
está versionado no repositório para a análise ser reproduzível sem depender da rede.

## Decisões de análise

- **Pontos e classificação** são recalculados a partir dos resultados, não copiados de tabelas
  publicadas, para que qualquer temporada possa ser reauditada.
- **Média da liga** é a média de pontos de todos os clubes naquela temporada: mostra o tamanho
  da vantagem do Flamengo sobre o resto da tabela, não só a posição final.
- **Confrontos diretos** contam apenas partidas de Série A no período. O recorte de
  aproveitamento por adversário exige pelo menos 8 jogos para evitar distorção de amostra.
- **Rivais** aparecem apenas nos anos em que disputaram a Série A; a linha é interrompida nos
  anos de Série B.

## Reprodutibilidade

Toda a análise é reproduzível: rode o script e os números têm que bater.

---

## Checagem visual antes de publicar

Dashboard quebrado no celular passa despercebido: rótulo de eixo amontoado, tabela que estoura a tela, texto cortado. O repositório tem um validador que renderiza o `index.html` no Chrome em várias larguras e falha quando encontra esse tipo de erro.

```bash
python3 tools/visual_check.py
python3 tools/visual_check.py --widths 360,390,768,1280,1440 --screenshots out/visual
python3 tools/visual_check.py --url https://pablopietro-data.github.io/flamengo-em-numeros/
```

Ele acusa rolagem lateral, elemento vazando da viewport, texto cortado, rótulo de eixo sobreposto ou maior que a área do gráfico, canvas estreito demais e texto abaixo de 10 px. Sai com código 1 quando encontra erro, então serve de portão em pipeline, e roda no GitHub Actions a cada push (`.github/workflows/visual-check.yml`).

---

Feito por **Pablo Pietro** · [LinkedIn](https://www.linkedin.com/in/pablo-pietro-pcd/)

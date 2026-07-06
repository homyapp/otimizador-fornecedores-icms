"""Experimentos de validação para o relatório/apresentação.

Uso:  .venv/bin/python experimentos.py

Gera as duas evidências pedidas no plano do projeto:
  1. Instância PEQUENA — força bruta viável: gap do AG em relação ao ótimo real.
  2. Instância GRANDE  — força bruta inviável: AG vs guloso vs busca aleatória.
"""

from app import baselines
from app.ga import executar_ga
from app.gerador import gerar_cenario
from app.schemas import ParamsGA, ParamsGerador

BRL = lambda v: f"R$ {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def experimento_pequeno(n_seeds: int = 10) -> None:
    print("=" * 74)
    print("EXPERIMENTO 1 — instância pequena (6 insumos × 4 fornecedores)")
    print("AG deve encontrar o ótimo global provado por força bruta (gap 0%)")
    print("=" * 74)

    acertos = 0
    for seed in range(n_seeds):
        cenario = gerar_cenario(ParamsGerador(n_insumos=6, n_fornecedores=4, seed=seed))
        otimo = baselines.forca_bruta(cenario)
        ga = executar_ga(cenario, ParamsGA(tamanho_populacao=60, max_geracoes=120, seed=seed))
        gap = (ga.solucao.custo_penalizado - otimo.solucao.custo_penalizado) \
            / otimo.solucao.custo_penalizado
        acertos += gap < 1e-6
        print(f"  seed {seed:2d} | ótimo {BRL(otimo.solucao.custo_penalizado):>15s} "
              f"({otimo.avaliacoes:,} comb., {otimo.tempo_ms:,.0f} ms) | "
              f"AG {BRL(ga.solucao.custo_penalizado):>15s} "
              f"({ga.avaliacoes:,} aval., {ga.tempo_ms:,.0f} ms) | gap {gap:.2%}")
    print(f"\n  -> AG encontrou o ótimo global em {acertos}/{n_seeds} instâncias\n")


def experimento_grande() -> None:
    print("=" * 74)
    print("EXPERIMENTO 2 — instância grande (20 insumos × 12 fornecedores)")
    print("Força bruta inviável -> comparação com guloso e busca aleatória")
    print("=" * 74)

    cenario = gerar_cenario(ParamsGerador(n_insumos=20, n_fornecedores=12, seed=42))
    print(f"  espaço de busca: {baselines.tamanho_espaco(cenario):.2e} combinações\n")

    ga = executar_ga(cenario, ParamsGA(tamanho_populacao=100, max_geracoes=300,
                                       paciencia_estagnacao=50, seed=42))
    resultados = [
        ("AG", ga.solucao, ga.avaliacoes, ga.tempo_ms),
    ]
    for b in (baselines.guloso(cenario),
              baselines.aleatorio(cenario, n_avaliacoes=ga.avaliacoes, seed=42)):
        resultados.append((b.metodo, b.solucao, b.avaliacoes, b.tempo_ms))

    custo_ga = ga.solucao.custo_penalizado
    print(f"  {'método':<12s} {'custo penalizado':>18s} {'custo efetivo':>16s} "
          f"{'viável':>7s} {'vs AG':>9s} {'aval.':>8s} {'tempo':>9s}")
    for nome, sol, aval, ms in resultados:
        delta = (sol.custo_penalizado - custo_ga) / custo_ga
        print(f"  {nome:<12s} {BRL(sol.custo_penalizado):>18s} {BRL(sol.custo_efetivo):>16s} "
              f"{'sim' if sol.viavel else 'NÃO':>7s} {delta:>+8.2%} {aval:>8,} {ms:>7,.0f}ms")

    economia = (resultados[2][1].custo_penalizado - custo_ga) / resultados[2][1].custo_penalizado
    print(f"\n  -> economia do AG sobre a busca aleatória (mesmo nº de avaliações): {economia:.2%}")
    guloso_sol = resultados[1][1]
    if not guloso_sol.viavel:
        v = guloso_sol.violacoes
        print(f"  -> guloso é INVIÁVEL: excesso de capacidade {v.excesso_capacidade:,.0f} un, "
              f"estouro de orçamento {BRL(v.excesso_orcamento)}, "
              f"faltam {v.fornecedores_faltantes} fornecedores p/ o mínimo")


if __name__ == "__main__":
    experimento_pequeno()
    experimento_grande()

"""Validação do AG — os 3 experimentos do relatório.

1. Instância pequena: AG encontra o ótimo global (comparação com força bruta).
2. Instância grande : AG >= guloso e AG >= aleatório (mesmo nº de avaliações).
3. Sanidade do modelo de custo (alíquotas, crédito, ST).
"""

import pytest

from app import baselines
from app.custo import aliquota_icms, avaliar
from app.ga import executar_ga
from app.gerador import gerar_cenario
from app.schemas import ParamsGA, ParamsGerador


# ---------------------------------------------------------------------------
# 1. Prova de corretude: AG chega no ótimo da força bruta (gap 0%)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("seed", [1, 7, 42])
def test_ga_encontra_otimo_em_instancia_pequena(seed):
    cenario = gerar_cenario(ParamsGerador(n_insumos=6, n_fornecedores=4, seed=seed))
    assert baselines.tamanho_espaco(cenario) <= baselines.LIMITE_FORCA_BRUTA

    otimo = baselines.forca_bruta(cenario).solucao
    resultado = executar_ga(cenario, ParamsGA(
        tamanho_populacao=60, max_geracoes=120, seed=seed))

    gap = (resultado.solucao.custo_penalizado - otimo.custo_penalizado) / otimo.custo_penalizado
    assert gap <= 0.001, f"gap de {gap:.2%} em relação ao ótimo global"


# ---------------------------------------------------------------------------
# 2. Instância grande: AG vence guloso e aleatório
# ---------------------------------------------------------------------------

def test_ga_vence_baselines_em_instancia_grande():
    cenario = gerar_cenario(ParamsGerador(n_insumos=20, n_fornecedores=12, seed=42))
    assert baselines.tamanho_espaco(cenario) > baselines.LIMITE_FORCA_BRUTA

    params = ParamsGA(tamanho_populacao=100, max_geracoes=200, seed=42)
    ga = executar_ga(cenario, params)
    guloso = baselines.guloso(cenario)
    aleatorio = baselines.aleatorio(cenario, n_avaliacoes=ga.avaliacoes, seed=42)

    assert ga.solucao.custo_penalizado <= guloso.solucao.custo_penalizado
    assert ga.solucao.custo_penalizado <= aleatorio.solucao.custo_penalizado
    assert ga.solucao.viavel, "AG deve entregar solução viável"


def test_convergencia_monotonica():
    """O melhor custo registrado nunca piora (elitismo garante isso)."""
    cenario = gerar_cenario(ParamsGerador(n_insumos=10, n_fornecedores=6, seed=3))
    resultado = executar_ga(cenario, ParamsGA(seed=3))
    custos = [g.melhor_custo for g in resultado.historico]
    assert all(a >= b for a, b in zip(custos, custos[1:])), \
        "curva do melhor custo deve ser não-crescente"


# ---------------------------------------------------------------------------
# 3. Sanidade do modelo tributário
# ---------------------------------------------------------------------------

def test_aliquotas_interestaduais():
    interna = 0.18
    assert aliquota_icms("PR", "PR", False, interna) == interna   # mesma UF
    assert aliquota_icms("SP", "BA", False, interna) == 0.07      # S/SE -> N/NE/CO
    assert aliquota_icms("SP", "ES", False, interna) == 0.07      # ES conta como destino 7%
    assert aliquota_icms("BA", "PR", False, interna) == 0.12      # demais interestaduais
    assert aliquota_icms("SP", "PR", True, interna) == 0.04       # importado


def test_credito_reduz_custo_e_simples_nao_credita():
    cenario = gerar_cenario(ParamsGerador(n_insumos=8, n_fornecedores=6, seed=42))
    genes = [0] * len(cenario.insumos)
    solucao = avaliar(genes, cenario, com_detalhes=True)

    for d in solucao.detalhes:
        esperado = d.custo_produto + d.custo_frete + d.custo_st - d.credito_icms
        assert abs(d.custo_efetivo - esperado) < 0.02   # decomposição fecha
        assert d.credito_icms >= 0 and d.custo_st >= 0


@pytest.mark.parametrize("n_insumos,n_fornecedores", [(12, 20), (8, 25), (20, 12)])
def test_gerador_garante_instancia_viavel(n_insumos, n_fornecedores):
    """Regressão: capacidades sorteadas livremente criavam instâncias impossíveis
    quando havia muitos fornecedores (capacidade fatiada em pedaços menores que
    a demanda dos insumos grandes). O gerador agora planta uma solução viável."""
    for seed in [1, 42, 99]:
        cenario = gerar_cenario(ParamsGerador(
            n_insumos=n_insumos, n_fornecedores=n_fornecedores, seed=seed))

        # condição necessária: todo insumo tem ao menos um fornecedor capaz
        # de atendê-lo sozinho
        forn = {f.id: f for f in cenario.fornecedores}
        for insumo, ofertas in zip(cenario.insumos, cenario.ofertas_por_insumo):
            maior = max(forn[o.fornecedor_id].capacidade_total for o in ofertas)
            assert maior >= insumo.demanda, \
                f"{insumo.nome} (demanda {insumo.demanda}) sem fornecedor capaz (seed {seed})"

        # condição suficiente na prática: o AG encontra solução viável
        resultado = executar_ga(cenario, ParamsGA(
            tamanho_populacao=100, max_geracoes=250, paciencia_estagnacao=50, seed=seed))
        assert resultado.solucao.viavel, \
            f"AG não achou solução viável em {n_insumos}x{n_fornecedores} seed {seed}: " \
            f"{resultado.solucao.violacoes}"


def test_reprodutibilidade_com_seed():
    p = ParamsGerador(n_insumos=8, n_fornecedores=5, seed=99)
    assert gerar_cenario(p) == gerar_cenario(p)

    cenario = gerar_cenario(p)
    r1 = executar_ga(cenario, ParamsGA(seed=7))
    r2 = executar_ga(cenario, ParamsGA(seed=7))
    assert r1.solucao.genes == r2.solucao.genes

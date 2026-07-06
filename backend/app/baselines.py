"""Baselines para validar e contextualizar o AG.

1. Força bruta  : enumera TODAS as combinações. Só viável em instâncias
                  pequenas — é a prova de que o AG acha o ótimo real (gap 0%).
2. Guloso       : para cada insumo, escolhe a oferta de menor custo efetivo
                  isolado. Ignora restrições acopladas (capacidade compartilhada,
                  orçamento, nº de fornecedores) — é exatamente onde ele falha.
3. Aleatório    : busca aleatória com o MESMO orçamento de avaliações do AG.
                  Comparação justa: mostra que o AG não ganha "por sorte".
"""

import itertools
import random
import time

from .custo import avaliar, custo_efetivo_item
from .schemas import Cenario, ResultadoBaseline

LIMITE_FORCA_BRUTA = 2_000_000   # nº máximo de combinações que aceitamos enumerar


def tamanho_espaco(cenario: Cenario) -> float:
    """Nº de combinações possíveis = Π (nº de ofertas por insumo)."""
    total = 1.0
    for ofertas in cenario.ofertas_por_insumo:
        total *= len(ofertas)
    return total


def forca_bruta(cenario: Cenario) -> ResultadoBaseline:
    inicio = time.perf_counter()
    espaco = tamanho_espaco(cenario)

    if espaco > LIMITE_FORCA_BRUTA:
        return ResultadoBaseline(
            metodo="forca_bruta", solucao=None, avaliacoes=0, tempo_ms=0.0,
            observacao=f"Inviável: {espaco:.2e} combinações (limite {LIMITE_FORCA_BRUTA:.0e}). "
                       "É exatamente por isso que usamos metaheurística.",
        )

    melhor = None
    avaliacoes = 0
    opcoes = [range(len(ofertas)) for ofertas in cenario.ofertas_por_insumo]
    for genes in itertools.product(*opcoes):
        s = avaliar(list(genes), cenario)
        avaliacoes += 1
        if melhor is None or s.custo_penalizado < melhor.custo_penalizado:
            melhor = s

    return ResultadoBaseline(
        metodo="forca_bruta",
        solucao=avaliar(melhor.genes, cenario, com_detalhes=True),
        avaliacoes=avaliacoes,
        tempo_ms=round((time.perf_counter() - inicio) * 1000, 1),
        observacao="Ótimo global garantido (enumeração completa).",
    )


def guloso(cenario: Cenario) -> ResultadoBaseline:
    """Sempre a oferta de menor custo efetivo por insumo, um insumo por vez."""
    inicio = time.perf_counter()
    fornecedores = {f.id: f for f in cenario.fornecedores}

    genes: list[int] = []
    for insumo, ofertas in zip(cenario.insumos, cenario.ofertas_por_insumo):
        custos = [
            custo_efetivo_item(insumo, o, fornecedores[o.fornecedor_id], cenario).custo_efetivo
            for o in ofertas
        ]
        genes.append(custos.index(min(custos)))

    solucao = avaliar(genes, cenario, com_detalhes=True)
    obs = "Menor custo efetivo por insumo, ignorando restrições globais."
    if not solucao.viavel:
        obs += " Resultado INVIÁVEL (viola restrições) — penalidade aplicada."

    return ResultadoBaseline(
        metodo="guloso", solucao=solucao,
        avaliacoes=sum(len(o) for o in cenario.ofertas_por_insumo),
        tempo_ms=round((time.perf_counter() - inicio) * 1000, 1),
        observacao=obs,
    )


def aleatorio(cenario: Cenario, n_avaliacoes: int, seed: int | None = 42) -> ResultadoBaseline:
    """Busca aleatória pura com orçamento de avaliações igual ao do AG."""
    inicio = time.perf_counter()
    rng = random.Random(seed)
    n_opcoes = [len(ofertas) for ofertas in cenario.ofertas_por_insumo]

    melhor = None
    for _ in range(n_avaliacoes):
        genes = [rng.randrange(n) for n in n_opcoes]
        s = avaliar(genes, cenario)
        if melhor is None or s.custo_penalizado < melhor.custo_penalizado:
            melhor = s

    return ResultadoBaseline(
        metodo="aleatorio",
        solucao=avaliar(melhor.genes, cenario, com_detalhes=True),
        avaliacoes=n_avaliacoes,
        tempo_ms=round((time.perf_counter() - inicio) * 1000, 1),
        observacao=f"Melhor de {n_avaliacoes} soluções sorteadas (mesmo nº de avaliações do AG).",
    )

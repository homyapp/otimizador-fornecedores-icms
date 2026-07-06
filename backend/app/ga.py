"""Algoritmo Genético escrito à mão (sem DEAP), para fins didáticos.

Mapeamento problema -> AG:
  Cromossomo : vetor de inteiros de tamanho N (nº de insumos);
               gene i = índice da oferta escolhida para o insumo i.
  Fitness    : -custo_penalizado (minimizamos custo; violações viram penalidade
               proporcional — ver custo.avaliar).
  Seleção    : torneio de k indivíduos (sorteia k, leva o melhor).
  Elitismo   : os n_elite melhores passam intactos para a próxima geração.
  Crossover  : uniforme (cada gene sorteia o pai) ou 1 ponto.
  Mutação    : cada gene tem probabilidade `taxa_mutacao` de trocar de fornecedor.
  Imigrantes : a cada geração, uma fração da população é substituída por
               indivíduos aleatórios ("random immigrants") — injeta diversidade
               contínua e evita convergência prematura em instâncias apertadas.
  Parada     : max_geracoes OU `paciencia_estagnacao` gerações sem melhora.
"""

import random
import time

from .custo import avaliar
from .schemas import Cenario, GeracaoInfo, ParamsGA, ResultadoGA, Solucao


def executar_ga(cenario: Cenario, params: ParamsGA) -> ResultadoGA:
    rng = random.Random(params.seed)
    inicio = time.perf_counter()

    n_genes = len(cenario.insumos)
    n_opcoes = [len(ofertas) for ofertas in cenario.ofertas_por_insumo]
    avaliacoes = 0

    # Regra de bolso: taxa de mutação 1/N mantém ~1 mutação por filho,
    # suficiente p/ explorar sem destruir os blocos bons do crossover.
    taxa_mutacao = params.taxa_mutacao if params.taxa_mutacao is not None else 1.0 / n_genes

    def fitness(genes: list[int]) -> Solucao:
        nonlocal avaliacoes
        avaliacoes += 1
        return avaliar(genes, cenario)

    # --- População inicial: aleatória uniforme ----------------------------
    populacao = [
        [rng.randrange(n_opcoes[i]) for i in range(n_genes)]
        for _ in range(params.tamanho_populacao)
    ]
    solucoes = [fitness(ind) for ind in populacao]

    melhor = min(solucoes, key=lambda s: s.custo_penalizado)
    historico: list[GeracaoInfo] = []
    sem_melhora = 0
    parou_por = "max_geracoes"
    geracao = 0

    for geracao in range(1, params.max_geracoes + 1):
        # --- Elitismo: os melhores sobrevivem intactos --------------------
        ordenados = sorted(range(len(populacao)), key=lambda i: solucoes[i].custo_penalizado)
        nova_pop = [populacao[i][:] for i in ordenados[: params.n_elite]]

        # --- Imigrantes aleatórios: diversidade contínua -------------------
        n_imigrantes = round(params.taxa_imigrantes * params.tamanho_populacao)
        for _ in range(min(n_imigrantes, params.tamanho_populacao - len(nova_pop))):
            nova_pop.append([rng.randrange(n_opcoes[i]) for i in range(n_genes)])

        # --- Reprodução até completar a população -------------------------
        while len(nova_pop) < params.tamanho_populacao:
            pai1 = _torneio(populacao, solucoes, params.k_torneio, rng)
            pai2 = _torneio(populacao, solucoes, params.k_torneio, rng)

            if rng.random() < params.taxa_crossover:
                filho = _crossover(pai1, pai2, params.tipo_crossover, rng)
            else:
                filho = pai1[:]                      # sem crossover: clona o pai

            _mutar(filho, n_opcoes, taxa_mutacao, rng)
            nova_pop.append(filho)

        populacao = nova_pop
        solucoes = [fitness(ind) for ind in populacao]

        # --- Estatísticas da geração e critério de parada ------------------
        melhor_geracao = min(solucoes, key=lambda s: s.custo_penalizado)
        if melhor_geracao.custo_penalizado < melhor.custo_penalizado - 1e-9:
            melhor = melhor_geracao
            sem_melhora = 0
        else:
            sem_melhora += 1

        historico.append(GeracaoInfo(
            geracao=geracao,
            melhor_custo=round(melhor.custo_penalizado, 2),
            custo_medio=round(sum(s.custo_penalizado for s in solucoes) / len(solucoes), 2),
        ))

        if sem_melhora >= params.paciencia_estagnacao:
            parou_por = "estagnacao"
            break

    tempo_ms = (time.perf_counter() - inicio) * 1000
    return ResultadoGA(
        solucao=avaliar(melhor.genes, cenario, com_detalhes=True),
        historico=historico,
        geracoes_executadas=geracao,
        avaliacoes=avaliacoes,
        tempo_ms=round(tempo_ms, 1),
        parou_por=parou_por,
    )


# ---------------------------------------------------------------------------
# Operadores genéticos
# ---------------------------------------------------------------------------

def _torneio(populacao: list[list[int]], solucoes: list[Solucao],
             k: int, rng: random.Random) -> list[int]:
    """Seleção por torneio: sorteia k competidores, vence o de menor custo."""
    indices = rng.sample(range(len(populacao)), k=min(k, len(populacao)))
    vencedor = min(indices, key=lambda i: solucoes[i].custo_penalizado)
    return populacao[vencedor]


def _crossover(pai1: list[int], pai2: list[int], tipo: str,
               rng: random.Random) -> list[int]:
    """Uniforme: cada gene vem de um pai sorteado. 1 ponto: corta e cola."""
    if tipo == "um_ponto" and len(pai1) > 1:
        ponto = rng.randrange(1, len(pai1))
        return pai1[:ponto] + pai2[ponto:]
    return [g1 if rng.random() < 0.5 else g2 for g1, g2 in zip(pai1, pai2)]


def _mutar(genes: list[int], n_opcoes: list[int], taxa: float,
           rng: random.Random) -> None:
    """Mutação: cada gene tem probabilidade `taxa` de trocar para outra oferta."""
    for i in range(len(genes)):
        if rng.random() < taxa and n_opcoes[i] > 1:
            atual = genes[i]
            novo = rng.randrange(n_opcoes[i] - 1)
            genes[i] = novo if novo < atual else novo + 1   # garante troca real

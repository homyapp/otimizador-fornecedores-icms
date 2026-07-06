"""Modelo de custo efetivo de compra com regras de ICMS (simplificado, didático).

Regras implementadas (simplificações documentadas no README):

1. Alíquota de ICMS da operação:
   - mesma UF (origem == destino)      -> alíquota interna do destino (ex.: 18%)
   - produto importado                 -> 4%  (Resolução SF 13/2012)
   - origem Sul/Sudeste (exceto ES) e
     destino Norte/NE/CO ou ES         -> 7%
   - demais operações interestaduais   -> 12%

2. Crédito de ICMS (comprador em regime não-cumulativo):
   - crédito = alíquota × preço  (ICMS destacado na nota, embutido no preço)
   - fornecedor do Simples Nacional  -> sem crédito (simplificação)
   - operação com ICMS-ST            -> sem crédito (imposto "morre" no ST)

3. ICMS-ST (substituição tributária), quando incide:
   - ST = preço × (1 + MVA) × alíquota_interna_destino − ICMS_destacado
   - é custo NÃO recuperável para o comprador.

custo_efetivo = preço + frete + ST − crédito_ICMS
"""

from .schemas import (Cenario, DetalheEscolha, Fornecedor, Insumo, Oferta,
                      Solucao, Violacoes)

# Regiões p/ regra dos 7%: origem S/SE (exceto ES) -> destino N/NE/CO+ES
SUL_SUDESTE = {"SP", "RJ", "MG", "PR", "SC", "RS"}          # ES fica de fora de propósito
NORTE_NE_CO_ES = {
    "AC", "AP", "AM", "PA", "RO", "RR", "TO",               # Norte
    "AL", "BA", "CE", "MA", "PB", "PE", "PI", "RN", "SE",   # Nordeste
    "DF", "GO", "MT", "MS",                                 # Centro-Oeste
    "ES",
}


def aliquota_icms(origem: str, destino: str, importado: bool, aliquota_interna: float) -> float:
    """Alíquota de ICMS aplicável à operação de compra."""
    if origem == destino:
        return aliquota_interna
    if importado:
        return 0.04
    if origem in SUL_SUDESTE and destino in NORTE_NE_CO_ES:
        return 0.07
    return 0.12


def custo_efetivo_item(insumo: Insumo, oferta: Oferta, fornecedor: Fornecedor,
                       cenario: Cenario) -> DetalheEscolha:
    """Decompõe o custo efetivo de comprar toda a demanda de um insumo de um fornecedor."""
    aliq = aliquota_icms(fornecedor.estado, cenario.estado_destino,
                         fornecedor.importado, cenario.aliquota_interna)

    custo_produto = oferta.preco_unit * insumo.demanda
    custo_frete = oferta.frete_unit * insumo.demanda
    icms_destacado = aliq * custo_produto

    if oferta.tem_st:
        # base do ST = preço presumido de revenda (preço × (1+MVA))
        custo_st = custo_produto * (1 + oferta.mva) * cenario.aliquota_interna - icms_destacado
        custo_st = max(custo_st, 0.0)
        credito = 0.0                       # ST encerra a cadeia: sem crédito
    else:
        custo_st = 0.0
        credito = 0.0 if fornecedor.regime == "simples" else icms_destacado

    return DetalheEscolha(
        insumo=insumo.nome,
        demanda=insumo.demanda,
        fornecedor=fornecedor.nome,
        estado=fornecedor.estado,
        aliquota_icms=aliq,
        custo_produto=round(custo_produto, 2),
        custo_frete=round(custo_frete, 2),
        custo_st=round(custo_st, 2),
        credito_icms=round(credito, 2),
        custo_efetivo=round(custo_produto + custo_frete + custo_st - credito, 2),
    )


def avaliar(genes: list[int], cenario: Cenario, com_detalhes: bool = False) -> Solucao:
    """Avalia um cromossomo: custo efetivo total + penalidades por violação.

    Penalidade proporcional à violação (não binária), para o AG conseguir
    "descer a rampa" em direção à viabilidade em vez de enxergar um muro.
    """
    fornecedores = {f.id: f for f in cenario.fornecedores}

    custo_total = 0.0
    gasto_bruto = 0.0                       # preço + frete (base do orçamento)
    uso_capacidade: dict[int, float] = {}   # fornecedor_id -> unidades alocadas
    detalhes: list[DetalheEscolha] = []

    for i, gene in enumerate(genes):
        insumo = cenario.insumos[i]
        oferta = cenario.ofertas_por_insumo[i][gene]
        forn = fornecedores[oferta.fornecedor_id]

        d = custo_efetivo_item(insumo, oferta, forn, cenario)
        custo_total += d.custo_efetivo
        gasto_bruto += d.custo_produto + d.custo_frete
        uso_capacidade[forn.id] = uso_capacidade.get(forn.id, 0.0) + insumo.demanda
        if com_detalhes:
            detalhes.append(d)

    # --- Violações -------------------------------------------------------
    excesso_cap = sum(
        max(0.0, uso - fornecedores[fid].capacidade_total)
        for fid, uso in uso_capacidade.items()
    )
    excesso_orc = max(0.0, gasto_bruto - cenario.orcamento) if cenario.orcamento else 0.0
    faltam_forn = max(0, cenario.min_fornecedores - len(uso_capacidade))

    # --- Penalidades -----------------------------------------------------
    # Escala: preço médio unitário do cenário, p/ penalidade acompanhar a
    # magnitude dos custos independentemente do tamanho da instância.
    # A penalidade de capacidade precisa ser bem maior que qualquer diferença
    # de preço entre ofertas, senão o AG estaciona "quase viável": ficar 50 un
    # acima da capacidade sairia mais barato do que trocar p/ um fornecedor caro.
    preco_medio = _preco_medio(cenario)
    penalidade = (
        excesso_cap * preco_medio * 8.0       # 8x o preço médio por unidade excedente
        + excesso_orc * 2.0                   # R$2 de penalidade por R$1 estourado
        + faltam_forn * preco_medio * 50.0    # penalidade alta por fornecedor faltante
    )

    viavel = excesso_cap == 0.0 and excesso_orc == 0.0 and faltam_forn == 0

    return Solucao(
        genes=list(genes),
        custo_efetivo=round(custo_total, 2),
        custo_penalizado=round(custo_total + penalidade, 2),
        viavel=viavel,
        violacoes=Violacoes(
            excesso_capacidade=round(excesso_cap, 2),
            excesso_orcamento=round(excesso_orc, 2),
            fornecedores_faltantes=faltam_forn,
        ),
        detalhes=detalhes,
    )


_cache_preco_medio: dict[int, float] = {}


def _preco_medio(cenario: Cenario) -> float:
    """Preço unitário médio de todas as ofertas (cacheado por identidade do cenário)."""
    chave = id(cenario)
    if chave not in _cache_preco_medio:
        precos = [o.preco_unit for ofertas in cenario.ofertas_por_insumo for o in ofertas]
        _cache_preco_medio[chave] = sum(precos) / len(precos)
        if len(_cache_preco_medio) > 100:   # evita crescer sem limite
            _cache_preco_medio.clear()
            _cache_preco_medio[chave] = sum(precos) / len(precos)
    return _cache_preco_medio[chave]

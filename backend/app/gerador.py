"""Gerador de cenários simulados, parametrizável e reprodutível (seed).

Decisões de projeto para o cenário ficar "interessante" (o guloso erra):
  - Capacidade dos fornecedores é APERTADA em relação à demanda total
    (~1.4x no agregado), então concentrar tudo no fornecedor mais barato
    estoura capacidade — é aí que o AG ganha do guloso.
  - Fornecedores de outros estados costumam ter preço menor, mas alíquota
    interestadual menor também gera MENOS crédito de ICMS: o trade-off
    preço × crédito × frete não é óbvio a olho nu.
  - Alguns fornecedores são do Simples (sem crédito) e algumas ofertas têm
    ICMS-ST (custo extra não creditável): armadilhas de "preço bom, custo ruim".

Garantia de viabilidade ("solução plantada"):
  Como cada insumo é atendido por UM único fornecedor, sortear capacidades
  livremente pode criar instâncias impossíveis (nenhum fornecedor grande o
  bastante para os insumos de maior demanda — acontecia ao aumentar o nº de
  fornecedores, que fatiava a capacidade em pedaços pequenos demais). Por isso
  o gerador primeiro sorteia uma atribuição viável escondida e depois garante
  que as capacidades e o orçamento comportem essa atribuição. A solução
  plantada NÃO é revelada nem precisa ser a ótima — só prova que o conjunto
  viável não é vazio.
"""

import random

from .schemas import Cenario, Fornecedor, Insumo, Oferta, ParamsGerador

ESTADOS = ["PR", "SP", "SC", "RS", "MG", "RJ", "ES", "BA", "GO", "PE", "AM"]

NOMES_INSUMOS = [
    "Chapa de aço", "Resina plástica", "Motor elétrico", "Rolamento",
    "Tinta industrial", "Parafuso M8", "Cabo de cobre", "Placa eletrônica",
    "Vidro temperado", "Borracha EPDM", "Alumínio perfil", "Sensor indutivo",
    "Válvula pneumática", "Correia dentada", "Filtro hidráulico", "Display LCD",
    "Fonte chaveada", "Conector industrial", "Mangueira alta pressão", "Graxa sintética",
]

# Distância rodoviária aproximada a partir do PR (usada p/ frete); didático.
DIST_DESDE_PR = {"PR": 100, "SC": 300, "SP": 400, "RS": 700, "MG": 900,
                 "RJ": 850, "ES": 1200, "GO": 900, "BA": 1900, "PE": 2600, "AM": 3900}


def gerar_cenario(p: ParamsGerador) -> Cenario:
    rng = random.Random(p.seed)

    # --- Insumos ----------------------------------------------------------
    nomes = NOMES_INSUMOS * (1 + p.n_insumos // len(NOMES_INSUMOS))
    insumos = [
        Insumo(id=i, nome=nomes[i], demanda=float(rng.randint(50, 500)))
        for i in range(p.n_insumos)
    ]
    demanda_total = sum(i.demanda for i in insumos)

    # --- Fornecedores ------------------------------------------------------
    fornecedores: list[Fornecedor] = []
    for j in range(p.n_fornecedores):
        estado = rng.choice(ESTADOS)
        fornecedores.append(Fornecedor(
            id=j,
            nome=f"Fornecedor {chr(65 + j % 26)}{j // 26 if j >= 26 else ''}",
            estado=estado,
            regime="simples" if rng.random() < 0.2 else "normal",
            importado=rng.random() < 0.12,
            capacidade_total=0.0,   # definida abaixo, em função da solução plantada
        ))

    # --- Ofertas -----------------------------------------------------------
    ofertas_por_insumo: list[list[Oferta]] = []
    for insumo in insumos:
        preco_base = rng.uniform(10, 200)          # preço de referência do insumo
        ofertas: list[Oferta] = []
        # cada insumo é ofertado por um subconjunto dos fornecedores (mín. 2)
        quem_oferta = rng.sample(fornecedores, k=max(2, rng.randint(
            max(2, p.n_fornecedores // 2), p.n_fornecedores)))
        for f in quem_oferta:
            # fornecedor de fora tende a dar desconto p/ compensar frete/logística
            desconto = rng.uniform(0.0, 0.18) if f.estado != p.estado_destino else rng.uniform(-0.05, 0.08)
            preco = preco_base * (1 - desconto) * rng.uniform(0.95, 1.05)
            frete = 2.0 + DIST_DESDE_PR.get(f.estado, 1000) * rng.uniform(0.002, 0.004)
            tem_st = rng.random() < 0.25
            ofertas.append(Oferta(
                fornecedor_id=f.id,
                preco_unit=round(preco, 2),
                frete_unit=round(frete, 2),
                tem_st=tem_st,
                mva=round(rng.uniform(0.3, 0.6), 2) if tem_st else 0.0,
            ))
        ofertas_por_insumo.append(ofertas)

    # --- Solução plantada (garante que existe pelo menos 1 solução viável) --
    min_fornecedores = min(p.min_fornecedores, p.n_fornecedores)
    carga_plantada = {f.id: 0.0 for f in fornecedores}
    gasto_plantado = 0.0
    usados: set[int] = set()
    for insumo, ofertas in zip(insumos, ofertas_por_insumo):
        candidatos = [o.fornecedor_id for o in ofertas]
        inexplorados = [c for c in candidatos if c not in usados]
        if len(usados) < min_fornecedores and inexplorados:
            # espalha as primeiras escolhas p/ satisfazer o mínimo de fornecedores
            escolhido = rng.choice(inexplorados)
        else:
            # entre alguns candidatos sorteados, fica com o menos carregado,
            # p/ a solução plantada não concentrar tudo em um fornecedor só
            amostra = rng.sample(candidatos, k=min(3, len(candidatos)))
            escolhido = min(amostra, key=lambda c: carga_plantada[c])
        usados.add(escolhido)
        carga_plantada[escolhido] += insumo.demanda
        oferta = next(o for o in ofertas if o.fornecedor_id == escolhido)
        gasto_plantado += (oferta.preco_unit + oferta.frete_unit) * insumo.demanda

    # --- Capacidades ---------------------------------------------------------
    # Três pisos combinados:
    #   base       - agregado ~1.4x a demanda total repartido com variação
    #                (apertado p/ punir concentração de compras);
    #   plantada   - cobre a solução plantada (instância nunca é impossível);
    #   honesta    - todo fornecedor consegue entregar sozinho o MAIOR insumo
    #                que oferta (oferta publicada é oferta entregável). Sem isso,
    #                com muitos fornecedores a capacidade vira confete e os
    #                insumos grandes ficam sem fornecedor possível.
    # O aperto continua: a capacidade é muito menor que a SOMA dos insumos que
    # o fornecedor oferta, então concentrar pedidos continua estourando.
    maior_insumo_ofertado = {f.id: 0.0 for f in fornecedores}
    for insumo, ofertas in zip(insumos, ofertas_por_insumo):
        for o in ofertas:
            maior_insumo_ofertado[o.fornecedor_id] = max(
                maior_insumo_ofertado[o.fornecedor_id], insumo.demanda)

    fator_total = 1.4
    pesos = [rng.uniform(0.5, 1.5) for _ in fornecedores]
    soma_pesos = sum(pesos)
    for f, w in zip(fornecedores, pesos):
        base = demanda_total * fator_total * w / soma_pesos
        plantada = carga_plantada[f.id] * rng.uniform(1.15, 1.40)
        honesta = maior_insumo_ofertado[f.id] * rng.uniform(1.0, 1.15)
        f.capacidade_total = round(max(base, plantada, honesta), 0)

    cenario = Cenario(
        estado_destino=p.estado_destino,
        insumos=insumos,
        fornecedores=fornecedores,
        ofertas_por_insumo=ofertas_por_insumo,
        orcamento=None,
        min_fornecedores=min_fornecedores,
    )

    # --- Orçamento ---------------------------------------------------------
    # Teto = 110% do gasto bruto do guloso-por-preço (dá folga para escolhas
    # mais caras "de nota" que rendem crédito), mas nunca abaixo do que a
    # solução plantada gasta — senão a garantia de viabilidade morre aqui.
    if p.usar_orcamento:
        gasto_guloso = 0.0
        for insumo, ofertas in zip(insumos, ofertas_por_insumo):
            mais_barata = min(ofertas, key=lambda o: o.preco_unit + o.frete_unit)
            gasto_guloso += (mais_barata.preco_unit + mais_barata.frete_unit) * insumo.demanda
        cenario.orcamento = round(max(gasto_guloso * 1.10, gasto_plantado * 1.05), 2)

    return cenario

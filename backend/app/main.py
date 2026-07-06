"""API do Otimizador de Planejamento Tributário (Algoritmo Genético).

Endpoints:
  POST /api/cenario   -> gera um cenário simulado (parametrizável, com seed)
  POST /api/otimizar  -> roda o AG + baselines (guloso, aleatório, força bruta)
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import baselines
from .ga import executar_ga
from .gerador import gerar_cenario
from .schemas import (Cenario, ParamsGerador, RequisicaoOtimizar,
                      RespostaOtimizar)

app = FastAPI(
    title="Otimizador de Planejamento Tributário — Algoritmo Genético",
    description="Projeto Final de Sistemas Inteligentes Aplicados (UTFPR)",
)

# Front roda em outra porta (Vite dev server) — liberar CORS p/ desenvolvimento.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/api/cenario", response_model=Cenario)
def criar_cenario(params: ParamsGerador) -> Cenario:
    return gerar_cenario(params)


@app.post("/api/otimizar", response_model=RespostaOtimizar)
def otimizar(req: RequisicaoOtimizar) -> RespostaOtimizar:
    resultado_ga = executar_ga(req.cenario, req.params)

    lista_baselines = []
    if req.rodar_baselines:
        lista_baselines = [
            baselines.guloso(req.cenario),
            baselines.aleatorio(req.cenario, n_avaliacoes=resultado_ga.avaliacoes,
                                seed=req.params.seed),
            baselines.forca_bruta(req.cenario),
        ]

    return RespostaOtimizar(
        ga=resultado_ga,
        baselines=lista_baselines,
        tamanho_espaco_busca=baselines.tamanho_espaco(req.cenario),
    )

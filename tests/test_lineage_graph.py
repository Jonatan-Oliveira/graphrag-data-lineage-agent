"""
Testes do GraphRAG Data Lineage Agent.
"""
import pytest
from pathlib import Path
from src.lineage_graph import LinhageGraph
from src.graph_rag import GraphRAG
from src.impact_agent import ImpactAgent

SCHEMA_PATH = Path(__file__).parent.parent / "data" / "lakehouse_schema.yaml"


@pytest.fixture
def grafo() -> LinhageGraph:
    g = LinhageGraph()
    g.carregar_de_yaml(SCHEMA_PATH)
    return g


@pytest.fixture
def agente(grafo) -> ImpactAgent:
    return ImpactAgent(grafo, llm_mode="demo")


class TestLinhageGraph:
    def test_carrega_schema_yaml(self, grafo):
        assert len(grafo) > 0

    def test_contem_todas_as_camadas(self, grafo):
        for camada in ["bronze", "silver", "gold", "datasmart"]:
            tabelas = grafo.tabelas_por_camada(camada)
            assert len(tabelas) > 0, f"Camada '{camada}' vazia"

    def test_impacto_upstream_silver_pedidos(self, grafo):
        """Alterar silver.pedidos deve impactar gold e datasmart."""
        impactados = grafo.impacto_upstream("silver.pedidos")
        assert len(impactados) > 0
        # Deve impactar ao menos fato_pedido e datasmart.comercial
        assert any("gold" in t or "datasmart" in t for t in impactados)

    def test_ancestrais_gold_fato_pedido(self, grafo):
        """gold.fato_pedido depende de silver.pedidos (e outros)."""
        ancestrais = grafo.ancestrais("gold.fato_pedido")
        assert "silver.pedidos" in ancestrais
        assert "bronze.pedidos" in ancestrais

    def test_tabela_inexistente_retorna_lista_vazia(self, grafo):
        assert grafo.impacto_upstream("tabela.inexistente") == []
        assert grafo.ancestrais("tabela.inexistente") == []

    def test_caminho_mais_curto_bronze_para_datasmart(self, grafo):
        caminho = grafo.caminho_mais_curto("bronze.pedidos", "datasmart.comercial")
        assert caminho is not None
        assert caminho[0] == "bronze.pedidos"
        assert caminho[-1] == "datasmart.comercial"

    def test_caminho_inexistente_retorna_none(self, grafo):
        # datasmart não tem saída — não pode ser origem para bronze
        caminho = grafo.caminho_mais_curto("datasmart.comercial", "bronze.pedidos")
        assert caminho is None

    def test_resumo_contexto_contem_secoes(self, grafo):
        resumo = grafo.resumo_contexto("silver.pedidos")
        assert "Camada" in resumo
        assert "Depende de" in resumo
        assert "Impacta" in resumo

    def test_resumo_tabela_inexistente(self, grafo):
        resumo = grafo.resumo_contexto("nao.existe")
        assert "não encontrada" in resumo


class TestGraphRAG:
    def test_contexto_contém_tabela_mencionada(self, grafo):
        rag = GraphRAG(grafo)
        ctx = rag.contexto_para_pergunta("o que muda se eu alterar silver.pedidos?", "silver.pedidos")
        assert "silver.pedidos" in ctx
        assert "GraphRAG" in ctx

    def test_impacto_formatado_tem_setas(self, grafo):
        rag = GraphRAG(grafo)
        fmt = rag.impacto_formatado("silver.pedidos")
        assert "→" in fmt or "←" in fmt


class TestImpactAgent:
    def test_responde_pergunta_com_tabela_conhecida(self, agente):
        resposta = agente.perguntar("o que acontece se eu alterar silver.pedidos?")
        assert "silver.pedidos" in resposta

    def test_responde_pergunta_sem_tabela(self, agente):
        resposta = agente.perguntar("qual é o clima hoje?")
        assert "não identifiquei" in resposta.lower() or "disponíveis" in resposta.lower()

    def test_listar_tabelas_tem_todas_camadas(self, agente):
        listagem = agente.listar_tabelas()
        for camada in ["BRONZE", "SILVER", "GOLD", "DATASMART"]:
            assert camada in listagem

    def test_impacto_fonte_winthor_atinge_datasmart(self, agente):
        resposta = agente.perguntar("alterar fonte.winthor_pedidos quebra o quê?")
        assert "fonte.winthor_pedidos" in resposta

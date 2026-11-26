"""
Agente de Impacto de Linhagem: responde perguntas sobre dependências de dados
usando GraphRAG (grafo de linhagem como contexto para LLM).
"""
from __future__ import annotations
import re
from src.lineage_graph import LinhageGraph
from src.graph_rag import GraphRAG


class ImpactAgent:
    """
    Agente que responde perguntas sobre impacto de mudanças no Lakehouse.

    Usa o padrão GraphRAG: navega o grafo de linhagem para recuperar
    contexto estruturalmente relevante antes de responder com LLM.

    Em produção: integra com Gemini via LangChain.
    Em modo demo/teste: usa respostas baseadas no grafo sem LLM.
    """

    def __init__(self, grafo: LinhageGraph, llm_mode: str = "demo"):
        """
        Args:
            grafo: Instância do LinhageGraph carregado com o schema.
            llm_mode: 'demo' (sem API key) ou 'gemini' (produção).
        """
        self.grafo = grafo
        self.rag = GraphRAG(grafo)
        self.llm_mode = llm_mode

    def _extrair_tabela_da_pergunta(self, pergunta: str) -> str | None:
        """
        Heurística para extrair o nome de uma tabela mencionada na pergunta.
        Em produção: usa NER ou extração via LLM.
        """
        # Busca por padrões como "tabela X", "alterar X", "mudar X"
        padroes = [
            r"(?:tabela|table|alterar?|mudar?|modificar?|remover?|deletar?)\s+[`'\"]?(\w+(?:\.\w+)?)[`'\"]?",
            r"[`'\"](\w+\.\w+)[`'\"]",
            r"\b(\w+\.\w+)\b",
        ]
        for padrao in padroes:
            match = re.search(padrao, pergunta, re.IGNORECASE)
            if match:
                candidato = match.group(1)
                if candidato in self.grafo.grafo:
                    return candidato

        # Busca qualquer token que seja um nó do grafo
        tokens = re.findall(r"\b\w+(?:\.\w+)?\b", pergunta)
        for token in tokens:
            if token in self.grafo.grafo:
                return token
        return None

    def perguntar(self, pergunta: str) -> str:
        """
        Responde uma pergunta sobre linhagem de dados usando GraphRAG.

        Args:
            pergunta: Pergunta em linguagem natural (PT-BR ou EN).

        Returns:
            Resposta em PT-BR baseada no grafo de linhagem.
        """
        tabela = self._extrair_tabela_da_pergunta(pergunta)

        if not tabela:
            nos_disponiveis = list(self.grafo.grafo.nodes())[:10]
            return (
                f"❓ Não identifiquei nenhuma tabela conhecida na pergunta.\n\n"
                f"**Tabelas disponíveis no grafo:**\n"
                + "\n".join(f"- `{n}`" for n in nos_disponiveis)
                + (f"\n- ... e mais {len(self.grafo.grafo) - 10}" if len(self.grafo.grafo) > 10 else "")
            )

        # Recupera contexto via GraphRAG
        contexto = self.rag.contexto_para_pergunta(pergunta, tabela)
        impacto = self.rag.impacto_formatado(tabela)

        if self.llm_mode == "demo":
            # Modo demo: responde com base pura no grafo (sem LLM)
            impactadas = self.grafo.impacto_upstream(tabela)
            ancestrais = self.grafo.ancestrais(tabela)

            resposta = (
                f"## 🔍 Análise de Impacto para `{tabela}`\n\n"
                f"{impacto}\n\n"
                f"---\n"
                f"**Resumo:** Alterar `{tabela}` afeta direta ou indiretamente "
                f"**{len(impactadas)} tabela(s)** downstream "
                f"e depende de **{len(ancestrais)} tabela(s)** upstream.\n\n"
                f"*[Modo demo — em produção: resposta enriquecida por Gemini com contexto GraphRAG]*"
            )
        else:
            # Modo produção: aqui viria a chamada ao Gemini com o contexto
            # from langchain_google_genai import ChatGoogleGenerativeAI
            # llm = ChatGoogleGenerativeAI(model="gemini-1.5-pro")
            # resposta = llm.invoke(contexto + "\n\nPergunta: " + pergunta).content
            resposta = impacto  # fallback

        return resposta

    def listar_tabelas(self) -> str:
        """
        Lista todas as tabelas do grafo organizadas por camada.
        """
        linhas = ["# 📊 Tabelas no Grafo de Linhagem\n"]
        for camada in ["bronze", "silver", "gold", "datasmart"]:
            tabelas = self.grafo.tabelas_por_camada(camada)
            if tabelas:
                linhas.append(f"## {camada.upper()} ({len(tabelas)} tabelas)")
                for t in tabelas:
                    desc = t.get("descricao", "")
                    linhas.append(f"  - `{t['id']}` {f'— {desc}' if desc else ''}")
                linhas.append("")
        return "\n".join(linhas)

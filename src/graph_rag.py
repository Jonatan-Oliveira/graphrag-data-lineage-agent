"""
GraphRAG: converte o grafo de linhagem em contexto para o LLM.
Implementa o padrão Graph-Retrieval Augmented Generation.
"""
from __future__ import annotations
from src.lineage_graph import LinhageGraph


class GraphRAG:
    """
    Converte contexto de grafo de linhagem em texto estruturado
    para enriquecer prompts de LLM (padrão GraphRAG).

    Em vez de busca semântica vetorial simples, navega o grafo
    de dependências para recuperar contexto estruturalmente relevante.
    """

    def __init__(self, grafo: LinhageGraph):
        self.grafo = grafo

    def contexto_para_pergunta(self, pergunta: str, tabela_mencionada: str) -> str:
        """
        Gera contexto GraphRAG para uma pergunta sobre uma tabela específica.

        1. Recupera linhagem completa da tabela
        2. Identifica tabelas afetadas
        3. Formata como contexto estruturado para o LLM

        Returns:
            String de contexto pronta para ser inserida no prompt do LLM.
        """
        contexto_tabela = self.grafo.resumo_contexto(tabela_mencionada)
        
        # Enriquece com informações das tabelas afetadas
        impactadas = self.grafo.impacto_upstream(tabela_mencionada)
        detalhes_impacto = []
        for tid in impactadas[:5]:  # Limita a 5 para não sobrecarregar o contexto
            dados = self.grafo.grafo.nodes.get(tid, {})
            detalhes_impacto.append(
                f"  [{dados.get('camada', '?').upper()}] {tid}: {dados.get('descricao', '')}"
            )

        secao_impacto = (
            "\n## Detalhes das tabelas downstream afetadas:\n"
            + "\n".join(detalhes_impacto)
            if detalhes_impacto else ""
        )

        return (
            f"## CONTEXTO DE LINHAGEM (GraphRAG)\n\n"
            f"Pergunta do usuário: {pergunta}\n\n"
            f"{contexto_tabela}"
            f"{secao_impacto}\n\n"
            f"---\n"
            f"Use APENAS as informações acima para responder. "
            f"Não invente tabelas ou campos que não estejam listados."
        )

    def impacto_formatado(self, tabela_id: str) -> str:
        """
        Retorna análise de impacto formatada em PT-BR para uma tabela.
        """
        impactadas = self.grafo.impacto_upstream(tabela_id)
        ancestrais = self.grafo.ancestrais(tabela_id)

        if not impactadas and not ancestrais:
            return f"A tabela `{tabela_id}` é isolada: sem dependências e sem dependentes."

        linhas = [f"# Análise de Impacto: `{tabela_id}`\n"]

        if ancestrais:
            linhas.append(f"## Depende de {len(ancestrais)} tabela(s) upstream:")
            for a in ancestrais:
                camada = self.grafo.grafo.nodes.get(a, {}).get("camada", "?")
                linhas.append(f"  ← [{camada.upper()}] `{a}`")

        if impactadas:
            linhas.append(f"\n## Impacta {len(impactadas)} tabela(s) downstream:")
            # Agrupa por camada
            por_camada: dict[str, list[str]] = {}
            for tid in impactadas:
                camada = self.grafo.grafo.nodes.get(tid, {}).get("camada", "desconhecida")
                por_camada.setdefault(camada, []).append(tid)
            
            for camada in ["bronze", "silver", "gold", "datasmart"]:
                if camada in por_camada:
                    linhas.append(f"\n  [{camada.upper()}]")
                    for tid in por_camada[camada]:
                        linhas.append(f"    → `{tid}`")

        return "\n".join(linhas)

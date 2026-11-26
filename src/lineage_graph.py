"""
Módulo principal de linhagem de dados do Lakehouse.
Constrói e consulta um grafo de dependências entre tabelas.
"""
from __future__ import annotations

import networkx as nx
import yaml
from pathlib import Path
from typing import Optional


class LinhageGraph:
    """
    Grafo de linhagem de dados baseado em NetworkX DiGraph.

    Modela as dependências do Lakehouse em camadas:
    Fontes → Bronze → Silver → Gold → Datasmarts

    Nodes: tabelas (id único)
    Edges: dependências diretas (A → B significa "B depende de A")
    """

    def __init__(self):
        self.grafo = nx.DiGraph()

    def carregar_de_yaml(self, caminho: str | Path) -> None:
        """
        Carrega o schema do Lakehouse de um arquivo YAML.

        Formato esperado:
            tabelas:
              - id: bronze.pedidos
                nome: bronze_pedidos
                camada: bronze
                sistema_fonte: winthor
                depende_de: []
              - id: silver.pedidos
                depende_de: [bronze.pedidos]
        """
        caminho = Path(caminho)
        with open(caminho, encoding="utf-8") as f:
            schema = yaml.safe_load(f)

        for tabela in schema.get("tabelas", []):
            tid = tabela["id"]
            self.grafo.add_node(
                tid,
                nome=tabela.get("nome", tid),
                camada=tabela.get("camada", "desconhecida"),
                sistema_fonte=tabela.get("sistema_fonte", ""),
                descricao=tabela.get("descricao", ""),
                campos=tabela.get("campos", []),
            )
            for dep in tabela.get("depende_de", []):
                self.grafo.add_edge(dep, tid)  # dep → tabela

    def impacto_upstream(self, tabela_id: str) -> list[str]:
        """
        Retorna todas as tabelas que dependem (direta ou indiretamente)
        da tabela informada. Útil para: "se eu alterar X, o que quebra?"

        Returns:
            Lista de IDs de tabelas afetadas (descendentes no grafo).
        """
        if tabela_id not in self.grafo:
            return []
        return list(nx.descendants(self.grafo, tabela_id))

    def ancestrais(self, tabela_id: str) -> list[str]:
        """
        Retorna todas as tabelas das quais a tabela informada depende
        (direta ou indiretamente). Útil para: "de onde vêm os dados de X?"

        Returns:
            Lista de IDs de tabelas ancestrais (antecessores no grafo).
        """
        if tabela_id not in self.grafo:
            return []
        return list(nx.ancestors(self.grafo, tabela_id))

    def caminho_mais_curto(self, origem: str, destino: str) -> Optional[list[str]]:
        """
        Retorna o caminho mais curto entre duas tabelas no grafo de linhagem.

        Returns:
            Lista de IDs representando o caminho, ou None se não existir.
        """
        try:
            return nx.shortest_path(self.grafo, origem, destino)
        except (nx.NetworkXNoPath, nx.NodeNotFound):
            return None

    def tabelas_por_camada(self, camada: str) -> list[dict]:
        """
        Retorna todas as tabelas de uma camada específica.

        Args:
            camada: 'bronze', 'silver', 'gold', 'datasmart'

        Returns:
            Lista de dicts com id e atributos da tabela.
        """
        return [
            {"id": nid, **dados}
            for nid, dados in self.grafo.nodes(data=True)
            if dados.get("camada") == camada
        ]

    def resumo_contexto(self, tabela_id: str) -> str:
        """
        Gera um resumo textual da linhagem de uma tabela para uso como
        contexto de um LLM (GraphRAG pattern).

        Returns:
            String formatada com ancestrais, impactados e campos.
        """
        if tabela_id not in self.grafo:
            return f"Tabela '{tabela_id}' não encontrada no grafo de linhagem."

        dados = self.grafo.nodes[tabela_id]
        ancestrais = self.ancestrais(tabela_id)
        impactados = self.impacto_upstream(tabela_id)
        campos = dados.get("campos", [])

        linhas_ancestrais = [f"  - {a}" for a in ancestrais] if ancestrais else ["  (sem dependências)"]
        linhas_impacto = [f"  - {i}" for i in impactados] if impactados else ["  (nenhuma tabela afetada)"]

        linhas = [
            f"# Linhagem: {tabela_id}",
            f"- Camada: {dados.get('camada', 'N/A')}",
            f"- Sistema fonte: {dados.get('sistema_fonte', 'N/A')}",
            f"- Descrição: {dados.get('descricao', 'N/A')}",
            f"- Campos sensíveis: {', '.join(c for c in campos if c) or 'nenhum'}",
            "",
            f"## Depende de ({len(ancestrais)} tabelas upstream):",
        ] + linhas_ancestrais + [
            "",
            f"## Impacta ({len(impactados)} tabelas downstream):",
        ] + linhas_impacto
        return "\n".join(linhas)

    def __len__(self) -> int:
        return self.grafo.number_of_nodes()

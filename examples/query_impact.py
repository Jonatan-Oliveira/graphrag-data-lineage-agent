"""
Demo: consulta ao agente de linhagem via CLI.
Execute: python examples/query_impact.py
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from pathlib import Path
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
from rich.table import Table
from src.lineage_graph import LinhageGraph
from src.impact_agent import ImpactAgent

console = Console()
SCHEMA = Path(__file__).parent.parent / "data" / "lakehouse_schema.yaml"


def demo():
    # Carrega grafo
    grafo = LinhageGraph()
    grafo.carregar_de_yaml(SCHEMA)
    agente = ImpactAgent(grafo, llm_mode="demo")

    console.print(Panel(
        f"[bold]GraphRAG Data Lineage Agent[/bold]\n"
        f"Grafo carregado: {len(grafo)} tabelas | "
        f"{grafo.grafo.number_of_edges()} dependências",
        title="🔗 Linhagem de Dados — Lakehouse Braveo",
        border_style="blue"
    ))

    # Demonstração 1: listar tabelas
    console.print("\n" + agente.listar_tabelas())

    # Demonstração 2: impacto de mudanças
    perguntas = [
        "se eu alterar silver.pedidos, o que quebra?",
        "quais tabelas dependem de fonte.winthor_pedidos?",
        "o que acontece se mudar gold.dim_filial?",
        "qual o caminho de bronze.pedidos até datasmart.comercial?",
        "o que é um índice de banco de dados?",  # fora do escopo
    ]

    for pergunta in perguntas:
        console.print(f"\n[bold cyan]❓ {pergunta}[/bold cyan]")
        resposta = agente.perguntar(pergunta)
        console.print(Panel(Markdown(resposta), border_style="green"))
        console.print("─" * 60)

    # Demonstração 3: tabela de impacto completo
    tabela_alvo = "silver.faturamento"
    impactados = grafo.impacto_upstream(tabela_alvo)
    ancestrais = grafo.ancestrais(tabela_alvo)

    table = Table(title=f"📊 Resumo de Impacto: {tabela_alvo}")
    table.add_column("Direção", style="cyan")
    table.add_column("Quantidade", style="green")
    table.add_column("Exemplos", style="yellow")
    table.add_row("Upstream (depende de)", str(len(ancestrais)), ", ".join(ancestrais[:3]))
    table.add_row("Downstream (impacta)", str(len(impactados)), ", ".join(impactados[:3]))
    console.print(table)


if __name__ == "__main__":
    demo()

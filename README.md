# 🔗 GraphRAG Data Lineage Agent

[![Python](https://img.shields.io/badge/Python-3.11+-blue?logo=python)](https://python.org)
[![NetworkX](https://img.shields.io/badge/NetworkX-3.0+-orange)](https://networkx.org)
[![BigQuery](https://img.shields.io/badge/BigQuery-Lakehouse-4285F4?logo=google-cloud)](https://cloud.google.com/bigquery)
[![GraphRAG](https://img.shields.io/badge/Padrão-GraphRAG-purple)](https://arxiv.org/abs/2404.16130)
[![Tests](https://img.shields.io/badge/pytest-15%20passed-brightgreen?logo=pytest)](tests/)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)

> **Agente de linhagem de dados** para ambientes Lakehouse enterprise que usa o padrão **GraphRAG** (Graph-Retrieval Augmented Generation) — navega um grafo de dependências entre tabelas para responder: *"Se eu alterar esta tabela, o que quebra?"*

**Autor:** [Jonatan Oliveira](https://www.linkedin.com/in/jonatanoliveirap/) | [Linktree](https://linktr.ee/jonatanoliveiradev)

---

## 🏗️ Arquitetura GraphRAG

```mermaid
flowchart LR
    A[📋 lakehouse_schema.yaml\nDefinição de tabelas] --> B[🔗 LinhageGraph\nNetworkX DiGraph]
    B --> C[🤖 GraphRAG\nContexto estruturado]
    C --> D[💬 LLM Gemini\nResposta PT-BR]
    
    subgraph Lakehouse Layers
        E[🟤 FONTE\nWinthor/Salesforce] --> F[🟠 BRONZE\nRaw BigQuery]
        F --> G[🟡 SILVER\nDados limpos]
        G --> H[🟢 GOLD\nTabelas analíticas]
        H --> I[🔵 DATASMART\nCubos BI]
    end
    
    B -.-> Lakehouse Layers
```

---

## ✨ Funcionalidades

| Recurso | Descrição |
|---|---|
| 🔗 **Grafo de dependências** | NetworkX DiGraph com todas as tabelas e relações de linhagem |
| 🔍 **Análise de impacto** | "Alterar `silver.pedidos` quebra 8 tabelas downstream" |
| 🧬 **Linhagem reversa** | "De onde vêm os dados de `gold.fato_pedido`?" |
| 📐 **Caminho mais curto** | Menor caminho entre duas tabelas no grafo |
| 🤖 **GraphRAG** | Grafo como contexto estruturado para LLM (evita alucinações) |
| 📋 **Schema YAML** | Definição declarativa do Lakehouse: fontes → bronze → silver → gold → datasmarts |

---

## 📁 Estrutura do Projeto

```
graphrag-data-lineage-agent/
├── src/
│   ├── lineage_graph.py    # LinhageGraph: NetworkX DiGraph + operações
│   ├── graph_rag.py        # GraphRAG: grafo → contexto para LLM
│   └── impact_agent.py     # ImpactAgent: responde perguntas de impacto
├── data/
│   └── lakehouse_schema.yaml  # Schema completo: 22 tabelas, 5 camadas
├── tests/
│   └── test_lineage_graph.py  # 14 testes unitários
├── examples/
│   └── query_impact.py        # Demo CLI com Rich output
├── requirements.txt
└── pyproject.toml
```

---

## 🚀 Como Executar

### Instalar dependências

```bash
pip install -r requirements.txt
```

### Rodar o demo

```bash
python examples/query_impact.py
```

**Saída esperada:**

```
🔗 Linhagem de Dados — Lakehouse Braveo
Grafo carregado: 22 tabelas | 32 dependências

❓ se eu alterar silver.pedidos, o que quebra?
# Análise de Impacto: `silver.pedidos`

## Depende de 2 tabela(s) upstream:
  ← [BRONZE] `bronze.pedidos`
  ← [BRONZE] `bronze.clientes`

## Impacta 5 tabela(s) downstream:
  [GOLD]
    → `gold.fato_pedido`
    → `gold.dim_produto`
  [DATASMART]
    → `datasmart.comercial`
```

### Rodar os testes

```bash
pytest tests/ -v
```

---

## 🧩 Como Estender

### Adicionar uma nova tabela

Edite `data/lakehouse_schema.yaml`:

```yaml
- id: silver.nova_tabela
  nome: silver_nova_tabela
  camada: silver
  sistema_fonte: Novo ERP
  descricao: "Descrição da nova tabela"
  campos: [campo1, campo2]
  depende_de: [bronze.tabela_origem]
```

### Integrar com Gemini (produção)

```python
from src.lineage_graph import LinhageGraph
from src.impact_agent import ImpactAgent

grafo = LinhageGraph()
grafo.carregar_de_yaml("data/lakehouse_schema.yaml")
agente = ImpactAgent(grafo, llm_mode="gemini")

resposta = agente.perguntar("alterar silver.pedidos quebra o quê?")
print(resposta)
```

---

## 🔧 Tecnologias

- **[NetworkX](https://networkx.org/)** — Grafo de dependências (DiGraph)
- **[PyYAML](https://pyyaml.org/)** — Schema declarativo do Lakehouse
- **[Pydantic v2](https://docs.pydantic.dev/)** — Validação de dados
- **[Rich](https://github.com/Textualize/rich)** — Interface de terminal
- **[Google Gemini](https://ai.google.dev/)** — LLM em modo produção (opcional)

---

## 📐 Padrão GraphRAG vs. RAG Clássico

| | RAG Clássico (vetorial) | **GraphRAG (este projeto)** |
|---|---|---|
| Recuperação | Similaridade semântica | Navegação estrutural no grafo |
| Contexto | Chunks de texto | Subgrafo de dependências |
| Precisão | Pode alucinar relações | Baseado em esquema real |
| Ideal para | FAQ, documentação | **Linhagem, impacto, dependências** |

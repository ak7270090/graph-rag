# Graph RAG

Minimal Graph RAG implementation using Neo4j, ChromaDB, and GPT-4o-mini. Ingest text or files, extract a knowledge graph, and compare answers from graph-only, vector-only, and combined retrieval side by side.

## Screenshots

### Interface — Knowledge Graph State
![Homepage](assets/homepage.png)

### Query Results — Graph RAG vs Vector DB vs Combined
![Query Results](assets/query_results.png)

## Why Graph RAG?

**Vector RAG** splits your text into chunks, converts them to embeddings, and at query time finds the chunks most _similar_ to your question. It works well when the answer lives inside a single chunk.

**Graph RAG** also extracts entities and relationships from your text and stores them as a knowledge graph. At query time it traverses that graph — following chains of relationships — to find answers that span multiple chunks.

| | Vector RAG | Graph RAG |
|---|---|---|
| Storage | ChromaDB embeddings | Neo4j nodes + edges |
| Retrieval | Similarity search | Graph traversal |
| Best for | "What is X?" | "How is A connected to B?" |
| Weakness | Multi-hop facts | Simple factual lookup |

### Where Graph RAG wins — multi-hop questions

A multi-hop question requires following a chain of facts that live in different parts of the document. Vector search finds one chunk at a time and cannot connect them.

**Q: "Which investor funded both NeuralBridge and the CTO's old employer?"**

This needs 3 hops across separate text sections:
```
Bob Sharma --[CTO of]--> NeuralBridge
Bob Sharma --[previously worked at]--> DeepMind
Horizon Ventures --[invested in]--> DeepMind
NeuralBridge --[raised funding from]--> Horizon Ventures
```

| Retrieval | Answer |
|---|---|
| Graph RAG Only | **Horizon Ventures** — traced through entity relationships |
| Vector DB Only | Horizon Ventures — found matching chunk but reasoning is weaker |
| Graph + Vector Combined | **Horizon Ventures** — confirmed by both graph traversal and text chunks |

**Q: "Who built the product that uses the database NeuralBridge partnered with for graph support?"**

4-hop chain: `NeuralBridge → Neo4j ← GraphSync → Carol Diaz`

Graph RAG walks the chain and returns **Carol Diaz**. Vector search has to guess from whichever chunks happen to rank highest.

## Demo Data

`graph_vs_vector_demo.txt` is a ready-to-use demo file. It describes a fictional AI company (NeuralBridge) with facts intentionally scattered across separate sections — perfect for showing where graph traversal beats similarity search.

Ingest it and try these queries:
- `Which investor funded both NeuralBridge and the CTO's old employer?`
- `Who built the product that uses the database NeuralBridge partnered with for graph support?`
- `Which company owns the platform where VectorFlow source code is hosted?`

## Stack

- **Backend** — FastAPI, LangChain, LLMGraphTransformer
- **Graph DB** — Neo4j Aura
- **Vector DB** — ChromaDB
- **LLM** — GPT-4o-mini

## Setup

```bash
cd backend
cp .env.example .env
# fill in your keys in .env

pip install -r requirements.txt
uvicorn main:app --reload
```

Open `http://localhost:8000`

## Project Structure

```
backend/
├── main.py            # FastAPI routes
├── graph_service.py   # core RAG logic
├── constants.py       # prompts and Cypher queries
├── config.py          # pydantic settings
├── requirements.txt
├── .env               # secrets — never commit
└── .env.example       # dummy template

frontend/
└── index.html         # served at localhost:8000

graph_vs_vector_demo.txt   # demo data for testing
```

## API

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/ingest/text` | Ingest raw text |
| POST | `/ingest/file` | Ingest `.pdf` or `.txt` |
| POST | `/query` | Query — returns graph-only, vector-only, combined answers |
| GET | `/graph` | Get all nodes and edges |
| DELETE | `/reset` | Clear graph and vector store |

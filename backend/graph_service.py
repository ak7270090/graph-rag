import re

from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_experimental.graph_transformers import LLMGraphTransformer
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from langchain_neo4j import Neo4jGraph

from config import settings
from constants import (
    CYPHER_HOP1, CYPHER_HOP2,
    CYPHER_GET_NODES, CYPHER_GET_EDGES, CYPHER_DELETE_ALL,
    GRAPH_ONLY_PROMPT, VECTOR_ONLY_PROMPT, COMBINED_PROMPT,
)


class GraphRAGService:
    def __init__(self):
        self.llm = ChatOpenAI(
            model="gpt-4o-mini",
            api_key=settings.openai_api_key,
            temperature=0,
        )
        self.embeddings = OpenAIEmbeddings(api_key=settings.openai_api_key)
        self.graph_transformer = LLMGraphTransformer(llm=self.llm)
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.chunk_size,
            chunk_overlap=settings.chunk_overlap,
        )
        self.neo4j = Neo4jGraph(
            url=settings.neo4j_uri,
            username=settings.neo4j_username,
            password=settings.neo4j_password,
            database=settings.neo4j_database,
        )
        self.vector_store = self._build_vector_store()

    def _build_vector_store(self) -> Chroma:
        return Chroma(
            persist_directory=settings.chroma_persist_dir,
            embedding_function=self.embeddings,
            collection_name=settings.chroma_collection,
        )

    def _extract_graph_context(self, question: str):
        question_words = [
            re.sub(r"[^a-z0-9]", "", w)
            for w in question.lower().split()
            if len(w) > 3
        ]
        question_words = [w for w in question_words if w]

        graph_triples: list[str] = []
        matched_nodes: list[str] = []

        def collect(rows):
            for row in rows:
                triple = f"{row['source']} --[{row['relation']}]--> {row['target']}"
                if triple not in graph_triples:
                    graph_triples.append(triple)
                if row["source"] not in matched_nodes:
                    matched_nodes.append(row["source"])

        for word in question_words:
            collect(self.neo4j.query(CYPHER_HOP1, params={"keyword": word}))
            collect(self.neo4j.query(CYPHER_HOP2, params={"keyword": word}))

        graph_context = "\n".join(graph_triples) if graph_triples else "No graph relationships found."
        return graph_triples, matched_nodes, graph_context

    async def ingest(self, text: str) -> dict:
        docs = self.text_splitter.create_documents([text])
        self.vector_store.add_documents(docs)

        graph_docs = self.graph_transformer.convert_to_graph_documents(docs)
        self.neo4j.add_graph_documents(graph_docs, include_source=False)

        nodes_added: set[str] = set()
        edges_added: list[dict] = []

        for graph_doc in graph_docs:
            for node in graph_doc.nodes:
                nodes_added.add(node.id)
            for rel in graph_doc.relationships:
                edges_added.append({
                    "source": rel.source.id,
                    "target": rel.target.id,
                    "relation": rel.type,
                })

        return {
            "chunks_processed": len(docs),
            "nodes_added": list(nodes_added),
            "edges_added": edges_added,
        }

    async def query(self, question: str) -> dict:
        vector_results = self.vector_store.similarity_search(question, k=settings.top_k_results)
        vector_context = "\n\n".join(doc.page_content for doc in vector_results)
        graph_triples, matched_nodes, graph_context = self._extract_graph_context(question)

        graph_only_answer = self.llm.invoke(
            GRAPH_ONLY_PROMPT.format(graph_context=graph_context, question=question)
        ).content

        vector_only_answer = self.llm.invoke(
            VECTOR_ONLY_PROMPT.format(vector_context=vector_context, question=question)
        ).content

        combined_answer = self.llm.invoke(
            COMBINED_PROMPT.format(vector_context=vector_context, graph_context=graph_context, question=question)
        ).content

        chunks = [doc.page_content for doc in vector_results]

        return {
            "graph_only":       {"answer": graph_only_answer,  "graph_triples": graph_triples},
            "vector_only":      {"answer": vector_only_answer, "chunks": chunks},
            "combined":         {"answer": combined_answer,    "graph_triples": graph_triples, "chunks": chunks},
            "entities_matched": matched_nodes,
        }

    def get_graph_data(self) -> dict:
        nodes = self.neo4j.query(CYPHER_GET_NODES)
        edges = self.neo4j.query(CYPHER_GET_EDGES)
        return {
            "nodes": [{"id": r["id"], "type": r["type"] or "Unknown"} for r in nodes],
            "edges": [{"source": r["source"], "relation": r["relation"], "target": r["target"]} for r in edges],
        }

    def reset(self):
        self.neo4j.query(CYPHER_DELETE_ALL)
        self.vector_store.delete_collection()
        self.vector_store = self._build_vector_store()

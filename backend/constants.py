CYPHER_HOP1 = """
MATCH (n)-[r]->(m)
WHERE toLower(n.id) CONTAINS $keyword
   OR $keyword CONTAINS toLower(n.id)
   OR toLower(m.id) CONTAINS $keyword
   OR $keyword CONTAINS toLower(m.id)
RETURN n.id AS source, type(r) AS relation, m.id AS target
LIMIT 15
"""

CYPHER_HOP2 = """
MATCH (seed)
WHERE toLower(seed.id) CONTAINS $keyword
   OR $keyword CONTAINS toLower(seed.id)
MATCH (seed)-[*1..1]-(neighbor)-[r2]->(hop2)
RETURN neighbor.id AS source, type(r2) AS relation, hop2.id AS target
LIMIT 20
"""

CYPHER_GET_NODES = """
MATCH (n)
WHERE n.id IS NOT NULL
RETURN n.id AS id, labels(n)[0] AS type
LIMIT 100
"""

CYPHER_GET_EDGES = """
MATCH (n)-[r]->(m)
WHERE n.id IS NOT NULL AND m.id IS NOT NULL
RETURN n.id AS source, type(r) AS relation, m.id AS target
LIMIT 100
"""

CYPHER_DELETE_ALL = "MATCH (n) DETACH DELETE n"

GRAPH_ONLY_PROMPT = """Answer the question using only the entity relationships below. Do not use any outside knowledge.

Relationships:
{graph_context}

Question: {question}
Answer:"""

VECTOR_ONLY_PROMPT = """Answer the question using only the text chunks below. Do not use any outside knowledge.

Text chunks:
{vector_context}

Question: {question}
Answer:"""

COMBINED_PROMPT = """Answer the question using both the text chunks and entity relationships below.

Text chunks:
{vector_context}

Relationships:
{graph_context}

Question: {question}
Answer:"""

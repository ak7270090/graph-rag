from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    openai_api_key: str
    neo4j_uri: str
    neo4j_username: str
    neo4j_password: str
    neo4j_database: str
    chroma_persist_dir: str = "./chroma_db"
    chroma_collection: str = "graph_rag"
    chunk_size: int = 500
    chunk_overlap: int = 50
    top_k_results: int = 3

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()

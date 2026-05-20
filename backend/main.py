import io

import PyPDF2
from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from graph_service import GraphRAGService

app = FastAPI(title="Graph RAG")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

service = GraphRAGService()


class TextInput(BaseModel):
    text: str


class QueryInput(BaseModel):
    question: str


@app.post("/ingest/text")
async def ingest_text(body: TextInput):
    if not body.text.strip():
        raise HTTPException(status_code=400, detail="Text cannot be empty")
    return await service.ingest(body.text)


@app.post("/ingest/file")
async def ingest_file(file: UploadFile = File(...)):
    content = await file.read()

    if file.filename.endswith(".pdf"):
        reader = PyPDF2.PdfReader(io.BytesIO(content))
        text = "\n".join(
            page.extract_text() for page in reader.pages if page.extract_text()
        )
    elif file.filename.endswith(".txt"):
        text = content.decode("utf-8")
    else:
        raise HTTPException(status_code=400, detail="Only .pdf and .txt files are supported")

    if not text.strip():
        raise HTTPException(status_code=400, detail="Could not extract text from file")

    return await service.ingest(text)


@app.post("/query")
async def query(body: QueryInput):
    if not body.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty")
    return await service.query(body.question)


@app.get("/graph")
def get_graph():
    return service.get_graph_data()


@app.delete("/reset")
def reset():
    service.reset()
    return {"message": "Graph and vector store cleared"}


app.mount("/", StaticFiles(directory="../frontend", html=True), name="frontend")

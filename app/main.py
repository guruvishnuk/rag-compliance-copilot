
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database.connection import engine, Base
from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.models.conversation import Conversation, ConversationMessage
from app.api.documents import router as documents_router
from app.api.search import router as search_router
from app.api.ask import router as ask_router
from app.api.conversations import router as conversations_router

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Compliance & Contract Intelligence Copilot",
    description="AI-powered document intelligence application",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(documents_router)
app.include_router(search_router)
app.include_router(ask_router)
app.include_router(conversations_router)


@app.get("/")
def home():
    return {
        "message": "Welcome to Compliance & Contract Intelligence Copilot",
        "status": "Application is running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }

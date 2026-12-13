import re
import uuid
from sqlalchemy.orm import Session
from app.models.conversation import Conversation, ConversationMessage
from app.services.search_service import search_documents
from app.services.citation_verifier import verify_citations
from app.retrieval.reranker_service import MIN_RERANKER_SCORE
from app.generation.groq_service import generate_structured_answer


def ask_documents(
    db: Session,
    query: str,
    top_k: int = 5,
    document_id: int | None = None,
    session_id: str | None = None,
):
    # Step 1: Find or create conversation
    if session_id:
        conversation = (
            db.query(Conversation)
            .filter(Conversation.session_id == session_id)
            .first()
        )
        if conversation is None:
            conversation = Conversation(session_id=session_id)
            db.add(conversation)
            db.commit()
            db.refresh(conversation)
    else:
        session_id = str(uuid.uuid4())
        conversation = Conversation(session_id=session_id)
        db.add(conversation)
        db.commit()
        db.refresh(conversation)

    # Load previous conversation messages
    previous_messages = (
        db.query(ConversationMessage)
        .filter(ConversationMessage.conversation_id == conversation.id)
        .order_by(ConversationMessage.id.asc())
        .all()
    )
    chat_history = [
        {"role": msg.role, "content": msg.content}
        for msg in previous_messages
    ]

    # Step 2: Retrieve relevant document chunks with relevance threshold
    chunks = search_documents(
        db=db,
        query=query,
        top_k=top_k,
        document_id=document_id,
        min_score=MIN_RERANKER_SCORE,
    )

    # Step 3: Generate structured answer using Groq (skip LLM if no chunks pass threshold)
    if not chunks:
        answer = "I could not find relevant information in the uploaded documents."
        evidence = []
        malformed_json = False
    else:
        structured = generate_structured_answer(
            query=query,
            chunks=chunks,
            chat_history=chat_history,
        )
        answer = structured["answer"]
        evidence = structured["evidence"]
        malformed_json = structured["malformed_json"]

    # Save user question and assistant answer
    db.add(ConversationMessage(conversation_id=conversation.id, role="user", content=query))
    db.add(ConversationMessage(conversation_id=conversation.id, role="assistant", content=answer))
    db.commit()

    # Step 4: Prepare source information
    sources = []
    for index, chunk in enumerate(chunks, start=1):
        sources.append({
            "source_number": index,
            "document": chunk["document"],
            "chunk_id": chunk["chunk_id"],
            "chunk_index": chunk["chunk_index"],
            "page_number": chunk.get("page_number"),
            "reranker_score": chunk["reranker_score"],
        })

    # Extract source numbers used in the answer
    citation_pattern = r"(?:\[|【)\s*SOURCE\s+(\d+)\s*(?:\]|】)"
    citation_numbers = list(
        dict.fromkeys(
            int(number)
            for number in re.findall(
                citation_pattern,
                answer,
                flags=re.IGNORECASE,
            )
        )
    )

    # Match citations with actual retrieved sources
    citations = [
        source
        for source in sources
        if source["source_number"] in citation_numbers
    ]

    # Step 5: Verify citations against retrieved chunks
    verification = verify_citations(
        answer=answer,
        evidence=evidence,
        chunks=chunks,
        malformed_json=malformed_json,
    )

    return {
        "session_id": session_id,
        "question": query,
        "answer": answer,
        "total_sources": len(sources),
        "sources": sources,
        "citations": citations,
        "citation_verification_status": verification["citation_verification_status"],
        "citation_verifications": verification["citation_verifications"],
    }

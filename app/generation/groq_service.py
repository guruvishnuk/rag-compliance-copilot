import json
import os
import re
from pathlib import Path
from dotenv import load_dotenv
from groq import Groq

BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env")

api_key = os.getenv("GROQ_API_KEY")
if not api_key:
    raise ValueError("GROQ_API_KEY is missing from .env")

MODEL_NAME = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
client = Groq(api_key=api_key)


def _build_context(chunks: list) -> str:
    context = ""
    for index, chunk in enumerate(chunks, start=1):
        context += (
            f"\n[SOURCE {index}]\n"
            f"Document: {chunk.get('document', 'Unknown')}\n"
            f"Page: {chunk.get('page_number') or 'Not available'}\n"
            f"Chunk ID: {chunk.get('chunk_id')}\n"
            f"Content:\n{chunk.get('content', '')}\n"
        )
    return context


def generate_answer(query: str, chunks: list, chat_history=None):
    if not chunks:
        return "I could not find relevant information in the uploaded documents."

    context = _build_context(chunks)

    system_prompt = """You are a professional Compliance and Contract Intelligence Assistant.

Rules:
1. Answer using only the provided document context.
2. Do not invent facts or information.
3. If the answer is not available, clearly say so.
4. Cite supporting information using [SOURCE 1], [SOURCE 2], etc.
5. Use only source numbers provided in the context.
6. Do not invent document names, page numbers, or source numbers.
7. Keep answers clear and professional.
8. If multiple sources support an answer, cite each relevant source.

EVIDENCE GROUNDING RULES:

1. Answer only using information explicitly available in the provided sources.
2. Never invent qualifications, experience, skills, dates, or achievements.
3. If the sources mention a skill but do not mention years of experience,
   do not assume or invent the duration.
4. If information is missing, clearly say:
   "The provided documents do not specify this information."
5. Every factual claim must have a supporting source citation.
6. Use only the source numbers provided in the context.
7. Do not treat assumptions or general knowledge as candidate-specific facts."""

    messages = [
        {"role": "system", "content": system_prompt},
    ]
    if chat_history:
        messages.extend(chat_history)
    messages.append({
        "role": "user",
        "content": f"Question: {query}\n\nDocument Context:\n{context}",
    })

    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=messages,
        temperature=0.1,
        max_completion_tokens=1000,
    )

    answer = response.choices[0].message.content
    return validate_citations(answer, len(chunks))


def generate_structured_answer(query: str, chunks: list, chat_history=None) -> dict:
    if not chunks:
        return {
            "answer": "I could not find relevant information in the uploaded documents.",
            "evidence": [],
            "malformed_json": False,
        }

    context = _build_context(chunks)

    system_prompt = """You are a professional Compliance and Contract Intelligence Assistant.

Return ONLY valid JSON with this exact structure:
{
  "answer": "Human-readable answer containing [SOURCE 1] citations",
  "evidence": [
    {
      "claim": "A factual claim from the answer",
      "source_number": 1,
      "quote": "An exact quotation copied verbatim from the retrieved source chunk"
    }
  ]
}

Rules:
1. Answer using only the provided document context.
2. Never invent facts, qualifications, experience, skills, dates, or quotations.
3. If information is missing, clearly say: "The provided documents do not specify this information." and return "evidence": [].
4. Every factual claim in "answer" must have a [SOURCE N] citation and a matching entry in "evidence" with an exact verbatim "quote" copied from that source chunk.
5. Use only source numbers provided in the context.
6. Keep "answer" clear and readable; do not include raw JSON inside "answer"."""

    messages = [
        {"role": "system", "content": system_prompt},
    ]
    if chat_history:
        messages.extend(chat_history)
    messages.append({
        "role": "user",
        "content": f"Question: {query}\n\nDocument Context:\n{context}",
    })

    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=messages,
        temperature=0.1,
        max_completion_tokens=1200,
        response_format={"type": "json_object"},
    )

    raw_content = response.choices[0].message.content or ""
    try:
        parsed = json.loads(raw_content)
        if not isinstance(parsed, dict) or not isinstance(parsed.get("answer"), str):
            raise ValueError("Missing 'answer' string in JSON response")
        evidence = parsed.get("evidence", [])
        if not isinstance(evidence, list):
            evidence = []
        return {
            "answer": parsed["answer"],
            "evidence": evidence,
            "malformed_json": False,
        }
    except Exception:
        return {
            "answer": raw_content or "I could not generate a structured response.",
            "evidence": [],
            "malformed_json": True,
        }


def validate_citations(answer: str, total_sources: int):
    pattern = r"(?:\[|【)\s*SOURCE\s+(\d+)\s*(?:\]|】)"

    def replace_invalid(match):
        source_number = int(match.group(1))
        if 1 <= source_number <= total_sources:
            return match.group(0)
        return f"[INVALID SOURCE {source_number}]"

    return re.sub(pattern, replace_invalid, answer, flags=re.IGNORECASE)

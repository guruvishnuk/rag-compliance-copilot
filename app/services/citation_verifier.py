import re
import unicodedata

CITATION_PATTERN = r"(?:\[|【)\s*SOURCE\s+(\d+)\s*(?:\]|】)"


def normalize_text(text: str) -> str:
    if not text:
        return ""
    normalized = unicodedata.normalize("NFKC", text)
    replacements = {
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2013": "-",
        "\u2014": "-",
        "\u00a0": " ",
        "\u202f": " ",
    }
    for src, dst in replacements.items():
        normalized = normalized.replace(src, dst)
    normalized = re.sub(r"\s+", " ", normalized).strip().lower()
    return normalized


def extract_citation_numbers(answer: str) -> list[int]:
    if not answer:
        return []
    return list(
        dict.fromkeys(
            int(num)
            for num in re.findall(CITATION_PATTERN, answer, flags=re.IGNORECASE)
        )
    )


def verify_citations(
    answer: str,
    evidence: list,
    chunks: list,
    malformed_json: bool = False,
) -> dict:
    citation_numbers = extract_citation_numbers(answer)

    if not citation_numbers:
        return {
            "citation_verification_status": "none",
            "citation_verifications": [],
        }

    if malformed_json:
        verifications = []
        for num in citation_numbers:
            chunk = chunks[num - 1] if 1 <= num <= len(chunks) else None
            verifications.append({
                "source_number": num,
                "verification_status": "unverified",
                "matched_quote": None,
                "document": chunk.get("document") if chunk else None,
                "page_number": chunk.get("page_number") if chunk else None,
                "reason": "Malformed LLM JSON response",
            })
        return {
            "citation_verification_status": "unverified",
            "citation_verifications": verifications,
        }

    evidence_by_source: dict[int, list[str]] = {}
    for item in evidence or []:
        if not isinstance(item, dict):
            continue
        src_num = item.get("source_number")
        quote = item.get("quote")
        if isinstance(src_num, int) and isinstance(quote, str) and quote.strip():
            evidence_by_source.setdefault(src_num, []).append(quote.strip())

    verifications = []
    verified_count = 0

    for num in citation_numbers:
        if num < 1 or num > len(chunks):
            verifications.append({
                "source_number": num,
                "verification_status": "unverified",
                "matched_quote": None,
                "document": None,
                "page_number": None,
                "reason": "Cited source number does not exist in retrieved chunks",
            })
            continue

        chunk = chunks[num - 1]
        chunk_norm = normalize_text(chunk.get("content", ""))
        quotes = evidence_by_source.get(num, [])

        if not quotes:
            verifications.append({
                "source_number": num,
                "verification_status": "unverified",
                "matched_quote": None,
                "document": chunk.get("document"),
                "page_number": chunk.get("page_number"),
                "reason": "No supporting quotation provided for this source",
            })
            continue

        matched_quote = None
        for quote in quotes:
            if normalize_text(quote) in chunk_norm:
                matched_quote = quote
                break

        if matched_quote is not None:
            verified_count += 1
            verifications.append({
                "source_number": num,
                "verification_status": "verified",
                "matched_quote": matched_quote,
                "document": chunk.get("document"),
                "page_number": chunk.get("page_number"),
                "reason": None,
            })
        else:
            verifications.append({
                "source_number": num,
                "verification_status": "unverified",
                "matched_quote": None,
                "document": chunk.get("document"),
                "page_number": chunk.get("page_number"),
                "reason": "Quoted passage not found in cited source chunk",
            })

    if verified_count == len(citation_numbers):
        overall_status = "verified"
    elif verified_count > 0:
        overall_status = "partially_verified"
    else:
        overall_status = "unverified"

    return {
        "citation_verification_status": overall_status,
        "citation_verifications": verifications,
    }

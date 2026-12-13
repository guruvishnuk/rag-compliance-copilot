from app.generation.groq_service import generate_answer

query = "What skills does the candidate have?"

chunks = [
    {
        "document": "Shruti_Kesti_data_analyst.pdf",
        "chunk_index": 1,
        "content": """
Candidate has experience with SQL, Python, Power BI and data analysis.
""",
    }
]

answer = generate_answer(query, chunks)

print("\nGenerated Answer:\n")
print(answer)

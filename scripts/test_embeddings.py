from app.embeddings.embedding_service import generate_embeddings

sample_texts = [
    "The employee must follow company security policies.",
    "Employees are required to comply with information security rules.",
    "The weather is sunny today.",
]

embeddings = generate_embeddings(sample_texts)

print("Total embeddings:", len(embeddings))

for index, embedding in enumerate(embeddings):
    print(f"\nText {index + 1}")
    print("Vector dimensions:", len(embedding))
    print("First 5 values:", embedding[:5])

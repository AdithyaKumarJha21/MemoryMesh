"""Opt-in real MiniLM semantic diagnostic; no NLI inference."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"backend"))
from app.services.semantic import EmbeddingService, cosine_similarity
texts=["Server A uses Python 3.10 in production.","Server A runs Python version 3.10 in production.","Server A uses Python 3.12 in production.","The cafeteria opens at 9 AM."]
service=EmbeddingService(); vectors=[service.embed(text) for text in texts]
print("model:",service.model_name); print("dimension:",len(vectors[0]))
for index in range(1,len(texts)): print(index,cosine_similarity(vectors[0],vectors[index]))

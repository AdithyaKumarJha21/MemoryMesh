from __future__ import annotations
import hashlib
import threading
from dataclasses import dataclass
from pathlib import Path
import numpy as np
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models.records import Memory

def cosine_similarity(left, right) -> float:
 a,b=np.asarray(left,dtype=float),np.asarray(right,dtype=float)
 if a.ndim!=1 or b.ndim!=1 or a.shape!=b.shape or not np.isfinite(a).all() or not np.isfinite(b).all(): raise ValueError("vectors must be finite equal-length vectors")
 norm=float(np.linalg.norm(a)*np.linalg.norm(b))
 if norm==0: raise ValueError("zero vectors cannot be compared")
 return float(np.clip(np.dot(a,b)/norm,-1,1))

def embedding_text(memory: Memory) -> str:
 context="; ".join(f"{k}={v}" for k,v in sorted(memory.context_json.items()))
 return f"entity={memory.entity_id}\npredicate={memory.predicate or ''}\nvalue={memory.object_value or ''}\ncontext={context}\nstatement={memory.normalized_statement or memory.raw_statement}"

class EmbeddingService:
 def __init__(self, model_name="sentence-transformers/all-MiniLM-L6-v2", local_files_only=True, cache_folder="model_cache"):
  self.model_name=model_name; self.local_files_only=local_files_only; self.cache_folder=cache_folder; self._model=None; self._lock=threading.Lock()
 def _load(self):
  if self._model is None:
   with self._lock:
    if self._model is None:
     from sentence_transformers import SentenceTransformer
     cache_root = Path(self.cache_folder)
     # The project cache follows the Hugging Face layout used by the NLI adapter.
     # Accepting the configured root and selecting its hub directory keeps callers
     # backwards-compatible while allowing SentenceTransformer to find snapshots.
     cache_folder = cache_root / "hub" if (cache_root / "hub").is_dir() else cache_root
     self._model=SentenceTransformer(self.model_name,device="cpu",trust_remote_code=False,cache_folder=str(cache_folder),local_files_only=self.local_files_only)
  return self._model
 def embed(self,text:str)->list[float]:
  vector=np.asarray(self._load().encode(text,normalize_embeddings=True),dtype=float)
  if vector.ndim!=1 or not np.isfinite(vector).all() or np.linalg.norm(vector)==0: raise ValueError("invalid embedding output")
  return vector.tolist()
 def persist(self,session:Session,memory:Memory)->Memory:
  text=embedding_text(memory); vector=self.embed(text); memory.embedding_vector=vector; memory.embedding_model=self.model_name; memory.embedding_dimension=len(vector); memory.additional_metadata={**memory.additional_metadata,"embedding_text_hash":hashlib.sha256(text.encode()).hexdigest(),"embedding_config_version":"1"}; session.commit(); return memory

@dataclass
class Candidate:
 memory_id:str; score:float|None; reasons:list[str]; classification:str

class HybridCandidateService:
 def search(self,session:Session,incoming:Memory,top_k:int=10)->list[Candidate]:
  structured=list(session.scalars(select(Memory).where(Memory.workspace_id==incoming.workspace_id,Memory.id!=incoming.id,Memory.entity_id==incoming.entity_id,Memory.predicate==incoming.predicate)))
  scores={}
  if incoming.embedding_vector:
   for item in session.scalars(select(Memory).where(Memory.workspace_id==incoming.workspace_id,Memory.id!=incoming.id,Memory.embedding_model==incoming.embedding_model)):
    if item.embedding_vector and len(item.embedding_vector)==len(incoming.embedding_vector): scores[item.id]=cosine_similarity(incoming.embedding_vector,item.embedding_vector)
  ids={m.id:m for m in structured}; ids.update({m.id:m for m in session.scalars(select(Memory).where(Memory.id.in_(list(scores) or ["__none__"])))})
  result=[]
  for mid,item in ids.items():
   reasons=[]
   if item in structured: reasons += ["ENTITY_MATCH","PREDICATE_MATCH","STRUCTURED_FACT_MATCH"]
   if mid in scores: reasons += ["SEMANTIC_MATCH"]
   exact=item.object_value==incoming.object_value and item.context_key==incoming.context_key
   kind="EXACT_DUPLICATE" if exact else "POTENTIAL_VALUE_CONFLICT" if item.object_value!=incoming.object_value else "CONTEXT_DIFFERENCE"
   result.append(Candidate(mid,scores.get(mid),reasons,kind))
  return sorted(result,key=lambda c:(-(c.score if c.score is not None else -2),c.memory_id))[:top_k]

from datetime import datetime
from typing import Any, Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator
class SourceInput(BaseModel):
 model_config=ConfigDict(extra="forbid"); id: str|None=None; name: str|None=None
 @model_validator(mode="after")
 def one(self):
  if bool(self.id)==bool(self.name): raise ValueError("provide exactly one source identifier")
  return self
class NaturalLanguageIngestionRequest(BaseModel):
 model_config=ConfigDict(extra="forbid"); mode:Literal["natural_language"]="natural_language"; statement:str=Field(min_length=1,max_length=10000); source:SourceInput; workspace_id:str="default"; context:dict[str,str]=Field(default_factory=dict); idempotency_key:str|None=Field(default=None,max_length=128)
class StructuredIngestionRequest(NaturalLanguageIngestionRequest):
 mode:Literal["structured"]="structured"; entity_name:str=Field(min_length=1,max_length=256); entity_type:str=Field(default="system",min_length=1); predicate:str=Field(min_length=1,max_length=256); object_value:str=Field(min_length=1); object_type:str|None=None; valid_from:datetime|None=None; valid_until:datetime|None=None
 @model_validator(mode="after")
 def interval(self):
  if self.valid_from and self.valid_until and self.valid_until<=self.valid_from: raise ValueError("valid_until must be after valid_from")
  return self

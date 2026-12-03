from typing import Literal
from pydantic import BaseModel, Field, ConfigDict, model_validator

Channel = Literal['email', 'search', 'social']
class Strict(BaseModel):
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)

class Allocation(Strict):
    email: float = Field(ge=0, le=1000000)
    search: float = Field(ge=0, le=1000000)
    social: float = Field(ge=0, le=1000000)
    @model_validator(mode='after')
    def positive(self):
        if sum(self.model_dump().values()) <= 0:
            raise ValueError('Total budget must be positive')
        return self

class Scenario(Strict):
    question: str = Field(min_length=3, max_length=1000)
    audience: Literal['loyal', 'new', 'dormant'] = 'loyal'
    baseline: Allocation
    proposed: Allocation
    frequency: int = Field(default=3, ge=1, le=10)
    baseline_frequency: int = Field(default=3, ge=1, le=10)
    creative: Literal['standard','offer','story'] = 'standard'
    baseline_creative: Literal['standard','offer','story'] = 'standard'
    journey: Literal['standard','email_first','social_first'] = 'standard'
    baseline_journey: Literal['standard','email_first','social_first'] = 'standard'
    draws: int = Field(default=2000, ge=200, le=10000)
    seed: int = Field(default=42, ge=0, le=4294967295)

class GraphNode(Strict):
    id: str = Field(pattern=r'^[a-zA-Z0-9_-]{1,80}$')
    kind: Literal['Audience','Campaign','Channel','Creative','Journey','Experiment','Policy','Metric']
    label: str = Field(min_length=1,max_length=160)
    text: str = Field(min_length=1,max_length=4000)
    source: str = Field(min_length=1,max_length=400)

class GraphEdge(Strict):
    src: str = Field(pattern=r'^[a-zA-Z0-9_-]{1,80}$')
    dst: str = Field(pattern=r'^[a-zA-Z0-9_-]{1,80}$')
    relation: Literal['TARGETS','USES','MEASURED_BY','SUPPORTS','RESTRICTED_BY','FOLLOWS','INFLUENCES','TESTED_IN']

class GraphImport(Strict):
    nodes: list[GraphNode] = Field(max_length=500)
    edges: list[GraphEdge] = Field(max_length=1500)

class Approval(Strict):
    decision: Literal['approved','rejected']
    reason: str = Field(min_length=3,max_length=1000)

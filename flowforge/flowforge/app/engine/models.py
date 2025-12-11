from pydantic import BaseModel, Field
from typing import Dict, Optional, Any, List

class NodeDef(BaseModel):
    name: str
    fn: str
    next: Optional[str] = None
    branches: Dict[str, str] = {}
    loop_condition: Optional[str] = None
    timeout_seconds: Optional[int] = 10
    retries: int = 0

class GraphDef(BaseModel):
    graph_id: str
    start: str
    nodes: Dict[str, NodeDef]

class RunLogEntry(BaseModel):
    node: str
    result: Dict[str, Any]

class RunState(BaseModel):
    run_id: str
    graph_id: str
    state: Dict[str, Any]
    logs: List[RunLogEntry] = []
    done: bool = False
    error: Optional[str] = None

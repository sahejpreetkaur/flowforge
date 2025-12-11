from sqlmodel import Field, SQLModel, create_engine, Session, select
from typing import Optional, Dict, Any
from datetime import datetime
import json
import uuid

DATABASE_URL = "sqlite:///./flowforge.db"
engine = create_engine(DATABASE_URL, echo=False, connect_args={"check_same_thread": False})

class Graph(SQLModel, table=True):
    graph_id: str = Field(primary_key=True)
    spec: str

class Run(SQLModel, table=True):
    run_id: str = Field(primary_key=True)
    graph_id: str
    state: str
    logs: str
    done: bool = False
    error: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

def init_db():
    SQLModel.metadata.create_all(engine)

def save_graph(graph_id: str, spec: Dict):
    with Session(engine) as s:
        g = Graph(graph_id=graph_id, spec=json.dumps(spec))
        s.merge(g)
        s.commit()

def load_graph(graph_id: str) -> Optional[Dict]:
    with Session(engine) as s:
        g = s.exec(select(Graph).where(Graph.graph_id == graph_id)).one_or_none()
        if not g:
            return None
        return json.loads(g.spec)

def create_run(graph_id: str, init_state: Dict) -> str:
    rid = str(uuid.uuid4())
    with Session(engine) as s:
        r = Run(run_id=rid, graph_id=graph_id, state=json.dumps(init_state), logs=json.dumps([]))
        s.add(r)
        s.commit()
    return rid

def append_log(run_id: str, log: Dict):
    with Session(engine) as s:
        r = s.exec(select(Run).where(Run.run_id == run_id)).one()
        logs = json.loads(r.logs)
        logs.append(log)
        r.logs = json.dumps(logs)
        r.updated_at = datetime.utcnow()
        s.add(r)
        s.commit()

def update_state(run_id: str, state: Dict):
    with Session(engine) as s:
        r = s.exec(select(Run).where(Run.run_id == run_id)).one()
        r.state = json.dumps(state)
        r.updated_at = datetime.utcnow()
        s.add(r)
        s.commit()

def mark_done(run_id: str, error: Optional[str] = None):
    with Session(engine) as s:
        r = s.exec(select(Run).where(Run.run_id == run_id)).one()
        r.done = True
        if error:
            r.error = error
        r.updated_at = datetime.utcnow()
        s.add(r)
        s.commit()

def get_run(run_id: str) -> Optional[Dict]:
    with Session(engine) as s:
        r = s.exec(select(Run).where(Run.run_id == run_id)).one_or_none()
        if not r:
            return None
        return {
            "run_id": r.run_id,
            "graph_id": r.graph_id,
            "state": json.loads(r.state),
            "logs": json.loads(r.logs),
            "done": r.done,
            "error": r.error,
            "created_at": r.created_at.isoformat(),
            "updated_at": r.updated_at.isoformat()
        }

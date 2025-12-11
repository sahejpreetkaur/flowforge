from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from pydantic import BaseModel
import uuid
from app.utils.logging_config import configure_logging
from app.engine.models import GraphDef, NodeDef
from app.engine.core import Engine
from app.store.sql import init_db, save_graph, load_graph, get_run
import asyncio

configure_logging()
init_db()
app = FastAPI(title="FlowForge - Workflow Engine")
engine = Engine()

class CreateGraphRequest(BaseModel):
    graph_id: str | None = None
    start: str
    nodes: dict

class RunRequest(BaseModel):
    graph_id: str
    state: dict
    background: bool = False

@app.post("/graph/create")
async def create_graph(req: CreateGraphRequest):
    graph_id = req.graph_id or str(uuid.uuid4())
    # validate nodes
    nodes = {}
    for name, nd in req.nodes.items():
        nodes[name] = nd
        nodes[name]["name"] = name
    g = GraphDef(graph_id=graph_id, start=req.start, nodes=nodes)
    engine.register_graph(g)
    return {"graph_id": graph_id}

@app.post("/graph/run")
async def run_graph(req: RunRequest):
    if not load_graph(req.graph_id):
        raise HTTPException(status_code=404, detail="graph not found")
    if req.background:
        run_id = engine.start_run_background(req.graph_id, req.state)
        return {"run_id": run_id}
    else:
        res = await engine.run_foreground(req.graph_id, req.state)
        return res

@app.get("/graph/state/{run_id}")
async def get_state(run_id: str):
    r = get_run(run_id)
    if not r:
        raise HTTPException(status_code=404, detail="run not found")
    return r

# Simple websocket placeholder (detailed queueing omitted to keep code compact)
@app.websocket("/ws/logs/{run_id}")
async def ws_logs(websocket: WebSocket, run_id: str):
    await websocket.accept()
    try:
        # naive: poll DB for new logs periodically
        last_len = 0
        while True:
            r = get_run(run_id)
            if not r:
                await websocket.send_json({"error": "run not found"})
                break
            logs = r["logs"]
            if len(logs) > last_len:
                for item in logs[last_len:]:
                    await websocket.send_json(item)
                last_len = len(logs)
            if r.get("done"):
                await websocket.send_json({"__done__": True})
                break
            await asyncio.sleep(0.5)
    except WebSocketDisconnect:
        return

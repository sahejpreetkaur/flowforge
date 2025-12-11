import asyncio
import logging
from typing import Dict, Any
from app.engine.models import GraphDef, NodeDef
from app.store.sql import save_graph, load_graph, create_run, append_log, update_state, mark_done, get_run
from app.engine.registry import get_tool
logger = logging.getLogger("flowforge.engine")

class Engine:
    def __init__(self):
        self._tasks = {}
        self._max_steps = 2000

    def register_graph(self, graph: GraphDef):
        # validate simple references
        if graph.start not in graph.nodes:
            raise ValueError("start node missing in nodes")
        for n in graph.nodes.values():
            if n.next and n.next not in graph.nodes:
                raise ValueError(f"{n.name} references missing next {n.next}")
            for v in n.branches.values():
                if v not in graph.nodes:
                    raise ValueError(f"{n.name} has branch to missing {v}")
        save_graph(graph.graph_id, graph.dict())

    async def _execute_node(self, run_id: str, node: NodeDef, state: Dict[str, Any]):
        tool = get_tool(node.fn)
        if not tool:
            raise RuntimeError(f"tool {node.fn} not registered")
        # Support timeout & retries
        last_exc = None
        for attempt in range(node.retries + 1):
            try:
                if node.timeout_seconds:
                    coro = tool(state)
                    result = await asyncio.wait_for(coro, timeout=node.timeout_seconds)
                else:
                    result = await tool(state)
                return result
            except Exception as e:
                last_exc = e
                logger.warning("Node %s attempt %d failed: %s", node.name, attempt, e)
                await asyncio.sleep(0.1)
        raise last_exc

    async def _run(self, graph: Dict[str, Any], run_id: str):
        try:
            # load graph dict -> NodeDef easier to use directly as dict
            start = graph["start"]
            nodes = graph["nodes"]
            # get initial state from DB
            r = get_run(run_id)
            state = r["state"]
            current = start
            steps = 0
            while current and steps < self._max_steps:
                steps += 1
                node_def = nodes[current]
                # execute
                res = await self._execute_node(run_id, NodeDef(**node_def), state)
                # merge
                if isinstance(res, dict):
                    state.update(res)
                append_log(run_id, {"node": current, "result": res})
                update_state(run_id, state)
                # loop condition
                if node_def.get("loop_condition"):
                    cond = node_def["loop_condition"]
                    if not state.get(cond):
                        # repeat same node
                        continue
                # branching
                if node_def.get("branches"):
                    taken = False
                    for k, nxt in node_def["branches"].items():
                        if state.get(k):
                            current = nxt
                            taken = True
                            break
                    if taken:
                        continue
                current = node_def.get("next")
            mark_done(run_id)
        except Exception as e:
            logger.exception("Run %s failed: %s", run_id, e)
            mark_done(run_id, error=str(e))

    def start_run_background(self, graph_id: str, init_state: Dict[str, Any]) -> str:
        graph = load_graph(graph_id)
        if not graph:
            raise KeyError("graph not found")
        run_id = create_run(graph_id, init_state)
        # start background task
        task = asyncio.create_task(self._run(graph, run_id))
        self._tasks[run_id] = task
        return run_id

    async def run_foreground(self, graph_id: str, init_state: Dict[str, Any]) -> Dict[str, Any]:
        graph = load_graph(graph_id)
        if not graph:
            raise KeyError("graph not found")
        run_id = create_run(graph_id, init_state)
        await self._run(graph, run_id)
        return get_run(run_id)

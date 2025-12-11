from typing import Callable, Dict, Any, Awaitable
_registry: Dict[str, Callable[[dict], Awaitable[dict]]] = {}

def register(name: str):
    def decorator(fn):
        _registry[name] = fn
        return fn
    return decorator

def get_tool(name: str):
    return _registry.get(name)

def list_tools():
    return list(_registry.keys())

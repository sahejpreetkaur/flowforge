import asyncio
from app.engine.registry import register
from typing import Dict, Any

# Rule-based (no ML). Simple text operations.

@register("split_text")
async def split_text(state: Dict[str, Any]) -> Dict[str, Any]:
    await asyncio.sleep(0.02)
    text = state.get("text", "")
    chunk_size = state.get("chunk_size", 500)  # chars
    chunks = [text[i:i+chunk_size] for i in range(0, len(text), chunk_size)]
    return {"chunks": chunks, "num_chunks": len(chunks)}

@register("summarize_chunks")
async def summarize_chunks(state: Dict[str, Any]) -> Dict[str, Any]:
    await asyncio.sleep(0.05)
    chunks = state.get("chunks", [])
    # naive "summarization": take first and last sentences
    summaries = []
    for c in chunks:
        sentences = [s.strip() for s in c.replace("\n", " ").split('.') if s.strip()]
        if not sentences:
            summaries.append("")
        elif len(sentences) == 1:
            summaries.append(sentences[0])
        else:
            summaries.append(sentences[0] + (". " + sentences[-1] if len(sentences) > 1 else ""))
    return {"chunk_summaries": summaries}

@register("merge_summaries")
async def merge_summaries(state: Dict[str, Any]) -> Dict[str, Any]:
    await asyncio.sleep(0.01)
    chunk_summaries = state.get("chunk_summaries", [])
    merged = " ".join([s for s in chunk_summaries if s])
    return {"merged_summary": merged}

@register("refine_summary")
async def refine_summary(state: Dict[str, Any]) -> Dict[str, Any]:
    await asyncio.sleep(0.02)
    merged = state.get("merged_summary", "")
    # simple refinement: shorten to target_length if needed
    target = state.get("target_length", 300)  # characters
    refined = merged
    length_ok = len(refined) <= target
    if not length_ok:
        # truncate smartly at word boundary
        refined = refined[:target].rsplit(' ', 1)[0]
        length_ok = True if len(refined) <= target else False
    return {"final_summary": refined, "length_ok": length_ok}

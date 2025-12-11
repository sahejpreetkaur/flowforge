#!/usr/bin/env bash
set -e
# create graph (summarization + refinement)
GRAPH=$(cat <<'JSON'
{
  "start": "split",
  "nodes": {
    "split": {"fn": "split_text", "next": "summarize"},
    "summarize": {"fn": "summarize_chunks", "next": "merge"},
    "merge": {"fn": "merge_summaries", "next": "refine"},
    "refine": {"fn": "refine_summary", "loop_condition": "length_ok", "next": null}
  }
}
JSON
)

echo "Creating graph..."
CREATE_RES=$(curl -s -X POST "http://127.0.0.1:8000/graph/create" -H "Content-Type: application/json" -d "$GRAPH")
echo "$CREATE_RES"
GRAPH_ID=$(echo "$CREATE_RES" | jq -r '.graph_id')
echo "Graph ID: $GRAPH_ID"

# run foreground
echo "Running graph (foreground)..."
RUN_RESP=$(curl -s -X POST "http://127.0.0.1:8000/graph/run" -H "Content-Type: application/json" \
  -d "{\"graph_id\":\"$GRAPH_ID\",\"state\":{\"text\":\"$(sed ':a;N;$!ba;s/\n/\\n/g' sample_text.txt)\",\"target_length\":200}}")
echo "$RUN_RESP" | jq

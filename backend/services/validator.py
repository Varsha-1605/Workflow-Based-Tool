"""Workflow validation engine."""
from schemas import ValidationResult, ValidationIssue


def validate_workflow(nodes: list[dict], edges: list[dict]) -> ValidationResult:
    issues: list[ValidationIssue] = []

    if not nodes:
        issues.append(ValidationIssue(severity="error", message="Workflow has no nodes"))
        return ValidationResult(valid=False, issues=issues)

    node_ids = {n["id"] for n in nodes}

    # Must have a Start node (nodeType "trigger" — the internal key is unchanged)
    starts = [n for n in nodes if n["data"]["nodeType"] == "trigger"]
    if not starts:
        issues.append(ValidationIssue(severity="error", message="Missing Start node"))

    # Must have an End node
    ends = [n for n in nodes if n["data"]["nodeType"] == "end"]
    if not ends:
        issues.append(ValidationIssue(severity="warning", message="No End node found"))

    # Check for invalid edges
    for e in edges:
        if e["source"] not in node_ids or e["target"] not in node_ids:
            issues.append(ValidationIssue(severity="error", message=f"Edge {e.get('id')} references missing node"))

    # Disconnected nodes (except Trigger may have no incoming)
    incoming = {n["id"]: 0 for n in nodes}
    outgoing = {n["id"]: 0 for n in nodes}
    for e in edges:
        if e["target"] in incoming:
            incoming[e["target"]] += 1
        if e["source"] in outgoing:
            outgoing[e["source"]] += 1
    for n in nodes:
        nt = n["data"]["nodeType"]
        if nt != "trigger" and incoming[n["id"]] == 0:
            issues.append(ValidationIssue(node_id=n["id"], severity="warning",
                                          message=f"Node '{n['data']['label']}' has no incoming connection"))
        if nt != "end" and outgoing[n["id"]] == 0 and nt != "human_approval":
            issues.append(ValidationIssue(node_id=n["id"], severity="warning",
                                          message=f"Node '{n['data']['label']}' has no outgoing connection"))

    # Cycle detection (DFS)
    adj = {n["id"]: [] for n in nodes}
    for e in edges:
        if e["source"] in adj:
            adj[e["source"]].append(e["target"])

    WHITE, GRAY, BLACK = 0, 1, 2
    color = {nid: WHITE for nid in node_ids}

    def dfs(u):
        color[u] = GRAY
        for v in adj.get(u, []):
            if color.get(v) == GRAY:
                return True
            if color.get(v) == WHITE and dfs(v):
                return True
        color[u] = BLACK
        return False

    for nid in node_ids:
        if color[nid] == WHITE and dfs(nid):
            issues.append(ValidationIssue(severity="error", message="Workflow contains a cycle"))
            break

    has_errors = any(i.severity == "error" for i in issues)
    return ValidationResult(valid=not has_errors, issues=issues)

"""Canonical execution + node status values.

One source of truth so the orchestrator, persistence layer, and any consumer
(SSE stream, history UI) agree on the exact strings. Values are plain strings
(not an Enum) because they're stored directly in Mongo and serialized to JSON.
"""


class NodeStatus:
    """Lifecycle of a single node within one execution."""
    PENDING = "pending"                    # not yet scheduled (implicit: absent from node_status)
    RUNNING = "running"                    # executor in flight
    SUCCESS = "success"                    # completed, output recorded
    FAILED = "failed"                      # executor raised
    SKIPPED = "skipped"                    # a predecessor failed, or not routed to (condition branch)
    AWAITING_APPROVAL = "awaiting_approval"  # paused on a human_approval node

    #: statuses a node will never move out of
    TERMINAL = frozenset({SUCCESS, FAILED, SKIPPED})


class ExecutionStatus:
    """Lifecycle of a whole workflow execution."""
    PENDING = "pending"
    RUNNING = "running"
    PAUSED = "paused"      # waiting on human approval
    SUCCESS = "success"
    FAILED = "failed"

    TERMINAL = frozenset({SUCCESS, FAILED})

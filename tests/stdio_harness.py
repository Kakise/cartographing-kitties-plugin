"""A minimal stdio JSON-RPC client for driving the MCP server from tests.

The server runs as a subprocess and is spoken to the way a real MCP host talks to
it: requests are written to stdin and stdin stays open until every expected
response has been read. Piping all messages and closing stdin immediately (the
previous approach) lets the server observe EOF while a request is still in
flight and cancel it, so trailing tool calls silently lost their responses.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
import time
from collections.abc import Iterable
from pathlib import Path

SHUTDOWN_GRACE = 10.0
"""Seconds to wait for a clean exit after closing the server's stdin."""


def _collect_json(
    stream: Iterable[str],
    responses: dict[object, dict],
    problems: list[str],
) -> None:
    """Record every JSON-RPC message that carries an ``id``; drop notifications."""
    for line in stream:
        line = line.strip()
        if not line:
            continue
        try:
            message = json.loads(line)
        except json.JSONDecodeError:
            problems.append(f"non-JSON line on stdout: {line!r}")
            continue
        if "id" in message:
            responses[message["id"]] = message


def run_server(
    messages: list[str],
    project_root: str | Path,
    timeout: float = 30.0,
    *,
    storage_root: str | Path | None = None,
) -> list[dict]:
    """Start the MCP server over stdio, send *messages*, return responses in request order.

    Raises ``ValueError`` naming the unanswered request ids together with the tail of
    the server's stderr, so a crashed or hung server fails with a useful message.
    """
    env = {**os.environ, "CHATONS_PROJECT_ROOT": str(project_root)}
    if storage_root is not None:
        env["CHATONS_STORAGE_ROOT"] = str(storage_root)

    expected_ids = [json.loads(message)["id"] for message in messages if "id" in json.loads(message)]
    responses: dict[object, dict] = {}
    problems: list[str] = []
    stderr_lines: list[str] = []

    proc = subprocess.Popen(
        [sys.executable, "-m", "cartograph.server.main"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        env=env,
    )
    readers = [
        threading.Thread(target=_collect_json, args=(proc.stdout, responses, problems), daemon=True),
        threading.Thread(target=lambda: stderr_lines.extend(proc.stderr), daemon=True),
    ]
    for reader in readers:
        reader.start()

    try:
        for message in messages:
            proc.stdin.write(message + "\n")
        proc.stdin.flush()
    except (BrokenPipeError, OSError):
        pass  # The server died early; the missing responses are reported below.

    deadline = time.monotonic() + timeout
    while not set(expected_ids) <= set(responses):
        if proc.poll() is not None and not readers[0].is_alive():
            break
        if time.monotonic() > deadline:
            break
        time.sleep(0.01)

    # Finished requesting: close stdin so the server shuts down cleanly.
    try:
        proc.stdin.close()
    except (BrokenPipeError, OSError):
        pass
    try:
        proc.wait(timeout=SHUTDOWN_GRACE)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()
    for reader in readers:
        reader.join(timeout=SHUTDOWN_GRACE)

    missing = [request_id for request_id in expected_ids if request_id not in responses]
    if missing:
        tail = "\n".join(stderr_lines[-40:])
        raise ValueError(
            f"No response for request id(s) {missing} (server exit code {proc.returncode}).\n"
            f"Server stderr (tail):\n{tail}"
        )
    return [responses[request_id] for request_id in expected_ids]

"""
src/api/routers/alerts_router.py
=================================
WebSocket endpoint for live alert streaming.

Streams:
  • Real-time simulation results (node removal impact)
  • Pipeline progress events
  • Fiedler threshold crossing alerts

WebSocket protocol:
  Client → Server:  { "type": "simulate_node", "node_id": "12.9716,77.5946" }
  Server → Client:  { "type": "simulation_result", "data": { ... } }
  Server → Client:  { "type": "alert", "severity": "critical", "message": "..." }
  Server → Client:  { "type": "ping" }  (heartbeat every 30s)
"""

from __future__ import annotations

import asyncio
import json
from typing import Any

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Request
from fastapi.responses import JSONResponse

from src.analysis.simulator import NetworkSimulator
from src.api.session_store import sync_default_graph_service
from src.config.constants import WEBSOCKET_HEARTBEAT_INTERVAL
from src.utils.logger import get_logger

log = get_logger(__name__, component="alerts_router")

router = APIRouter(prefix="/ws", tags=["WebSocket"])


# ── Connection Manager ────────────────────────────────────────────────────────

class ConnectionManager:
    """
    Manages active WebSocket connections with broadcast capability.
    Used to push resilience alerts to all connected dashboard clients.
    """

    def __init__(self) -> None:
        self._connections: list[WebSocket] = []

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        self._connections.append(ws)
        log.info("ws_connected", active=len(self._connections))

    def disconnect(self, ws: WebSocket) -> None:
        self._connections.remove(ws)
        log.info("ws_disconnected", active=len(self._connections))

    async def broadcast(self, message: dict) -> None:
        """Send a message to all connected clients."""
        dead: list[WebSocket] = []
        for ws in self._connections:
            try:
                await ws.send_json(message)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self._connections.remove(ws)


manager = ConnectionManager()


# ── WebSocket Endpoint ────────────────────────────────────────────────────────

@router.websocket("/alerts")
async def websocket_alerts(ws: WebSocket) -> None:
    """
    Main WebSocket endpoint.
    Clients connect here to receive live simulation results and alerts.
    """
    await manager.connect(ws)
    graph_service = sync_default_graph_service(ws.app.state.graph_service)

    # Send initial state on connect
    if graph_service.is_loaded:
        stats = graph_service.get_stats()
        await ws.send_json({"type": "connected", "graph_stats": stats})

    # Start heartbeat task
    heartbeat_task = asyncio.create_task(_heartbeat(ws))

    try:
        while True:
            raw = await ws.receive_text()
            try:
                msg = json.loads(raw)
                await _handle_message(ws, msg, graph_service)
            except json.JSONDecodeError:
                await ws.send_json({"type": "error", "message": "Invalid JSON"})

    except WebSocketDisconnect:
        log.info("ws_client_disconnected")
    finally:
        heartbeat_task.cancel()
        manager.disconnect(ws)


async def _handle_message(
    ws: WebSocket,
    msg: dict[str, Any],
    graph_service: Any,
) -> None:
    """Dispatch incoming WebSocket messages to the appropriate handler."""
    sync_default_graph_service(graph_service)
    msg_type = msg.get("type")

    if msg_type == "simulate_node":
        node_id = msg.get("node_id")
        if not node_id:
            await ws.send_json({"type": "error", "message": "node_id required"})
            return

        await ws.send_json({"type": "simulation_started", "node_id": node_id})
        try:
            sim = NetworkSimulator(graph_service.graph)
            result = sim.remove_node(node_id)
            await ws.send_json({
                "type": "simulation_result",
                "node_id": node_id,
                "data": {
                    "fiedler_drop": result.fiedler_drop,
                    "fiedler_before": result.fiedler_before,
                    "fiedler_after": result.fiedler_after,
                    "n_components_before": result.n_components_before,
                    "n_components_after": result.n_components_after,
                    "path_length_increase_pct": result.path_length_increase_pct,
                    "disconnected_nodes": result.disconnected_nodes[:20],
                },
            })
        except Exception as exc:
            await ws.send_json({"type": "error", "message": str(exc)})

    elif msg_type == "simulate_edge":
        u, v = msg.get("u"), msg.get("v")
        if not u or not v:
            await ws.send_json({"type": "error", "message": "u and v required"})
            return
        try:
            sim = NetworkSimulator(graph_service.graph)
            result = sim.close_edge(u, v)
            await ws.send_json({"type": "simulation_result", "data": vars(result)})
        except Exception as exc:
            await ws.send_json({"type": "error", "message": str(exc)})

    elif msg_type == "get_stats":
        stats = graph_service.get_stats()
        await ws.send_json({"type": "stats", "data": stats})

    else:
        await ws.send_json({"type": "error", "message": f"Unknown message type: {msg_type}"})


async def _heartbeat(ws: WebSocket) -> None:
    """Send periodic ping to keep connection alive."""
    while True:
        await asyncio.sleep(WEBSOCKET_HEARTBEAT_INTERVAL)
        try:
            await ws.send_json({"type": "ping"})
        except Exception:
            break


# ── Broadcast utility (called from pipeline worker) ───────────────────────────

async def broadcast_alert(severity: str, message: str, data: dict | None = None) -> None:
    """
    Called by Celery tasks or pipeline stages to push alerts to all WS clients.
    severity: "info" | "warning" | "critical"
    """
    await manager.broadcast({
        "type": "alert",
        "severity": severity,
        "message": message,
        "data": data or {},
    })

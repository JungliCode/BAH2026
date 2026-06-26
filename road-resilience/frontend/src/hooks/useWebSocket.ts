// frontend/src/hooks/useWebSocket.ts
// =====================================
// Custom hook for the live WebSocket connection to the backend.
// Handles reconnection, heartbeat, and dispatches messages to the store.

import { useEffect, useRef, useCallback } from 'react'
import { useAppStore } from '@/store/appStore'

const WS_URL = import.meta.env.VITE_WS_URL || 'ws://localhost:8000'
const RECONNECT_DELAY_MS = 3000
const MAX_RECONNECTS = 10

export function useWebSocket() {
  const wsRef = useRef<WebSocket | null>(null)
  const reconnectCount = useRef(0)
  const reconnectTimer = useRef<ReturnType<typeof setTimeout> | null>(null)

  const {
    setWsConnected,
    setGraphStats,
    setSimulationResult,
    setSimulating,
    addAlert,
  } = useAppStore()

  const handleMessage = useCallback((event: MessageEvent) => {
    try {
      const msg = JSON.parse(event.data)
      switch (msg.type) {
        case 'connected':
          if (msg.graph_stats) setGraphStats(msg.graph_stats)
          break
        case 'simulation_started':
          setSimulating(true)
          break
        case 'simulation_result':
          setSimulating(false)
          setSimulationResult(msg.data)
          if (msg.data.fiedler_drop > 0.05) {
            addAlert({
              severity: 'critical',
              message: `Removing node ${msg.node_id} drops Fiedler value by ${(msg.data.fiedler_drop * 100).toFixed(1)}%`,
            })
          }
          break
        case 'alert':
          addAlert({ severity: msg.severity, message: msg.message })
          break
        case 'stats':
          setGraphStats(msg.data)
          break
        case 'ping':
          wsRef.current?.send(JSON.stringify({ type: 'pong' }))
          break
        default:
          break
      }
    } catch {
      // Ignore malformed messages
    }
  }, [setWsConnected, setGraphStats, setSimulationResult, setSimulating, addAlert])

  const connect = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) return

    const ws = new WebSocket(`${WS_URL}/api/v1/ws/alerts`)
    wsRef.current = ws

    ws.onopen = () => {
      setWsConnected(true)
      reconnectCount.current = 0
      console.log('[WS] Connected')
    }
    ws.onmessage = handleMessage
    ws.onclose = () => {
      setWsConnected(false)
      console.log('[WS] Disconnected')
      if (reconnectCount.current < MAX_RECONNECTS) {
        reconnectCount.current++
        reconnectTimer.current = setTimeout(connect, RECONNECT_DELAY_MS)
      }
    }
    ws.onerror = () => ws.close()
  }, [handleMessage, setWsConnected])

  const send = useCallback((msg: object) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify(msg))
    }
  }, [])

  const simulateNode = useCallback((nodeId: string) => {
    send({ type: 'simulate_node', node_id: nodeId })
  }, [send])

  useEffect(() => {
    connect()
    return () => {
      if (reconnectTimer.current) clearTimeout(reconnectTimer.current)
      wsRef.current?.close()
    }
  }, [connect])

  return { send, simulateNode }
}

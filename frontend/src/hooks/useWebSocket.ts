// hooks/useWebSocket.ts — Auto-reconnect WS, dispatches events to Zustand store

import { useEffect, useRef } from 'react'
import { useAppStore } from '@/store/appStore'
import { WS_URL } from '@/api/client'

const WS_ENDPOINT = `${WS_URL}/api/v1/ws/alerts`

export function useWebSocket() {
  const setWsConnected = useAppStore((s) => s.setWsConnected)
  const addAlert = useAppStore((s) => s.addAlert)
  const setResilienceReport = useAppStore((s) => s.setResilienceReport)
  const setSimulationResult = useAppStore((s) => s.setSimulationResult)
  const setSimulating = useAppStore((s) => s.setSimulating)

  const wsRef = useRef<WebSocket | null>(null)
  const retryRef = useRef<ReturnType<typeof setTimeout> | null>(null)
  const retries = useRef(0)

  const connect = () => {
    try {
      const ws = new WebSocket(WS_ENDPOINT)
      wsRef.current = ws

      ws.onopen = () => {
        setWsConnected(true)
        retries.current = 0
      }

      ws.onclose = () => {
        setWsConnected(false)
        // Exponential back-off: 1s, 2s, 4s … max 30s
        const delay = Math.min(1000 * 2 ** retries.current, 30_000)
        retries.current++
        retryRef.current = setTimeout(connect, delay)
      }

      ws.onerror = () => ws.close()

      ws.onmessage = (ev) => {
        try {
          const msg = JSON.parse(ev.data)
          switch (msg.type) {
            case 'alert':
              addAlert({ severity: msg.severity ?? 'info', message: msg.message })
              break
            case 'resilience':
              setResilienceReport(msg.data)
              break
            case 'simulation_update':
              setSimulationResult(msg.data)
              setSimulating(false)
              break
            case 'heartbeat':
              setWsConnected(true)
              break
          }
        } catch {}
      }
    } catch {
      // WebSocket not available (dev without backend)
      setWsConnected(false)
    }
  }

  useEffect(() => {
    connect()
    return () => {
      if (retryRef.current) clearTimeout(retryRef.current)
      wsRef.current?.close()
    }
  }, [])
}

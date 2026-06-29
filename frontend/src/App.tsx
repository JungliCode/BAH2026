// App.tsx — Root: QueryClient + WS init + routing
import React from 'react'
import { BrowserRouter, Routes, Route } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import '@/styles/global.css'
import '@/styles/design-tokens.css'
import Dashboard from '@/pages/Dashboard'
import { useWebSocket } from '@/hooks/useWebSocket'

const queryClient = new QueryClient({
  defaultOptions: {
    queries: { retry: 2, staleTime: 30_000 },
  },
})

// Start WS once at root level
function WSInit() { useWebSocket(); return null }

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <WSInit />
      <BrowserRouter>
        <Routes>
          <Route path="/*" element={<Dashboard />} />
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  )
}

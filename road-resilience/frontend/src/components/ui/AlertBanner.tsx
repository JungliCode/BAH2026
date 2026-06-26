// frontend/src/components/ui/AlertBanner.tsx
import React from 'react'
import { useAppStore, Alert } from '@/store/appStore'
import { AlertTriangle, Info, XCircle, X } from 'lucide-react'

interface AlertBannerProps {
  alert: Alert
}

export default function AlertBanner({ alert }: AlertBannerProps) {
  const dismissAlert = useAppStore((s) => s.dismissAlert)

  const iconMap = {
    critical: <XCircle size={16} />,
    warning: <AlertTriangle size={16} />,
    info: <Info size={16} />,
  }

  return (
    <div className={`alert-banner ${alert.severity}`}>
      {iconMap[alert.severity]}
      <span style={{ flex: 1 }}>{alert.message}</span>
      <button
        onClick={() => dismissAlert(alert.id)}
        style={{ background: 'none', border: 'none', cursor: 'pointer', color: 'inherit', padding: 2 }}
      >
        <X size={14} />
      </button>
    </div>
  )
}

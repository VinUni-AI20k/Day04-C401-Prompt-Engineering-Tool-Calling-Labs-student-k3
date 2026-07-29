import React from 'react';
import { Bot, Sparkles, RefreshCw, Settings, Cpu, ShieldCheck } from 'lucide-react';

export default function Header({ 
  config, 
  currentVersion, 
  onVersionChange, 
  currentProvider, 
  onProviderChange, 
  onClearChat,
  onOpenConfig,
  isStreaming 
}) {
  return (
    <header className="header-container">
      {/* Left: Brand Logo & Title */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
        <div style={{
          width: '40px',
          height: '40px',
          borderRadius: '12px',
          background: 'linear-gradient(135deg, #2563eb, #4f46e5)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          color: '#ffffff',
          boxShadow: '0 4px 10px rgba(37, 99, 235, 0.25)',
          flexShrink: 0
        }}>
          <Bot size={22} />
        </div>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <h1 style={{ fontSize: '17px', fontWeight: '700', color: '#0f172a', margin: 0, lineHeight: 1.2 }}>
              Research Agent UI
            </h1>
            <span style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: '4px',
              padding: '2px 8px',
              borderRadius: '9999px',
              fontSize: '11px',
              fontWeight: '600',
              backgroundColor: '#eff6ff',
              color: '#1d4ed8',
              border: '1px solid #bfdbfe'
            }}>
              <Sparkles size={12} color="#3b82f6" />
              Day 04 Lab
            </span>
            <span style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: '4px',
              padding: '2px 8px',
              borderRadius: '9999px',
              fontSize: '11px',
              fontWeight: '600',
              backgroundColor: '#f0fdf4',
              color: '#15803d',
              border: '1px solid #bbf7d0'
            }} title="Anti-Prompt Injection Defense is Active">
              <ShieldCheck size={13} color="#16a34a" />
              SafeGuard: Active
            </span>
          </div>
          <p style={{ fontSize: '11px', color: '#64748b', margin: '2px 0 0 0', fontWeight: '500' }}>
            FastAPI SSE Streaming &bull; Agent Reasoning & Tool Trace &bull; Guardrail Security Enabled
          </p>
        </div>
      </div>

      {/* Right: Controls & Toolbar */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '10px', flexWrap: 'wrap' }}>
        {/* Provider Selector Dropdown */}
        <div style={{
          display: 'flex',
          alignItems: 'center',
          backgroundColor: '#f1f5f9',
          padding: '3px 8px',
          borderRadius: '10px',
          border: '1px solid #e2e8f0',
          gap: '4px'
        }}>
          <Cpu size={13} color="#64748b" />
          <select
            value={currentProvider}
            onChange={(e) => onProviderChange(e.target.value)}
            disabled={isStreaming}
            style={{
              backgroundColor: '#ffffff',
              border: '1px solid #cbd5e1',
              borderRadius: '6px',
              padding: '3px 8px',
              fontSize: '12px',
              fontWeight: '600',
              color: '#0f172a',
              outline: 'none',
              cursor: isStreaming ? 'not-allowed' : 'pointer'
            }}
          >
            {config?.providers?.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name}
              </option>
            ))}
          </select>
        </div>

        {/* Config Button */}
        <button
          onClick={onOpenConfig}
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '6px',
            padding: '6px 12px',
            backgroundColor: '#ffffff',
            border: '1px solid #cbd5e1',
            borderRadius: '8px',
            fontSize: '12px',
            fontWeight: '600',
            color: '#334155',
            cursor: 'pointer',
            boxShadow: '0 1px 2px rgba(0,0,0,0.04)'
          }}
          title="Cấu hình hệ thống"
        >
          <Settings size={14} />
          <span>Cấu hình</span>
        </button>

        {/* Clear Chat Button */}
        <button
          onClick={onClearChat}
          disabled={isStreaming}
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '6px',
            padding: '6px 12px',
            backgroundColor: '#ffffff',
            border: '1px solid #cbd5e1',
            borderRadius: '8px',
            fontSize: '12px',
            fontWeight: '600',
            color: isStreaming ? '#94a3b8' : '#dc2626',
            cursor: isStreaming ? 'not-allowed' : 'pointer',
            boxShadow: '0 1px 2px rgba(0,0,0,0.04)'
          }}
          title="Xóa cuộc trò chuyện"
        >
          <RefreshCw size={14} />
          <span>Xóa chat</span>
        </button>
      </div>
    </header>
  );
}

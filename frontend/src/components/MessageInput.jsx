import React, { useState } from 'react';
import { Send, Square, Sparkles, Search, BookOpen, ShieldCheck, Share2 } from 'lucide-react';

const PRESET_PROMPTS = [
  { label: "Tìm bài báo arXiv", query: "Tìm 3 bài báo mới nhất trên arXiv về LLM Agent Reasoning", icon: BookOpen },
  { label: "Tra cứu chính sách", query: "Tra cứu chính sách công ty về quy định bảo mật dữ liệu", icon: ShieldCheck },
  { label: "Tìm kiếm social media", query: "Tìm kiếm các bài đăng xã hội về chủ đề AI Agents", icon: Search },
  { label: "Gửi Telegram Digest", query: "Hãy tìm kiếm tin tức AI và gửi bản tin digest qua Telegram", icon: Share2 },
];

export default function MessageInput({ onSend, isStreaming, onStop }) {
  const [input, setInput] = useState('');

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!input.trim() || isStreaming) return;
    onSend(input.trim());
    setInput('');
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e);
    }
  };

  return (
    <div className="input-container">
      <div className="input-wrapper">
        {/* Quick Suggestion Chips */}
        <div style={{
          display: 'flex',
          alignItems: 'center',
          gap: '8px',
          overflowX: 'auto',
          paddingBottom: '4px'
        }} className="no-scrollbar">
          <span style={{
            fontSize: '11px',
            fontWeight: '600',
            color: '#64748b',
            display: 'flex',
            alignItems: 'center',
            gap: '4px',
            flexShrink: 0
          }}>
            <Sparkles size={12} color="#3b82f6" />
            Gợi ý:
          </span>
          {PRESET_PROMPTS.map((item, idx) => {
            const Icon = item.icon;
            return (
              <button
                key={idx}
                onClick={() => !isStreaming && onSend(item.query)}
                disabled={isStreaming}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px',
                  padding: '5px 12px',
                  borderRadius: '9999px',
                  backgroundColor: '#ffffff',
                  border: '1px solid #cbd5e1',
                  fontSize: '12px',
                  fontWeight: '500',
                  color: '#334155',
                  cursor: isStreaming ? 'not-allowed' : 'pointer',
                  flexShrink: 0,
                  boxShadow: '0 1px 2px rgba(0,0,0,0.03)',
                  transition: 'all 0.15s ease'
                }}
              >
                <Icon size={13} color="#64748b" />
                <span>{item.label}</span>
              </button>
            );
          })}
        </div>

        {/* Input Form Box */}
        <form onSubmit={handleSubmit} style={{
          display: 'flex',
          alignItems: 'center',
          gap: '8px',
          backgroundColor: '#ffffff',
          borderRadius: '16px',
          border: '1.5px solid #cbd5e1',
          padding: '8px 12px',
          boxShadow: '0 4px 12px rgba(0,0,0,0.05)',
          transition: 'border-color 0.2s'
        }}>
          <textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Nhập yêu cầu nghiên cứu hoặc câu hỏi của bạn (Ấn Enter để gửi)..."
            rows={1}
            disabled={isStreaming}
            style={{
              flex: 1,
              border: 'none',
              outline: 'none',
              fontSize: '14px',
              color: '#0f172a',
              backgroundColor: 'transparent',
              resize: 'none',
              fontFamily: 'inherit',
              lineHeight: 1.4,
              minHeight: '24px',
              maxHeight: '120px'
            }}
          />

          {isStreaming ? (
            <button
              type="button"
              onClick={onStop}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '6px',
                padding: '8px 14px',
                borderRadius: '10px',
                backgroundColor: '#ef4444',
                color: '#ffffff',
                border: 'none',
                fontSize: '12px',
                fontWeight: '600',
                cursor: 'pointer',
                flexShrink: 0
              }}
            >
              <Square size={13} fill="#ffffff" />
              <span>Dừng</span>
            </button>
          ) : (
            <button
              type="submit"
              disabled={!input.trim()}
              style={{
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                width: '38px',
                height: '38px',
                borderRadius: '10px',
                backgroundColor: input.trim() ? '#2563eb' : '#e2e8f0',
                color: input.trim() ? '#ffffff' : '#94a3b8',
                border: 'none',
                cursor: input.trim() ? 'pointer' : 'not-allowed',
                flexShrink: 0,
                transition: 'background-color 0.15s ease'
              }}
            >
              <Send size={16} />
            </button>
          )}
        </form>
        
        <div style={{ fontSize: '11px', textAlign: 'center', color: '#94a3b8', marginTop: '2px' }}>
          Research Agent tự động chạy vòng lặp suy nghĩ và gọi các Tool (`lookup`, `papers`, `fetch`, `policy`, `format`...).
        </div>
      </div>
    </div>
  );
}

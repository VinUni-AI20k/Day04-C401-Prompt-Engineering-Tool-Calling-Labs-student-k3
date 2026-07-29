import React from 'react';
import { User, Bot, Sparkles, FileText } from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import ThoughtLog from './ThoughtLog';
import ClarificationPrompt from './ClarificationPrompt';

export default function ChatMessage({ message, isLatest, isStreaming, onClarifyAnswer }) {
  const isUser = message.role === 'user';

  if (isUser) {
    return (
      <div style={{ display: 'flex', justifyContent: 'flex-end', margin: '16px 0' }}>
        <div style={{
          display: 'flex',
          alignItems: 'flex-start',
          gap: '10px',
          maxWidth: '75%',
          flexDirection: 'row-reverse'
        }}>
          <div style={{
            width: '32px',
            height: '32px',
            borderRadius: '9999px',
            backgroundColor: '#1e293b',
            color: '#ffffff',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            flexShrink: 0,
            boxShadow: '0 2px 4px rgba(0,0,0,0.1)'
          }}>
            <User size={16} />
          </div>
          <div style={{
            backgroundColor: '#2563eb',
            color: '#ffffff',
            padding: '12px 16px',
            borderRadius: '16px 16px 4px 16px',
            fontSize: '14px',
            fontWeight: '500',
            lineHeight: 1.5,
            whiteSpace: 'pre-wrap',
            wordBreak: 'break-word',
            boxShadow: '0 2px 6px rgba(37, 99, 235, 0.15)'
          }}>
            {message.content}
          </div>
        </div>
      </div>
    );
  }

  // Check if this assistant message is asking for clarification
  const clarifyEvent = message.toolEvents?.find(e => e.tool === 'clarify' || e.result?.awaiting_user);
  const clarifyArgs = clarifyEvent?.args || clarifyEvent?.result || {};
  const isWaiting = message.status === 'waiting_for_user';

  return (
    <div style={{ display: 'flex', justifyContent: 'flex-start', margin: '20px 0' }}>
      <div style={{ display: 'flex', alignItems: 'flex-start', gap: '12px', width: '100%' }}>
        {/* Avatar */}
        <div style={{
          width: '34px',
          height: '34px',
          borderRadius: '9999px',
          background: 'linear-gradient(135deg, #2563eb, #4f46e5)',
          color: '#ffffff',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          flexShrink: 0,
          boxShadow: '0 2px 5px rgba(37, 99, 235, 0.2)',
          marginTop: '2px'
        }}>
          <Bot size={18} />
        </div>

        {/* Message Container */}
        <div style={{ flex: 1, minWidth: 0 }}>
          {/* Header Info */}
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '6px' }}>
            <span style={{ fontWeight: '700', fontSize: '13px', color: '#0f172a' }}>Research Agent</span>
            {message.artifact_version && (
              <span style={{
                fontSize: '10px',
                backgroundColor: '#f1f5f9',
                color: '#475569',
                fontFamily: 'monospace',
                padding: '1px 6px',
                borderRadius: '4px',
                border: '1px solid #cbd5e1'
              }}>
                {message.artifact_version}
              </span>
            )}
            {message.transcript_id && (
              <span style={{ fontSize: '11px', color: '#94a3b8', fontFamily: 'monospace' }}>
                ID: {message.transcript_id.slice(0, 16)}...
              </span>
            )}
          </div>

          {/* Thought Log Trace */}
          {(message.rounds?.length > 0 || (isLatest && isStreaming)) && (
            <ThoughtLog
              rounds={message.rounds || []}
              toolEvents={message.toolEvents || []}
              isStreaming={isLatest && isStreaming}
              status={message.status}
            />
          )}

          {/* Assistant Final Content Box (React Markdown Rendered) */}
          {message.content ? (
            <div style={{
              backgroundColor: message.status === 'security_blocked' ? '#fef2f2' : '#ffffff',
              border: message.status === 'security_blocked' ? '1px solid #fecaca' : '1px solid #e2e8f0',
              borderRadius: '4px 16px 16px 16px',
              padding: '16px',
              boxShadow: message.status === 'security_blocked' ? '0 2px 8px rgba(220, 38, 38, 0.08)' : '0 1px 3px rgba(0,0,0,0.04)'
            }}>
              <div className="markdown-body">
                <ReactMarkdown>{message.content}</ReactMarkdown>
              </div>
            </div>
          ) : (
            isLatest && isStreaming && (
              <div style={{
                backgroundColor: '#ffffff',
                border: '1px solid #e2e8f0',
                borderRadius: '4px 16px 16px 16px',
                padding: '14px 16px',
                color: '#64748b',
                fontSize: '13px',
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                boxShadow: '0 1px 3px rgba(0,0,0,0.04)'
              }} className="animate-pulse">
                <Sparkles size={16} color="#3b82f6" />
                <span>Agent đang suy nghĩ & tổng hợp câu trả lời...</span>
              </div>
            )
          )}

          {/* Interactive Clarification UI Prompt */}
          {(isWaiting || clarifyEvent) && (
            <ClarificationPrompt
              question={clarifyArgs.question || message.content || "Vui lòng xác nhận thông tin..."}
              responseType={clarifyArgs.response_type || "text"}
              options={clarifyArgs.options || []}
              onAnswer={onClarifyAnswer}
              isInteractive={isWaiting && isLatest && !isStreaming}
            />
          )}

          {/* Transcript Footer */}
          {message.transcript_path && (
            <div style={{
              marginTop: '6px',
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              fontSize: '11px',
              color: '#94a3b8'
            }}>
              <FileText size={12} />
              <span>Transcript đã lưu: <code style={{ fontFamily: 'monospace', backgroundColor: '#f1f5f9', padding: '1px 4px', borderRadius: '3px' }}>{message.transcript_path.split('\\').pop()?.split('/').pop()}</code></span>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

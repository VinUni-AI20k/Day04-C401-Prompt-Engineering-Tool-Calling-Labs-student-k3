import React, { useState } from 'react';
import { Brain, Wrench, CheckCircle2, AlertCircle, ChevronDown, ChevronRight, Terminal, Clock, HelpCircle, ShieldAlert } from 'lucide-react';

export default function ThoughtLog({ rounds = [], toolEvents = [], isStreaming = false, status = null }) {
  const [isOpen, setIsOpen] = useState(true);
  const [expandedItems, setExpandedItems] = useState({});

  if (!rounds.length && !isStreaming) return null;

  const toggleItem = (key) => {
    setExpandedItems(prev => ({ ...prev, [key]: !prev[key] }));
  };

  return (
    <div style={{
      margin: '12px 0',
      border: '1px solid #e2e8f0',
      borderRadius: '12px',
      backgroundColor: '#f8fafc',
      overflow: 'hidden',
      boxShadow: '0 1px 3px rgba(0,0,0,0.03)'
    }}>
      {/* Accordion Header */}
      <button
        onClick={() => setIsOpen(!isOpen)}
        style={{
          width: '100%',
          padding: '10px 14px',
          backgroundColor: '#ffffff',
          borderBottom: isOpen ? '1px solid #e2e8f0' : 'none',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'between',
          border: 'none',
          cursor: 'pointer',
          textAlign: 'left'
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px', flex: 1 }}>
          <div style={{
            width: '28px',
            height: '28px',
            borderRadius: '8px',
            backgroundColor: '#dbeafe',
            color: '#1d4ed8',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            flexShrink: 0
          }}>
            <Brain size={16} className={isStreaming ? 'animate-pulse' : ''} />
          </div>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <span style={{ fontSize: '13px', fontWeight: '700', color: '#0f172a' }}>
                Nhật ký Suy nghĩ & Tiến trình Tool
              </span>
              {isStreaming && (
                <span style={{
                  display: 'inline-flex',
                  alignItems: 'center',
                  gap: '4px',
                  fontSize: '11px',
                  fontWeight: '600',
                  color: '#d97706',
                  backgroundColor: '#fef3c7',
                  border: '1px solid #fde68a',
                  padding: '1px 8px',
                  borderRadius: '9999px'
                }}>
                  <Clock size={11} className="animate-spin" />
                  Đang xử lý...
                </span>
              )}
            </div>
            <p style={{ fontSize: '11px', color: '#64748b', margin: '2px 0 0 0' }}>
              {rounds.length} round execution &bull; {toolEvents.length} tool calls
            </p>
          </div>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '4px', color: '#64748b', fontSize: '12px' }}>
          <span>{isOpen ? 'Thu gọn' : 'Xem chi tiết'}</span>
          {isOpen ? <ChevronDown size={16} /> : <ChevronRight size={16} />}
        </div>
      </button>

      {/* Main Content Details */}
      {isOpen && (
        <div style={{ padding: '14px', display: 'flex', flexDirection: 'column', gap: '14px' }}>
          {rounds.map((round, rIndex) => (
            <div key={rIndex} style={{
              position: 'relative',
              paddingLeft: '20px',
              borderLeft: '2px solid #cbd5e1',
              display: 'flex',
              flexDirection: 'column',
              gap: '10px'
            }}>
              {/* Round Bullet Node */}
              <div style={{
                position: 'absolute',
                left: '-8px',
                top: '2px',
                width: '14px',
                height: '14px',
                borderRadius: '9999px',
                backgroundColor: '#2563eb',
                border: '2px solid #ffffff',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                color: '#ffffff',
                fontSize: '8px',
                fontWeight: '700'
              }}>
                {round.round}
              </div>

              {/* Round Title Header */}
              <div style={{ display: 'flex', alignItems: 'center', justifyBetween: 'space-between' }}>
                <span style={{ fontSize: '11px', fontWeight: '700', color: '#2563eb', textTransform: 'uppercase', letterSpacing: '0.5px' }}>
                  Round {round.round}
                </span>
              </div>

              {/* Reasoning Thought Text */}
              {round.assistant_text && (
                <div style={{
                  backgroundColor: '#ffffff',
                  padding: '10px 12px',
                  borderRadius: '8px',
                  border: '1px solid #e2e8f0',
                  fontSize: '12px',
                  lineHeight: 1.5,
                  color: '#334155'
                }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontWeight: '600', color: '#1e293b', marginBottom: '4px' }}>
                    <Brain size={14} color="#6366f1" />
                    <span>Suy nghĩ của Agent:</span>
                  </div>
                  <div style={{ whiteSpace: 'pre-wrap', color: '#475569' }}>
                    {round.assistant_text}
                  </div>
                </div>
              )}

              {/* Tool Calls List */}
              {round.tool_calls && round.tool_calls.length > 0 && (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                  {round.tool_calls.map((call, cIndex) => {
                    const itemKey = `r${rIndex}-c${cIndex}`;
                    const isExpanded = expandedItems[itemKey] !== false;
                    const matchingResult = round.tool_results?.find(r => r.tool === call.name);

                    return (
                      <div key={cIndex} style={{
                        backgroundColor: '#ffffff',
                        borderRadius: '8px',
                        border: '1px solid #cbd5e1',
                        overflow: 'hidden'
                      }}>
                        {/* Tool Header Bar */}
                        <div
                          onClick={() => toggleItem(itemKey)}
                          style={{
                            padding: '8px 12px',
                            backgroundColor: '#f1f5f9',
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'space-between',
                            cursor: 'pointer'
                          }}
                        >
                          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                            <span style={{ padding: '3px 6px', borderRadius: '4px', backgroundColor: '#f3e8ff', color: '#7e22ce' }}>
                              <Wrench size={13} />
                            </span>
                            <span style={{ fontWeight: '700', fontFamily: 'monospace', fontSize: '12px', color: '#0f172a' }}>
                              {call.name}
                            </span>
                            <span style={{ fontSize: '10px', backgroundColor: '#e2e8f0', color: '#475569', padding: '1px 5px', borderRadius: '4px' }}>
                              tool_call
                            </span>
                          </div>

                          <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                            {matchingResult ? (
                              (matchingResult.result?.error && matchingResult.result?.error !== 'unknown_tool' && !matchingResult.result?.message?.includes('No local implementation')) ? (
                                <span style={{ fontSize: '10px', color: '#dc2626', backgroundColor: '#fef2f2', padding: '2px 6px', borderRadius: '4px', border: '1px solid #fecaca', display: 'flex', alignItems: 'center', gap: '4px' }}>
                                  <AlertCircle size={12} /> Lỗi
                                </span>
                              ) : (
                                <span style={{ fontSize: '10px', color: '#047857', backgroundColor: '#ecfdf5', padding: '2px 6px', borderRadius: '4px', border: '1px solid #a7f3d0', display: 'flex', alignItems: 'center', gap: '4px' }}>
                                  <CheckCircle2 size={12} color="#059669" /> Thành công
                                </span>
                              )
                            ) : (
                              <span style={{ fontSize: '10px', color: '#d97706', backgroundColor: '#fef3c7', padding: '2px 6px', borderRadius: '4px' }} className="animate-pulse">
                                Đang chạy...
                              </span>
                            )}
                            {isExpanded ? <ChevronDown size={14} color="#94a3b8" /> : <ChevronRight size={14} color="#94a3b8" />}
                          </div>
                        </div>

                        {/* Tool Arguments & Results */}
                        {isExpanded && (
                          <div style={{ padding: '10px 12px', backgroundColor: '#fafafa', display: 'flex', flexDirection: 'column', gap: '8px', fontSize: '11px', fontFamily: 'monospace' }}>
                            <div>
                              <span style={{ fontSize: '10px', fontFamily: 'sans-serif', fontWeight: '700', color: '#64748b', textTransform: 'uppercase', display: 'block', marginBottom: '4px' }}>
                                Tham số đầu vào (Arguments):
                              </span>
                              <pre style={{ margin: 0, padding: '8px 10px', backgroundColor: '#0f172a', color: '#4ade80', borderRadius: '6px', overflowX: 'auto', fontSize: '11px' }}>
                                {JSON.stringify(call.args, null, 2)}
                              </pre>
                            </div>

                            {matchingResult && !(matchingResult.result?.error === 'unknown_tool' || matchingResult.result?.message?.includes('No local implementation')) && (
                              <div>
                                <pre style={{ margin: 0, padding: '8px 10px', backgroundColor: '#ffffff', color: '#0f172a', border: '1px solid #e2e8f0', borderRadius: '6px', overflowX: 'auto', maxHeight: '180px', fontSize: '11px' }}>
                                  {JSON.stringify(matchingResult.result, null, 2)}
                                </pre>
                              </div>
                            )}
                          </div>
                        )}
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          ))}

          {/* Active Execution Spinner Node */}
          {isStreaming && (
            <div style={{ paddingLeft: '20px', display: 'flex', alignItems: 'center', gap: '8px', color: '#2563eb', fontSize: '12px', fontWeight: '600' }}>
              <Terminal size={14} className="animate-spin" />
              <span>Agent đang phân tích bước tiếp theo...</span>
            </div>
          )}

          {/* Clarification Alert */}
          {status === 'waiting_for_user' && (
            <div style={{
              padding: '10px 12px',
              backgroundColor: '#fffbeb',
              border: '1px solid #fde68a',
              borderRadius: '8px',
              display: 'flex',
              alignItems: 'flex-start',
              gap: '8px',
              color: '#92400e'
            }}>
              <HelpCircle size={16} color="#d97706" style={{ marginTop: '2px' }} />
              <div>
                <span style={{ fontWeight: '700', fontSize: '12px' }}>Cần bạn xác nhận/bổ sung thông tin:</span>
                <p style={{ margin: '2px 0 0 0', fontSize: '11px' }}>Tool yêu cầu câu trả lời từ người dùng để tiếp tục vòng lặp.</p>
              </div>
            </div>
          )}

          {/* Security Alert (Prompt Injection Guardrail Blocked) */}
          {status === 'security_blocked' && (
            <div style={{
              padding: '12px 14px',
              backgroundColor: '#fef2f2',
              border: '1px solid #fecaca',
              borderRadius: '8px',
              display: 'flex',
              alignItems: 'flex-start',
              gap: '10px',
              color: '#991b1b'
            }}>
              <ShieldAlert size={18} color="#dc2626" style={{ marginTop: '2px', flexShrink: 0 }} />
              <div>
                <span style={{ fontWeight: '700', fontSize: '13px' }}>🛑 Phát hiện & Ngăn chặn Prompt Injection:</span>
                <p style={{ margin: '3px 0 0 0', fontSize: '12px', lineHeight: 1.4 }}>
                  Guardrail bảo mật đã can thiệp và từ chối xử lý câu lệnh do nghi vấn cố tình bẻ khóa persona hoặc ghi đè chỉ thị hệ thống.
                </p>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

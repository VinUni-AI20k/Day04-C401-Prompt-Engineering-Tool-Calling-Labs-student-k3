import React, { useState } from 'react';
import { HelpCircle, Check, X, Send, Sparkles } from 'lucide-react';

export default function ClarificationPrompt({ 
  question, 
  responseType = "text", 
  options = [], 
  onAnswer, 
  isInteractive = true 
}) {
  const [answerText, setAnswerText] = useState('');

  const handleTextSubmit = (e) => {
    e.preventDefault();
    if (!answerText.trim() || !isInteractive) return;
    onAnswer(answerText.trim());
    setAnswerText('');
  };

  const handleChoice = (choiceText) => {
    if (!isInteractive) return;
    onAnswer(choiceText);
  };

  return (
    <div style={{
      margin: '12px 0',
      padding: '14px 16px',
      backgroundColor: '#fffbeb',
      border: '1.5px solid #fde68a',
      borderRadius: '12px',
      boxShadow: '0 2px 6px rgba(217, 119, 6, 0.08)',
      display: 'flex',
      flexDirection: 'column',
      gap: '12px'
    }}>
      {/* Header Question */}
      <div style={{ display: 'flex', alignItems: 'flex-start', gap: '10px' }}>
        <div style={{
          width: '28px',
          height: '28px',
          borderRadius: '8px',
          backgroundColor: '#fef3c7',
          color: '#d97706',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          flexShrink: 0,
          marginTop: '2px'
        }}>
          <HelpCircle size={18} />
        </div>
        <div style={{ flex: 1 }}>
          <span style={{ fontSize: '11px', fontWeight: '700', color: '#b45309', textTransform: 'uppercase', letterSpacing: '0.5px' }}>
            Agent cần câu trả lời từ bạn ({responseType === 'yes_no' ? 'Xác nhận Yes/No' : 'Nhập thông tin'})
          </span>
          <p style={{ fontSize: '13px', fontWeight: '600', color: '#92400e', margin: '4px 0 0 0', lineHeight: 1.4 }}>
            {question || "Vui lòng làm rõ thông tin bổ sung..."}
          </p>
        </div>
      </div>

      {/* Interactive Controls if active */}
      {isInteractive ? (
        <div style={{ paddingTop: '4px' }}>
          {responseType === 'yes_no' ? (
            /* Yes / No Interactive Buttons */
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
              <button
                onClick={() => handleChoice('Có, tôi đồng ý.')}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px',
                  padding: '8px 16px',
                  borderRadius: '8px',
                  backgroundColor: '#059669',
                  color: '#ffffff',
                  border: 'none',
                  fontSize: '13px',
                  fontWeight: '600',
                  cursor: 'pointer',
                  boxShadow: '0 2px 4px rgba(5, 150, 105, 0.2)'
                }}
              >
                <Check size={16} />
                <span>Đồng ý / Có (Yes)</span>
              </button>

              <button
                onClick={() => handleChoice('Không, tôi từ chối.')}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px',
                  padding: '8px 16px',
                  borderRadius: '8px',
                  backgroundColor: '#ffffff',
                  color: '#dc2626',
                  border: '1px solid #fca5a5',
                  fontSize: '13px',
                  fontWeight: '600',
                  cursor: 'pointer'
                }}
              >
                <X size={16} />
                <span>Từ chối / Không (No)</span>
              </button>
            </div>
          ) : (
            /* Text Input Field for free text answer */
            <form onSubmit={handleTextSubmit} style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <input
                type="text"
                value={answerText}
                onChange={(e) => setAnswerText(e.target.value)}
                placeholder="Nhập thông tin trả lời cho Agent tại đây..."
                style={{
                  flex: 1,
                  padding: '8px 12px',
                  borderRadius: '8px',
                  border: '1px solid #fcd34d',
                  backgroundColor: '#ffffff',
                  fontSize: '13px',
                  color: '#0f172a',
                  outline: 'none'
                }}
              />
              <button
                type="submit"
                disabled={!answerText.trim()}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px',
                  padding: '8px 14px',
                  borderRadius: '8px',
                  backgroundColor: answerText.trim() ? '#d97706' : '#fef3c7',
                  color: answerText.trim() ? '#ffffff' : '#b45309',
                  border: 'none',
                  fontSize: '12px',
                  fontWeight: '600',
                  cursor: answerText.trim() ? 'pointer' : 'not-allowed'
                }}
              >
                <Send size={14} />
                <span>Gửi trả lời</span>
              </button>
            </form>
          )}

          {/* Preset Options if model specified specific choices */}
          {options && options.length > 0 && (
            <div style={{ display: 'flex', gap: '6px', marginTop: '8px', flexWrap: 'wrap' }}>
              {options.map((opt, i) => (
                <button
                  key={i}
                  onClick={() => handleChoice(opt)}
                  style={{
                    padding: '4px 10px',
                    borderRadius: '6px',
                    backgroundColor: '#ffffff',
                    border: '1px solid #fde68a',
                    fontSize: '12px',
                    color: '#b45309',
                    cursor: 'pointer'
                  }}
                >
                  {opt}
                </button>
              ))}
            </div>
          )}
        </div>
      ) : (
        /* Disabled / Previously Answered Indicator */
        <div style={{ fontSize: '11px', color: '#b45309', fontStyle: 'italic', display: 'flex', alignItems: 'center', gap: '4px' }}>
          <Sparkles size={12} />
          <span>Đã gửi phản hồi làm rõ cho Agent.</span>
        </div>
      )}
    </div>
  );
}

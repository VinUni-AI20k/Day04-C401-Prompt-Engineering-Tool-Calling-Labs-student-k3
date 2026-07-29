import React, { useState, useEffect, useRef } from 'react';
import Header from './components/Header';
import ChatMessage from './components/ChatMessage';
import MessageInput from './components/MessageInput';
import ConfigPanel from './components/ConfigPanel';
import { Bot, Sparkles, AlertCircle, RefreshCw } from 'lucide-react';

const API_BASE = window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1' 
  ? 'http://localhost:8000' 
  : `http://${window.location.hostname}:8000`;

export default function App() {
  const [config, setConfig] = useState(null);
  const [currentVersion, setCurrentVersion] = useState('v1');
  const [currentProvider, setCurrentProvider] = useState('openrouter');
  const [messages, setMessages] = useState([]);
  const [isStreaming, setIsStreaming] = useState(false);
  const [isConfigOpen, setIsConfigOpen] = useState(false);
  
  const [maxRounds, setMaxRounds] = useState(4);
  const [historyWindow, setHistoryWindow] = useState(0); // 0 = Full history
  const [errorMsg, setErrorMsg] = useState(null);

  const chatBottomRef = useRef(null);
  const abortControllerRef = useRef(null);

  // Fetch system config on load
  const loadConfig = async () => {
    try {
      setErrorMsg(null);
      const res = await fetch(`${API_BASE}/api/config`);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      setConfig(data);
      if (data.versions?.includes('v1')) setCurrentVersion('v1');
      else if (data.versions?.length) setCurrentVersion(data.versions[0]);
      if (data.providers?.length) setCurrentProvider(data.providers[0].id);
    } catch (err) {
      console.error('Failed to load API config:', err);
      setErrorMsg(`Không thể kết nối Backend tại ${API_BASE}. Hãy đảm bảo uvicorn api:app --port 8000 đang chạy!`);
    }
  };

  useEffect(() => {
    loadConfig();
  }, []);

  // Auto scroll to bottom
  const scrollToBottom = () => {
    chatBottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, isStreaming]);

  // Handle send message
  const handleSendMessage = async (userText) => {
    setErrorMsg(null);

    // Build seamless multi-turn history including user prompts and assistant outputs
    const newHistory = messages
      .filter((m) => m.content && m.content.trim())
      .map((m) => ({
        role: m.role,
        content: m.content || '',
      }));

    const userMsg = { role: 'user', content: userText };
    const assistantMsgPlaceholder = {
      role: 'assistant',
      content: '',
      rounds: [],
      toolEvents: [],
      status: 'started',
      artifact_version: null,
      transcript_id: null,
      transcript_path: null,
    };

    setMessages((prev) => [...prev, userMsg, assistantMsgPlaceholder]);
    setIsStreaming(true);

    abortControllerRef.current = new AbortController();

    try {
      const response = await fetch(`${API_BASE}/api/chat/stream`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        signal: abortControllerRef.current.signal,
        body: JSON.stringify({
          user_message: userText,
          history: newHistory,
          provider: currentProvider,
          version: currentVersion,
          max_tool_rounds: maxRounds,
          history_window: historyWindow,
        }),
      });

      if (!response.ok) {
        const errorText = await response.text();
        throw new Error(`Server API Error (${response.status}): ${errorText}`);
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder('utf-8');
      let buffer = '';

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        buffer = lines.pop() || '';

        for (const rawLine of lines) {
          const line = rawLine.trim();
          if (line.startsWith('data: ')) {
            try {
              const jsonStr = line.slice(6).trim();
              if (jsonStr) {
                const payload = JSON.parse(jsonStr);
                handleSSEEvent(payload.event, payload.data);
              }
            } catch (e) {
              console.error('SSE parse error:', e, line);
            }
          }
        }
      }
    } catch (err) {
      if (err.name !== 'AbortError') {
        console.error('Streaming error:', err);
        setErrorMsg(`Lỗi kết nối API: ${err.message}`);
        setMessages((prev) => {
          const updated = [...prev];
          const lastIdx = updated.length - 1;
          if (updated[lastIdx]?.role === 'assistant') {
            updated[lastIdx] = {
              ...updated[lastIdx],
              content: (updated[lastIdx].content || '') + `\n\n⚠️ [Lỗi API: ${err.message}]`,
              status: 'error',
            };
          }
          return updated;
        });
      }
    } finally {
      setIsStreaming(false);
      abortControllerRef.current = null;
    }
  };

  const handleSSEEvent = (event, data) => {
    setMessages((prevMessages) => {
      if (!prevMessages.length) return prevMessages;
      const updated = [...prevMessages];
      const lastIndex = updated.length - 1;
      const target = updated[lastIndex];

      if (!target || target.role !== 'assistant') return prevMessages;

      // Immutable deep clone of target assistant message
      const assistantMsg = {
        ...target,
        rounds: Array.isArray(target.rounds) ? target.rounds.map(r => ({
          ...r,
          tool_calls: Array.isArray(r.tool_calls) ? [...r.tool_calls] : [],
          tool_results: Array.isArray(r.tool_results) ? [...r.tool_results] : [],
        })) : [],
        toolEvents: Array.isArray(target.toolEvents) ? [...target.toolEvents] : [],
      };

      if (event === 'status') {
        assistantMsg.status = data.status;
        assistantMsg.artifact_version = data.artifact_version;
        assistantMsg.transcript_id = data.transcript_id;
      } else if (event === 'thought') {
        let roundObj = assistantMsg.rounds.find((r) => r.round === data.round);
        if (!roundObj) {
          roundObj = { round: data.round, assistant_text: '', tool_calls: [], tool_results: [] };
          assistantMsg.rounds.push(roundObj);
        }
        if (data.type === 'model_reasoning') {
          roundObj.assistant_text = data.message.replace(/^Suy nghĩ của Agent:\s*/, '');
        }
      } else if (event === 'tool_call') {
        let roundObj = assistantMsg.rounds.find((r) => r.round === data.round);
        if (!roundObj) {
          roundObj = { round: data.round, assistant_text: '', tool_calls: [], tool_results: [] };
          assistantMsg.rounds.push(roundObj);
        }
        roundObj.tool_calls.push({ name: data.tool, args: data.args });
      } else if (event === 'tool_result') {
        let roundObj = assistantMsg.rounds.find((r) => r.round === data.round);
        if (roundObj) {
          roundObj.tool_results.push({ tool: data.tool, args: data.args, result: data.result });
        }
        assistantMsg.toolEvents.push({ tool: data.tool, args: data.args, result: data.result });
      } else if (event === 'content_chunk') {
        assistantMsg.content = (assistantMsg.content || '') + (data.chunk || '');
      } else if (event === 'transcript') {
        assistantMsg.transcript_path = data.path;
        assistantMsg.artifact_version = data.artifact_version;
      } else if (event === 'done') {
        assistantMsg.status = data.status;
      } else if (event === 'error') {
        assistantMsg.status = 'error';
        assistantMsg.content = (assistantMsg.content || '') + `\n\n⚠️ Lỗi từ server: ${data.error}`;
      }

      updated[lastIndex] = assistantMsg;
      return updated;
    });
  };

  const handleStopStreaming = () => {
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
      setIsStreaming(false);
    }
  };

  const handleClearChat = () => {
    setMessages([]);
    setErrorMsg(null);
  };

  return (
    <div className="min-h-screen flex flex-col bg-slate-50 text-slate-900 font-sans">
      {/* Top Header */}
      <Header
        config={config}
        currentVersion={currentVersion}
        onVersionChange={setCurrentVersion}
        currentProvider={currentProvider}
        onProviderChange={setCurrentProvider}
        onClearChat={handleClearChat}
        onOpenConfig={() => setIsConfigOpen(true)}
        isStreaming={isStreaming}
      />

      {/* Connection Warning Banner */}
      {errorMsg && (
        <div className="bg-red-50 border-b border-red-200 px-6 py-2.5 text-xs text-red-700 flex items-center justify-between shadow-2xs">
          <div className="flex items-center gap-2">
            <AlertCircle className="w-4 h-4 text-red-500 shrink-0" />
            <span>{errorMsg}</span>
          </div>
          <button
            onClick={loadConfig}
            className="font-semibold underline hover:text-red-800 flex items-center gap-1"
          >
            <RefreshCw className="w-3 h-3" /> Kết nối lại
          </button>
        </div>
      )}

      {/* Main Chat Area */}
      <main className="flex-1 max-w-4xl w-full mx-auto px-4 py-6 flex flex-col">
        {messages.length === 0 ? (
          /* Landing Empty State */
          <div className="flex-1 flex flex-col items-center justify-center text-center my-auto py-12 px-4">
            <div className="w-16 h-16 rounded-2xl bg-gradient-to-tr from-blue-600 to-indigo-500 text-white flex items-center justify-center shadow-lg shadow-blue-500/20 mb-4">
              <Bot className="w-8 h-8" />
            </div>
            <h2 className="text-xl font-bold text-slate-900 mb-2">Research Agent (Day 04)</h2>
            <p className="text-sm text-slate-500 max-w-md mb-6 leading-relaxed">
              Agent sẵn sàng tự động chạy vòng lặp suy nghĩ (Reasoning Loop), thực thi các Tool (`papers`, `policy`, `fetch`, `lookup`, `format`...) và stream kết quả về UI.
            </p>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 max-w-lg w-full text-left text-xs">
              <div className="p-3.5 bg-white border border-slate-200 rounded-xl shadow-2xs">
                <span className="font-bold text-slate-800 block mb-1">🧠 Thought Trace Log</span>
                <p className="text-slate-500">Hiển thị từng bước suy nghĩ của Agent trước khi quyết định gọi Tool.</p>
              </div>
              <div className="p-3.5 bg-white border border-slate-200 rounded-xl shadow-2xs">
                <span className="font-bold text-slate-800 block mb-1">⚡ SSE Streaming Response & Clarify UI</span>
                <p className="text-slate-500">Nhận kết quả trực tiếp với hỗ trợ nút bấm tương tác cho tool `clarify`.</p>
              </div>
            </div>
          </div>
        ) : (
          /* Chat History List */
          <div className="flex-1 space-y-4">
            {messages.map((msg, index) => (
              <ChatMessage
                key={index}
                message={msg}
                isLatest={index === messages.length - 1}
                isStreaming={isStreaming}
                onClarifyAnswer={handleSendMessage}
              />
            ))}
            <div ref={chatBottomRef} />
          </div>
        )}
      </main>

      {/* Bottom Message Input Bar */}
      <MessageInput
        onSend={handleSendMessage}
        isStreaming={isStreaming}
        onStop={handleStopStreaming}
      />

      {/* System Settings Modal */}
      <ConfigPanel
        isOpen={isConfigOpen}
        onClose={() => setIsConfigOpen(false)}
        config={config}
        maxRounds={maxRounds}
        setMaxRounds={setMaxRounds}
        historyWindow={historyWindow}
        setHistoryWindow={setHistoryWindow}
      />
    </div>
  );
}

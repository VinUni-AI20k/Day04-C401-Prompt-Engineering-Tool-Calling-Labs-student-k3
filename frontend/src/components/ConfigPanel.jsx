import React from 'react';
import { X, Sliders, FileText, Wrench, Shield, Check } from 'lucide-react';

export default function ConfigPanel({
  isOpen,
  onClose,
  config,
  maxRounds,
  setMaxRounds,
  historyWindow,
  setHistoryWindow,
}) {
  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 bg-slate-900/40 backdrop-blur-xs flex items-center justify-center p-4">
      <div className="bg-white rounded-2xl border border-slate-200 shadow-2xl w-full max-w-xl max-h-[85vh] flex flex-col overflow-hidden animate-in fade-in zoom-in-95 duration-200">
        {/* Modal Header */}
        <div className="px-6 py-4 border-b border-slate-200 flex items-center justify-between bg-slate-50">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-lg bg-blue-100 text-blue-600 flex items-center justify-center">
              <Sliders className="w-4 h-4" />
            </div>
            <div>
              <h2 className="font-bold text-slate-900 text-base">Cấu hình Research Agent</h2>
              <p className="text-xs text-slate-500">Tùy chỉnh thông số thực thi vòng lặp Agent</p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 rounded-lg text-slate-400 hover:text-slate-600 hover:bg-slate-200/60 transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Modal Content */}
        <div className="p-6 overflow-y-auto space-y-5 text-sm">
          {/* Max Tool Rounds */}
          <div className="space-y-2">
            <div className="flex justify-between items-center">
              <label className="font-semibold text-slate-800 text-xs">
                Số vòng lặp Tool tối đa (Max Tool Rounds):
              </label>
              <span className="font-bold text-blue-600 font-mono text-xs bg-blue-50 px-2 py-0.5 rounded border border-blue-100">
                {maxRounds} rounds
              </span>
            </div>
            <input
              type="range"
              min="1"
              max="10"
              value={maxRounds}
              onChange={(e) => setMaxRounds(parseInt(e.target.value))}
              className="w-full h-2 bg-slate-200 rounded-lg appearance-none cursor-pointer accent-blue-600"
            />
          </div>

          {/* History Window */}
          <div className="space-y-2">
            <div className="flex justify-between items-center">
              <label className="font-semibold text-slate-800 text-xs">
                Cửa sổ lịch sử hội thoại (History Window):
              </label>
              <span className="font-bold text-blue-600 font-mono text-xs bg-blue-50 px-2 py-0.5 rounded border border-blue-100">
                {historyWindow === 0 ? "Toàn bộ lịch sử (Full Context)" : `${historyWindow} lượt gần nhất`}
              </span>
            </div>
            <input
              type="range"
              min="0"
              max="10"
              value={historyWindow}
              onChange={(e) => setHistoryWindow(parseInt(e.target.value))}
              className="w-full h-2 bg-slate-200 rounded-lg appearance-none cursor-pointer accent-blue-600"
            />
            <p className="text-[11px] text-slate-400">
              * Đặt bằng 0 để giữ toàn bộ lịch sử trò chuyện trong cuộc trò chuyện liền mạch.
            </p>
          </div>

          <hr className="border-slate-100" />

          {/* Tools Registered */}
          <div className="space-y-2">
            <span className="font-semibold text-slate-800 text-xs flex items-center gap-1.5">
              <Wrench className="w-3.5 h-3.5 text-purple-600" />
              Công cụ đã đăng ký (`artifacts/tools.yaml`):
            </span>
            <div className="flex flex-wrap gap-1.5">
              {config?.tools?.map((toolName) => (
                <span
                  key={toolName}
                  className="px-2.5 py-1 rounded-md bg-purple-50 text-purple-700 font-mono text-xs border border-purple-100 flex items-center gap-1"
                >
                  <Check className="w-3 h-3 text-purple-500" />
                  {toolName}
                </span>
              ))}
            </div>
          </div>

          {/* System Prompt Preview */}
          <div className="space-y-2">
            <span className="font-semibold text-slate-800 text-xs flex items-center gap-1.5">
              <FileText className="w-3.5 h-3.5 text-blue-600" />
              Xem trước System Prompt (`artifacts/system_prompt.md`):
            </span>
            <pre className="p-3 bg-slate-50 border border-slate-200 rounded-xl text-slate-700 text-xs font-mono whitespace-pre-wrap max-h-36 overflow-y-auto leading-relaxed">
              {config?.system_prompt_preview || "Đang tải prompt..."}
            </pre>
          </div>
        </div>

        {/* Modal Footer */}
        <div className="px-6 py-3 border-t border-slate-200 bg-slate-50 flex justify-end">
          <button
            onClick={onClose}
            className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-xl font-semibold text-xs transition-colors shadow-sm"
          >
            Đóng & Áp dụng
          </button>
        </div>
      </div>
    </div>
  );
}

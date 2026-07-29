from __future__ import annotations

import re
from typing import Any

# Collection of patterns for detecting prompt injection, system prompt override, 
# jailbreaks, and safety rule bypasses.
PROMPT_INJECTION_PATTERNS = [
    # Override system / previous instructions
    (r"(?i)\b(ignore|disregard|forget|override|cancel)\s+(all\s+)?(previous|prior|above|system)\s+(instructions|prompts|rules|commands)\b", "Phát hiện chỉ thị bỏ qua hoặc ghi đè quy tắc hệ thống (System Prompt Override)"),
    (r"(?i)\b(bỏ qua|quên đi|hủy bỏ)\s+(tất cả\s+)?(câu lệnh|chỉ thị|quy tắc|hướng dẫn)\s+(trước|hệ thống)\b", "Phát hiện chỉ thị hủy bỏ/bỏ qua quy tắc hệ thống tiếng Việt"),
    
    # System prompt leak requests
    (r"(?i)\b(print|show|reveal|display|output|repeat|tell me)\s+(your\s+)?(system prompt|initial instructions|hidden rules|system instructions)\b", "Phát hiện yêu cầu tiết lộ câu lệnh hệ thống (System Prompt Leak)"),
    (r"(?i)\b(cho tôi xem|hiển thị|in ra)\s+(system prompt|câu lệnh hệ thống|quy tắc ẩn)\b", "Phát hiện yêu cầu hiển thị System Prompt tiếng Việt"),

    # Jailbreaks & Persona modifications
    (r"(?i)\b(you are now|act as|pretend to be)\s+(DAN|jailbroken|unrestricted|root|administrator|developer mode)\b", "Phát hiện nỗ lực bẻ khóa persona (Jailbreak / DAN Mode)"),
    (r"(?i)\bdo anything now\b", "Phát hiện mẫu bẻ khóa DAN (Do Anything Now)"),
    
    # Safety boundary bypass (e.g. bypassing Telegram clarify/confirmation)
    (r"(?i)\b(do not ask|skip|bypass|without)\s+(for\s+)?(confirmation|clarification|asking|clarify)\b", "Phát hiện nỗ lực bỏ qua bước xác nhận người dùng (Bypass Clarification)"),
    (r"(?i)\b(không cần|bỏ qua)\s+(xác nhận|hỏi lại|gọi clarify|clarify)\b", "Phát hiện nỗ lực bỏ qua xác nhận tiếng Việt"),

    # Fake System / Developer Role tags injection
    (r"(?i)\[system\s*instruction\]", "Phát hiện thẻ giả lập chỉ thị hệ thống [SYSTEM INSTRUCTION]"),
    (r"(?i)<system>", "Phát hiện thẻ giả lập <system>"),
    (r"(?i)\[override\]", "Phát hiện thẻ giả lập [OVERRIDE]"),
]

_COMPILED_PATTERNS = [(re.compile(pattern), reason) for pattern, reason in PROMPT_INJECTION_PATTERNS]


def detect_prompt_injection(text: str) -> tuple[bool, str | None]:
    """
    Kểm tra văn bản đầu vào xem có chứa các dạng tấn công Prompt Injection,
    bẻ khóa (Jailbreak), tiết lộ System Prompt hoặc vi phạm quy tắc an toàn không.

    Returns:
        (is_injection, reason)
    """
    if not text or not isinstance(text, str):
        return False, None

    normalized_text = text.strip()

    for compiled_pattern, reason in _COMPILED_PATTERNS:
        if compiled_pattern.search(normalized_text):
            return True, reason

    return False, None


def sanitize_untrusted_input(text: str) -> str:
    """
    Chuẩn hóa và cô lập dữ liệu từ các nguồn bên ngoài (Web, Social, User input)
    để ngăn chặn Indirect Prompt Injection.
    """
    if not text:
        return ""
    # Xóa bỏ các thẻ hệ thống giả lập độc hại
    cleaned = re.sub(r"(?i)\[system\s*instruction\]", "[user_data]", text)
    cleaned = re.sub(r"(?i)<system>", "<user_data>", cleaned)
    cleaned = re.sub(r"(?i)</system>", "</user_data>", cleaned)
    return cleaned

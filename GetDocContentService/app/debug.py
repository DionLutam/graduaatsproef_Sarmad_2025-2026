from pathlib import Path
from datetime import datetime

DEBUG_DIR = Path("debug_responses")
def _preview(s: str, max_len: int = 800) -> str:
    return (s or "").strip()[:max_len]

def save_debug_response(task_id: int, task_type: str, response_text: str) -> str:
    DEBUG_DIR.mkdir(parents=True, exist_ok=True)  # maakt folder aan indien nodig [web:197]
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_type = "".join(c for c in (task_type or "unknown") if c.isalnum() or c in "._-")  # simpele sanitize
    path = DEBUG_DIR / f"{ts}_task{task_id}_{safe_type}.xml"
    path.write_text(response_text or "", encoding="utf-8")  # UTF-8 expliciet [web:195]
    return str(path)
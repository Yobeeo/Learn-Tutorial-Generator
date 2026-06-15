"""教程存储层：目录管理、JSON 索引、Markdown 文件读写"""

import json
import os
from pathlib import Path
from datetime import datetime, timezone

import config


def tutorials_dir() -> Path:
    """确保 tutorials 根目录存在并返回"""
    p = Path(config.TUTORIALS_DIR)
    p.mkdir(parents=True, exist_ok=True)
    return p


def create_tutorial_dir(tutorial_id: str, user_input: dict) -> Path:
    """创建新教程目录，写入初始 index.json"""
    tutorial_path = tutorials_dir() / tutorial_id
    tutorial_path.mkdir(parents=True, exist_ok=True)
    index = {
        "id": tutorial_id,
        "title": f"学习 {user_input.get('topic', tutorial_id)}",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "user_input": user_input,
        "chapters": [],
        "current_chapter": 0,
        "glossary": [],
    }
    _write_json(tutorial_path / "index.json", index)
    return tutorial_path


def load_index(tutorial_id: str) -> dict:
    """读取教程的 index.json"""
    path = tutorials_dir() / tutorial_id / "index.json"
    if not path.exists():
        return None
    return _read_json(path)


def save_index(tutorial_id: str, index: dict):
    """保存教程的 index.json"""
    path = tutorials_dir() / tutorial_id / "index.json"
    _write_json(path, index)


def save_chapter(tutorial_id: str, chapter_file: str, content: str):
    """写入章节 Markdown 文件"""
    path = tutorials_dir() / tutorial_id / chapter_file
    path.write_text(content, encoding="utf-8")


def load_chapter(tutorial_id: str, chapter_file: str) -> str:
    """读取章节 Markdown 文件"""
    path = tutorials_dir() / tutorial_id / chapter_file
    if not path.exists():
        return None
    return path.read_text(encoding="utf-8")


def list_tutorials() -> list[dict]:
    """列出所有已创建的教程"""
    result = []
    td = tutorials_dir()
    for d in sorted(td.iterdir(), reverse=True):
        if d.is_dir():
            idx_path = d / "index.json"
            if idx_path.exists():
                idx = _read_json(idx_path)
                result.append({
                    "id": d.name,
                    "title": idx.get("title", d.name),
                    "created_at": idx.get("created_at", ""),
                    "total_chapters": len(idx.get("chapters", [])),
                    "completed_chapters": sum(
                        1 for c in idx.get("chapters", [])
                        if c.get("status") == "completed"
                    ),
                })
    return result


def _read_json(path: Path) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _write_json(path: Path, data: dict):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

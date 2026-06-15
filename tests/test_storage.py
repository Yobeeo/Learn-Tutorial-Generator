import sys
sys.path.insert(0, ".")

import tempfile
import shutil
from pathlib import Path
import config
from server.storage import (
    create_tutorial_dir, load_index, save_index,
    save_chapter, load_chapter, list_tutorials
)


def setup_module():
    """使用临时目录作为 tutorials 目录"""
    config.TUTORIALS_DIR = tempfile.mkdtemp()


def teardown_module():
    shutil.rmtree(config.TUTORIALS_DIR, ignore_errors=True)


def test_create_and_load_index():
    idx = create_tutorial_dir("test-idx-1", {
        "topic": "Python", "level": "beginner",
        "goal": "write scripts", "why_learning": "automation",
        "os": "macOS", "dev_tools": "none",
        "hours_per_day": 1, "learning_style": "practice_first",
        "project_idea": ""
    })
    assert idx.exists()
    assert (idx / "index.json").exists()

    data = load_index("test-idx-1")
    assert data["id"] == "test-idx-1"
    assert data["user_input"]["topic"] == "Python"
    assert data["chapters"] == []


def test_save_and_update_index():
    # Self-contained: creates its own tutorial
    create_tutorial_dir("test-idx-2", {"topic": "Rust", "level": "experienced",
        "goal": "", "why_learning": "", "os": "Windows", "dev_tools": "has_full_env",
        "hours_per_day": 2, "learning_style": "understand_first", "project_idea": ""})

    idx = load_index("test-idx-2")
    idx["chapters"].append({
        "file": "chapter-01-intro.md",
        "title": "入门",
        "status": "pending",
        "glossary_terms": [],
        "prerequisites": [],
        "estimated_minutes": 20,
    })
    idx["current_chapter"] = 1
    save_index("test-idx-2", idx)

    reloaded = load_index("test-idx-2")
    assert len(reloaded["chapters"]) == 1
    assert reloaded["current_chapter"] == 1


def test_save_and_load_chapter():
    create_tutorial_dir("test-idx-3", {"topic": "Go", "level": "beginner",
        "goal": "", "why_learning": "", "os": "Linux", "dev_tools": "none",
        "hours_per_day": 1, "learning_style": "follow_along", "project_idea": ""})

    save_chapter("test-idx-3", "chapter-01-intro.md", "# Hello\n\nWorld")
    content = load_chapter("test-idx-3", "chapter-01-intro.md")
    assert content == "# Hello\n\nWorld"


def test_load_chapter_not_found():
    create_tutorial_dir("test-idx-4", {"topic": "C", "level": "expert",
        "goal": "", "why_learning": "", "os": "Linux", "dev_tools": "has_full_env",
        "hours_per_day": 3, "learning_style": "practice_first", "project_idea": ""})

    assert load_chapter("test-idx-4", "nonexistent.md") is None


def test_load_index_not_found():
    assert load_index("nonexistent-tutorial-id") is None


def test_list_tutorials():
    # Create two known tutorials
    create_tutorial_dir("test-list-1", {"topic": "React", "level": "beginner",
        "goal": "", "why_learning": "", "os": "macOS", "dev_tools": "has_full_env",
        "hours_per_day": 1, "learning_style": "practice_first", "project_idea": ""})
    create_tutorial_dir("test-list-2", {"topic": "Vue", "level": "expert",
        "goal": "", "why_learning": "", "os": "Windows", "dev_tools": "none",
        "hours_per_day": 2, "learning_style": "understand_first", "project_idea": ""})

    tutorials = list_tutorials()
    ids = {t["id"] for t in tutorials}
    assert "test-list-1" in ids
    assert "test-list-2" in ids

    # Check fields on one tutorial
    t1 = next(t for t in tutorials if t["id"] == "test-list-1")
    assert t1["title"] == "学习 React"
    assert t1["total_chapters"] == 0
    assert t1["completed_chapters"] == 0
    assert t1["created_at"]  # non-empty timestamp

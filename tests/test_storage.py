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
    idx = create_tutorial_dir("test-tutorial", {
        "topic": "Python", "level": "beginner",
        "goal": "write scripts", "why_learning": "automation",
        "os": "macOS", "dev_tools": "none",
        "hours_per_day": 1, "learning_style": "practice_first",
        "project_idea": ""
    })
    assert idx.exists()
    assert (idx / "index.json").exists()

    data = load_index("test-tutorial")
    assert data["id"] == "test-tutorial"
    assert data["user_input"]["topic"] == "Python"
    assert data["chapters"] == []


def test_save_and_update_index():
    idx = load_index("test-tutorial")
    idx["chapters"].append({
        "file": "chapter-01-intro.md",
        "title": "入门",
        "status": "pending",
        "glossary_terms": [],
        "prerequisites": [],
        "estimated_minutes": 20,
    })
    idx["current_chapter"] = 1
    save_index("test-tutorial", idx)

    reloaded = load_index("test-tutorial")
    assert len(reloaded["chapters"]) == 1
    assert reloaded["current_chapter"] == 1


def test_save_and_load_chapter():
    save_chapter("test-tutorial", "chapter-01-intro.md", "# Hello\n\nWorld")
    content = load_chapter("test-tutorial", "chapter-01-intro.md")
    assert content == "# Hello\n\nWorld"


def test_load_chapter_not_found():
    assert load_chapter("test-tutorial", "nonexistent.md") is None


def test_list_tutorials():
    tutorials = list_tutorials()
    assert len(tutorials) >= 1
    assert any(t["id"] == "test-tutorial" for t in tutorials)

import sys
sys.path.insert(0, ".")
from server.writer import _get_prev_chapter_title, _get_next_chapter_title


def test_get_prev_chapter_title():
    index = {
        "chapters": [
            {"title": "第一章", "file": "c01.md"},
            {"title": "第二章", "file": "c02.md"},
            {"title": "第三章", "file": "c03.md"},
        ]
    }
    assert _get_prev_chapter_title(index, index["chapters"][0]) == ""
    assert _get_prev_chapter_title(index, index["chapters"][1]) == "第1章：第一章"
    assert _get_prev_chapter_title(index, index["chapters"][2]) == "第2章：第二章"


def test_get_next_chapter_title():
    index = {
        "chapters": [
            {"title": "第一章", "file": "c01.md"},
            {"title": "第二章", "file": "c02.md"},
        ]
    }
    assert _get_next_chapter_title(index, index["chapters"][0]) == "第2章：第二章"
    assert _get_next_chapter_title(index, index["chapters"][1]) == ""

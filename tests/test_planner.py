import sys
sys.path.insert(0, ".")
from server.planner import _parse_outline_response


def test_parse_plain_json_array():
    resp = '["第一章", "第二章", "第三章"]'
    assert _parse_outline_response(resp) == ["第一章", "第二章", "第三章"]


def test_parse_code_block_wrapped():
    resp = '```json\n["安装", "入门", "进阶"]\n```'
    assert _parse_outline_response(resp) == ["安装", "入门", "进阶"]


def test_parse_no_code_fence_prefix():
    resp = 'json\n["A", "B"]'
    assert _parse_outline_response(resp) == ["A", "B"]


def test_parse_with_extra_text():
    resp = '以下是推荐的大纲：\n["Python 基础", "面向对象", "Web 开发"]\n共3章。'
    assert _parse_outline_response(resp) == ["Python 基础", "面向对象", "Web 开发"]

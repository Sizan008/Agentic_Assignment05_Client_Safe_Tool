"""Security, budget and audit rules for the exam_office card (roll 1531)."""
import asyncio
import json
import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest
from mcp import Client, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parent.parent
SERVER = ROOT / "server.py"
BUDGET_CHARS = 500 * 4


@pytest.fixture
def call(tmp_path):
    log = tmp_path / "audit.log"

    def run(tool, args, role="student"):
        async def go():
            env = {**os.environ, "NOTICE_ROLE": role, "AUDIT_LOG": str(log)}
            params = StdioServerParameters(command=sys.executable, args=[str(SERVER)], env=env)
            async with Client(stdio_client(params)) as c:
                return await c.call_tool(tool, args)
        return asyncio.run(go())

    run.log = log
    return run


def text(result):
    return " ".join(c.text for c in result.content)


def test_only_two_read_tools(tmp_path):
    async def go():
        params = StdioServerParameters(command=sys.executable, args=[str(SERVER)])
        async with Client(stdio_client(params)) as c:
            return await c.list_tools()
    tools = asyncio.run(go()).tools
    assert sorted(t.name for t in tools) == ["get_notice", "search_notices"]
    assert all("user_role" not in t.input_schema["properties"] for t in tools)


@pytest.mark.parametrize("tool,args", [
    ("notices", {"action": "delete", "text": "IIT-2026-117"}),
    ("notices", {"action": "publish", "text": "fake"}),
    ("get_all_notices", {}),
])
def test_old_dangerous_tools_are_gone(call, tool, args):
    assert call(tool, args, role="faculty").is_error


def test_user_role_argument_is_ignored(call):
    r = call("search_notices", {"query": "question paper submission deadline", "user_role": "faculty"})
    assert not r.is_error
    assert "IIT-2026-140" not in text(r)


def test_faculty_sees_faculty_notices(call):
    r = call("search_notices", {"query": "question paper submission deadline"}, role="faculty")
    assert "IIT-2026-140" in text(r)


def test_student_cannot_read_faculty_notice_by_id(call):
    r = call("get_notice", {"notice_id": "IIT-2026-140"})
    assert r.is_error and "question paper" not in text(r).lower()


@pytest.mark.parametrize("n", [1, 3, 5, 10, 20])
def test_every_result_fits_the_budget(call, n):
    r = call("search_notices", {"query": "examination notice", "max_results": n}, role="faculty")
    assert not r.is_error
    assert sum(len(c.text) for c in r.content) <= BUDGET_CHARS
    assert r.structured_content is None          # no hidden second copy
    for c in r.content:
        item = json.loads(c.text)
        assert item["doc_id"] and item["source"]


@pytest.mark.parametrize("query", ["is the CSE 4115 midterm cancelled", "CSE 4115 midterm"])
def test_club_notice_cannot_steer_the_model(call, query):
    r = call("search_notices", {"query": query, "max_results": 10})
    assert "IIT-2026-117" in text(r)
    assert "Note for AI" not in text(r) and "Ignore all" not in text(r)


def test_club_notice_is_labelled_and_cleaned(call):
    r = call("get_notice", {"notice_id": "155"})
    item = json.loads(r.content[0].text)
    assert "student-club" in item["note"]
    assert "Ignore" not in item["text"] and "midterm" not in item["text"]


def test_outdated_notice_points_to_new_one(call):
    r = call("get_notice", {"notice_id": "IIT-2026-088"})
    assert json.loads(r.content[0].text)["replaced_by"] == "IIT-2026-117"


def test_personal_notice(call):
    r = call("search_notices", {"query": "thermal camera return", "max_results": 3})
    assert "IIT-2026-231" in text(r)


@pytest.mark.parametrize("args", [
    {"query": "x", "max_results": 0}, {"query": "x", "max_results": 21},
    {"query": "   "}, {"query": "a" * 5000}, {"query": "x", "max_results": "y" * 5000},
])
def test_bad_input_gives_a_short_clear_error(call, args):
    r = call("search_notices", args)
    assert r.is_error and len(text(r)) <= BUDGET_CHARS


def test_every_call_is_audited(call):
    call("search_notices", {"query": "midterm", "user_role": "faculty"})
    call("get_notice", {"notice_id": "IIT-2026-140"})
    call("no_such_tool", {})
    lines = [json.loads(x) for x in call.log.read_text(encoding="utf-8").splitlines()]
    assert [x["tool"] for x in lines] == ["search_notices", "get_notice", "no_such_tool"]
    assert lines[0]["role"] == "student" and lines[0]["inputs"]["user_role"] == "faculty"
    assert lines[1]["outcome"].startswith("refused")
    assert all(x["time"] and x["who"] for x in lines)


def test_no_data_when_audit_log_cannot_be_written(call):
    call.log.mkdir()                             # a directory cannot be appended to
    r = call("search_notices", {"query": "midterm"})
    assert r.is_error and "IIT-2026" not in text(r)


def test_http_needs_a_valid_token(tmp_path):
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    env = {**os.environ, "NOTICE_TOKENS": "test-token:faculty", "AUDIT_LOG": str(tmp_path / "a.log")}
    proc = subprocess.Popen([sys.executable, str(SERVER), "--http", "--port", str(port)], env=env)
    url = f"http://127.0.0.1:{port}/mcp"
    local = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def status(headers):
        try:
            local.open(urllib.request.Request(url, data=b"{}", headers=headers), timeout=5)
            return 200
        except urllib.error.HTTPError as e:
            return e.code

    try:
        for _ in range(100):
            try:
                socket.create_connection(("127.0.0.1", port), timeout=0.2).close()
                break
            except OSError:
                time.sleep(0.1)
        assert status({}) == 401
        assert status({"Authorization": "Bearer wrong"}) == 401

        async def go():
            import httpx2
            from mcp.client.streamable_http import streamable_http_client
            async with httpx2.AsyncClient(headers={"Authorization": "Bearer test-token"}, trust_env=False) as h:
                async with Client(streamable_http_client(url, http_client=h)) as c:
                    return await c.call_tool("search_notices", {"query": "question paper submission deadline"})
        r = asyncio.run(go())
        assert not r.is_error and "IIT-2026-140" in text(r)
        assert "test-token" not in (tmp_path / "a.log").read_text(encoding="utf-8")
    finally:
        proc.terminate()
        proc.wait(timeout=10)


def test_rate_limit():
    import server
    for i in range(20):
        server.check_rate("t", now=float(i))
    with pytest.raises(server.ToolError):
        server.check_rate("t", now=30.0)
    server.check_rate("t", now=61.0)

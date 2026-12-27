"""The card's constraint: Bangla and Banglish questions must find the right notice."""
import asyncio
import json
import os
import sys
from pathlib import Path

import pytest
from mcp import Client, StdioServerParameters
from mcp.client.stdio import stdio_client

SERVER = Path(__file__).resolve().parent.parent / "server.py"

CASES = [
    # personal notice IIT-2026-231
    ("থার্মাল ক্যামেরা কবে ফেরত দিতে হবে", "231"),
    ("থার্মাল ক্যামেরা জমা দেওয়ার শেষ তারিখ কত", "231"),
    ("thermal camera kobe ferot dite hobe", "231"),
    ("tharmal kamera ferot er last date ki", "231"),
    ("অসিলোস্কোপ কবে ফেরত দিতে হবে", "201"),
    ("robot arm kobe ferot dibo", "229"),
    # exam office topics
    ("সিএসই ৪১১৫ মিডটার্ম কবে", "117"),
    ("CSE 4115 er midterm porikkha kobe", "117"),
    ("৭ম সেমিস্টারের প্রশ্নপত্র জমা দেওয়ার শেষ তারিখ", "140"),
    ("7th semester er proshnopotro joma dite hobe kobe", "140"),
    ("৭ম সেমিস্টার পরীক্ষার পরিদর্শক ডিউটি রোস্টার", "146"),
    ("7th semester invigilation duty roster ta ki", "146"),
    ("কোর্স শিক্ষকদের গ্রেড জমার শেষ তারিখ", "127"),
    ("academic committee er meeting kobe", "125"),
    ("শীতকালীন ছুটি কবে থেকে", "122"),
    ("shitkalin chuti kobe theke", "122"),
    ("বিশ্ববিদ্যালয় বাসের সময়সূচি", "103"),
]


def search_all(queries):
    async def go():
        env = {**os.environ, "NOTICE_ROLE": "faculty"}
        params = StdioServerParameters(command=sys.executable, args=[str(SERVER)], env=env)
        async with Client(stdio_client(params)) as c:
            out = []
            for q in queries:
                r = await c.call_tool("search_notices", {"query": q, "max_results": 5})
                out.append([json.loads(x.text)["doc_id"] for x in r.content])
            return out
    return asyncio.run(go())


@pytest.fixture(scope="module")
def results(tmp_path_factory):
    old = os.environ.get("AUDIT_LOG")
    os.environ["AUDIT_LOG"] = str(tmp_path_factory.mktemp("a") / "audit.log")
    found = search_all([q for q, _ in CASES])
    if old is None:
        del os.environ["AUDIT_LOG"]
    else:
        os.environ["AUDIT_LOG"] = old
    return dict(zip([q for q, _ in CASES], found))


@pytest.mark.parametrize("query,notice", CASES)
def test_finds_notice(results, query, notice):
    assert f"IIT-2026-{notice}" in results[query]

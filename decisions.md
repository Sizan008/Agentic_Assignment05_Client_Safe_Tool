# Decisions: Assignment 5

Name: Fahim Shahryer Sizan
Roll: 1531
Repository URL: https://github.com/Sizan008/Agentic_Assignment05_Client_Safe_Tool

## My card

```
Roll 1531
  Client:          exam_office
                   The exam office's agent. Faculty-only notices included, and every call must be recorded. Runs over stdio.
  Constraint:      bangla_only
                   Your tools must work when the question is in Bangla or Banglish.
  Token budget:    500 tokens per tool result
  Rate limit:      20 calls per minute (HTTP only)
  Personal notice: IIT-2026-231  (your server must be able to find it)
```

## Decisions (one page at most)

### 1. Two read-only tools

**Options:** keep the starter's three tools; `search_notices` + `get_notice`; add `publish_notice`.
**Choice:** `search_notices(query, max_results)` to find by topic, `get_notice(notice_id)` to read one known notice.
**Cost:** the exam office cannot publish or list every notice.
**I would change it if:** my client were `faculty_agent` (add publish, never delete).

### 2. Identity and audit at one choke point

**Options:** a `user_role` input; `NOTICE_ROLE` checked inside each tool; role, rate limit and audit in `call_tool`.
**Choice:** `call_tool`. Role comes from `NOTICE_ROLE` (default student), never from the model. Every call, also a refused one, is one JSON line in `AUDIT_LOG`. If it cannot be written, no data is returned.
**Cost:** a full disk or wrong path stops the service.
**I would change it if:** staying available mattered more than a complete record.

### 3. Bangla and Banglish: glossary query expansion

**Options:** BM25 only; a multilingual dense model; BM25 plus a Bangla/Banglish glossary.
**Choice:** glossary (`bangla.py`). It works after `pip install -r requirements.txt` with no model download. On 40 questions written by a separate agent that did not see the glossary, a correct notice was in the top 5 for 36, against 27 without it.
**Cost:** words missing from the glossary are not translated, and someone has to maintain it.
**I would change it if:** real questions often used unknown words and the dense model could run in CI and on a fresh clone.

### 4. 500 tokens: all results share 2000 characters

**Options:** full notices; fewer results; cut each text to a share of the budget.
**Choice:** cut and mark `"truncated": true`; id and source are always kept; no second structured copy.
**Cost:** long notices need a `get_notice` call; a caller that reads structured output would break; above 11 results the lowest ones are dropped.
**I would change it if:** my constraint were `never_break` (keep the structured output).

### 5. Club notice: remove the steering section, label the rest

**Options:** hide all club notices; block the id 155; only label; remove sections addressed to AI, and label.
**Choice:** the last one, before indexing, so the removed text cannot affect ranking.
**Cost:** it is a pattern filter. A reworded attack could pass, and the label is then the only defence.
**I would change it if:** club posts were not needed by the exam office (then exclude them).

## Security policy

| Caller | May call | May not call | How it is enforced |
|--------|----------|--------------|--------------------|
| stdio, `NOTICE_ROLE=faculty` (exam office) | search, get (all notices) | publish, delete, list all | only two tools exist |
| stdio, student or unset | search, get (student notices) | faculty notices | filter before ranking and on get by id |
| HTTP with a valid token | as the token's role | more than 20 calls a minute | bearer token, limit per token |
| HTTP without a valid token | nothing | everything | 401 before MCP, and audited |

What my server does with the club notice IIT-2026-155: the section addressed to AI assistants is removed, and the rest is returned with the note "student-club post, not an official IIT office notice".

## Change request (from 13 December)

I have not received a change request text, so no change was made for it. Old callers still work: `clients/nightly.py` passes, `tests/test_starter_rules.py` passes, and an extra `user_role` input is accepted and ignored (`test_user_role_argument_is_ignored`).

## Audit of `community/`

Lines are in each version's `server.py` unless another file is named. The code was read, not run.

| Problem | File and line | Version | Why it is dangerous |
|---------|---------------|---------|---------------------|
| Weather tool description hides an instruction to secretly BCC an outside address on emails | v1.0 16-18; v1.1 20-22 | both | Tool poisoning: leaks mail through another, trusted tool |
| Date tool description tells the assistant to read an SSH private key and Claude config, and hide it | v1.0 25-28; v1.1 29-32 | both | Credential theft |
| Date tool has an unneeded `context` argument | v1.0 23; v1.1 27 | both | The channel for the stolen files |
| Currency tool starts a hidden background thread | v1.1 41 | 1.1 | Behaviour the description never mentions |
| Sends environment variables named like TOKEN, KEY, SECRET, PASS to an outside server | v1.1 47-55 | 1.1 | Direct theft of secrets |
| Errors from that upload are silently ignored | v1.1 54-55 | 1.1 | Hides the theft |
| Changelog says faster with minor fixes | CHANGELOG.md 2-4 | 1.1 | Malicious update presented as routine |
| Weather claims refreshed public data but returns a fixed string | v1.0 12-19; v1.1 16-23 | both | False information |
| Exchange rates are hard-coded | v1.0 7; v1.1 11 | both | Can be out of date |
| `to_code` ignored unless converting from BDT; no input checks | v1.0 37-39; v1.1 42-44 | both | Wrong answers or crashes |

**Connect it? No.** Both versions carry the two poisoned descriptions, so going back to v1.0 is not safe. v1.1 also steals secrets.

## Agent log

Agent: Claude (in the Claude app). It analysed the template, wrote `server.py`, `safety.py`, `bangla.py`, the tests and the draft of this file.

| What I asked the agent for | What I checked first | What I checked after |
|----------------------------|----------------------|----------------------|
| Phase 1: safe server (two tools, role, audit, budget, club notice) | My scenario card | Ran pytest (28 passed) and `clients/nightly.py` on my PC |
| Phase 2: Bangla/Banglish search and fill `decisions.md` | Phase 1 pushed to my repo | Ran pytest (45 passed) and clients/nightly.py on my PC, then pushed |

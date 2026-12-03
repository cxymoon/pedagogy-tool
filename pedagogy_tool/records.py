"""One inspectable record format, independent of any API provider."""
from __future__ import annotations
import hashlib
import json
import re
from pathlib import Path

SCHEMA = "pedagogy.trajectory/v1"
INSTRUCTION = "Solve the following problem step by step, showing your reasoning."
ACTIONS = ("self", "hint", "critique", "socratic")


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def read(path):
    p = Path(path)
    if p.suffix == ".jsonl":
        return [json.loads(line) for line in p.read_text().splitlines() if line.strip()]
    value = json.loads(p.read_text())
    if isinstance(value, dict) and "records" in value:
        return value["records"]
    return value if isinstance(value, list) else [value]


def write(path, value):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    if p.suffix == ".jsonl":
        rows = value if isinstance(value, list) else [value]
        p.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in rows))
    else:
        p.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def normalize(value, method=None):
    if value.get("schema") == SCHEMA:
        validate(value)
        return value
    value = value.get("result", value)
    if "best_trajectory" in value:
        record = dict(schema=SCHEMA, id=str(value.get("problem_id") or digest(value["problem"])[:16]),
                      method="edumcts", problem=value["problem"], reference=value.get("reference_answer", ""),
                      turns=value.get("best_trajectory") or [],
                      search={k: value.get(k) for k in ("correct_rate", "total_rollouts", "best_reward", "best_verifier",
                              "best_action_sequence", "final_selection", "root_action_stats", "llm_calls", "mean_progress")},
                      tree=[], events=[], provenance={"origin": "imported search result"})
    elif "conversations" in value:
        conv = value["conversations"]
        if len(conv) != 2 or conv[0].get("from") not in ("human", "user") or conv[1].get("from") not in ("gpt", "assistant"):
            raise ValueError("Expected one human/gpt SFT pair; import multi-turn data as native records.")
        problem = conv[0]["value"]
        prefix = INSTRUCTION + "\n\n"
        if problem.startswith(prefix):
            problem = problem[len(prefix):]
        return normalize({"input": problem, "output": conv[1]["value"]}, method=method)
    elif "input" in value and "output" in value:
        problem = value["input"]
        turns = parse_output(value["output"])
        is_master = bool(re.search(r"\[(?:Dull Student|Student A|Teacher Guidance|Round 1)\]", value["output"]))
        record = dict(schema=SCHEMA, id=digest(problem)[:16], method=method or ("master" if is_master else "imported"),
                      problem=problem, reference="", turns=turns, tree=[], events=[], search={},
                      provenance={"origin": "imported SFT; search statistics unavailable"})
        record["instruction"] = value.get("instruction", INSTRUCTION)
    else:
        raise ValueError("Expected native trajectory, EduMCTS search result, Alpaca, or ShareGPT.")
    validate(record)
    return record


def parse_output(text):
    # Preserve content verbatim apart from surrounding whitespace. No gold answer insertion.
    pattern = r"<reflection type=\"([^\"]+)\">\s*([\s\S]*?)\s*</reflection>"
    if "<reflection" in text:
        turns, start = [], 0
        for match in re.finditer(pattern, text):
            if text[start:match.start()].strip():
                turns.append({"role": "student", "content": text[start:match.start()].strip()})
            turns.append({"role": "teacher_" + match[1], "content": match[2]})
            start = match.end()
        if text[start:].strip():
            turns.append({"role": "student", "content": text[start:].strip()})
        return turns
    headers = list(re.finditer(r"(?m)^\[(Dull Student|Teacher Guidance|Smart Student - Corrected|Student A|Student B|Student C - Final|Teacher|Student Solution)\]:\s*", text))
    if headers:
        result = []
        for i, h in enumerate(headers):
            content = text[h.end():headers[i+1].start() if i+1 < len(headers) else len(text)].strip()
            content = re.sub(r"\n*\[Round 2 - Analogical Problem\]\s*$", "", content).strip()
            role = "teacher_guidance" if h[1] in ("Teacher Guidance", "Teacher") else "student"
            result.append({"role": role, "label": h[1], "content": content})
        return result
    return [{"role": "student", "content": text}]


def solution(record, student_only=False):
    if record["method"] == "master" and not student_only:
        return "\n\n".join("[" + t.get("label", "Teacher" if t["role"].startswith("teacher") else "Student") + "]: " + t["content"] for t in record["turns"])
    parts = []
    for t in record["turns"]:
        if t["role"].startswith("teacher"):
            if not student_only:
                action = t["role"].removeprefix("teacher_")
                parts.append(f'<reflection type="{action}">\n{t["content"]}\n</reflection>')
        else:
            parts.append(t["content"])
    return "\n\n".join(parts)


def export(record, fmt, student_only=False):
    if fmt == "native":
        return record
    text = solution(record, student_only)
    inst = record.get("instruction", INSTRUCTION)
    if fmt == "alpaca":
        return {"instruction": inst, "input": record["problem"], "output": text}
    if fmt == "sharegpt":
        return {"conversations": [{"from": "human", "value": inst + "\n\n" + record["problem"]}, {"from": "gpt", "value": text}]}
    if fmt == "markdown":
        parts = [f'# {record.get("title", record["id"])}', f'Method: {record["method"]}', record["problem"]]
        parts.extend(f'### {t.get("label", t["role"])}\n\n{t["content"]}' for t in record["turns"] if not student_only or not t["role"].startswith("teacher"))
        parts.append("## Provenance\n\n```json\n" + json.dumps(record.get("provenance", {}), ensure_ascii=False, indent=2) + "\n```")
        return "\n\n".join(parts) + "\n"
    raise ValueError("Unknown export format: " + fmt)


def validate(record):
    if record.get("schema") != SCHEMA:
        raise ValueError("Unsupported schema")
    if not record.get("id") or not isinstance(record.get("problem"), str) or not record["problem"].strip():
        raise ValueError("Record needs id and nonempty problem")
    turns = record.get("turns")
    if not isinstance(turns, list) or not turns:
        raise ValueError("Record needs a nonempty turns array")
    for t in turns:
        if not isinstance(t.get("role"), str) or not isinstance(t.get("content"), str) or not t["content"].strip():
            raise ValueError("Every turn needs a role and nonempty content")
    tree = record.get("tree", [])
    by_id = {n["node_id"]: n for n in tree}
    if len(by_id) != len(tree):
        raise ValueError("Duplicate tree node ids")
    if tree:
        roots = [n for n in tree if n.get("parent_id") is None]
        if len(roots) != 1:
            raise ValueError("Tree needs exactly one root")
        for n in tree:
            seen, current = set(), n
            while current.get("parent_id") is not None:
                if current["node_id"] in seen:
                    raise ValueError("Cycle in tree")
                seen.add(current["node_id"])
                if current["parent_id"] not in by_id:
                    raise ValueError("Missing parent")
                current = by_id[current["parent_id"]]
    s = record.get("search", {})
    rate = s.get("correct_rate")
    if rate is not None and not 0 <= rate <= 1:
        raise ValueError("Search correct_rate outside [0, 1]")
    if s.get("total_rollouts", 0) and s.get("root_action_stats"):
        if sum(v["visits"] for v in s["root_action_stats"].values()) != s["total_rollouts"]:
            raise ValueError("Root action visits disagree with rollout budget")
    return record


def summarize(records):
    methods = {}
    for r in records:
        validate(r)
        m = methods.setdefault(r["method"], {"records": 0, "turns": 0, "teacher_turns": 0, "tree_nodes": 0,
                         "search_rollouts": 0, "search_successes": 0, "terminal_verified_records": 0,
                         "records_without_terminal_verdict": 0, "actions": {}})
        m["records"] += 1
        m["turns"] += len(r["turns"])
        m["teacher_turns"] += sum(t["role"].startswith("teacher") for t in r["turns"])
        m["tree_nodes"] += len(r.get("tree", []))
        s = r.get("search", {})
        n = s.get("total_rollouts") or 0
        m["search_rollouts"] += n
        m["search_successes"] += round((s.get("correct_rate") or 0) * n)
        v = s.get("best_verifier") or {}
        if v.get("correct") is True:
            m["terminal_verified_records"] += 1
        else:
            m["records_without_terminal_verdict"] += 1
        for t in r["turns"]:
            if t["role"].startswith("teacher_"):
                a = t["role"].removeprefix("teacher_")
                m["actions"][a] = m["actions"].get(a, 0) + 1
    return {"scope": "supplied records only; curated examples are not an unbiased benchmark", "methods": methods}

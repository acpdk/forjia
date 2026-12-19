"""`forjia digest tests`: pass/fail counts and the first failures of any engine's test report.

Reads JUnit XML (GUT, gdUnit4, Vitest, pytest, most CI runners), NUnit 3 XML (Unity Test
Framework `-testResults`) and Unreal's automation `index.json` (`-ReportExportPath`). The model
gets counts and one line per failure with its file and line when the report has them; --full
adds every case and the whole failure text.
"""

from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

from forjia.envelope import BadInput, Envelope, checked
from forjia.lean.estimate import saving, text_tokens

DEFAULT_TOP = 10
MESSAGE_CHARS = 300
LOCATION_RE = re.compile(r"((?:res://|user://)?[\w./\\-]+\.(?:gd|cs|cpp|h|js|ts|mjs|py|lua)):(\d+)")


def _first_line(text: str | None) -> str:
    for line in (text or "").splitlines():
        if line.strip():
            return line.strip()[:MESSAGE_CHARS]
    return ""


def _location(*texts: str | None) -> str:
    for text in texts:
        match = LOCATION_RE.search(text or "")
        if match:
            return f"{match.group(1)}:{match.group(2)}"
    return ""


def _case(name: str, status: str, message: str = "", detail: str = "",
          seconds: float | None = None) -> dict:
    return {"name": name, "status": status, "message": _first_line(message or detail),
            "location": _location(detail, message), "detail": detail or message,
            "seconds": seconds}


def _float(value: str | None) -> float | None:
    try:
        return float(value) if value is not None else None
    except ValueError:
        return None


def junit(root: ET.Element) -> list[dict]:
    cases = []
    for case in root.iter("testcase"):
        name = ".".join(p for p in (case.get("classname"), case.get("name")) if p)
        seconds = _float(case.get("time"))
        bad = case.find("failure")
        if bad is None:
            bad = case.find("error")
        if bad is not None:
            cases.append(_case(name, "failed", bad.get("message") or "", bad.text or "",
                               seconds))
        elif case.find("skipped") is not None:
            cases.append(_case(name, "skipped", seconds=seconds))
        else:
            cases.append(_case(name, "passed", seconds=seconds))
    return cases


def nunit(root: ET.Element) -> list[dict]:
    cases = []
    for case in root.iter("test-case"):
        result = (case.get("result") or "").lower()
        status = {"passed": "passed", "failed": "failed", "skipped": "skipped",
                  "inconclusive": "skipped"}.get(result, "failed")
        message = case.findtext("failure/message") or ""
        stack = case.findtext("failure/stack-trace") or ""
        cases.append(_case(case.get("fullname") or case.get("name") or "?", status, message,
                           stack, _float(case.get("duration"))))
    return cases


def unreal(report: dict) -> list[dict]:
    cases = []
    for test in report.get("tests", []):
        state = str(test.get("state", "")).lower()
        status = "passed" if state in ("success", "succeeded") else \
            "skipped" if state in ("skipped", "notrun", "not run") else "failed"
        errors = [e for e in test.get("entries", [])
                  if str(e.get("event", {}).get("type", "")).lower() == "error"]
        message = errors[0]["event"].get("message", "") if errors else ""
        where = f"{errors[0].get('filename', '')}:{errors[0].get('lineNumber', '')}" \
            if errors and errors[0].get("filename") else ""
        case = _case(test.get("fullTestPath") or test.get("testDisplayName") or "?", status,
                     message, "\n".join(e["event"].get("message", "") for e in errors),
                     _float(str(test.get("duration"))) if test.get("duration") else None)
        case["location"] = case["location"] or where
        cases.append(case)
    return cases


def parse(path: Path) -> tuple[str, list[dict]]:
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    if path.suffix.lower() == ".json":
        try:
            report = json.loads(text)
        except json.JSONDecodeError as exc:
            raise BadInput(f"{path.name} is not valid JSON: {exc}") from exc
        if not isinstance(report, dict) or "tests" not in report:
            raise BadInput(f"{path.name} is not an Unreal automation report (no 'tests').")
        return "unreal", unreal(report)
    if "<!DOCTYPE" in text or "<!ENTITY" in text:
        # Test reports never need a DTD; refusing one rules out entity-expansion attacks.
        raise BadInput(f"{path.name} declares a DTD or entities; test reports never need one.")
    try:
        root = ET.fromstring(text)
    except ET.ParseError as exc:
        raise BadInput(f"{path.name} is not valid XML: {exc}") from exc
    if root.tag == "test-run" or root.find(".//test-case") is not None:
        return "nunit", nunit(root)
    if root.tag in ("testsuites", "testsuite") or root.find(".//testcase") is not None:
        return "junit", junit(root)
    raise BadInput(f"{path.name} is neither JUnit, NUnit 3 nor an Unreal report.")


def digest(paths: list[str], full: bool = False, top: int = DEFAULT_TOP) -> Envelope:
    files = [Path(p) for p in paths]
    missing = [str(p) for p in files if not p.is_file()]
    if missing:
        raise BadInput(f"Test report not found: {', '.join(missing)}.", {"missing": missing})
    cases, formats, raw_chars = [], set(), 0
    for path in files:
        raw_chars += path.stat().st_size
        kind, found = parse(path)
        formats.add(kind)
        cases += found
    counts = {s: sum(c["status"] == s for c in cases) for s in ("passed", "failed", "skipped")}
    failures = [c for c in cases if c["status"] == "failed"]
    slowest = sorted((c for c in cases if c["seconds"]), key=lambda c: -c["seconds"])[:3]
    if full:
        listed = cases
    else:
        listed = [{k: c[k] for k in ("name", "message", "location")} for c in failures[:top]]
    data = {"reports": [str(p) for p in files], "formats": sorted(formats),
            "total": len(cases), **counts, "failures": listed,
            "hidden_failures": 0 if full else max(0, len(failures) - top),
            "slowest": [{"name": c["name"], "seconds": c["seconds"]} for c in slowest]}
    data["tokens"] = saving(text_tokens(raw_chars), text_tokens(str(data)))
    problems = [f"{c['name']}: {c['message']}" for c in failures[:top]]
    if not cases:
        problems.append("the report holds no test cases: zero tests is not a pass")
    return checked(problems, f"{counts['passed']} tests passed, {counts['skipped']} skipped.",
                   f"{counts['failed']} of {len(cases)} tests failed." if cases else
                   "No tests ran.", data,
                   next=None if full or not failures else
                   "forjia digest tests " + " ".join(paths) + " --full")

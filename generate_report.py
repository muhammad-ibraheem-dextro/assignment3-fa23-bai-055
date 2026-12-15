import json
import os
import subprocess
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone


def get_git_commit():
    env_commit = os.environ.get("GIT_COMMIT", "").strip()
    if env_commit:
        return env_commit
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], text=True).strip()
    except Exception:
        return "unknown"


def parse_junit_xml(xml_path):
    if not os.path.exists(xml_path):
        return {
            "total_tests": 0,
            "passed_tests": 0,
            "failed_tests": 0,
            "error_tests": 0,
            "skipped_tests": 0,
            "test_cases": [],
        }

    tree = ET.parse(xml_path)
    root = tree.getroot()
    suites = root.findall("testsuite") if root.tag == "testsuites" else [root]

    total = 0
    failures = 0
    errors = 0
    skipped = 0
    cases = []

    for suite in suites:
        total += int(suite.attrib.get("tests", 0))
        failures += int(suite.attrib.get("failures", 0))
        errors += int(suite.attrib.get("errors", 0))
        skipped += int(suite.attrib.get("skipped", 0))

        for tc in suite.findall("testcase"):
            name = tc.attrib.get("name", "unknown")
            classname = tc.attrib.get("classname", "")
            duration = float(tc.attrib.get("time", 0.0))
            failure_el = tc.find("failure")
            error_el = tc.find("error")
            skipped_el = tc.find("skipped")

            if failure_el is not None:
                outcome = "FAILED"
                message = failure_el.attrib.get("message", (failure_el.text or "").strip())
            elif error_el is not None:
                outcome = "ERROR"
                message = error_el.attrib.get("message", (error_el.text or "").strip())
            elif skipped_el is not None:
                outcome = "SKIPPED"
                message = skipped_el.attrib.get("message", "")
            else:
                outcome = "PASSED"
                message = ""

            cases.append(
                {
                    "name": name,
                    "classname": classname,
                    "outcome": outcome,
                    "duration_sec": round(duration, 4),
                    "message": message,
                }
            )

    passed = max(0, total - failures - errors - skipped)
    return {
        "total_tests": total,
        "passed_tests": passed,
        "failed_tests": failures + errors,
        "error_tests": errors,
        "skipped_tests": skipped,
        "test_cases": cases,
    }


def main():
    junit_path = sys.argv[1] if len(sys.argv) > 1 else "reports/junit.xml"
    output_path = sys.argv[2] if len(sys.argv) > 2 else "reports/test_report.json"

    summary = parse_junit_xml(junit_path)
    build_status = "PASSED" if summary["failed_tests"] == 0 and summary["total_tests"] > 0 else "FAILED"

    report = {
        "student_name": "Muhammad Ibraheem",
        "registration_number": "FA23-BAI-055",
        "job_name": os.environ.get("JOB_NAME", "local"),
        "build_number": os.environ.get("BUILD_NUMBER", "0"),
        "agent_node": os.environ.get("NODE_NAME", "local"),
        "git_commit": get_git_commit(),
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "status": build_status,
        **summary,
    }

    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2)

    print(f"Generated test report at {output_path}:")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

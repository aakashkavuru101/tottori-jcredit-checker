"""Check one plan: python -m jcredit plan.pdf [--json]"""

import argparse
import json
from pathlib import Path

from jcredit.checks import run
from jcredit.plan import extract
from jcredit.rules import load_rules


def main() -> None:
    parser = argparse.ArgumentParser(prog="jcredit", description="Check a J-Credit FO-001 project plan.")
    parser.add_argument("plan", type=Path)
    parser.add_argument("--json", action="store_true", help="print findings as JSON")
    args = parser.parse_args()
    plan = extract(args.plan)
    if plan.methodology is None:
        parser.error("no FO-001 version was found in this file")
    try:
        findings = run(plan, load_rules(f"fo001_v{plan.methodology.value}"))
    except ValueError as error:
        parser.error(str(error))
    if args.json:
        print(json.dumps(findings, ensure_ascii=False, indent=2))
        return
    for item in findings:
        pages = ", ".join(sorted({f"p.{e['page']}" for e in item["plan_evidence"]}))
        print(f"{item['id']} [{item['result']}] {item['check']}: {item['summary_en']}")
        print(f"      plan {pages or 'none'} | FO-001 v{item['rule']['version']} {item['rule']['clause']}")


if __name__ == "__main__":
    main()

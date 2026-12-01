import argparse
import json
import os
import sys
from pathlib import Path

from .agent import run_agent
from .coverage import Request


def print_report(result):
    print(f"\nSHIFTPROOF  /  {result['event']}")
    print(result["shift"])
    if result["status"] == "needs_clarification":
        print(f"\nClarification needed\n  {result['question']}")
        return

    total = result["total_stations"]
    print("\nCancellation evidence")
    for item in result["absences"]:
        print(f"  {item['name']}  ·  “{item['quote']}”")
    print(f"\nCoverage  {result['covered_after_cancellation']}/{total} → {result['covered_with_plan']}/{total}")
    for station in result["stations"]:
        before = station["before"] or "Uncovered"
        after = station["after"] or "Uncovered"
        print(f"  {station['name']:<24} {before} → {after}")
    if gap := result["bottleneck"]:
        people = ", ".join(gap["eligible_volunteers"]) or "none"
        print(f"\nShort by {gap['short_by']} for {', '.join(gap['stations'])}.")
        print(f"Qualified, available volunteers  ·  {people}")


def main():
    parser = argparse.ArgumentParser(description="Verify coverage after a volunteer cancellation.")
    parser.add_argument("request", type=Path, help="JSON file containing a roster and handoff message")
    parser.add_argument("--local", action="store_true", help="Use Ollama instead of Amazon Bedrock")
    parser.add_argument("--json", action="store_true", help="Print a machine-readable report")
    args = parser.parse_args()

    try:
        request = Request.model_validate_json(args.request.read_text(encoding="utf-8"))
        model = None
        if args.local:
            from strands.models.ollama import OllamaModel

            model = OllamaModel(
                host="http://127.0.0.1:11434",
                model_id=os.getenv("OLLAMA_MODEL", "qwen3:4b"),
                ollama_client_args={"timeout": 60},
                options={"temperature": 0, "num_predict": 1100},
            )
        result = run_agent(request, model=model)
    except Exception as exc:
        print(f"ShiftProof could not complete the request. {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print_report(result)
    return 0


if __name__ == "__main__":
    sys.exit(main())

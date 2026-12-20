"""Local demo. Supply a bundle path to replay it or --export to save the example."""
import argparse
import json
from pathlib import Path
from replaysafe import capture, examples, replay


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('bundle', nargs='?', type=Path)
    parser.add_argument('--export', type=Path)
    parser.add_argument('--scenario', choices=examples(), default='winter-rush')
    args = parser.parse_args()
    if args.bundle:
        print(json.dumps(replay(json.loads(args.bundle.read_text())),indent=2))
        return
    report = capture(examples()[args.scenario])
    if report["status"] == "unsupported":
        print(report["reason"])
        return
    print(args.scenario.upper().replace("-", " "), "/ post-authentication synthetic incident")
    for handler, result in report["reference"].items():
        print(f"{handler}: {result['dispatched_units']} units, {result['dispatches']} dispatches")
    for mode,row in report["comparisons"].items():
        print(mode+": "+("MATCH" if row["matches_reference"] else "MISMATCH"))
    print(json.dumps(report["bundle"],indent=2))
    assert replay(report["bundle"]) == report["reference"]
    if args.export:
        with args.export.open("x") as f:
            json.dump(report["bundle"],f,indent=2)
    print("CONTACT ROUTING /", capture(examples()["unsupported-contact"])["reason"])


if __name__ == "__main__":
    main()

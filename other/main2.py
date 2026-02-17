#!/usr/bin/env python3
import argparse
import os
from pathlib import Path

from engine.orchestrator import run_founder_engine


def parse_args():
    p = argparse.ArgumentParser(description="Stable Founder Engine (V5)")
    p.add_argument("--idea", required=True)
    p.add_argument("--whitepaper", required=True)
    p.add_argument("--owner", default="Founder")
    p.add_argument("--type", dest="idea_type", default="product")
    p.add_argument("--status", default="prototype")
    p.add_argument("--stage", default="build")
    p.add_argument("--valuation", default="$0")
    p.add_argument("--hours", type=int, default=0)
    p.add_argument("--contributors", type=int, default=1)
    p.add_argument("--openai", action="store_true")
    p.add_argument("--model", default=None)
    return p.parse_args()


def safe_slug(name: str) -> str:
    return "".join(ch.lower() for ch in name if ch.isalnum())


def safe_swift_filename(name: str) -> str:
    # Keep letters/numbers only, but preserve original casing as best as possible
    cleaned = "".join(ch for ch in name if ch.isalnum())
    return cleaned if cleaned else "IdeaSeed"


def main():
    args = parse_args()

    if args.model:
        os.environ["OPENAI_MODEL"] = args.model

    wp_path = Path(args.whitepaper)
    if not wp_path.exists():
        raise FileNotFoundError(f"Whitepaper not found: {wp_path.resolve()}")
    whitepaper_text = wp_path.read_text(encoding="utf-8", errors="ignore")

    ctx = {
        "idea": args.idea,
        "owner": args.owner,
        "valuation": args.valuation,
        "hoursWorked": args.hours,
        "contributors": args.contributors,
        "type": args.idea_type,
        "status": args.status,
        "stage": args.stage,
    }

    blueprint_json_str, swift_seed_str = run_founder_engine(
        ctx=ctx,
        whitepaper_text=whitepaper_text,
        use_openai=bool(args.openai),
    )

    out_dir = Path("output")
    out_dir.mkdir(parents=True, exist_ok=True)

    slug = safe_slug(args.idea)
    json_path = out_dir / f"idea.{slug}.json"

    swift_name = safe_swift_filename(args.idea)
    swift_path = out_dir / f"{swift_name}.generated.swift"

    json_path.write_text(blueprint_json_str, encoding="utf-8")
    swift_path.write_text(swift_seed_str, encoding="utf-8")

    print(f"\n✅ Blueprint written: {json_path}")
    print(f"✅ Swift seed written: {swift_path}\n")


if __name__ == "__main__":
    main()

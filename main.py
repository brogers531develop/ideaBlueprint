import argparse
from orchestrator import run_founder_engine

def main():
    parser = argparse.ArgumentParser()

    parser.add_argument("--idea", required=True)
    parser.add_argument("--whitepaper", required=True)
    parser.add_argument("--owner", default="Founder")
    parser.add_argument("--valuation", default="$0")
    parser.add_argument("--hours", type=int, default=0)
    parser.add_argument("--contributors", type=int, default=1)
    parser.add_argument("--mode", default="base",
                        choices=["base", "optimistic", "brutal", "investor"])
    parser.add_argument("--openai", action="store_true")

    args = parser.parse_args()

    with open(args.whitepaper, "r") as f:
        wp = f.read()

    run_founder_engine(
        idea_name=args.idea,
        whitepaper_text=wp,
        owner=args.owner,
        valuation=args.valuation,
        hours=args.hours,
        contributors=args.contributors,
        use_openai=args.openai,
        mode=args.mode
    )

if __name__ == "__main__":
    main()

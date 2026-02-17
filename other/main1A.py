import argparse
import json
from engine.agents.risk_agent import run_risk_analysis
from engine.agents.reference_agent import run_reference_agent
from engine.agents.timeline_agent import generate_timeline
from engine.agents.financial_model_agent import generate_financials
from engine.agents.arbitration_agent import run_arbitration

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--idea", required=True)
    parser.add_argument("--whitepaper", required=True)
    parser.add_argument("--owner", default="Unknown")
    parser.add_argument("--valuation", default="0")
    parser.add_argument("--mode", default="base")
    parser.add_argument("--openai", action="store_true")
    args = parser.parse_args()

    with open(args.whitepaper, "r") as f:
        whitepaper = f.read()

    results = {}
    results["risk"] = run_risk_analysis(args.idea, whitepaper)
    results["references"] = run_reference_agent(args.idea, whitepaper)
    results["timeline"] = generate_timeline(args.idea)
    results["financials"] = generate_financials(args.idea, mode=args.mode)
    results["arbitration"] = run_arbitration(results)


    output_path = f"output/run_{args.idea}.json"
    with open(output_path, "w") as f:
        json.dump(results, f, indent=2)

    print(f"Run complete: {output_path}")

if __name__ == "__main__":
    main()

#!/usr/bin/env bash
set -euo pipefail

IDEA="IdeaShop"
WHITEPAPER="whitepaper.ideashop.txt"
OWNER="Brian Rogers"
VAL='$500,000'     # ✅ single quotes prevents $ expansion
HOURS=240
CONTRIB=1

if [ ! -f "$WHITEPAPER" ]; then
  echo "❌ Missing $WHITEPAPER. Create it from the whitepaper content provided."
  exit 1
fi

echo "🚀 Running Founder Engine for: $IDEA"
python3 main.py \
  --idea "$IDEA" \
  --whitepaper "$WHITEPAPER" \
  --owner "$OWNER" \
  --valuation "$VAL" \
  --hours "$HOURS" \
  --contributors "$CONTRIB"

echo ""
echo "✅ Outputs:"
echo " - output/idea.$(echo "$IDEA" | tr '[:upper:]' '[:lower:]').json"
echo " - output/IdeaSeed.generated.swift"

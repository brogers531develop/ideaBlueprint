#!/bin/bash

OWNER="Brian Rogers"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WP_DIR="$SCRIPT_DIR/whitepapers1"

shopt -s nullglob

files=("$WP_DIR"/*.txt)

if [ ${#files[@]} -eq 0 ]; then
  echo "❌ No whitepapers found in $WP_DIR"
  exit 1
fi

for file in "${files[@]}"; do
    name=$(basename "$file" .txt)

    echo "Running idea: $name"

    python3 main.py \
      --idea "$name" \
      --whitepaper "$file" \
      --owner "$OWNER" \
      --valuation "100000000" \
      --hours 0 \
      --contributors 1 \
      --openai
done

echo "✅ All ideas processed."

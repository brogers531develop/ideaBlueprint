#!/bin/bash

OWNER="Brian Rogers"

for file in whitepapers3/*.txt; do
    name=$(basename "$file" .txt)
    
    echo "Running idea: $name"
    
    python3 main.py       --idea "$name"       --whitepaper "$file"       --owner "$OWNER"       --valuation "100000000"       --hours 0       --contributors 1       --openai

done

echo "All ideas processed."

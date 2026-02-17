#!/bin/bash

IDEAS=(
"JetCircle"
"SkyLedger"
"AirFraction"
"CabinChain"
"JetMatch"
"WingReserve"
"FlyVault"
"AltitudeClub"
"CloudCharter"
"RunwayX"
)

for IDEA in "${IDEAS[@]}"
do
    echo "Running $IDEA..."

    python3 main.py \
      --idea "$IDEA" \
      --whitepaper "whitepapers/$IDEA.txt" \
      --owner "Brian Rogers" \
      --valuation "$150,000" \
      --hours 80 \
      --contributors 1

done

echo "✅ All jet ideas generated."

#!/usr/bin/env bash
set -euo pipefail

ENGINE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OUT_DIR="$ENGINE_DIR/output/jet_guess_trials"
WP_DIR="$ENGINE_DIR/whitepapers/jet_guesses"

mkdir -p "$OUT_DIR" "$WP_DIR"

run_one () {
  local idea="$1"
  local wpfile="$2"
  echo "==> Generating: $idea"
  python3 "$ENGINE_DIR/main.py" \
    --idea "$idea" \
    --whitepaper "$wpfile" \
    --owner "Brian Rogers" \
    --valuation "$0" \
    --hours 0 \
    --contributors 1

  # move outputs to a folder per idea
  local lower
  lower="$(echo "$idea" | tr '[:upper:]' '[:lower:]')"
  mkdir -p "$OUT_DIR/$lower"
  cp "$ENGINE_DIR/output/idea.$lower.json" "$OUT_DIR/$lower/" || true
  cp "$ENGINE_DIR/output/IdeaSeed.generated.swift" "$OUT_DIR/$lower/IdeaSeed.generated.swift" || true
}

# 1) EmptyLeg Radar
cat > "$WP_DIR/EmptyLegRadar.txt" <<'TXT'
# Summary
EmptyLeg Radar helps travelers find and book last-minute empty-leg private jet flights at steep discounts.

# Product
- MVP: browse empty legs, alerts by route/date, request/hold flow
- Core flows: set prefs -> browse -> alert -> request -> confirm
- Roles: User, Operator, Broker/Admin
- Requirements: price transparency, time windows, tail number/operator details

# Infrastructure
Frontend: iOS SwiftUI
Backend: Node/Express
Database: MongoDB
Packages: Mongoose; dotenv
- Needs provider adapter strategy: operators/brokers feeds + manual uploads
- Rate limiting + caching for search/alerts
- Auth + roles; admin tools for listing management

# Finance
- Revenue: booking fee + operator subscription for listings
- Pricing: $X per booked leg or % of savings

# Legal
- Terms: disclaimers, operator responsibility, cancellation policy
- Compliance: broker/agent disclaimers; data retention

# Marketing
- Positioning: “Hopper for private jets”
- Channels: affluent travel creators, exec communities, concierge partners

# Sales
- B2B: onboard operators/brokers
- Funnel: operator signup -> upload feed -> convert bookings

# Analytics
- KPIs: alerts->requests conversion, bookings/day, average discount

# Operations
- Support: flight change notifications, cancellations, refunds workflow
- Runbooks: operator feed outage, booking mismatch
TXT
run_one "EmptyLegRadar" "$WP_DIR/EmptyLegRadar.txt"

# 2) JetSplit
cat > "$WP_DIR/JetSplit.txt" <<'TXT'
# Summary
JetSplit matches travelers to share seats on private jet charters, splitting costs safely with identity + escrow.

# Product
- MVP: create trip intent, match by route/date, escrow + confirmation
- Roles: Traveler, Trip Organizer, Broker/Admin
- Requirements: identity verification, payment escrow, group chat

# Infrastructure
Frontend: iOS SwiftUI
Backend: Node/Express
Database: MongoDB
Packages: Stripe; Mongoose; dotenv

# Finance
- Revenue: service fee + optional membership

# Legal
- Strong compliance disclosures; refund/escrow policy

# Marketing
- “Private jet vibe at first-class price”
- Channels: group travel, ski trips, weddings
TXT
run_one "JetSplit" "$WP_DIR/JetSplit.txt"

# 3) HangarLedger
cat > "$WP_DIR/HangarLedger.txt" <<'TXT'
# Summary
Hangar Ledger tracks private-jet ownership costs: maintenance, inspections, crew, fuel, hangar, insurance.

# Product
- MVP: expense entry + categories, document vault, reminders, cost reports
- Roles: Owner, Manager, Mechanic/Vendor (shared uploads)
- Requirements: recurring reminders (100-hr, annual, engine cycles)

# Infrastructure
Frontend: iOS SwiftUI
Backend: Node/Express
Database: MongoDB
Packages: Mongoose; dotenv

# Finance
- Revenue: subscription tiers (single aircraft / fleet)

# Legal
- Document privacy + sharing permissions
TXT
run_one "HangarLedger" "$WP_DIR/HangarLedger.txt"

# 4) JetCrewOps
cat > "$WP_DIR/JetCrewOps.txt" <<'TXT'
# Summary
JetCrew Ops is a crew scheduling + duty/rest compliance + trip brief app for small private fleets.

# Product
- MVP: trip calendar, crew assignment, brief packs, duty/rest tracking
- Roles: Pilot, Scheduler, Ops Manager
- Requirements: offline access for brief packs

# Infrastructure
Frontend: iOS SwiftUI
Backend: Node/Express
Database: MongoDB
Packages: PDF generation; Mongoose; dotenv

# Operations
- Audit logs + RBAC required
TXT
run_one "JetCrewOps" "$WP_DIR/JetCrewOps.txt"

# 5) TailWatch
cat > "$WP_DIR/TailWatch.txt" <<'TXT'
# Summary
TailWatch provides live aircraft tracking + trip timeline sharing for VIP guests and internal ops.

# Product
- MVP: track tail number, share ETA link, notifications, FBO info
- Roles: Passenger, Concierge, Operator
- Requirements: privacy controls; share links

# Infrastructure
Frontend: iOS + web share pages
Backend: Node/Express
Database: MongoDB
Packages: caching; dotenv

# Operations
- Provider adapters, rate limits, retries
TXT
run_one "TailWatch" "$WP_DIR/TailWatch.txt"

# 6) JetBids
cat > "$WP_DIR/JetBids.txt" <<'TXT'
# Summary
JetBids runs a reverse-auction for charter quotes: user posts trip, operators bid, user selects.

# Product
- MVP: trip request form, quote board, compare bids, book
- Roles: User, Operator, Admin
- Requirements: quote normalization + transparency

# Infrastructure
Frontend: iOS
Backend: Node/Express
Database: MongoDB
Packages: Stripe; Mongoose; dotenv

# Sales
- Onboard operators with dashboards
TXT
run_one "JetBids" "$WP_DIR/JetBids.txt"

# 7) FBOFinderPro
cat > "$WP_DIR/FBOFinderPro.txt" <<'TXT'
# Summary
FBO Finder Pro ranks FBOs by fees, fuel, amenities, and reviews, with recommendations per aircraft.

# Product
- MVP: search by airport, compare FBO costs, save favorites
- Roles: Pilot, Ops, Owner
- Requirements: crowdsourced updates + moderation

# Infrastructure
Frontend: iOS
Backend: Node/Express
Database: MongoDB
Packages: moderation tools; dotenv
TXT
run_one "FBOFinderPro" "$WP_DIR/FBOFinderPro.txt"

# 8) JetSeatConcierge
cat > "$WP_DIR/JetSeatConcierge.txt" <<'TXT'
# Summary
JetSeat Concierge connects jet travelers with last-mile luxury ground transport + catering + hotel coordination.

# Product
- MVP: itinerary -> recommended vendors -> booking requests
- Roles: Traveler, Concierge Vendor, Admin
- Requirements: vendor onboarding + service guarantees

# Finance
- Revenue: commission per booking + vendor subscription
TXT
run_one "JetSeatConcierge" "$WP_DIR/JetSeatConcierge.txt"

# 9) WingShareClub
cat > "$WP_DIR/WingShareClub.txt" <<'TXT'
# Summary
WingShare Club manages jet membership programs: credits, perks, blackout dates, upgrades, referrals.

# Product
- MVP: membership wallet, booking requests, credit accounting
- Roles: Member, Club Admin
- Requirements: credit ledger + disputes

# Finance
- Revenue: membership dues + upgrade fees
TXT
run_one "WingShareClub" "$WP_DIR/WingShareClub.txt"

# 10) JetDocsVault
cat > "$WP_DIR/JetDocsVault.txt" <<'TXT'
# Summary
JetDocs Vault is a secure compliance document system for aircraft: certificates, maintenance logs, insurance, pilot docs.

# Product
- MVP: upload + tag docs, expiry alerts, share read-only links
- Roles: Owner, Operator, Broker
- Requirements: secure sharing, expirations, audit trails

# Infrastructure
Frontend: iOS + web
Backend: Node/Express
Database: MongoDB
Packages: encryption; storage; dotenv
TXT
run_one "JetDocsVault" "$WP_DIR/JetDocsVault.txt"

echo ""
echo "✅ Done. Outputs saved in:"
echo "   $OUT_DIR"

#!/bin/bash
# Download the SEC Financial Statement Data Sets (6 GB), the Financial Statement
# and Notes Data Sets (26 GB), and the SEC ticker list. The SEC requires a name
# and an email address, which the script asks for unless SEC_USER_AGENT is set.
#
# Usage: bash download_sec_files.sh <target folder>
# Finished files are skipped, so the script can be restarted at any time.
set -u
TARGET="${1:?Give a target folder}"
if [ -z "${SEC_USER_AGENT:-}" ]; then
  read -r -p "Your name and email address for the SEC: " SEC_USER_AGENT
fi
if [[ ! "$SEC_USER_AGENT" =~ .+\ .+@.+\..+ ]]; then
  echo "Please give a name and an email address, separated by a space."; exit 1
fi
SEC="${SEC_URL:-https://www.sec.gov/files}"
STATEMENTS="$SEC/dera/data/financial-statement-data-sets"
NOTES="$SEC/dera/data/financial-statement-notes-data-sets"
mkdir -p "$TARGET/statements" "$TARGET/notes"

# Dropped connections continue where they stopped, up to ten times
fetch() {
  local url="$1" file="$2" try code
  if [ -f "$file" ]; then echo "have $(basename "$file")"; return 0; fi
  for try in 1 2 3 4 5 6 7 8 9 10; do
    curl -sSf --http1.1 --connect-timeout 30 --speed-limit 1000 --speed-time 60 \
      -C - -A "$SEC_USER_AGENT" -o "$file.part" "$url"
    code=$?
    if [ "$code" = 0 ]; then
      if [[ "$file" == *.zip ]] && ! unzip -tq "$file.part" >/dev/null; then
        rm -f "$file.part"; continue
      fi
      mv "$file.part" "$file"; echo "ok   $(basename "$file")"; sleep 1; return 0
    fi
    # 22: the SEC refused the request, so more requests do not help
    if [ "$code" = 22 ]; then
      echo "The SEC refused $url. Check your name and email address."; exit 1
    fi
    # 33: the server cannot continue a download
    if [ "$code" = 33 ]; then rm -f "$file.part"; fi
    sleep "${RETRY_WAIT:-5}"
  done
  echo "FAIL $(basename "$file")"; failed=1
}

failed=0
# Almost all firms tag their statements from the third quarter of 2011
quarters=(2011q3 2011q4)
for y in {2012..2025}; do quarters+=("${y}q1" "${y}q2" "${y}q3" "${y}q4"); done
quarters+=(2026q1 2026q2 2026q3)
for q in "${quarters[@]}"; do fetch "$STATEMENTS/$q.zip" "$TARGET/statements/$q.zip"; done

# The notes are monthly from October 2025
periods=()
for q in "${quarters[@]}"; do [[ "$q" < "2025q4" ]] && periods+=("$q"); done
periods+=(2025_10 2025_11 2025_12)
for m in 01 02 03 04 05 06 07 08 09; do periods+=("2026_$m"); done
for p in "${periods[@]}"; do
  fetch "$NOTES/${p}_notes.zip" "$TARGET/notes/${p}_notes.zip"
done
fetch "$SEC/company_tickers_exchange.json" "$TARGET/company_tickers_exchange.json"

if [ "$failed" = 0 ]; then echo "DONE"; else echo "FINISHED WITH ERRORS"; exit 1; fi

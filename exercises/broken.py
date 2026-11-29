# Day 2, Block 5: debugging exercise
#
# This script has 4 bugs. Three of them crash; one gives the wrong answer
# without crashing.
#
# How to work:
#   1. Run it:  python exercises/broken.py
#   2. Read the traceback from the BOTTOM up: the last line says what went
#      wrong, the lines above it say where.
#   3. Fix only that bug, run again, repeat.
#   4. When it stops crashing, compare the output with the expected output
#      below. If a number is wrong, find out why.
# For each bug, be ready to explain what the error message meant.
#
# Expected output:
# 2023: contributed $3,000 of $6,500
# 2024: contributed $7,000 of $7,000
# 2025: contributed $2,500 of $7,000
# Most recent contribution: 2025 ($2,500)
# Total room 2023 to 2026: $27,500
# Contributed: $12,500
# Room left: $15,000

# Annual TFSA dollar limits (illustrative)
LIMITS = {2023: 6500, 2024: 7000, 2025: 7000, 2026: 7000}

# Contributions as they would come out of csv.DictReader: every value is a string
CONTRIBUTIONS = [
    {"year": "2023", "amount": "3000"},
    {"year": "2024", "amount": "7000"},
    {"year": "2025", "amount": "2500"},
]


def room_for_years(start_year: int, end_year: int) -> int:
    """Total room from start_year to end_year, both included."""
    total = 0
    for year in range(start_year, end_year):
        total += LIMITS[year]
    return total


def total_contributed(contributions: list[dict[str, str]]) -> int:
    total = 0
    for row in contributions:
        total += row["amount"]
    return total


def main() -> None:
    for row in CONTRIBUTIONS:
        limit = LIMITS[row["year"]]
        amount = int(row["amount"])
        print(f"{row['year']}: contributed ${amount:,} of ${limit:,}")

    latest = CONTRIBUTIONS[len(CONTRIBUTIONS)]
    print(f"Most recent contribution: {latest['year']} (${int(latest['amount']):,})")

    room = room_for_years(2023, 2026)
    contributed = total_contributed(CONTRIBUTIONS)
    print(f"Total room 2023 to 2026: ${room:,}")
    print(f"Contributed: ${contributed:,}")
    print(f"Room left: ${room - contributed:,}")


if __name__ == "__main__":
    main()

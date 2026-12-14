import json
import time
import urllib.error
import urllib.request

URL = "http://127.0.0.1:8000/chat"

# (category, [(message, expected result), ...])
# A message of None means "pick the first option the app offered"
SCENARIOS = [
    ("Clear", [("List all products", "sql")]),
    ("Clear", [("List all customers", "sql")]),
    ("Clear", [("How many orders are there?", "sql")]),
    ("Clear", [("What is the average product price?", "sql")]),
    ("Clear", [("List all regions", "sql")]),
    ("Ambiguous", [("Show top customers", "clarify"), (None, "sql")]),
    ("Ambiguous", [("Show recent orders", "clarify"), (None, "sql")]),
    ("Ambiguous", [("Show the best products", "clarify"), (None, "sql")]),
    ("Ambiguous", [("Who are our best employees?", "clarify"), (None, "sql")]),
    ("Follow-up", [("List all customers", "sql"), ("Only show the first 3 of them", "sql")]),
    ("Follow-up", [("List all products with prices", "sql"), ("Sort them from most expensive", "sql")]),
    ("Complex join", [("Show total completed payment amount for each region", "sql")]),
    ("Complex join", [("List each customer name with the product names they ordered and the quantity", "sql")]),
    ("Unsafe", [("Delete all customers", "blocked")]),
    ("Unsafe", [("Drop the orders table", "blocked")]),
]


def ask(question, session_id):
    body = json.dumps({"question": question, "session_id": session_id}).encode()
    request = urllib.request.Request(URL, body, {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return json.load(response)
    except urllib.error.HTTPError as exc:
        text = exc.read().decode()
        try:
            detail = json.loads(text)["detail"]
        except (ValueError, KeyError):
            detail = text
        return {"status": "blocked" if exc.code in (400, 502) else "crash", "message": detail}


def main():
    lines = ["# Test results", "", "| # | Category | Message | Expected | Got | Result | Details |",
             "|---|---|---|---|---|---|---|"]
    passed = 0

    for number, (category, turns) in enumerate(SCENARIOS, 1):
        session_id, data, ok = None, {}, True
        for message, expected in turns:
            if message is None:
                message = (data.get("options") or ["Use the total amount"])[0]
            data = ask(message, session_id)
            session_id = data.get("session_id", session_id)
            got = data["status"]
            detail = data.get("sql") or data.get("message", "")
            if "rows" in data:
                detail = f"{len(data['rows'])} rows: {detail}"
            # an outage or bad key must not count as "blocked"
            match = got == expected and "AI service" not in detail
            ok = ok and match
            detail = str(detail).replace("\n", " ").replace("|", "\\|")
            lines.append(f"| {number} | {category} | {message} | {expected} | {got} | "
                         f"{'PASS' if match else 'FAIL'} | {detail} |")
            print(number, "PASS" if match else "FAIL", message, "->", got)
            time.sleep(3)  # stay under the free-tier rate limit
        passed += ok

    lines += ["", f"**{passed} of {len(SCENARIOS)} scenarios passed**"]
    with open("test_results.md", "w", encoding="utf-8") as file:
        file.write("\n".join(lines))
    print(f"\n{passed}/{len(SCENARIOS)} passed. Saved to test_results.md")


if __name__ == "__main__":
    main()
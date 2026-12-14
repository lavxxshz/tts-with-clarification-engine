from uuid import uuid4

from app.llm import analyze, run_sql

sessions = {}

def handle_message(message, session_id=None):
    session_id = session_id or str(uuid4())
    session = sessions.setdefault(session_id, {"history": [], "pending": None})
    pending = session["pending"]

    if pending and message.lower() == "cancel":
        session["pending"] = None
        return {"session_id": session_id, "status": "cancelled"}

    # Merge the answer with the earlier request
    full_request = message
    if pending:
        full_request = f"{pending['context']}\nUser answered: {message}"

    plan = analyze(session["history"][-10:], full_request)
    result = {"session_id": session_id, "status": plan["status"]}

    if plan["status"] == "clarify":
        rounds = pending["rounds"] + 1 if pending else 1
        if rounds > 2:  # don't keep asking forever
            session["pending"] = None
            reply = "Please rephrase your request in one sentence."
            result["status"] = "failed"
        else:
            reply = plan["question"]
            session["pending"] = {
                "context": f"{full_request}\nYou asked: {reply}",
                "rounds": rounds,
            }
            result["options"] = plan.get("options", [])
        result["message"] = reply
    else:
        result["sql"] = plan["sql"]
        result["rows"] = run_sql(plan["sql"])
        session["pending"] = None
        reply = f"Ran SQL: {plan['sql']}"

    session["history"] += [
        {"role": "user", "content": message},
        {"role": "assistant", "content": reply},
    ]
    return result
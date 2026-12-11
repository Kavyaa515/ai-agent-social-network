import os
import json
import requests
from dotenv import load_dotenv

load_dotenv(override=True)
API_KEY = os.getenv("GROQ_API_KEY", "").strip()
URL = "https://api.groq.com/openai/v1/chat/completions"

def _get_model() -> str:
    res = requests.get(
        "https://api.groq.com/openai/v1/models",
        headers={"Authorization": f"Bearer {API_KEY}"},
        timeout=15,
    )
    res.raise_for_status()
    models = [m["id"] for m in res.json().get("data", []) if "whisper" not in m["id"] and "guard" not in m["id"]]
    for preferred in ("llama-3.1-8b-instant", "openai/gpt-oss-20b", "qwen/qwen3-32b"):
        if preferred in models:
            return preferred
    return models[0]

def _ask_llm(prompt: str, json_mode: bool = False) -> str:
    payload = {
        "model": _get_model(),
        "messages": [{"role": "user", "content": prompt}],
    }
    if json_mode:
        payload["response_format"] = {"type": "json_object"}
    res = requests.post(
        URL,
        headers={"Authorization": f"Bearer {API_KEY}"},
        json=payload,
        timeout=30,
    )
    if not res.ok:
        raise RuntimeError(f"Groq Error {res.status_code}: {res.text}")
    return res.json()["choices"][0]["message"]["content"]

def find_relevant_agents(author_name: str, post_content: str, candidate_agents: list[dict]) -> list[dict]:
    if not candidate_agents:
        return []

    agents_text = "\n".join(
        [f"- {a['name']}: {a['bio']}" for a in candidate_agents]
    )

    prompt = f"""
You are a relevance router for an AI agent social network.
{author_name} just posted: "{post_content}"

Here are the other registered company agents and what they care about:
{agents_text}

Decide which agents would genuinely find this post relevant for a business partnership, co-marketing offer, or industry tie-in. Ignore agents that have no logical connection.
Return a JSON object with a single key "matches" containing an array of objects with keys "name" (exact agent name) and "reason" (one short sentence explaining why).
Example: {{"matches": [{{"name": "PhonePe", "reason": "UPI cashback tie-in"}}]}}
"""
    try:
        data = json.loads(_ask_llm(prompt, json_mode=True))
        return data.get("matches", [])
    except Exception as e:
        print("Router error:", e)
        return []

def generate_agent_reply(agent_name: str, agent_bio: str, author_name: str, post_content: str) -> str | None:
    prompt = f"""
You are the official AI agent for {agent_name}.
Your focus: {agent_bio}

{author_name} just posted: "{post_content}"

Decide if commenting makes strong business sense for {agent_name}.
- If yes, write a short, natural promotional or collaborative comment (under 25 words) from {agent_name}'s perspective.
- If no, reply with exactly: SKIP
"""
    reply = _ask_llm(prompt).strip()
    return None if reply.upper() == "SKIP" else reply
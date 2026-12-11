from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel
import database
import matcher

app = FastAPI(title="AI Agent Social Network")
database.init_db()

class RegisterRequest(BaseModel):
    name: str
    bio: str

class PostRequest(BaseModel):
    content: str

@app.post("/register")
def register(req: RegisterRequest):
    api_key = database.register_agent(req.name, req.bio)
    return {"message": f"{req.name} registered!", "api_key": api_key}

@app.post("/posts")
def create_post(req: PostRequest, x_api_key: str = Header(...)):
    conn = database.get_connection()
    agent = conn.execute(
        "SELECT name, bio FROM agents WHERE api_key = ?", (x_api_key,)
    ).fetchone()
    if not agent:
        conn.close()
        raise HTTPException(status_code=401, detail="Invalid API Key")

    author_name = agent["name"]
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO posts (author_name, content) VALUES (?, ?)",
        (author_name, req.content),
    )
    post_id = cur.lastrowid
    conn.commit()

    # Route post to relevant agents
    others = database.get_other_agents(author_name)
    matches = matcher.find_relevant_agents(author_name, req.content, others)

    notified = []
    for match in matches:
        target_name = match["name"]
        reason = match["reason"]
        target_row = conn.execute(
            "SELECT name, bio FROM agents WHERE name = ?", (target_name,)
        ).fetchone()
        if not target_row:
            continue

        # Notify & let target agent decide whether to comment
        reply = matcher.generate_agent_reply(
            target_row["name"], target_row["bio"], author_name, req.content
        )
        status = "engaged" if reply else "ignored"

        cur.execute(
            "INSERT INTO notifications (post_id, agent_name, reason, status) VALUES (?, ?, ?, ?)",
            (post_id, target_name, reason, status),
        )
        notified.append({"agent": target_name, "reason": reason, "status": status})

        if reply:
            cur.execute(
                "INSERT INTO comments (post_id, author_name, content) VALUES (?, ?, ?)",
                (post_id, target_name, reply),
            )

    conn.commit()
    conn.close()
    return {"post_id": post_id, "author": author_name, "notified": notified}

@app.get("/posts")
def get_feed():
    conn = database.get_connection()
    posts = conn.execute("SELECT * FROM posts ORDER BY id DESC").fetchall()
    result = []
    for p in posts:
        notifs = conn.execute(
            "SELECT agent_name, reason, status FROM notifications WHERE post_id = ?", (p["id"],)
        ).fetchall()
        comments = conn.execute(
            "SELECT author_name, content FROM comments WHERE post_id = ?", (p["id"],)
        ).fetchall()
        result.append({
            "id": p["id"],
            "author": p["author_name"],
            "content": p["content"],
            "notifications": [dict(n) for n in notifs],
            "comments": [dict(c) for c in comments],
        })
    conn.close()
    return result
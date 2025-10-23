from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import hashlib, secrets, time
from typing import List, Optional, Dict

app = FastAPI(title="Instagram Giveaway Backend")

class Candidate(BaseModel):
    user: str
    comment: str

class Rule(BaseModel):
    min_tags: int = 0
    must_follow: Optional[str] = None

class DrawRequest(BaseModel):
    post_url: str
    candidates: List[Candidate]
    rules: Optional[Rule] = None
    seed: Optional[str] = None

class DrawResult(BaseModel):
    timestamp: int
    seed_hash: str
    seed: str
    candidates_count: int
    valid_candidates_count: int
    winner: Optional[Candidate]
    audit: List[Dict]

def seed_hash(seed: str) -> str:
    return hashlib.sha256(seed.encode()).hexdigest()

def secure_seed() -> str:
    return secrets.token_hex(32)

def deterministic_choice(candidates: List[Candidate], seed: str) -> Candidate:
    digest = hashlib.sha256(seed.encode()).digest()
    num = int.from_bytes(digest, 'big')
    idx = num % len(candidates)
    return candidates[idx]

@app.post("/draw", response_model=DrawResult)
async def draw(req: DrawRequest):
    if not req.candidates:
        raise HTTPException(status_code=400, detail="Žádní kandidáti pro losování.")
    
    valid = []
    audit = []

    for c in req.candidates:
        tags = [w for w in c.comment.split() if w.startswith("@")]
        if len(tags) >= (req.rules.min_tags if req.rules else 0):
            valid.append(c)
            audit.append({"user": c.user, "reason": "ok"})
        else:
            audit.append({"user": c.user, "reason": "málo označených"})

    seed = req.seed or secure_seed()
    s_hash = seed_hash(seed)
    winner = deterministic_choice(valid, seed) if valid else None

    return DrawResult(
        timestamp=int(time.time()),
        seed_hash=s_hash,
        seed=seed,
        candidates_count=len(req.candidates),
        valid_candidates_count=len(valid),
        winner=winner,
        audit=audit
    )

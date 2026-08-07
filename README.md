# ChainVote — Blockchain-Based Voting System

A working Flask web app that implements a real (if simplified) blockchain from
scratch — SHA-256 hashing, proof-of-work mining, and chain validation — to
record and tally votes in a tamper-evident way.

## Features

- **Custom blockchain engine** (`blockchain.py`) — no external blockchain
  library needed; every mechanic (hashing, linking, proof-of-work, validation)
  is implemented from first principles so you can explain exactly how it works.
- **Proof-of-Work mining** — each block must be mined (nonce search) until its
  hash starts with `000`, making retroactive tampering computationally costly.
- **One vote per voter ID**, enforced both by the registry and by the chain.
- **Chain explorer** — inspect every block, its hash, previous hash, and votes.
- **Integrity validation** — `/validate` walks the chain and verifies hash
  linkage + proof-of-work on every block.
- **Tamper demo** — an admin-only endpoint lets you edit a mined block directly
  (bypassing proof-of-work) so you can then run validation and *watch it get
  caught*. Great for a viva/demo.
- **JSON persistence** — the chain and voter registry survive app restarts
  (stored in `data/chain.json` and `data/voters.json`).

## Project Structure

```
blockchain_voting/
├── app.py                # Flask routes
├── blockchain.py         # Block + Blockchain classes (core logic)
├── voters.py              # Voter registry (separate from the chain)
├── requirements.txt
├── data/                  # Auto-created: chain.json, voters.json
├── static/
│   └── style.css
└── templates/
    ├── base.html
    ├── index.html
    ├── vote.html
    ├── results.html
    ├── chain.html
    └── admin.html
```

## Setup

```bash
cd blockchain_voting
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Visit **http://127.0.0.1:5000**.

## How to demo it end-to-end

1. Go to **Admin** → register a couple of voter IDs (e.g. `V1001`, `V1002`).
2. Go to **Vote** → cast a vote with `V1001`. It's queued, mined into a new
   block immediately, and you're redirected to **Results**.
3. Try voting again with `V1001` — it will be rejected (already voted).
4. Open **Chain Explorer** to see the mined block: index, hash, previous hash,
   nonce, and the vote(s) it contains.
5. Click **Validate Chain Integrity** — should report the chain is valid.
6. Back in **Admin**, use the **Tamper Demo** to edit a block's vote directly.
7. Run **Validate** again — it will now report exactly which block was
   tampered with, because its stored hash no longer matches its recomputed
   hash. This is the core value proposition of a blockchain: tampering is
   *detectable*, even if it isn't magically *prevented*.

## Design notes / talking points

- **Why batch votes into blocks instead of one block per vote?** Mirrors how
  real blockchains batch transactions, and makes the mining cost meaningful
  (though here we mine immediately after each vote for demo simplicity — see
  "Extending" below for a batching alternative).
- **Why proof-of-work?** It's the simplest classic mechanism to make history
  rewriting expensive: an attacker who edits an old block must also
  re-mine every block after it.
- **What this system does *not* do:** it doesn't provide voter anonymity,
  Sybil resistance, or decentralization (there's a single Flask process, not
  a peer-to-peer network). Framing it honestly as "an educational
  tamper-evident ledger" rather than "a production e-voting system" is the
  right call in a report or viva.

## Ideas for extending it

- Batch multiple votes and mine on a timer or a "close polling" admin action,
  instead of mining after every single vote.
- Add digital signatures (`cryptography` / RSA) so each vote is signed by the
  voter's private key, and the block verifies the signature — this adds
  authenticity on top of the chain's tamper-evidence.
- Run multiple Flask instances with a shared chain and a basic consensus rule
  (longest valid chain wins) to demonstrate decentralization.
- Swap JSON persistence for SQLite for concurrent-write safety.

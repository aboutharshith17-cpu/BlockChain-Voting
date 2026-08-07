"""
blockchain.py
--------------
A lightweight, dependency-free blockchain implementation purpose-built
for a voting system. Each block stores a batch of vote transactions.

Core concepts implemented:
  - SHA-256 hashed, tamper-evident blocks
  - Proof-of-Work (adjustable difficulty) to make retroactive tampering costly
  - Chain validation (hash links + proof-of-work + vote integrity)
  - Simple persistence to a JSON file so the chain survives app restarts
"""

import hashlib
import json
import time
import os

CHAIN_FILE = os.path.join(os.path.dirname(__file__), "data", "chain.json")
VOTERS_FILE = os.path.join(os.path.dirname(__file__), "data", "voters.json")


class Block:
    def __init__(self, index, timestamp, votes, previous_hash, nonce=0, block_hash=None):
        self.index = index
        self.timestamp = timestamp
        self.votes = votes  # list of vote dicts: {voter_id, candidate, timestamp}
        self.previous_hash = previous_hash
        self.nonce = nonce
        self.hash = block_hash or self.compute_hash()

    def compute_hash(self):
        block_string = json.dumps(
            {
                "index": self.index,
                "timestamp": self.timestamp,
                "votes": self.votes,
                "previous_hash": self.previous_hash,
                "nonce": self.nonce,
            },
            sort_keys=True,
        ).encode()
        return hashlib.sha256(block_string).hexdigest()

    def to_dict(self):
        return {
            "index": self.index,
            "timestamp": self.timestamp,
            "votes": self.votes,
            "previous_hash": self.previous_hash,
            "nonce": self.nonce,
            "hash": self.hash,
        }

    @staticmethod
    def from_dict(d):
        return Block(
            d["index"], d["timestamp"], d["votes"], d["previous_hash"],
            d["nonce"], d["hash"],
        )


class Blockchain:
    DIFFICULTY = 3  # number of leading zeros required in a valid block hash

    def __init__(self):
        self.chain = []
        self.pending_votes = []
        self.voted_ids = set()
        os.makedirs(os.path.dirname(CHAIN_FILE), exist_ok=True)
        self._load()
        if not self.chain:
            self._create_genesis_block()
            self._save()

    # ------------------------------------------------------------------ #
    # Core chain operations
    # ------------------------------------------------------------------ #
    def _create_genesis_block(self):
        genesis = Block(0, time.time(), [], "0")
        genesis.hash = genesis.compute_hash()
        self.chain.append(genesis)

    @property
    def last_block(self):
        return self.chain[-1]

    def proof_of_work(self, block):
        block.nonce = 0
        computed_hash = block.compute_hash()
        target = "0" * self.DIFFICULTY
        while not computed_hash.startswith(target):
            block.nonce += 1
            computed_hash = block.compute_hash()
        return computed_hash

    def add_vote(self, voter_id, candidate):
        """Queue a vote transaction. Returns (success, message)."""
        if voter_id in self.voted_ids:
            return False, "This voter ID has already voted."
        vote = {
            "voter_id": voter_id,
            "candidate": candidate,
            "timestamp": time.time(),
        }
        self.pending_votes.append(vote)
        self.voted_ids.add(voter_id)
        return True, "Vote accepted and queued for mining."

    def mine_pending_votes(self):
        """Mine a new block containing all pending votes. Returns the block or None."""
        if not self.pending_votes:
            return None
        new_block = Block(
            index=self.last_block.index + 1,
            timestamp=time.time(),
            votes=self.pending_votes,
            previous_hash=self.last_block.hash,
        )
        new_block.hash = self.proof_of_work(new_block)
        self.chain.append(new_block)
        self.pending_votes = []
        self._save()
        return new_block

    def is_chain_valid(self):
        """Validate hash linkage, proof-of-work, and detect tampering."""
        target = "0" * self.DIFFICULTY
        for i in range(1, len(self.chain)):
            current = self.chain[i]
            previous = self.chain[i - 1]

            if current.hash != current.compute_hash():
                return False, f"Block {current.index} data has been tampered with."
            if current.previous_hash != previous.hash:
                return False, f"Block {current.index} is not linked correctly to block {previous.index}."
            if i > 0 and not current.hash.startswith(target):
                return False, f"Block {current.index} has invalid proof-of-work."
        return True, "Blockchain is valid."

    def tally_votes(self):
        """Count votes for every candidate across the whole chain."""
        tally = {}
        for block in self.chain:
            for vote in block.votes:
                tally[vote["candidate"]] = tally.get(vote["candidate"], 0) + 1
        return tally

    def total_votes_cast(self):
        return sum(len(block.votes) for block in self.chain)

    # ------------------------------------------------------------------ #
    # Persistence
    # ------------------------------------------------------------------ #
    def _save(self):
        with open(CHAIN_FILE, "w") as f:
            json.dump([b.to_dict() for b in self.chain], f, indent=2)

    def _load(self):
        if os.path.exists(CHAIN_FILE):
            try:
                with open(CHAIN_FILE) as f:
                    data = json.load(f)
                self.chain = [Block.from_dict(b) for b in data]
                for block in self.chain:
                    for vote in block.votes:
                        self.voted_ids.add(vote["voter_id"])
            except (json.JSONDecodeError, KeyError):
                self.chain = []

    def tamper_block(self, index, candidate_name):
        """DEMO ONLY: maliciously edit a mined block's first vote without
        recomputing its hash, so is_chain_valid() can demonstrate detection."""
        for block in self.chain:
            if block.index == index and block.votes:
                block.votes[0]["candidate"] = candidate_name
                self._save()
                return True
        return False

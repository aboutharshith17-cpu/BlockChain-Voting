"""
voters.py
---------
Simple voter registry (separate from the blockchain itself).
In a real system this would be backed by an authenticated identity
provider; here it's a JSON file mapping voter_id -> name.
"""

import json
import os

VOTERS_FILE = os.path.join(os.path.dirname(__file__), "data", "voters.json")


def _load():
    if os.path.exists(VOTERS_FILE):
        try:
            with open(VOTERS_FILE) as f:
                return json.load(f)
        except json.JSONDecodeError:
            return {}
    return {}


def _save(voters):
    os.makedirs(os.path.dirname(VOTERS_FILE), exist_ok=True)
    with open(VOTERS_FILE, "w") as f:
        json.dump(voters, f, indent=2)


def register_voter(voter_id, name):
    voters = _load()
    if voter_id in voters:
        return False, "Voter ID already registered."
    voters[voter_id] = {"name": name}
    _save(voters)
    return True, "Voter registered successfully."


def is_registered(voter_id):
    return voter_id in _load()


def get_voter(voter_id):
    return _load().get(voter_id)


def all_voters():
    return _load()

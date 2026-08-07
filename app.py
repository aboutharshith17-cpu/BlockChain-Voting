"""
app.py
------
Flask front-end for the blockchain voting system.

Routes:
  GET  /                 Home / candidate overview
  GET  /vote              Voting form
  POST /vote              Submit a vote (queued, then mined immediately)
  GET  /results           Live tally read from the blockchain
  GET  /chain              Full block-by-block explorer
  GET  /validate           Runs chain integrity validation
  GET  /admin              Admin panel: register voters, list voters
  POST /admin/register      Register a new voter
  POST /admin/tamper        DEMO: tamper with a block to prove validation works
"""

from flask import Flask, render_template, request, redirect, url_for, flash

from blockchain import Blockchain
import voters as voter_registry

app = Flask(__name__)
app.secret_key = "dev-secret-key-change-in-production"

CANDIDATES = ["Alice Johnson", "Brian Kumar", "Chidi Okafor", "Diya Sharma"]

chain = Blockchain()


@app.route("/")
def index():
    return render_template(
        "index.html",
        candidates=CANDIDATES,
        blocks_count=len(chain.chain),
        total_votes=chain.total_votes_cast(),
        pending=len(chain.pending_votes),
    )


@app.route("/vote", methods=["GET", "POST"])
def vote():
    if request.method == "POST":
        voter_id = request.form.get("voter_id", "").strip()
        candidate = request.form.get("candidate", "")

        if not voter_id:
            flash("Please enter your voter ID.", "error")
            return redirect(url_for("vote"))

        if not voter_registry.is_registered(voter_id):
            flash("Voter ID not recognized. Please register with the admin first.", "error")
            return redirect(url_for("vote"))

        if candidate not in CANDIDATES:
            flash("Invalid candidate selection.", "error")
            return redirect(url_for("vote"))

        success, message = chain.add_vote(voter_id, candidate)
        if not success:
            flash(message, "error")
            return redirect(url_for("vote"))

        # Mine immediately so the vote is confirmed on-chain right away.
        block = chain.mine_pending_votes()
        flash(f"Vote recorded in block #{block.index}. Thank you!", "success")
        return redirect(url_for("results"))

    return render_template("vote.html", candidates=CANDIDATES)


@app.route("/results")
def results():
    tally = chain.tally_votes()
    ordered = sorted(
        ((c, tally.get(c, 0)) for c in CANDIDATES),
        key=lambda x: x[1],
        reverse=True,
    )
    total = chain.total_votes_cast()
    return render_template("results.html", results=ordered, total=total)


@app.route("/chain")
def view_chain():
    return render_template("chain.html", blocks=chain.chain)


@app.route("/validate")
def validate():
    is_valid, message = chain.is_chain_valid()
    return render_template("chain.html", blocks=chain.chain, validation=(is_valid, message))


@app.route("/admin", methods=["GET"])
def admin():
    return render_template(
        "admin.html",
        voters=voter_registry.all_voters(),
        candidates=CANDIDATES,
        blocks=chain.chain,
    )


@app.route("/admin/register", methods=["POST"])
def admin_register():
    voter_id = request.form.get("voter_id", "").strip()
    name = request.form.get("name", "").strip()
    if not voter_id or not name:
        flash("Voter ID and name are both required.", "error")
    else:
        success, message = voter_registry.register_voter(voter_id, name)
        flash(message, "success" if success else "error")
    return redirect(url_for("admin"))


@app.route("/admin/tamper", methods=["POST"])
def admin_tamper():
    """Educational endpoint: shows what happens to chain validity if a
    block's contents are altered after the fact without redoing PoW."""
    index = int(request.form.get("block_index"))
    fake_candidate = request.form.get("fake_candidate")
    ok = chain.tamper_block(index, fake_candidate)
    if ok:
        flash(f"Block #{index} was tampered with. Run /validate to see it detected.", "error")
    else:
        flash("Could not tamper with that block (no votes in it).", "error")
    return redirect(url_for("admin"))


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)

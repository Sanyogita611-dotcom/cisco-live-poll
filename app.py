import os
import threading
from flask import Flask, Response, jsonify, request

app = Flask(__name__)
lock = threading.Lock()

ADMIN_PIN = os.environ.get("ADMIN_PIN", "2026")

QUESTIONS = [
    {
        "id": "q1",
        "topic": "Architecture: Switch vs Router IP",
        "question": "You need to configure a 24-port Layer 2 Switch and a Router. How many IP addresses must you assign for basic operation?",
        "options": [
            "24 IPs on the Switch (one per port), 1 IP on the Router",
            "1 IP on the Switch (Vlan 1), and 1 unique IP per active Router port",
            "1 IP on both devices (Vlan 1)",
            "No IPs are needed on either device",
        ],
        "correct": 1,
        "theory_en": "A Layer 2 switch forwards traffic by MAC address, so physical ports stay unassigned—only interface Vlan 1 (192.168.16.26) gets 1 management IP. A Router connects separate Layer 3 networks, so every active port (Gi0/0/0-3, 20, 22) needs its own subnet IP.",
        "theory_mr": "स्विच MAC address वर काम करतो, म्हणून फक्त Vlan 1 ला एक मॅनेजमेंट IP (192.168.16.26) लागतो. राउटर वेगवेगळ्या नेटवर्क्सना जोडतो, म्हणून प्रत्येक वापरल्या जाणाऱ्या पोर्टला वेगळा IP द्यावा लागतो.",
    },
    {
        "id": "q2",
        "topic": "Switch Layer 3 Port (no switchport)",
        "question": "When you type 'ip address 192.168.2.5 255.255.255.0' directly on switch port Te1/0/27, the CLI rejects it. Why?",
        "options": [
            "10G ports cannot have IP addresses",
            "The port is in Layer 2 mode by default; you must run 'no switchport' first",
            "You must run 'no shutdown' before assigning an IP",
            "You must change the subnet mask to /30",
        ],
        "correct": 1,
        "theory_en": "By default, Catalyst switch ports act as Layer 2 bridge ports. Running 'no switchport' converts that physical port into a Layer 3 routed interface so it can hold an IP address.",
        "theory_mr": "डिफॉल्टनुसार स्विचचे पोर्ट्स Layer 2 असतात. पोर्टला थेट IP देण्यासाठी आधी 'no switchport' कमांड वापरून त्याला Layer 3 मोडवर आणावे लागते.",
    },
    {
        "id": "q3",
        "topic": "Router Port Stuck down/down",
        "question": "On the ASR-920 Router, you assigned 192.168.2.1 to Gi0/0/2 and ran 'no shutdown', yet 'show ip interface brief' still shows down/down. What fixes it?",
        "options": [
            "Reboot the router immediately",
            "Reset link negotiation ('no negotiation auto' -> 'negotiation auto') + 'no shutdown'",
            "Delete the IP and put it on Vlan 1",
            "Run 'erase disk0:'",
        ],
        "correct": 1,
        "theory_en": "Assigning an IP alone does not bring up the physical link. On ASR-920 Ethernet ports, toggling 'no negotiation auto' then 'negotiation auto' and 'no shutdown' restarts link negotiation with the connected device.",
        "theory_mr": "फक्त IP दिल्याने पोर्ट चालू होत नाही. केबल जोडलेली असतानाही पोर्ट down दिसत असल्यास 'negotiation auto' आणि 'no shutdown' वापरून पोर्ट up/up करावा लागतो.",
    },
    {
        "id": "q4",
        "topic": "Firewall Boot & 503 Error",
        "question": "Right after setting 192.168.16.60 on the Firepower firewall and opening https://192.168.16.60, the browser shows '503 Service Unavailable'. What should you do?",
        "options": [
            "Unplug the power cable and reboot the firewall",
            "Run 'factory-reset' from ROMMON",
            "Wait up to 10 minutes without rebooting and refresh the browser",
            "Change your laptop IP to 1.1.1.2",
        ],
        "correct": 2,
        "theory_en": "503 means the FDM web service is still initializing in the background after boot/IP setup. Never reboot during this window—wait up to 10 minutes and refresh. (1.1.1.2 is only for ROMMON TFTP reimaging.)",
        "theory_mr": "सुरुवातीला 503 Service Unavailable आल्यास फायरवॉल रीस्टार्ट करू नका—बॅकग्राउंडला FDM सेवा सुरू होण्यासाठी १० मिनिटे लागतात; नंतर पेज रिफ्रेश करा.",
    },
    {
        "id": "q5",
        "topic": "Firewall ROMMON TFTP (1.1.1.2)",
        "question": "During Firewall ROMMON reimaging (tftpdnld), why do we temporarily set the Laptop IP to 1.1.1.2 instead of 192.168.16.x?",
        "options": [
            "1.1.1.2 transfers data faster than 192.168.16.x",
            "In ROMMON recovery, the firewall has no OS/config yet and uses 1.1.1.1 on a direct point-to-point subnet with the laptop TFTP server (1.1.1.2)",
            "192.168.16.x only works on switches",
            "1.1.1.2 is required for HTTPS web login",
        ],
        "correct": 1,
        "theory_en": "ROMMON is a pre-OS bootloader (after 'erase disk0:' there is no FTD software or management IP). A direct 1.1.1.1 <-> 1.1.1.2 link (with Laptop Firewall OFF) pulls the boot image from C:\\TFTP-Root.",
        "theory_mr": "ROMMON मध्ये पूर्ण सॉफ्टवेअर नसते, त्यामुळे तात्पुरत्या 1.1.1.1 आणि लॅपटॉप 1.1.1.2 IP द्वारे TFTP सर्व्हरवरून नवीन इमेज फायरवॉलवर घेतली जाते.",
    },
    {
        "id": "q6",
        "topic": "Saving Configs & HA Backups",
        "question": "Which statement is TRUE before leaving a newly configured device or starting a Firewall HA update?",
        "options": [
            "Router and Switch configs save automatically when exiting config mode",
            "You can restore a Primary Firewall backup onto the Secondary Firewall",
            "You must explicitly save ('wr' / 'copy run start'), and Primary & Secondary firewall backups must stay separate",
            "Encrypting the FDM backup file is mandatory for local recovery",
        ],
        "correct": 2,
        "theory_en": "Changes stay in volatile RAM (running-config) until saved to NVRAM (startup-config) with 'wr' or 'copy running-config startup-config'. For Firewalls, always take an unencrypted manual backup and never swap Primary/Secondary files.",
        "theory_mr": "'wr' किंवा 'copy running-config startup-config' न केल्यास पॉवर गेल्यावर सर्व सेटिंग्ज पुसल्या जातात. तसेच Primary आणि Secondary फायरवॉलचे बॅकअप नेहमी वेगळे ठेवावेत.",
    },
]

# votes[voter_id] = { "q1": 1, "q2": 0, ... }
votes = {}


def compute_counts():
    counts = {q["id"]: [0] * len(q["options"]) for q in QUESTIONS}
    for voter_answers in votes.values():
        for qid, opt_idx in voter_answers.items():
            if qid in counts and 0 <= opt_idx < len(counts[qid]):
                counts[qid][opt_idx] += 1
    return counts


VOTER_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Live Network Quiz — Vote</title>
  <style>
    * { box-sizing: border-box; }
    body {
      margin: 0; padding: 16px;
      font-family: system-ui, -apple-system, sans-serif;
      background: #f4f4f4; color: #161616;
      line-height: 1.45;
    }
    .wrap { max-width: 640px; margin: 0 auto; display: grid; gap: 16px; }
    .header {
      background: #161616; color: #ffffff; padding: 16px;
      border-left: 4px solid #0f62fe;
    }
    .header h1 { margin: 0 0 4px 0; font-size: 1.25rem; }
    .header p { margin: 0; font-size: 0.875rem; color: #c6c6c6; }
    .card {
      background: #ffffff; border: 1px solid #e0e0e0; padding: 16px;
      display: grid; gap: 10px;
    }
    .topic {
      font-size: 0.75rem; font-weight: 700; text-transform: uppercase;
      letter-spacing: 0.06em; color: #0f62fe;
    }
    .q-text { margin: 0; font-weight: 600; font-size: 1rem; }
    .opt-btn {
      width: 100%; text-align: left; padding: 12px;
      border: 1px solid #8d8d8d; background: #ffffff; color: #161616;
      font-size: 0.9375rem; cursor: pointer; display: flex; gap: 10px; align-items: flex-start;
    }
    .opt-btn:hover { background: #e8e8e8; }
    .opt-btn.selected {
      background: #d0e2ff; border-color: #0f62fe; border-width: 2px; font-weight: 600;
    }
    .badge {
      display: inline-block; min-width: 24px; height: 24px; line-height: 24px;
      text-align: center; background: #e0e0e0; font-weight: 700; font-size: 0.8rem; flex-shrink: 0;
    }
    .opt-btn.selected .badge { background: #0f62fe; color: #ffffff; }
    .status { font-size: 0.8rem; color: #198038; font-weight: 600; min-height: 1.1em; }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="header">
      <h1>Trainee Live Poll — Switch, Firewall &amp; Router</h1>
      <p>Tap one option for each question. Your votes appear live on the presenter screen.</p>
    </div>
    <div id="questions-root" style="display:grid; gap:14px;">Loading questions...</div>
  </div>
  <script>
    const letters = ["A", "B", "C", "D"];
    let voterId = localStorage.getItem("cisco_poll_voter_id");
    if (!voterId) {
      voterId = "v_" + Math.random().toString(36).slice(2) + "_" + Date.now();
      localStorage.setItem("cisco_poll_voter_id", voterId);
    }
    let myVotes = JSON.parse(localStorage.getItem("cisco_poll_my_votes") || "{}");

    function esc(s) {
      return String(s).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;");
    }

    async function load() {
      const res = await fetch("/api/state");
      const data = await res.json();
      const root = document.getElementById("questions-root");
      root.innerHTML = data.questions.map((q, qi) => `
        <div class="card">
          <div class="topic">Q${qi + 1} // ${esc(q.topic)}</div>
          <p class="q-text">${esc(q.question)}</p>
          <div style="display:grid; gap:8px;">
            ${q.options.map((opt, oi) => `
              <button type="button" class="opt-btn ${myVotes[q.id] === oi ? "selected" : ""}"
                onclick="castVote('${q.id}', ${oi})">
                <span class="badge">${letters[oi]}</span>
                <span>${esc(opt)}</span>
              </button>
            `).join("")}
          </div>
          <div class="status" id="st-${q.id}">${myVotes[q.id] !== undefined ? "Vote recorded (" + letters[myVotes[q.id]] + ")" : ""}</div>
        </div>
      `).join("");
    }

    async function castVote(qid, optIdx) {
      myVotes[qid] = optIdx;
      localStorage.setItem("cisco_poll_my_votes", JSON.stringify(myVotes));
      await load();
      const st = document.getElementById("st-" + qid);
      if (st) st.textContent = "Saving...";
      try {
        const res = await fetch("/api/vote", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ voter_id: voterId, question_id: qid, option: optIdx })
        });
        if (res.ok && st) st.textContent = "Vote recorded (" + letters[optIdx] + ")";
      } catch (e) {
        if (st) st.textContent = "Network error — tap again";
      }
    }

    load();
  </script>
</body>
</html>
"""

PRESENTER_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Presenter Live Poll &amp; Theory Screen</title>
  <script src="https://cdnjs.cloudflare.com/ajax/libs/qrcodejs/1.0.0/qrcode.min.js"></script>
  <style>
    * { box-sizing: border-box; }
    body {
      margin: 0; padding: 20px;
      font-family: system-ui, -apple-system, sans-serif;
      background: #f4f4f4; color: #161616;
    }
    .layout {
      max-width: 1180px; margin: 0 auto;
      display: grid; grid-template-columns: 300px 1fr; gap: 20px; align-items: start;
    }
    @media (max-width: 860px) { .layout { grid-template-columns: 1fr; } }
    .panel { background: #ffffff; border: 1px solid #e0e0e0; padding: 18px; display: grid; gap: 14px; }
    .qr-box { display: flex; justify-content: center; padding: 12px; background: #ffffff; border: 1px solid #e0e0e0; }
    .url-pill {
      font-family: monospace; font-size: 0.85rem; word-break: break-all;
      background: #f4f4f4; padding: 8px; border-left: 3px solid #0f62fe;
    }
    .btn {
      padding: 10px 14px; border: 1px solid #0f62fe; background: #0f62fe; color: #ffffff;
      font-weight: 600; font-size: 0.875rem; cursor: pointer;
    }
    .btn:hover { background: #0353e9; }
    .btn-outline { background: #ffffff; color: #0f62fe; }
    .btn-outline:hover { background: #d0e2ff; }
    .btn-danger { background: #ffffff; color: #da1e28; border-color: #da1e28; }
    .q-tabs { display: flex; flex-wrap: wrap; gap: 6px; }
    .q-tab {
      padding: 8px 12px; border: 1px solid #8d8d8d; background: #ffffff;
      cursor: pointer; font-weight: 600; font-size: 0.85rem;
    }
    .q-tab.active { background: #0f62fe; color: #ffffff; border-color: #0f62fe; }
    .bar-row { display: grid; gap: 6px; padding: 10px; border: 1px solid #e0e0e0; background: #ffffff; }
    .bar-row.is-correct { border-color: #198038; border-width: 2px; background: #defbe6; }
    .bar-head { display: flex; justify-content: space-between; gap: 12px; font-size: 0.95rem; font-weight: 500; }
    .bar-track { height: 22px; background: #e0e0e0; overflow: hidden; }
    .bar-fill {
      height: 100%; background: #0f62fe; width: 0%;
      transition: width 0.35s ease;
    }
    .bar-row.is-correct .bar-fill { background: #198038; }
    .theory-box {
      background: #f4f4f4; border-left: 4px solid #198038; padding: 14px;
      display: grid; gap: 8px;
    }
    .mr { color: #262626; border-left: 3px solid #0f62fe; padding-left: 10px; }
  </style>
</head>
<body>
  <div class="layout">
    <aside class="panel">
      <div>
        <div style="font-size:0.75rem; font-weight:700; color:#0f62fe; text-transform:uppercase;">Scan to Join Live Poll</div>
        <h2 style="margin:4px 0 0 0; font-size:1.25rem;">Trainee QR Access</h2>
      </div>
      <div class="qr-box"><div id="qrcode"></div></div>
      <div class="url-pill" id="join-url"></div>
      <div style="display:flex; justify-content:space-between; align-items:center; background:#f4f4f4; padding:10px;">
        <span style="font-size:0.875rem; font-weight:600;">Active Respondents</span>
        <strong id="total-voters" style="font-size:1.4rem; color:#0f62fe;">0</strong>
      </div>
      <button type="button" class="btn btn-danger" onclick="resetPoll()">Reset All Votes</button>
    </aside>

    <main class="panel">
      <div style="display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:10px;">
        <div class="q-tabs" id="q-tabs"></div>
        <div style="display:flex; gap:8px; flex-wrap:wrap;">
          <button type="button" class="btn btn-outline" id="btn-bars" onclick="toggleBars()">Hide Bars</button>
          <button type="button" class="btn" id="btn-reveal" onclick="toggleReveal()">Reveal Answer &amp; Theory</button>
        </div>
      </div>

      <div id="question-stage" style="display:grid; gap:12px;"></div>
    </main>
  </div>

  <script>
    const letters = ["A", "B", "C", "D"];
    let state = null;
    let activeIdx = 0;
    let showBars = true;
    let revealAnswer = false;

    const joinUrl = window.location.origin + "/";
    document.getElementById("join-url").textContent = joinUrl;
    try {
      new QRCode(document.getElementById("qrcode"), { text: joinUrl, width: 200, height: 200 });
    } catch (e) {
      document.getElementById("qrcode").textContent = "Open: " + joinUrl;
    }

    function esc(s) {
      return String(s).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;");
    }

    function selectQuestion(idx) {
      activeIdx = idx;
      revealAnswer = false;
      document.getElementById("btn-reveal").textContent = "Reveal Answer & Theory";
      render();
    }

    function toggleBars() {
      showBars = !showBars;
      document.getElementById("btn-bars").textContent = showBars ? "Hide Bars" : "Show Bars";
      render();
    }

    function toggleReveal() {
      revealAnswer = !revealAnswer;
      document.getElementById("btn-reveal").textContent = revealAnswer ? "Hide Answer & Theory" : "Reveal Answer & Theory";
      render();
    }

    async function resetPoll() {
      const pin = prompt("Enter Admin PIN to clear all votes (default: 2026):");
      if (!pin) return;
      const res = await fetch("/api/reset", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ pin })
      });
      if (!res.ok) {
        alert("Wrong PIN");
        return;
      }
      await fetchState();
    }

    function render() {
      if (!state) return;
      document.getElementById("total-voters").textContent = state.total_voters;
      document.getElementById("q-tabs").innerHTML = state.questions.map((q, i) => `
        <button type="button" class="q-tab ${i === activeIdx ? "active" : ""}" onclick="selectQuestion(${i})">Q${i + 1}</button>
      `).join("");

      const q = state.questions[activeIdx];
      const counts = state.counts[q.id] || [0, 0, 0, 0];
      const totalQ = counts.reduce((a, b) => a + b, 0);

      document.getElementById("question-stage").innerHTML = `
        <div>
          <div style="font-size:0.8rem; font-weight:700; color:#0f62fe; text-transform:uppercase;">
            Question ${activeIdx + 1} of ${state.questions.length} // ${esc(q.topic)}
          </div>
          <h1 style="margin:6px 0 0 0; font-size:1.35rem;">${esc(q.question)}</h1>
        </div>
        <div style="display:grid; gap:10px;">
          ${q.options.map((opt, oi) => {
            const c = counts[oi] || 0;
            const pct = totalQ > 0 ? Math.round((c / totalQ) * 100) : 0;
            const isCorr = revealAnswer && oi === q.correct;
            return `
              <div class="bar-row ${isCorr ? "is-correct" : ""}">
                <div class="bar-head">
                  <span><strong>${letters[oi]}.</strong> ${esc(opt)} ${isCorr ? " ✅" : ""}</span>
                  <span>${showBars ? `${pct}% (${c})` : "Hidden"}</span>
                </div>
                <div class="bar-track">
                  <div class="bar-fill" style="width:${showBars ? pct : 0}%;"></div>
                </div>
              </div>
            `;
          }).join("")}
        </div>
        ${revealAnswer ? `
          <div class="theory-box">
            <strong style="color:#198038;">THEORY EXPLANATION (Correct Answer: ${letters[q.correct]})</strong>
            <div>${esc(q.theory_en)}</div>
            <div class="mr"><strong>मराठी स्पष्टीकरण:</strong> ${esc(q.theory_mr)}</div>
          </div>
        ` : ""}
      `;
    }

    async function fetchState() {
      try {
        const res = await fetch("/api/state");
        state = await res.json();
        render();
      } catch (e) {}
    }

    fetchState();
    setInterval(fetchState, 2000);
  </script>
</body>
</html>
"""


@app.get("/")
def voter_page():
    return Response(VOTER_HTML, mimetype="text/html")


@app.get("/presenter")
def presenter_page():
    return Response(PRESENTER_HTML, mimetype="text/html")


@app.get("/api/state")
def get_state():
    with lock:
        return jsonify({
            "questions": QUESTIONS,
            "counts": compute_counts(),
            "total_voters": len(votes),
        })


@app.post("/api/vote")
def post_vote():
    data = request.get_json(silent=True) or {}
    voter_id = str(data.get("voter_id", "")).strip()
    qid = str(data.get("question_id", "")).strip()
    opt = data.get("option")

    valid_q = next((q for q in QUESTIONS if q["id"] == qid), None)
    if not voter_id or not valid_q or not isinstance(opt, int) or not (0 <= opt < len(valid_q["options"])):
        return jsonify({"error": "Invalid vote"}), 400

    with lock:
        if voter_id not in votes:
            votes[voter_id] = {}
        votes[voter_id][qid] = opt
        return jsonify({"ok": True, "counts": compute_counts(), "total_voters": len(votes)})


@app.post("/api/reset")
def post_reset():
    data = request.get_json(silent=True) or {}
    if str(data.get("pin", "")) != ADMIN_PIN:
        return jsonify({"error": "Invalid PIN"}), 403
    with lock:
        votes.clear()
    return jsonify({"ok": True})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    app.run(host="0.0.0.0", port=port)
import os, uuid, time
from flask import Flask, render_template, request, session, redirect, url_for, jsonify
from flask_socketio import SocketIO, emit, join_room, leave_room
from werkzeug.middleware.proxy_fix import ProxyFix

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-before-launch")
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)
socketio = SocketIO(app, cors_allowed_origins=[], async_mode="threading")

# MVP note: waiting queue and active matches are in memory. Run one web instance only.
waiting = []
matches = {}          # sid -> room
reports = []          # temporary MVP moderation log
banned_sids = set()

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/chat")
def chat():
    if not session.get("age_confirmed"):
        return redirect(url_for("home"))
    return render_template("chat.html")

@app.route("/confirm-age", methods=["POST"])
def confirm_age():
    session["age_confirmed"] = True
    session["guest_id"] = str(uuid.uuid4())
    return jsonify(ok=True)

def remove_from_queue(sid):
    while sid in waiting:
        waiting.remove(sid)

def end_match(sid, notify=True):
    room = matches.pop(sid, None)
    if not room:
        remove_from_queue(sid)
        return
    other = next((s for s, r in list(matches.items()) if r == room), None)
    if other:
        matches.pop(other, None)
        if notify:
            socketio.emit("partner_left", {"message": "অপর ব্যক্তি চ্যাট ছেড়ে গেছেন।"}, to=other)
    socketio.close_room(room)

@socketio.on("find_partner")
def find_partner():
    sid = request.sid
    if sid in banned_sids:
        emit("match_error", {"message": "আপনার সংযোগ সীমাবদ্ধ করা হয়েছে।"})
        return
    if sid in matches:
        end_match(sid, notify=False)
    remove_from_queue(sid)
    while waiting:
        partner = waiting.pop(0)
        if partner != sid and partner not in matches and partner not in banned_sids:
            room = str(uuid.uuid4())
            join_room(room)
            join_room(room, sid=partner)
            matches[sid] = room
            matches[partner] = room
            socketio.emit("matched", {"status": "connected"}, to=sid)
            socketio.emit("matched", {"status": "connected"}, to=partner)
            return
    waiting.append(sid)
    emit("searching", {"message": "একজন সঙ্গী খোঁজা হচ্ছে..."})

@socketio.on("send_message")
def send_message(data):
    sid = request.sid
    room = matches.get(sid)
    if not room or not isinstance(data, dict):
        return
    message = str(data.get("message", "")).strip()
    if not message:
        return
    message = message[:1000]
    emit("message", {"message": message, "mine": False}, to=room, include_self=False)
    emit("message", {"message": message, "mine": True}, to=sid)

@socketio.on("next_partner")
def next_partner():
    end_match(request.sid)
    find_partner()

@socketio.on("leave_chat")
def leave_chat():
    end_match(request.sid)

@socketio.on("report_partner")
def report_partner(data):
    sid = request.sid
    room = matches.get(sid)
    if room:
        other = next((s for s, r in list(matches.items()) if r == room and s != sid), None)
        reports.append({"reporter": sid, "reported": other, "reason": str((data or {}).get("reason", "unspecified"))[:200], "at": time.time()})
        emit("report_received", {"message": "রিপোর্ট গ্রহণ করা হয়েছে।"}, to=sid)
        end_match(sid)

@socketio.on("disconnect")
def on_disconnect():
    end_match(request.sid)

if __name__ == "__main__":
    socketio.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))

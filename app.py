"""MaintenanceHub. Jalankan dengan python app.py."""
import io
import os
import re
import secrets
import sqlite3
import time
import webbrowser
from datetime import datetime
from pathlib import Path
from threading import Timer
from urllib.parse import urlsplit

from flask import (Flask, Response, abort, flash, g, redirect, render_template,
                   request, session, url_for)
from PIL import Image, ImageOps, UnidentifiedImageError
from werkzeug.security import check_password_hash, generate_password_hash

root = Path(__file__).resolve().parent
data = Path(os.environ.get("MH_DATA", root / "data"))
data.mkdir(parents=True, exist_ok=True)
secret = data / "secret"
if not secret.exists():
    secret.write_bytes(secrets.token_bytes(48))
app = Flask(__name__)
base = os.environ.get("MH_URL", "").rstrip("/")
app.config.update(SECRET_KEY=secret.read_bytes(), MAX_CONTENT_LENGTH=6*1024*1024,
                  SESSION_COOKIE_SAMESITE="Lax", SESSION_COOKIE_HTTPONLY=True,
                  SESSION_COOKIE_SECURE=base.startswith("https://"),
                  TRUSTED_HOSTS=["127.0.0.1","localhost"] + ([urlsplit(base).hostname] if base else []))

choices = {
    "Air tidak mengalir":"water", "Wi-Fi bermasalah":"wifi", "Lampu mati":"light",
    "Perlu dibersihkan":"clean", "AC tidak dingin":"ac", "Proyektor mati":"screen",
    "Kipas rusak":"ac", "Layar mati":"screen", "Masalah lain":"other"
}
presets = {"Umum":[0,2,3,1], "Kos":[0,1,2,3], "Sekolah":[5,6,2,3],
           "Kantor":[4,1,7,3], "Toilet":[0,2,3,8]}
states = ["Baru","Ditangani","Selesai"]
actions = ["Buka kembali","Mulai tangani","Tandai selesai"]
events = ["Dibuka kembali","Mulai ditangani","Ditandai selesai"]

def db():
    if "db" not in g:
        g.db = sqlite3.connect(data / "laporan.sqlite3", timeout=10)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys=ON")
    return g.db

@app.teardown_appcontext
def close_db(error):
    if "db" in g:
        g.db.close()

with app.app_context():
    db().executescript("""
        CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL, password TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS places(
            code TEXT PRIMARY KEY, owner INTEGER NOT NULL REFERENCES users(id),
            building TEXT NOT NULL, room TEXT NOT NULL, kind TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS reports(
            id INTEGER PRIMARY KEY, token TEXT UNIQUE, place TEXT REFERENCES places(code),
            issue TEXT NOT NULL, note TEXT, image BLOB, status INTEGER DEFAULT 0, manual INTEGER DEFAULT 0);
        CREATE INDEX IF NOT EXISTS by_place ON reports(place,status);
        CREATE TABLE IF NOT EXISTS followers(
            report INTEGER REFERENCES reports(id), visitor TEXT, PRIMARY KEY(report,visitor));
        CREATE TABLE IF NOT EXISTS history(
            id INTEGER PRIMARY KEY, report INTEGER REFERENCES reports(id), action TEXT, created INTEGER);
    """)

def one(sql, *args):
    return db().execute(sql,args).fetchone()

def require_user():
    if not session.get("uid"):
        abort(403, "Masuk sebagai pengelola terlebih dahulu.")

def location(code, private=False):
    p = one("SELECT * FROM places WHERE code=?",code)
    if not p:
        abort(404,"Kode lokasi tidak ditemukan. Periksa kembali kode pada stiker.")
    if private and session.get("uid") != p["owner"]:
        abort(403,"Hanya pengelola lokasi ini yang memiliki akses.")
    return p

def options(p):
    return [list(choices)[i] for i in dict.fromkeys(presets[p["kind"]]+[8])]

def page(view, **kw):
    return render_template("main.html", view=view, choices=choices, states=states,
                           actions=actions, presets=presets, **kw)

@app.before_request
def session_check():
    if request.endpoint == "static":
        return
    if request.method == "POST":
        if not session.get("csrf") or request.form.get("csrf") != session["csrf"]:
            abort(400,"Sesi berubah. Muat ulang halaman, lalu coba lagi.")
    session.setdefault("csrf",secrets.token_urlsafe(24))
    session.setdefault("visitor",secrets.token_urlsafe(24))

@app.after_request
def headers(response):
    response.headers.update({"Cache-Control":"no-store","Referrer-Policy":"no-referrer",
        "X-Content-Type-Options":"nosniff","Content-Security-Policy":
        "default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"})
    return response

@app.errorhandler(400)
@app.errorhandler(403)
@app.errorhandler(404)
@app.errorhandler(409)
@app.errorhandler(413)
def error(e):
    return page("error",message="Ukuran foto maksimal 5 MB." if e.code==413 else e.description),e.code

@app.template_filter("dateid")
def dateid(ts):
    return datetime.fromtimestamp(ts).strftime("%d/%m/%Y · %H.%M")

@app.route("/")
def index():
    return page("home")

@app.get("/cari")
def find_code():
    code = request.args.get("kode","").strip().upper().replace("-","")
    location(code)
    return redirect(url_for("public",code=code))

@app.route("/akun/<mode>",methods=["GET","POST"])
def account(mode):
    if mode not in ("masuk","daftar"):
        abort(404)
    if request.method == "GET":
        return page(mode)
    name = request.form.get("name","").strip().lower()
    password = request.form.get("password","")
    if not re.fullmatch(r"[a-z0-9_.-]{3,40}",name) or not 8<=len(password)<=128:
        return page(mode,err="Gunakan nama pengguna 3–40 karakter dan kata sandi 8–128 karakter.")
    if mode=="daftar":
        try:
            with db() as conn:
                conn.execute("INSERT INTO users(name,password) VALUES(?,?)",
                             (name,generate_password_hash(password)))
        except sqlite3.IntegrityError:
            return page(mode,err="Nama pengguna sudah dipakai. Pilih nama lain atau masuk.")
    user = one("SELECT * FROM users WHERE name=?",name)
    if not user or not check_password_hash(user["password"],password):
        return page(mode,err="Nama pengguna atau kata sandi salah.")
    session.update(uid=user["id"],name=name,csrf=secrets.token_urlsafe(24))
    return redirect("/kelola")

@app.post("/keluar")
def logout():
    session.clear()
    return redirect("/")

@app.route("/lokasi",methods=["GET","POST"])
def create_place():
    require_user()
    if request.method=="GET":
        return page("create")
    building,room,kind = [request.form.get(k,"").strip() for k in ("building","room","kind")]
    if not (1<=len(building)<=65 and 1<=len(room)<=65 and kind in presets):
        return page("create",err="Isi nama tempat, ruang, dan jenis fasilitas.")
    code = "".join(secrets.choice("ABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(8))
    with db() as conn:
        conn.execute("INSERT INTO places VALUES(?,?,?,?,?)",(code,session["uid"],building,room,kind))
    flash("Lokasi siap digunakan. Bagikan kode atau cetak stiker QR.")
    return redirect("/kelola/"+code)

summary = """SELECT r.id, r.token, r.place, r.issue, r.status, r.manual,
    (SELECT COUNT(*) FROM followers WHERE report=r.id) AS total,
    EXISTS(SELECT 1 FROM followers WHERE report=r.id AND visitor=?) AS mine,
    (SELECT max(created) FROM history WHERE report=r.id) AS updated """

@app.route("/kelola",defaults={"code":None})
@app.route("/kelola/<code>")
def manage(code):
    if not session.get("uid"):
        return redirect("/akun/masuk")
    places = db().execute("SELECT * FROM places WHERE owner=? ORDER BY rowid DESC",
                         (session["uid"],)).fetchall()
    if not places:
        return redirect("/lokasi")
    p = location(code,True) if code else places[0]
    rows = db().execute(summary+""",r.note, r.image IS NOT NULL AS photo
        FROM reports r WHERE place=? ORDER BY status,updated DESC,r.id DESC""",
        (session["visitor"],p["code"])).fetchall()
    link = (base or request.host_url.rstrip("/"))+"/l/"+p["code"]
    return page("manage",p=p,places=places,rows=rows,link=link,
                local=urlsplit(link).hostname in ("127.0.0.1","localhost"),
                counts=[sum(t["status"]==i for t in rows) for i in range(3)])

@app.get("/qr/<code>.png")
def qr(code):
    import cv2
    location(code,True)
    link = (base or request.host_url.rstrip("/"))+"/l/"+code
    pixels = cv2.QRCodeEncoder_create().encode(link)
    im = ImageOps.expand(Image.fromarray(pixels),border=4,fill=255)
    buf = io.BytesIO()
    im.resize((im.width*12,im.height*12),Image.Resampling.NEAREST).save(buf,"PNG")
    return Response(buf.getvalue(),mimetype="image/png")

@app.get("/l/<code>")
def public(code):
    p = location(code)
    rows = db().execute(summary+"""FROM reports r WHERE place=?
          AND ((issue<>'Masalah lain' AND status<>2) OR
          EXISTS(SELECT 1 FROM followers WHERE report=r.id AND visitor=?))
          ORDER BY updated DESC,r.id DESC""",(session["visitor"],code,session["visitor"])).fetchall()
    return page("public",p=p,rows=rows,options=options(p))

def image_data():
    f = request.files.get("photo")
    if not f:
        return None
    raw=f.read(5*1024*1024+1)
    if len(raw)>5*1024*1024:
        abort(413)
    try:
        with Image.open(io.BytesIO(raw),formats=("JPEG","PNG","WEBP")) as img:
            if img.width*img.height > 24000000:
                abort(400,"Resolusi foto maksimal 24 megapiksel.")
            img.thumbnail((1440,1440))
            clean=ImageOps.exif_transpose(img).convert("RGB")
            clean.info.clear()
            buf=io.BytesIO()
            clean.save(buf,"JPEG",quality=83)
            return buf.getvalue()
    except (UnidentifiedImageError,ValueError,OSError,Image.DecompressionBombError):
        abort(400,"Pilih foto JPG, PNG, atau WebP yang dapat dibuka.")

def event(rid, action):
    db().execute("INSERT INTO history(report,action,created) VALUES(?,?,?)",
                 (rid,action,int(time.time())))

@app.route("/l/<code>/lapor/<int:k>",methods=["GET","POST"])
def report(code,k):
    manual=request.args.get("asal")=="manual"
    p=location(code,manual)
    opts=options(p)
    if k>=len(opts):
        abort(404)
    issue=opts[k]
    if request.method=="GET":
        match=None if manual or k==4 else one(summary+"""FROM reports r
            WHERE place=? AND issue=? AND status<>2 ORDER BY id DESC LIMIT 1""",
            session["visitor"],code,issue)
        return page("report",p=p,issue=issue,match=match,manual=manual,options=opts)
    if manual:
        issue=request.form.get("issue")
        if issue not in opts:
            abort(400)
    note=request.form.get("note","").strip()
    if len(note)>500 or (not note and issue=="Masalah lain"):
        abort(400,"Isi keterangan singkat, maksimal 500 karakter.")
    token=secrets.token_urlsafe(16)
    photo=image_data()
    with db() as conn:
        rid=conn.execute("INSERT INTO reports(token,place,issue,note,image,manual) VALUES(?,?,?,?,?,?)",
                         (token,code,issue,note,photo,manual)).lastrowid
        conn.execute("INSERT INTO followers VALUES(?,?)",
                     (rid,secrets.token_urlsafe(20) if manual else session["visitor"]))
        event(rid,"Dicatat pengelola" if manual else "Laporan diterima")
    flash("Laporan berhasil disimpan.")
    return redirect("/kelola/"+code if manual else "/status/"+token)

def ticket(token):
    t=one(summary+" FROM reports r WHERE r.token=?",session["visitor"],token)
    if not t:
        abort(404)
    return t

@app.post("/ikuti/<token>")
def follow(token):
    t=ticket(token)
    if t["status"]==2 or t["issue"]=="Masalah lain":
        abort(409,"Laporan ini tidak lagi menerima tambahan pelapor.")
    with db() as conn:
        conn.execute("INSERT OR IGNORE INTO followers VALUES(?,?)",(t["id"],session["visitor"]))
    return redirect("/status/"+token)

@app.get("/status/<token>")
def status(token):
    t=ticket(token)
    log=db().execute("SELECT * FROM history WHERE report=? ORDER BY id",(t["id"],)).fetchall()
    return page("status",p=location(t["place"]),t=t,log=log)

@app.get("/foto/<token>")
def photo(token):
    t=ticket(token)
    location(t["place"],True)
    pic=one("SELECT image FROM reports WHERE id=?",t["id"])["image"]
    if not pic:
        abort(404)
    return Response(pic,mimetype="image/jpeg")

@app.post("/ubah/<token>/<int:state>")
def change(token,state):
    t=ticket(token)
    own=location(t["place"])["owner"]==session.get("uid")
    if not own and not (state==0 and t["mine"]):
        abort(403)
    if state!=(t["status"]+1)%3:
        abort(409,"Status sudah berubah. Muat ulang halaman.")
    with db() as conn:
        if not conn.execute("UPDATE reports SET status=? WHERE id=? AND status=?",
                            (state,t["id"],t["status"])).rowcount:
            abort(409,"Status sudah berubah. Muat ulang halaman.")
        event(t["id"],events[state])
    return redirect("/kelola/"+t["place"] if own and request.form.get("manage") else "/status/"+token)

if __name__=="__main__":
    port=int(os.getenv("MH_PORT","8765"))
    if os.getenv("MH_OPEN")=="1":
        Timer(1.3,lambda:webbrowser.open("http://127.0.0.1:"+str(port))).start()
    app.run(host=os.getenv("MH_HOST","127.0.0.1"),port=port,debug=False)

import os, sqlite3, csv, io, hmac, html
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit
from datetime import datetime, timezone
import base64
DB=os.getenv("DB","data/register.db")
PASSWORD=os.environ["ADMIN_PASSWORD"]
os.makedirs(os.path.dirname(DB) or ".",exist_ok=True)
def db():
    c=sqlite3.connect(DB,timeout=15)
    c.row_factory=sqlite3.Row
    return c
with db() as c:
    c.execute("CREATE TABLE IF NOT EXISTS people(id TEXT PRIMARY KEY,name TEXT NOT NULL,category TEXT,faculty TEXT,department TEXT,day TEXT,attendance TEXT,materials TEXT)")
def esc(x): return html.escape(str(x or ""),quote=True)
class Handler(BaseHTTPRequestHandler):
    def auth(self):
        expected="Basic "+base64.b64encode(("admin:"+PASSWORD).encode()).decode()
        if hmac.compare_digest(self.headers.get("Authorization",""),expected): return True
        self.send_response(401); self.send_header("WWW-Authenticate",'Basic realm="FUTES"'); self.end_headers(); return False
    def send(self,body,status=200,kind="text/html; charset=utf-8"):
        self.send_response(status); self.send_header("Content-Type",kind); self.send_header("Cache-Control","no-store"); self.send_header("X-Content-Type-Options","nosniff"); self.end_headers(); self.wfile.write(body.encode())
    def do_GET(self):
        if not self.auth(): return
        u=urlsplit(self.path); q=parse_qs(u.query); search=q.get("q",[""])[0]; cat=q.get("category",[""])[0]; day=q.get("day",[""])[0]
        with db() as c:
            if u.path=="/export":
                out=io.StringIO(); w=csv.writer(out); w.writerow(["id","name","category","faculty","department","day","attendance","materials"])
                for r in c.execute("SELECT * FROM people"): w.writerow([("'"+v if isinstance(v,str) and v.startswith(("=","+","-","@","\t","\r")) else v) for v in r])
                return self.send(out.getvalue(),kind="text/csv; charset=utf-8")
            total,att,mat=c.execute("SELECT count(*),count(attendance),count(materials) FROM people").fetchone()
            rows=c.execute("SELECT * FROM people WHERE (name LIKE ? OR department LIKE ? OR id LIKE ?) AND (?='' OR category=?) AND (?='' OR day=?) ORDER BY name LIMIT 100",("%"+search+"%","%"+search+"%","%"+search+"%",cat,cat,day,day)).fetchall()
        cards=""
        for r in rows:
            cards+=f'<article><strong>{esc(r["name"])}</strong><small>{esc(r["category"])} · {esc(r["department"])} · {esc(r["day"])}</small><form method="post"><input type="hidden" name="id" value="{esc(r["id"])}"><button name="action" value="attendance" {"disabled" if r["attendance"] else ""}>{"Present ✓" if r["attendance"] else "Mark present"}</button> <button name="action" value="materials" {"disabled" if r["materials"] or not r["attendance"] else ""}>{"Collected ✓" if r["materials"] else "Issue materials"}</button></form></article>'
        self.send(f"""<!doctype html><html><meta name="viewport" content="width=device-width,initial-scale=1"><title>FUTES CEESD Register</title><style>*{{box-sizing:border-box}}body{{font:16px system-ui;background:#f0f5f2;color:#17392d;margin:0}}header{{background:#124b38;color:white;padding:24px}}main{{max-width:960px;margin:auto;padding:16px}}section{{display:flex;gap:10px;flex-wrap:wrap}}article,section div{{background:white;border:1px solid #d8e4dc;border-radius:12px;padding:16px;margin:10px 0}}section div{{flex:1;min-width:100px}}small{{display:block;margin:8px 0;color:#53665d}}input,select,button{{font:inherit;padding:12px;border:1px solid #b9cfc1;border-radius:8px;margin:4px 0}}button{{background:#146344;color:white;cursor:pointer}}button:disabled{{background:#dce6df;color:#53665d;cursor:default}}a{{color:#146344}}h1{{margin:0}}input[type=search]{{width:100%}}</style><header><small style="color:white">FUTES · CEESD</small><h1>Training registration</h1>Entrepreneurship programme 2026</header><main><section><div>Approved<h2>{total}</h2></div><div>Present<h2>{att}</h2></div><div>Materials issued<h2>{mat}</h2></div></section><a href="/export">Export CSV</a><form><input type="search" name="q" placeholder="Search name, department or ID" value="{esc(search)}"><select name="category"><option value="">All categories</option>{''.join(f'<option {"selected" if cat==v else ""}>{v}</option>' for v in ["Staff","Student"])}</select><input name="day" placeholder="Training day" value="{esc(day)}"><button>Search</button></form><p>Showing up to 100 matches. Verify identity before issuing materials.</p>{cards or '<article>No approved match. Do not issue materials.</article>'}</main></html>""")
    def do_POST(self):
        if not self.auth(): return
        if self.headers.get("Sec-Fetch-Site") not in (None,"same-origin","none"): return self.send("Forbidden",403)
        n=int(self.headers.get("Content-Length",0))
        if n>8192: return self.send("Too large",413)
        p=parse_qs(self.rfile.read(n).decode()); ident=p.get("id",[""])[0]; action=p.get("action",[""])[0]
        if action not in ("attendance","materials"): return self.send("Invalid action",400)
        stamp=datetime.now(timezone.utc).isoformat()
        with db() as c:
            condition=" AND attendance IS NOT NULL" if action=="materials" else ""
            result=c.execute(f"UPDATE people SET {action}=? WHERE id=? AND {action} IS NULL"+condition,(stamp,ident))
            if result.rowcount!=1: return self.send("Not approved, already recorded, or attendance required. <a href='/'>Return</a>",409)
        self.send_response(303); self.send_header("Location","/"); self.end_headers()
if __name__=="__main__":
    ThreadingHTTPServer(("0.0.0.0",8080),Handler).serve_forever()

"""Local-only HTTP API + static interface. No account, no tracking, no secrets."""
from __future__ import annotations
import json, mimetypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from .parser import plan_scene
from .exporters import EXPORTERS, EXTENSIONS, MIME

ROOT=Path(__file__).resolve().parent.parent
WEB=ROOT/"web"
EXAMPLES=["A blue robot next to a red house and three green trees",
"Un dragon violet neon sur une ile avec un chateau dore",
"A gold crown on a purple planet with a silver rocket",
"Une voiture rouge devant une montagne et un pont",
"A tiny cat, a lamp and a table in a park",
"Un phare rouge qui tourne au coucher de soleil","A neon spaceship floating over a crystal island at night",
"Une grande roue dorée dans un parc qui danse","Un volcan avec un dragon violet qui flotte"]

class Handler(BaseHTTPRequestHandler):
    server_version="Prompt3DStudio/2.0"
    def log_message(self,*args): pass
    def _send(self,code,body,ctype="application/json",download=None):
        if isinstance(body,(dict,list)): body=json.dumps(body).encode()
        elif isinstance(body,str): body=body.encode()
        self.send_response(code)
        self.send_header("Content-Type",ctype); self.send_header("Content-Length",str(len(body)))
        self.send_header("X-Content-Type-Options","nosniff"); self.send_header("Referrer-Policy","no-referrer")
        if download: self.send_header("Content-Disposition",f'attachment; filename="{download}"')
        self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        path=self.path.split("?")[0]
        if path=="/api/health": return self._send(200,{"ok":True,"service":"prompt-3d-studio","version":"2.0.0","local":True})
        if path=="/api/examples": return self._send(200,{"examples":EXAMPLES})
        name="index.html" if path=="/" else path.lstrip("/")
        if name not in {"index.html","styles.css","app.js"}: return self._send(404,{"error":"not found"})
        file=WEB/name
        return self._send(200,file.read_bytes(),mimetypes.guess_type(file)[0] or "text/plain")
    def do_POST(self):
        if self.path not in {"/api/plan","/api/export"}: return self._send(404,{"error":"not found"})
        try:
            length=int(self.headers.get("Content-Length","0"))
            if length<=0 or length>65536: raise ValueError("invalid body size")
            data=json.loads(self.rfile.read(length))
            prompt=str(data.get("prompt",""))[:600]
            detail=max(0,min(3,int(data.get("detail",2))))
            scene=plan_scene(prompt,detail)
            if self.path=="/api/plan": return self._send(200,scene)
            fmt=str(data.get("format","glb")).lower()
            if fmt not in EXPORTERS: raise ValueError("format must be glb, gltf, obj, stl, ply, usda, blender or json")
            return self._send(200,EXPORTERS[fmt](scene,detail),MIME[fmt],f"prompt-3d-scene.{EXTENSIONS[fmt]}")
        except Exception as exc:
            return self._send(400,{"error":str(exc)})

def serve(host="127.0.0.1",port=8765):
    print(f"Prompt 3D Studio: http://{host}:{port}  (Ctrl+C to stop)")
    ThreadingHTTPServer((host,port),Handler).serve_forever()

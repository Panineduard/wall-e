"""Run a FreeCAD Python file inside the open FreeCAD via the FreeCADMCP addon RPC (port 9875).
Usage: python rpc.py <script.py> [screenshot.png]"""
import sys, xmlrpc.client, base64
s = xmlrpc.client.ServerProxy("http://127.0.0.1:9875", allow_none=True)
code = open(sys.argv[1], encoding="utf-8").read()
r = s.execute_code(code)
print(r.get("message", r) if isinstance(r, dict) else r)
if len(sys.argv) > 2:
    img = s.get_active_screenshot("Isometric")
    if img:
        open(sys.argv[2], "wb").write(base64.b64decode(img)); print("screenshot ->", sys.argv[2])

"""A small page and its back end, to try the skill. It has ONE bug on purpose: the page refuses quantity zero, the back end accepts it.

    python app.py        then open http://localhost:8765
"""
import json
from http.server import BaseHTTPRequestHandler, HTTPServer

ORDERS = []
PAGE = """<!doctype html><html lang="en"><meta charset="utf-8"><title>Sample Orders</title>
<style>body{font:16px 'Segoe UI',sans-serif;margin:0;background:#f3f5f9;color:#1c232b}header{background:#1e5aa8;color:#fff;padding:16px 32px;font-size:20px}
main{display:flex;gap:24px;padding:32px;flex-wrap:wrap}section{background:#fff;border-radius:12px;padding:24px;flex:1 1 320px;box-shadow:0 1px 4px #0002}
label{display:block;margin:12px 0 4px;font-weight:600}input,select{width:100%;box-sizing:border-box;padding:10px;border:1px solid #c9d0d9;border-radius:8px;font:inherit}
button{margin-top:18px;padding:11px 22px;border:0;border-radius:8px;background:#1e5aa8;color:#fff;font:inherit}td,th{text-align:left;padding:8px 14px 8px 0}#m{margin-top:14px;color:#b42318}</style>
<header>Sample Orders</header><main><section><h2>New order</h2><label for="c">Customer</label><input id="c"><label for="p">Product</label>
<select id="p"><option value="10">Coffee</option><option value="4.5">Tea</option></select><label for="q">Quantity</label><input id="q" inputmode="numeric">
<button id="s">Save order</button><div id="m" role="status"></div></section><section><h2>Orders</h2><table><thead><tr><th>No.<th>Customer<th>Total</thead><tbody id="t"></tbody></table></section></main>
<script>const $=i=>document.getElementById(i);async function load(){const a=await(await fetch('/api/orders')).json();
$('t').replaceChildren(...a.map(o=>{const r=document.createElement('tr');for(const v of[o.id,o.customer,o.total.toFixed(2)]){const d=document.createElement('td');d.textContent=v;r.append(d)}return r}))}
$('s').onclick=async()=>{if(!(+$('q').value>0)){$('m').textContent='Quantity must be greater than zero.';return}
const r=await fetch('/api/orders',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({customer:$('c').value,price:+$('p').value,quantity:+$('q').value})});
const a=await r.json();$('m').textContent=r.ok?'Order '+a.id+' saved.':a.error;load()};load()</script></html>"""


class Handler(BaseHTTPRequestHandler):
    def answer(self, status, body, kind='application/json'):
        b = (body if isinstance(body, str) else json.dumps(body)).encode()
        self.send_response(status)
        self.send_header('Content-Type', kind + '; charset=utf-8')
        self.send_header('Content-Length', str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        if self.path == '/':
            return self.answer(200, PAGE, 'text/html')
        self.answer(200, ORDERS) if self.path == '/api/orders' else self.answer(404, {'error': 'not found'})

    def do_POST(self):
        o = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        if not str(o.get('customer', '')).strip():
            return self.answer(400, {'error': 'Fill in the customer.'})
        ORDERS.append({'id': len(ORDERS) + 1, 'customer': o['customer'], 'total': round(o['price'] * o['quantity'], 2)})      # the bug: quantity is not checked here
        self.answer(201, ORDERS[-1])

    def log_message(self, *a):
        pass


if __name__ == '__main__':
    print('http://localhost:8765')
    HTTPServer(('127.0.0.1', 8765), Handler).serve_forever()

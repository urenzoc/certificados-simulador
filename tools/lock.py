"""Cifra cada página con una clave (AES-256-GCM, clave derivada con PBKDF2-SHA256).
Uso: python3 lock.py <dir_sitio> <clave>   -> reescribe index.html y teoria/*.html cifrados.
El repo público solo guarda texto cifrado; sin la clave no se puede leer el contenido."""
import sys, os, base64, glob, json
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes

site, pw = sys.argv[1], sys.argv[2]
ITER = 600000
salt = os.urandom(16)  # una sal por sitio: así la clave recordada abre todas las páginas
key = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=ITER).derive(pw.encode())
b64 = lambda b: base64.b64encode(b).decode()

SHELL = r"""<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow"><title>Simulador · acceso</title>
<style>
:root{color-scheme:light dark;--bg:#f6f5f1;--card:#fff;--ink:#1d1d1b;--muted:#6b6a65;--line:#d9d6cc;--accent:#2f5d50;--bad:#b3261e}
@media (prefers-color-scheme:dark){:root{--bg:#000;--card:#111;--ink:#ecebe6;--muted:#9b9a94;--line:#2a2a2a;--accent:#7fc4ae;--bad:#ff8a80}}
html.thm-dark{--bg:#000;--card:#111;--ink:#ecebe6;--muted:#9b9a94;--line:#2a2a2a;--accent:#7fc4ae;--bad:#ff8a80}
html.thm-light{--bg:#f6f5f1;--card:#fff;--ink:#1d1d1b;--muted:#6b6a65;--line:#d9d6cc;--accent:#2f5d50;--bad:#b3261e}
*{box-sizing:border-box}body{margin:0;min-height:100vh;display:grid;place-items:center;background:var(--bg);color:var(--ink);font:16px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif;padding:20px}
form{width:100%;max-width:340px;background:var(--card);border:1px solid var(--line);border-radius:14px;padding:22px;display:flex;flex-direction:column;gap:12px}
h1{font-size:1.15rem;margin:0}p{margin:0;color:var(--muted);font-size:.92rem}
input[type=password]{font:inherit;padding:11px 12px;border:1px solid var(--line);border-radius:10px;background:transparent;color:var(--ink);width:100%}
input:focus-visible,button:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
label.r{display:flex;gap:8px;align-items:center;font-size:.92rem;color:var(--muted)}label.r input{width:18px;height:18px;accent-color:var(--accent)}
button{font:inherit;font-weight:600;padding:11px;border:0;border-radius:10px;background:var(--accent);color:var(--bg);cursor:pointer}button:disabled{opacity:.6}
.err{color:var(--bad);font-size:.9rem;min-height:1.2em}
</style><script>try{var t=localStorage.getItem('sim_theme');if(t==='dark'||t==='light')document.documentElement.className='thm-'+t}catch(e){}</script></head>
<body><form id="f" autocomplete="on" hidden>
<h1>Simulador de certificaciones</h1><p>Esta página está protegida. Ingresa la clave para continuar.</p>
<input type="text" name="username" value="simulador" autocomplete="username" hidden>
<input id="pw" type="password" autocomplete="current-password" aria-label="Clave" placeholder="Clave" required>
<label class="r"><input id="rem" type="checkbox" checked> Recordar en este dispositivo</label>
<button id="go">Entrar</button><div class="err" id="err" role="alert"></div></form>
<script>
const P=__PAYLOAD__,K='sim_lock_key';
const u8=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0)),b64=b=>btoa(String.fromCharCode(...new Uint8Array(b)));
async function open(raw){if(document.readyState==='loading')await new Promise(r=>addEventListener('DOMContentLoaded',r,{once:true}));const k=await crypto.subtle.importKey('raw',raw,'AES-GCM',false,['decrypt']);
  const pt=await crypto.subtle.decrypt({name:'AES-GCM',iv:u8(P.iv)},k,u8(P.ct));const html=new TextDecoder().decode(pt);
  document.open();document.write(html);document.close()}
function saved(){try{return localStorage.getItem(K)||sessionStorage.getItem(K)}catch(e){return null}}
(async()=>{const s=saved();if(s){try{const v=JSON.parse(s);if(v.salt===P.salt){await open(u8(v.k));return}}catch(e){}
  try{localStorage.removeItem(K);sessionStorage.removeItem(K)}catch(e){}}
  const f=document.getElementById('f');f.hidden=false;document.getElementById('pw').focus();
  f.onsubmit=async e=>{e.preventDefault();const btn=document.getElementById('go'),err=document.getElementById('err');btn.disabled=true;btn.textContent='Verificando…';err.textContent='';
    try{const base=await crypto.subtle.importKey('raw',new TextEncoder().encode(document.getElementById('pw').value),'PBKDF2',false,['deriveBits']);
      const raw=await crypto.subtle.deriveBits({name:'PBKDF2',hash:'SHA-256',salt:u8(P.salt),iterations:P.it},base,256);
      const val=JSON.stringify({salt:P.salt,k:b64(raw)}),rem=document.getElementById('rem').checked;
      await open(raw);try{(rem?localStorage:sessionStorage).setItem(K,val)}catch(e){}
    }catch(x){btn.disabled=false;btn.textContent='Entrar';err.textContent='Clave incorrecta.';document.getElementById('pw').select()}}})();
</script></body></html>"""

files = [os.path.join(site, 'index.html')] + sorted(glob.glob(os.path.join(site, 'teoria', '*.html')))
for fp in files:
    pt = open(fp, encoding='utf-8').read()
    if 'sim_lock_key' in pt[:20000]:
        raise SystemExit(f'{fp} ya está cifrado')
    iv = os.urandom(12)
    ct = AESGCM(key).encrypt(iv, pt.encode('utf-8'), None)
    payload = json.dumps({'salt': b64(salt), 'it': ITER, 'iv': b64(iv), 'ct': b64(ct)})
    open(fp, 'w', encoding='utf-8').write(SHELL.replace('__PAYLOAD__', payload))
print('cifradas', len(files), 'páginas')

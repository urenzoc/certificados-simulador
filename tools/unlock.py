"""Descifra las páginas para poder editarlas. Uso: python3 tools/unlock.py <dir_sitio> <clave>
Después de editar, volver a cifrar con: python3 tools/lock.py <dir_sitio> <clave>"""
import sys, re, json, base64, glob, os
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes
site, pw = sys.argv[1], sys.argv[2]; keys = {}
for fp in [os.path.join(site, 'index.html')] + sorted(glob.glob(os.path.join(site, 'teoria', '*.html'))):
    s = open(fp, encoding='utf-8').read(); m = re.search(r'const P=(\{.*?\}),K=', s)
    if not m: continue
    P = json.loads(m.group(1)); salt = base64.b64decode(P['salt'])
    if P['salt'] not in keys:
        keys[P['salt']] = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=P['it']).derive(pw.encode())
    pt = AESGCM(keys[P['salt']]).decrypt(base64.b64decode(P['iv']), base64.b64decode(P['ct']), None)
    open(fp, 'w', encoding='utf-8').write(pt.decode('utf-8'))
print('descifrado')

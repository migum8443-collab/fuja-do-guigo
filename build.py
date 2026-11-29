from pathlib import Path
import hashlib, shutil, zipfile
parts=sorted(Path('.').glob('parte_*.bin'))
assert len(parts)==9, 'Faltam partes do jogo'
h=hashlib.sha256()
with open('jogo_temporario.zip','wb') as f:
    for p in parts:
        with p.open('rb') as s:
            while chunk:=s.read(1024*1024):
                h.update(chunk); f.write(chunk)
assert h.hexdigest()=='4280446bb0037f978855eb22ff9779bfa2a00dcbbfc080c1be06674f96fa6fd7', 'Arquivos incompletos ou alterados'
with zipfile.ZipFile('jogo_temporario.zip') as z:
    with z.open('index.html') as s, open('index.html','wb') as f:
        shutil.copyfileobj(s,f)
Path('jogo_temporario.zip').unlink()
print('Jogo preparado com sucesso!')

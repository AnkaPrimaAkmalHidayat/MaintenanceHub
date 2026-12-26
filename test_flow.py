from pathlib import Path
import os,sys, tempfile,io,re,random

tmp=tempfile.TemporaryDirectory()
os.environ['MH_DATA']=tmp.name
from app import app
from PIL import Image
import cv2,numpy as np
app.testing=True
a,b,c,d=(app.test_client() for _ in range(4))
def get(client,url,expected=200):
    r=client.get(url,follow_redirects=True)
    assert r.status_code==expected,(url,r.status_code)
    return r
def save(client,url,expected=200,**data):
    with client.session_transaction() as s:
        data["csrf"]=s["csrf"]
    r=client.post(url,data=data,follow_redirects=True)
    assert r.status_code==expected,(url,r.status_code)
    return r
def html(r):
    return r.get_data(as_text=True)
for client in (a,b,c,d):
    home=get(client,"/")
    assert "demo" not in html(home).lower()
for cl,name in ((a,"user1"),(b,"user2")):
    save(cl,'/akun/daftar',name=name,password='securepass')
    r=save(cl,'/lokasi',building='Gedung',room='Ruang A',kind='Kos')
    if cl==a: code=r.request.path.split("/")[-1]
print("registration and place ok",code)
img=get(a,"/qr/"+code+".png").data
url=cv2.QRCodeDetector().detectAndDecode(cv2.imdecode(np.frombuffer(img,np.uint8),0))[0]
assert url=="http://localhost/l/"+code,url
print("QR decoded",url)
get(b,"/kelola/"+code,403)
assert get(c,"/kelola/"+code).request.path=="/akun/masuk"
get(c,"/cari?kode="+code.lower())
get(c,"/l/"+code+"/lapor/1")
buf=io.BytesIO()
Image.new('RGB',(50,50),'blue').save(buf,'JPEG')
buf.seek(0)
result=save(c,"/l/"+code+"/lapor/1",note="PrivateData",photo=(buf,"test.jpg"))
token=result.request.path.split("/")[-1]
assert "PrivateData" not in html(result)
assert "PrivateData" not in html(get(c,"/l/"+code))
get(c,"/foto/"+token,403)
get(b,"/foto/"+token,403)
assert get(a,"/foto/"+token).mimetype=="image/jpeg"
assert "PrivateData" in html(get(a,"/kelola/"+code))
print("privacy ok")
get(d,"/l/"+code+"/lapor/1")
for _ in range(2):
    assert '2 pelapor' in html(save(d,"/ikuti/"+token))
save(b,"/ubah/"+token+"/1",403)
save(a,"/ubah/"+token+"/1",manage="1")
save(a,"/ubah/"+token+"/2",manage="1")
assert "Masalah belum selesai" in html(get(d,"/status/"+token))
save(c,"/ubah/"+token+"/0")
assert "Dibuka kembali" in html(get(c,"/status/"+token))
save(a,"/l/"+code+"/lapor/0?asal=manual",note="Tercatat",issue="Lampu mati")
save(a,"/keluar")
save(a,"/akun/masuk",name="user1",password="securepass")
assert 'Tercatat' in html(get(a,'/kelola'))
print("follow, state changes, manual report and login ok")

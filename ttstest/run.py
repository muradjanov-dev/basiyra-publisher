import sys,json,os,re,uuid,urllib.request
sys.path.insert(0,'producer')
from pathlib import Path
import eleven,produce
OUT=Path('ttstest/out');OUT.mkdir(parents=True,exist_ok=True)
base="O‘n. Bo‘r. To‘r. Ko‘l. G‘oz. Tog‘. Bog‘. G‘or. Ulug‘bek to‘g‘ri yo‘lni o‘zi topdi, g‘amgin do‘sti esa tog‘ yonida to‘xtadi."
cyr="Ўн. Бўр. Тўр. Кўл. Ғоз. Тоғ. Боғ. Ғор. Улуғбек тўғри йўлни ўзи топди, ғамгин дўсти эса тоғ ёнида тўхтади."
V={'q2018':base,'u02bb':base.replace('‘','ʻ'),'ascii':base.replace('‘',"'"),'cyr':cyr}
def stt(mp3):
    b=uuid.uuid4().hex;p=b''
    for k,v in (('model_id','scribe_v1'),('language_code','uzb')):
        p+=f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
    p+=f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="a.mp3"\r\nContent-Type: audio/mpeg\r\n\r\n'.encode()+mp3.read_bytes()+f'\r\n--{b}--\r\n'.encode()
    r=urllib.request.Request(eleven.API+'/v1/speech-to-text',data=p,headers={'xi-api-key':eleven.key(),'Content-Type':f'multipart/form-data; boundary={b}'})
    try: return json.loads(urllib.request.urlopen(r,timeout=120).read())['text']
    except urllib.error.HTTPError as e: return f'STT {e.code} {e.read()[:200]}'
res={}
print('qoldi',eleven.remaining()[0])
for n,t in V.items():
    for g,vid in (('m','9TwIsobDB8LwfbmaVTlt'),('f','132QLQIkg1RJGmpicuhR')):
        k=f'el_{n}_{g}';f=OUT/f'{k}.mp3'
        try: w=eleven.tts(t,vid,f);res[k]={'words':w,'stt':stt(f)}
        except Exception as e: res[k]={'err':str(e)[:300]}
    k=f'edge_{n}';f=OUT/f'{k}.mp3'
    try: w=produce.tts(t,f,OUT/'x.srt','uz-UZ-SardorNeural');res[k]={'words':w,'stt':stt(f)}
    except Exception as e: res[k]={'err':str(e)[:300]}
(OUT/'res.json').write_text(json.dumps(res,ensure_ascii=False,indent=1))
# rerun

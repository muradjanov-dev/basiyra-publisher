import uuid,urllib.request,urllib.error
def stt(mp3):
    b=uuid.uuid4().hex;p=b''
    for k,v in (('model_id','scribe_v1'),('language_code','uzb')):
        p+=f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
    p+=f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="a.mp3"\r\nContent-Type: audio/mpeg\r\n\r\n'.encode()+mp3.read_bytes()+f'\r\n--{b}--\r\n'.encode()
    r=urllib.request.Request(eleven.API+'/v1/speech-to-text',data=p,headers={'xi-api-key':eleven.key(),'Content-Type':f'multipart/form-data; boundary={b}'})
    try: return json.loads(urllib.request.urlopen(r,timeout=120).read())['text']
    except urllib.error.HTTPError as e: return f'STT {e.code} {e.read()[:200]}'


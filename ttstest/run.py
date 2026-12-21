import sys,json
sys.path.insert(0,'producer')
from pathlib import Path
import eleven,produce
exec(open('ttstest/stt.py').read())
OUT=Path('ttstest/out')
T=["Navoiy o‘z mablag‘idan ko‘priklar qurdirgan. Ma’nosi: o‘zgalarning g‘ami — sizning g‘amingiz.","[warmly] Tog‘ yonida bog‘ bor. San’at va ne’mat haqida o‘ylab ko‘ring, g‘alati tuyg‘u."]
res={}
for g,vid in (('m','9TwIsobDB8LwfbmaVTlt'),('f','132QLQIkg1RJGmpicuhR')):
    for i,t in enumerate(T):
        f=OUT/f'fix_{g}{i}.mp3';w=produce.drop_tag_words(produce.display_words(eleven.tts(produce.speakable(t,'eleven'),vid,f)));res[f'el_{g}{i}']={'stt':stt(f),'show':' '.join(x[2] for x in w)}
for i,t in enumerate(T):
    f=OUT/f'fix_e{i}.mp3';w=produce.display_words(produce.tts(produce.speakable(produce.strip_tags(t),'edge'),f,OUT/'x.srt','uz-UZ-MadinaNeural'));res[f'edge{i}']={'stt':stt(f),'show':' '.join(x[2] for x in w)}
(OUT/'fix.json').write_text(json.dumps(res,ensure_ascii=False,indent=1))

"""Keep list + concat filter for the A-cut. Run from <video>/work: python3 build_keep.py

Reads work/keep_config.json: {"duration": <raw s>, "takes": [[start, end], ...], "protect": [<silence starts>], "head": null}
  takes   = raw ranges to keep (drop false starts / earlier takes / the tail reach)
  protect = silence starts NOT to cut (they swallowed a quiet word; found by the A-cut word diff)
Reads work/silences.json ([[start, end], ...] from silencedetect). Writes keep.json and acut_filter.txt.
"""
import json
C=json.load(open('keep_config.json'))
DUR=C['duration']; PAD=0.1
sil=json.load(open('silences.json'))
# merge silences separated by < 0.05 s blips
m=[]
for a,b in sil:
    if m and a-m[-1][1]<0.05: m[-1][1]=b
    else: m.append([a,b])
# protect silences that swallowed a quiet word (found by diffing raw vs A-cut transcripts)
PROTECT=C.get('protect',[])
m=[x for x in m if not any(abs(x[0]-p)<0.02 for p in PROTECT)]
# speech regions = complement
sp=[];t=0.0
for a,b in m:
    if a>t: sp.append([t,a])
    t=b
if t<DUR: sp.append([t,DUR])
TAKES=[tuple(t) for t in C['takes']]
keep=[]
for a,b in sp:
    a2,b2=max(0,a-PAD),min(DUR,b+PAD)
    for ta,tb in TAKES:
        lo,hi=max(a2,ta),min(b2,tb)
        if hi-lo>0.05: keep.append([round(lo,3),round(hi,3)])
if C.get('head') is not None: keep[0][0]=C['head']  # soft first word under -40 dB
# merge overlaps
out=[]
for a,b in keep:
    if out and a<=out[-1][1]: out[-1][1]=max(out[-1][1],b)
    else: out.append([a,b])
json.dump(out,open('keep.json','w'))
tot=sum(b-a for a,b in out)
print(len(out),'ranges',round(tot,2),'s')
v=[];au=[];cat=[]
for i,(a,b) in enumerate(out):
    d=b-a
    v.append(f"[0:v]trim=start={a}:end={b},setpts=PTS-STARTPTS[v{i}]")
    au.append(f"[0:a:0]atrim=start={a}:end={b},asetpts=PTS-STARTPTS,afade=t=in:d=0.012,afade=t=out:st={d-0.012:.3f}:d=0.012[a{i}]")
    cat.append(f"[v{i}][a{i}]")
f=";".join(v+au)+";"+"".join(cat)+f"concat=n={len(out)}:v=1:a=1[v][a]"
open('acut_filter.txt','w').write(f)

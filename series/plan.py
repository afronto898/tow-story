"""One Thai dialogue line per beat. Explicit tags override keyword inference."""
import json,re
from pathlib import Path
from .acting import emotion,reaction

SETS={'school':'โรงเรียน','street':'ถนน','home':'บ้าน','warehouse':'โกดัง','bedroom':'ห้องนอน'}
POSES={'run','cell','shield','beckon','point','reach','wave','up','dead','torch','sleep',''}
def load(path):return json.loads(Path(path).read_text(encoding='utf8'))

def plan(text,cast,previous=None):
    previous=previous or {}
    state=dict(previous.get('locations',{}))
    roster=dict(previous.get('cast',{}))
    for name,details in roster.items():
        if cast.get(name)!=details:raise ValueError(f'Continuity: changed cast for {name}')
    scene=previous.get('scene','home')
    beats=[]
    for raw in text.splitlines():
        raw=raw.strip()
        if not raw or raw.startswith('#'):continue
        tag=re.match(r'^\[([^\]]+)\]',raw)
        opts={}
        if tag:
            for token in tag[1].split():
                key,sep,val=token.partition('=')
                if not sep or key not in ('scene','pose','fx','camera','door','zombie','cut','sound'):raise ValueError(token)
                opts[key]=val
            raw=raw[tag.end():].strip()
        who,sep,line=raw.partition(':')
        if not sep:who,line='นนท์',raw
        who=who.strip();line=line.strip()
        if who not in cast or not line:raise ValueError(raw)
        inferred=next((k for k,w in SETS.items() if w in line),state.get(who,scene))
        scene=opts.get('scene',inferred)
        if scene not in SETS:raise ValueError(scene)
        if who in state and state[who]!=scene and opts.get('cut')!='yes':
            raise ValueError(f'Continuity: {who} moved to {scene}, specify cut=yes')
        state[who]=scene
        roster[who]=cast[who]
        pose=opts.get('pose','torch' if 'ไฟฉาย' in line else reaction(line))
        if pose not in POSES:raise ValueError(pose)
        if opts.get('door','closed') not in ('open','close','closed','opened'):raise ValueError('door')
        if opts.get('camera','auto') not in ('auto','wide','close','track'):raise ValueError('camera')
        if opts.get('sound','') not in ('','knock','phone','slam'):raise ValueError('sound')
        fx=opts.get('fx','rain' if 'ฝน' in line else 'flicker' if 'ไฟดับ' in line else 'fog' if scene=='street' else 'none')
        if fx not in ('rain','fog','flicker','none'):raise ValueError(fx)
        beats.append(dict(opts,scene=scene,who=who,text=line,face=emotion(line),pose=pose,fx=fx,
                          zombie=opts.get('zombie','yes' if 'ซอมบี้' in line else 'no')))
    if not beats:raise ValueError('Empty episode')
    return beats,dict(scene=scene,locations=state,cast=roster)

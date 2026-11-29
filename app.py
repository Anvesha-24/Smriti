"""Smriti: key-free shared memory prototype. All data is synthetic in demos."""
import os, re, sqlite3, secrets, hashlib, unicodedata
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo
from fastapi import FastAPI, HTTPException, Header, Depends
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, ConfigDict

DB = os.getenv('SMRITI_DB', 'data/smriti.sqlite3')
app = FastAPI(title='Smriti')
ROOT = Path(__file__).resolve().parent

@contextmanager
def db():
    Path(DB).parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB, timeout=10)
    c.row_factory = sqlite3.Row
    c.execute('PRAGMA foreign_keys=ON')
    try:
        yield c
        c.commit()
    except Exception:
        c.rollback()
        raise
    finally:
        c.close()


def init():
    with db() as c:
        c.executescript('''
        PRAGMA journal_mode=WAL;
        CREATE TABLE IF NOT EXISTS households(id TEXT PRIMARY KEY, invite TEXT UNIQUE);
        CREATE TABLE IF NOT EXISTS members(id TEXT PRIMARY KEY, household TEXT NOT NULL REFERENCES households(id), role TEXT NOT NULL, name TEXT NOT NULL, token TEXT UNIQUE NOT NULL);
        CREATE TABLE IF NOT EXISTS memories(id INTEGER PRIMARY KEY, household TEXT NOT NULL REFERENCES households(id), author TEXT NOT NULL REFERENCES members(id), kind TEXT NOT NULL, subject TEXT NOT NULL, value TEXT NOT NULL, raw TEXT NOT NULL, certainty TEXT NOT NULL, created TEXT NOT NULL);
        CREATE INDEX IF NOT EXISTS memory_scope ON memories(household,kind,subject,id DESC);
        CREATE TABLE IF NOT EXISTS requests(id INTEGER PRIMARY KEY, household TEXT NOT NULL REFERENCES households(id), author TEXT NOT NULL REFERENCES members(id), subject TEXT NOT NULL, question TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending', created TEXT NOT NULL, resolved_memory INTEGER REFERENCES memories(id));
        CREATE UNIQUE INDEX IF NOT EXISTS pending_subject ON requests(household,subject) WHERE status='pending';
        ''')

@app.on_event('startup')
def startup(): init()

def now(): return datetime.now(timezone.utc).isoformat()
def digest(s): return hashlib.sha256(s.encode()).hexdigest()
def new_id(): return secrets.token_hex(16)
def fail(code, detail): raise HTTPException(code, detail)

class StrictModel(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra='forbid')

class Name(StrictModel):
    name: str = Field(min_length=1,max_length=60)
class Join(Name):
    invite: str = Field(min_length=5,max_length=80)
class Message(StrictModel):
    text: str = Field(min_length=1,max_length=1500)
class Memory(StrictModel):
    kind: str = Field(pattern='^(location|event|fact)$')
    subject: str = Field(min_length=1,max_length=180)
    value: str = Field(min_length=1,max_length=1000)
    raw: str = Field(min_length=1,max_length=1500)
    certainty: str = Field(default='reported',pattern='^(reported|uncertain)$')
class Rescue(StrictModel):
    subject: str = Field(min_length=1,max_length=180)
    question: str = Field(min_length=1,max_length=1500)
class Resolve(StrictModel):
    value: str = Field(min_length=1,max_length=1000)

def member(c, household, role, name):
    token=secrets.token_urlsafe(32)
    ident=new_id()
    c.execute('INSERT INTO members VALUES(?,?,?,?,?)',(ident,household,role,name.strip(),digest(token)))
    return dict(token=token,role=role,name=name.strip())

def auth(authorization: str = Header(default='')):
    if not authorization.startswith('Bearer '): fail(401,'Sign in first.')
    with db() as c:
        m=c.execute('SELECT * FROM members WHERE token=?',(digest(authorization[7:]),)).fetchone()
    if not m: fail(401,'Session invalid.')
    return dict(m)

def require(m,role):
    if m['role']!=role: fail(403,'This action is not available for your role.')

@app.get('/api/health')
def health():
    with db() as c: c.execute('SELECT 1')
    return {'status':'ok','voice':'browser','api_key_required':False}

@app.post('/api/create')
def create(body:Name):
    h=new_id(); invite=secrets.token_urlsafe(12)
    with db() as c:
        c.execute('INSERT INTO households VALUES(?,?)',(h,digest(invite)))
        out=member(c,h,'patient',body.name)
    return dict(out,invite=invite)

@app.post('/api/join')
def join(body:Join):
    # Invite is single use; patient may generate another explicitly.
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        h=c.execute('SELECT id FROM households WHERE invite=?',(digest(body.invite.strip()),)).fetchone()
        if not h: fail(404,'Invalid or already used invite.')
        c.execute('UPDATE households SET invite=NULL WHERE id=?',(h['id'],))
        return member(c,h['id'],'caregiver',body.name)

@app.post('/api/invite')
def invite(m=Depends(auth)):
    require(m,'patient'); code=secrets.token_urlsafe(12)
    with db() as c: c.execute('UPDATE households SET invite=? WHERE id=?',(digest(code),m['household']))
    return {'invite':code}

@app.get('/api/me')
def me(m=Depends(auth)): return {k:m[k] for k in ('name','role')}

ALIASES={'keys':['key','keys','chabi','chaabi','chabhi','चाबी','चाबियां'], 'glasses':['glasses','spectacles','specs','chashma','chasma','चश्मा'], 'passbook':['passbook','bank passbook','bank book','bank ki passbook','bank wali book','bank wala book','पासबुक','बैंक की किताब'], 'hearing aid':['hearing aid','hearing device','kaan ki machine','कान की मशीन'], 'wallet':['wallet','purse','batua','बटुआ'], 'passport':['passport','पासपोर्ट']}

def clean(s):
    return ' '.join(unicodedata.normalize('NFKC',s).casefold().strip(' ?.!।,').split())

def norm(s):
    s=clean(s)
    for k, variants in ALIASES.items():
        if s in variants: return k
    return s

def tokens(s): return set(re.findall(r'\w+',clean(s)))

def identify(s):
    s=clean(s)
    for k,variants in ALIASES.items():
        if any(re.search(r'(?<!\w)'+re.escape(v)+r'(?!\w)',s) for v in variants): return k
    s=re.sub(r'^(where (?:did i (?:leave|put|keep)|(?:is|are|was|were))\s+|(?:i )?can.t find\s+|mera\s+|meri\s+|mere\s+|my\s+)','',s)
    s=re.sub(r'^(?:my|the)\s+','',s)
    s=re.sub(r'\s+(?:kahan hai|kidhar hai|कहाँ है|कहां है|before that|previously|earlier|yesterday|today)$','',s)
    return norm(s)

def memory_rows(c,h):
    return c.execute('SELECT m.*,u.name AS source,u.role AS source_role FROM memories m JOIN members u ON u.id=m.author WHERE m.household=? ORDER BY m.id DESC LIMIT 500',(h,)).fetchall()

def store(c,m,body):
    return c.execute('INSERT INTO memories(household,author,kind,subject,value,raw,certainty,created) VALUES(?,?,?,?,?,?,?,?)',(m['household'],m['id'],body.kind,norm(body.subject),body.value.strip(),body.raw.strip(),body.certainty,now())).lastrowid

@app.post('/api/memories')
def add(body:Memory,m=Depends(auth)):
    with db() as c: ident=store(c,m,body)
    return {'id':ident}

@app.get('/api/memories')
def list_memories(m=Depends(auth)):
    with db() as c: return [dict(r) for r in memory_rows(c,m['household'])]

@app.post('/api/interpret')
def interpret(body:Message,m=Depends(auth)):
    raw=body.text.strip(); s=clean(raw)
    # Conservative parser: unsupported input asks for clarification instead of saving guesses.
    match=re.match(r'^(?:i (?:kept|put|left|placed|moved|stored) (?:my |the )?)(.+?)\s+(in|inside|on|under|beside|near|next to|into|at)\s+(.+)$',raw,re.I)
    if match:
        obj,rel,loc=match.groups()
        if re.search(r'\b(?:and|then)\b',loc,re.I):
            return {'action':'clarify_input','answer':'Please record one object and location at a time so I do not mix them up.'}
        return {'action':'propose','memory':dict(kind='location',subject=norm(obj),value=f'{rel} {loc}'.rstrip('.'),raw=raw,certainty='reported')}
    match=re.match(r'^(?:maine|main ne|मैंने)\s+(?:apn[aei]\s+|अपन[ाीे]\s+)?(.+?)\s+(.+?)\s+(?:mein|me|par|pe|में|पर)\s+(?:rakha|rakhi|rakh diya|रखा|रखी)(?:\s+(?:hai|है))?[.!।]?$',raw,re.I)
    if match:
        obj,loc=match.groups()
        return {'action':'propose','memory':dict(kind='location',subject=norm(obj),value=loc,raw=raw,certainty='reported')}
    if re.search(r'what did i do today|tell me about my day|aaj maine kya kiya|आज मैंने क्या किया',s):
        with db() as c: rows=memory_rows(c,m['household'])
        today=datetime.now(ZoneInfo('Asia/Kolkata')).date()
        events=[r for r in rows if r['kind']=='event' and datetime.fromisoformat(r['created']).astimezone(ZoneInfo('Asia/Kolkata')).date()==today]
        return {'action':'answer','answer':'Today you recorded: '+ '; '.join(r['value'] for r in reversed(events)) if events else 'No diary entries are recorded for today.','evidence':[dict(r) for r in events]}
    if re.search(r'\b(where|kahan|kidhar|find)\b|कहाँ|कहां|किधर',s):
        if re.search(r'bank.*(?:book|kitab)|reading.*(?:thing|use)|kaan.*(?:machine|lagat)',s) and not any(v in s for v in ('passbook','hearing aid','glasses')):
            obj='passbook' if 'bank' in s else ('hearing aid' if 'kaan' in s else 'glasses')
            return {'action':'clarify','subject':obj,'answer':f'Are you asking about your {obj}?'}
        return recall_subject(identify(s),raw,m)
    if re.match(r'^(?:diary:|today i |i went |i met |i had |aaj |आज )',s):
        return {'action':'propose','memory':dict(kind='event',subject='daily experience',value=re.sub(r'^diary:\s*','',raw,flags=re.I),raw=raw,certainty='reported')}
    return {'action':'clarify_input','answer':'I am not sure what to record. Try “I kept my keys in the drawer”, or start a diary entry with “Diary”. You can also use the memory form.'}

def recall_subject(subject, question, m):
    subject=norm(subject)
    if not subject: return {'action':'clarify_input','answer':'Which item are you looking for?'}
    with db() as c:
        rows=c.execute('SELECT m.*,u.name AS source,u.role AS source_role FROM memories m JOIN members u ON u.id=m.author WHERE m.household=? AND m.subject=? AND m.kind IN (\'location\',\'fact\') ORDER BY m.id DESC LIMIT 12',(m['household'],subject)).fetchall()
    if not rows:
        return {'action':'missing','subject':subject,'question':question,'answer':f'I have no saved information about {subject}. Would you like to ask your family?','evidence':[]}
    if re.search(r'\b(?:before that|previously|earlier)\b',clean(question)):
        if len(rows)<2:
            return {'action':'answer','answer':f'I have no earlier report about {subject}.','evidence':[]}
        row=rows[1]
        return {'action':'answer','answer':f"An earlier report from {row['source']} says: {row['value']}.",'evidence':[dict(row)]}
    latest=rows[0]; certain=next((r for r in rows if r['certainty']=='reported'),None)
    answer=f"{latest['source']} last reported: {latest['value']}."
    if latest['certainty']=='uncertain':
        answer=f"{latest['source']} was unsure: {latest['value']}."
        if certain: answer+=f" An earlier report from {certain['source']} says: {certain['value']}."
    elif len(rows)>1 and rows[1]['author']!=latest['author'] and clean(rows[1]['value'])!=clean(latest['value']):
        answer+=f" An earlier different report from {rows[1]['source']} says: {rows[1]['value']}. I cannot verify the actual location."
    return {'action':'answer','answer':answer,'evidence':[dict(r) for r in rows[:3]]}

@app.post('/api/recall')
def recall(body:Rescue,m=Depends(auth)): return recall_subject(body.subject,body.question,m)

@app.post('/api/rescue')
def rescue(body:Rescue,m=Depends(auth)):
    require(m,'patient'); subject=norm(body.subject)
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        old=c.execute("SELECT id FROM requests WHERE household=? AND subject=? AND status='pending'",(m['household'],subject)).fetchone()
        if old: return {'id':old['id'],'duplicate':True}
        ident=c.execute('INSERT INTO requests(household,author,subject,question,created) VALUES(?,?,?,?,?)',(m['household'],m['id'],subject,body.question,now())).lastrowid
    return {'id':ident,'duplicate':False}

@app.get('/api/rescue')
def requests_list(m=Depends(auth)):
    with db() as c:
        rows=c.execute('SELECT r.*,mem.value AS answer,u.name AS responder FROM requests r LEFT JOIN memories mem ON r.resolved_memory=mem.id LEFT JOIN members u ON mem.author=u.id WHERE r.household=? ORDER BY r.id DESC LIMIT 100',(m['household'],)).fetchall()
    return [dict(r) for r in rows]

@app.post('/api/rescue/{ident}/resolve')
def resolve(ident:int,body:Resolve,m=Depends(auth)):
    require(m,'caregiver')
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        r=c.execute('SELECT * FROM requests WHERE id=? AND household=?',(ident,m['household'])).fetchone()
        if not r: fail(404,'Request not found.')
        if r['status']!='pending': fail(409,'Already answered.')
        mid=store(c,m,Memory(kind='fact',subject=r['subject'],value=body.value,raw=body.value))
        c.execute("UPDATE requests SET status='resolved',resolved_memory=? WHERE id=?",(mid,ident))
    return {'id':ident,'memory_id':mid}

app.mount('/',StaticFiles(directory=ROOT/'static',html=True),name='frontend')

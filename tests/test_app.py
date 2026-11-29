import pytest
from fastapi.testclient import TestClient
import app as project

@pytest.fixture
def client(tmp_path,monkeypatch):
    monkeypatch.setattr(project,'DB',str(tmp_path/'test.db'))
    with TestClient(project.app) as c: yield c

def create(c,name='Mother'):
    r=c.post('/api/create',json={'name':name}); assert r.status_code==200
    d=r.json();return {'Authorization':'Bearer '+d['token']},d['invite']
def join(c,code,name='Daughter'):
    r=c.post('/api/join',json={'name':name,'invite':code});assert r.status_code==200
    return {'Authorization':'Bearer '+r.json()['token']}
def post(c,h,path,body):return c.post('/api/'+path,headers=h,json=body)
def interpret(c,h,text):return post(c,h,'interpret',{'text':text}).json()

def test_health_and_home(client):
    assert client.get('/').status_code==200
    assert client.get('/api/health').json()['api_key_required'] is False

def test_rescue_end_to_end(client):
    p,code=create(client); f=join(client,code)
    result=interpret(client,p,'Where is my bank passbook?');assert result['action']=='missing'
    body={k:result[k] for k in ('subject','question')}
    r=post(client,p,'rescue',body).json();assert not r['duplicate']
    assert post(client,p,'rescue',body).json()['duplicate']
    assert client.get('/api/rescue',headers=f).json()[0]['id']==r['id']
    assert post(client,f,f"rescue/{r['id']}/resolve",{'value':'second drawer'}).status_code==200
    answer=interpret(client,p,'Where is my passbook?');assert 'second drawer' in answer['answer'];assert 'Daughter' in answer['answer']
    assert client.get('/api/rescue',headers=p).json()[0]['status']=='resolved'
    assert post(client,f,f"rescue/{r['id']}/resolve",{'value':'other'}).status_code==409

def test_isolation(client):
    p,code=create(client);f=join(client,code);other,othercode=create(client,'Other');otherf=join(client,othercode)
    r=post(client,p,'rescue',{'subject':'keys','question':'Where?'}).json()
    assert client.get('/api/rescue',headers=otherf).json()==[]
    assert post(client,otherf,f"rescue/{r['id']}/resolve",{'value':'secret'}).status_code==404
    assert post(client,p,f"rescue/{r['id']}/resolve",{'value':'secret'}).status_code==403
    assert post(client,f,'rescue',{'subject':'keys','question':'Where?'}).status_code==403
    assert client.get('/api/memories').status_code==401

def test_one_time_invite(client):
    p,code=create(client);join(client,code)
    assert client.post('/api/join',json={'name':'Other','invite':code}).status_code==404

def test_arbitrary_object_and_spatial(client):
    p,_=create(client)
    r=interpret(client,p,'I kept my wooden flute under the pillow.');assert r['action']=='propose'
    assert client.get('/api/memories',headers=p).json()==[]
    assert post(client,p,'memories',r['memory']).status_code==200
    assert 'under the pillow' in interpret(client,p,'Where is my wooden flute?')['answer']

def test_conflict_and_certainty(client):
    p,code=create(client);f=join(client,code)
    for h,val,certainty in [(p,'bedroom','reported'),(f,'kitchen','reported'),(p,'garage','uncertain')]:
        assert post(client,h,'memories',dict(kind='location',subject='keys',value=val,raw=val,certainty=certainty)).status_code==200
    r=interpret(client,p,'Where are my keys?');assert 'unsure' in r['answer'] and 'kitchen' in r['answer'];assert len(r['evidence'])==3

def test_diary(client):
    p,_=create(client);r=interpret(client,p,'I went to the park.');assert r['action']=='propose'
    post(client,p,'memories',r['memory']);assert 'park' in interpret(client,p,'What did I do today?')['answer']

def test_cross_language_and_clarify(client):
    p,_=create(client);r=interpret(client,p,'Maine apna chashma bedroom mein rakha hai.');assert r['action']=='propose'
    post(client,p,'memories',r['memory']);assert 'bedroom' in interpret(client,p,'Where are my glasses?')['answer']
    assert interpret(client,p,'Where is my bank wali book?')['action']=='clarify'

def test_persistence(client):
    p,_=create(client);r=interpret(client,p,'I kept my keys in the drawer.');post(client,p,'memories',r['memory']);project.init()
    with TestClient(project.app) as fresh: assert 'drawer' in interpret(fresh,p,'Where are my keys?')['answer']

def test_historical_location(client):
    p,_=create(client)
    for text in ['I kept my keys in the bedroom.','I moved my keys into the kitchen.']:
        r=interpret(client,p,text);assert post(client,p,'memories',r['memory']).status_code==200
    assert 'kitchen' in interpret(client,p,'Where are my keys?')['answer']
    r=post(client,p,'recall',{'subject':'keys','question':'Where were they before that?'}).json()
    assert 'bedroom' in r['answer'] and len(r['evidence'])==1

def test_reject_ambiguous_compound_location(client):
    p,_=create(client)
    assert interpret(client,p,'I kept my keys in the drawer and my wallet on the table.')['action']=='clarify_input'
    assert client.get('/api/memories',headers=p).json()==[]

def test_blank_and_extra_fields(client):
    assert client.post('/api/create',json={'name':'   '}).status_code==422
    assert client.post('/api/create',json={'name':'x','role':'caregiver'}).status_code==422

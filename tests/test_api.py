import pytest
from pathlib import Path
from fastapi.testclient import TestClient
from app.main import create_app

@pytest.fixture
def client(tmp_path):
    pytest.importorskip('langgraph')
    keys={'analyst':{'tenant':'a','actor':'a1','role':'analyst'},'reviewer':{'tenant':'a','actor':'a2','role':'reviewer'},'other':{'tenant':'b','actor':'b1','role':'analyst'}}
    with TestClient(create_app(tmp_path/'api.db',keys,True)) as c: yield c

def test_run_review_isolation(client):
    import json
    data=json.loads(Path('examples/scenario.json').read_text())
    a={'X-API-Key':'analyst'}; rev={'X-API-Key':'reviewer'}; other={'X-API-Key':'other'}
    assert client.get('/api/graph').status_code==401
    r=client.post('/api/simulations',json=data,headers=a); assert r.status_code==201,r.text
    body=r.json(); id=body['id']; path='/api/simulations/'+id
    assert set(body['trace'])=={'supervisor','audience','campaign','creative','governance','simulation','evaluator','synthesizer'}
    assert client.get(path,headers=other).status_code==404
    assert client.post(path+'/decision',json={'decision':'approved','reason':'reviewed'},headers=a).status_code==403
    assert client.post(path+'/decision',json={'decision':'approved','reason':'reviewed'},headers=rev).status_code==200
    assert client.get(path,headers=a).json()['status']=='approved'
    assert client.post(path+'/decision',json={'decision':'rejected','reason':'reviewed'},headers=rev).status_code==409

def test_blocked(client):
    import json
    data=json.loads(Path('examples/scenario.json').read_text()); data['frequency']=10
    r=client.post('/api/simulations',json=data,headers={'X-API-Key':'analyst'}); assert r.status_code==201
    assert r.json()['status']=='blocked'

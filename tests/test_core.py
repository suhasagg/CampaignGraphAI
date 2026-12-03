import json, sqlite3
from pathlib import Path
import pytest
from app.models import Scenario, GraphImport, GraphEdge
from app.simulation import simulate
from app.seed import demo_graph
from app.retrieval import retrieve
from app.store import Store

@pytest.fixture
def scenario(): return Scenario.model_validate_json(Path('examples/scenario.json').read_text())

def test_paired_identical(scenario):
    s=scenario.model_copy(update={'proposed':scenario.baseline,'creative':scenario.baseline_creative,'journey':scenario.baseline_journey,'frequency':scenario.baseline_frequency})
    r=simulate(s)
    assert all(v['mean']==0 and v['p05']==0 and v['p95']==0 for v in r['delta'].values())

def test_reproducible(scenario):
    r=simulate(scenario); assert r==simulate(scenario)
    assert 0<=r['probability_positive_contribution']<=1
    assert r['delta']['revenue']['p05']<=r['delta']['revenue']['p95']

def test_graph_paths():
    r=retrieve(demo_graph().model_dump(),'loyal email campaign',['loyal'],k=0)
    ids={x['id'] for x in r['evidence']}; assert {'loyal','spring','email'}<=ids
    assert any(len(x['path'])==2 for x in r['evidence'])
    assert all(x['source'] for x in r['evidence'])

def test_tenant_and_atomic_import(tmp_path):
    st=Store(tmp_path/'test.db'); st.init_tenant('a',True); st.init_tenant('b')
    assert len(st.graph('a')['nodes'])>0 and st.graph('b')['nodes']==[]
    with pytest.raises(sqlite3.IntegrityError): st.ingest('b',GraphImport(nodes=[],edges=[GraphEdge(src='loyal',dst='email',relation='USES')]))
    assert st.graph('b')['edges']==[]

def test_approval_atomic(tmp_path):
    st=Store(tmp_path/'test.db'); st.init_tenant('a'); st.save('a',{'id':'r','status':'pending_review','scenario':{'question':'test'}},'x')
    assert st.get('b','r') is None
    assert st.decide('a','r','approved','y','reason')
    assert not st.decide('a','r','rejected','z','reason')
    assert len(st.audit('a','r'))==2

def test_invalid_budget(scenario):
    with pytest.raises(ValueError): Scenario.model_validate({**scenario.model_dump(),'baseline':{'email':0,'search':0,'social':0}})

def test_policy_gate(scenario):
    from app.workflow import evaluator
    s={'scenario':scenario.model_copy(update={'frequency':10}).model_dump(),'graph':demo_graph().model_dump(),'simulation':simulate(scenario)}
    for k in ['audience','campaign','creative','governance']: s[k]={'evidence':[{'id':'x'}]}
    assert evaluator(s)['evaluation']['blocked']

def test_narrative_citation_validation():
    from app.narrative import validate_narrative
    assert validate_narrative('{"explanation":"Holdout required","citation_ids":["exp1"]}',{'exp1'})['citation_ids']==['exp1']
    with pytest.raises(ValueError): validate_narrative('{"explanation":"Holdout required","citation_ids":["invented"]}',{'exp1'})

def test_specialist_pipeline_without_runtime(scenario):
    from app.workflow import supervisor,specialist,simulation,evaluator,synthesize
    s={'scenario':scenario.model_dump(),'graph':demo_graph().model_dump()}
    s.update(supervisor(s))
    for name in ['audience','campaign','creative','governance']: s.update(specialist(name,name)(s))
    s.update(simulation(s)); s.update(evaluator(s)); s.update(synthesize(s))
    assert s['recommendation']['status']=='pending_review'
    assert s['recommendation']['citations']

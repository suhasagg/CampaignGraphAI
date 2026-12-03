from typing import TypedDict, Annotated
import operator
from app.retrieval import retrieve
from app.simulation import simulate
from app.models import Scenario
from app.narrative import generate

class State(TypedDict,total=False):
    scenario:dict
    graph:dict
    tasks:dict
    audience:dict
    campaign:dict
    creative:dict
    governance:dict
    simulation:dict
    evaluation:dict
    recommendation:dict
    trace:Annotated[list[str],operator.add]

def supervisor(s):
    q=Scenario.model_validate(s['scenario'])
    return {'tasks':{'audience':[q.audience],'campaign':['email','search','social'],'creative':[q.creative,q.baseline_creative,q.journey,q.baseline_journey],'governance':['consent','fatigue']},'trace':['supervisor']}

def specialist(name,focus):
    def node(s):
        sc=s['scenario']; r=retrieve(s['graph'],sc['question']+' '+focus,s['tasks'][name],limit=16)
        return {name:r,'trace':[name]}
    return node

def simulation(s):
    return {'simulation':simulate(Scenario.model_validate(s['scenario'])),'trace':['simulation']}

def evaluator(s):
    q=Scenario.model_validate(s['scenario']); issues=[]
    if q.frequency>(3 if q.audience=='dormant' else 5): issues.append('Frequency exceeds demonstration policy.')
    ids={n['id'] for n in s['graph']['nodes']}
    if not {'consent','fatigue',q.audience}.issubset(ids): issues.append('Required audience or governance evidence missing.')
    if any(not s[k]['evidence'] for k in ['audience','campaign','creative','governance']): issues.append('Missing specialist evidence.')
    p=s['simulation']['probability_positive_contribution']
    return {'evaluation':{'blocked':bool(issues),'issues':issues,'risk':'high' if issues or p<.5 else 'uncertain' if p<.9 else 'model_positive','causality':'not_established'},'trace':['evaluator']}

def synthesize(s):
    result=s['simulation']; e=s['evaluation']; evidence={n['id']:n for k in ['audience','campaign','creative','governance'] for n in s[k]['evidence']}
    action='Do not proceed: policy or evidence gate failed.' if e['blocked'] else 'Consider a randomized holdout test; do not activate automatically.' if result['probability_positive_contribution']>=.5 else 'Retain baseline for now; validate alternatives experimentally.'
    return {'recommendation':{'action':action,'status':'blocked' if e['blocked'] else 'pending_review','citations':[{'id':n['id'],'source':n['source'],'label':n['label']} for n in evidence.values()], 'note':'Graph context supports exploration, not numerical causal identification. Simulation priors are separately versioned.', **generate(s,evidence)},'trace':['synthesizer']}

def build_workflow():
    from langgraph.graph import StateGraph, START, END
    g=StateGraph(State); g.add_node('supervisor',supervisor)
    for name,focus in [('audience','customer audience segment eligibility'),('campaign','campaign channel historic experiment'),('creative','creative journey offer storytelling'),('governance','policy consent frequency fatigue')]:
        # Each specialist is a native compiled subgraph with its own input/output state.
        child=StateGraph(State); child.add_node('retrieve',specialist(name,focus)); child.add_edge(START,'retrieve'); child.add_edge('retrieve',END)
        # Wrapper returns only the branch's own fields, avoiding parallel state conflicts.
        compiled=child.compile()
        def invoke(s,compiled=compiled,name=name):
            out=compiled.invoke({k:s[k] for k in ('scenario','graph','tasks')}); return {name:out[name],'trace':[name]}
        g.add_node(name,invoke); g.add_edge('supervisor',name)
    for name,fn in [('simulation',simulation),('evaluator',evaluator),('synthesizer',synthesize)]: g.add_node(name,fn)
    g.add_edge(START,'supervisor'); g.add_edge(['audience','campaign','creative','governance'],'simulation'); g.add_edge('simulation','evaluator'); g.add_edge('evaluator','synthesizer'); g.add_edge('synthesizer',END)
    return g.compile()

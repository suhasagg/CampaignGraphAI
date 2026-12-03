import math, re, os
from collections import Counter, defaultdict, deque
import numpy as np

def tokens(s): return re.findall(r'[a-z0-9]+',s.lower())

def rank(query,nodes):
    docs=[Counter(tokens(n['label']+' '+n['text']+' '+n['kind'])) for n in nodes]
    df=Counter(w for d in docs for w in d)
    def vec(d): return {w:(1+math.log(v))*math.log(1+(len(docs)+1)/(1+df[w])) for w,v in d.items()}
    q=vec(Counter(tokens(query))); qnorm=math.sqrt(sum(v*v for v in q.values())) or 1
    scores=[]
    for d in docs:
        v=vec(d); norm=math.sqrt(sum(x*x for x in v.values())) or 1
        scores.append(sum(x*v.get(w,0) for w,x in q.items())/(qnorm*norm))
    return scores

def semantic_rank(query,nodes):
    # Explicit opt-in: graph text leaves the service when enabled.
    if os.getenv('ENABLE_REMOTE_EMBEDDINGS','false').lower()!='true' or not nodes: return None
    if len(nodes)>256: return None
    from openai import OpenAI
    client=OpenAI(timeout=15,max_retries=1)
    out=client.embeddings.create(model=os.getenv('EMBEDDING_MODEL','text-embedding-3-small'),input=[query]+[n['label']+' '+n['text'] for n in nodes])
    m=np.asarray([x.embedding for x in sorted(out.data,key=lambda x:x.index)])
    m=m/np.maximum(np.linalg.norm(m,axis=1,keepdims=True),1e-12)
    return (m[1:]@m[0]).tolist()

def retrieve(graph,query,anchors=(),k=5,depth=2,limit=20):
    nodes=graph['nodes']; lookup={n['id']:n for n in nodes}; edges=graph['edges']
    lexical=rank(query,nodes); mode='tfidf_graph'
    try:
        sem=semantic_rank(query,nodes)
        if sem is not None:
            lexical=[.55*a+.45*max(0,b) for a,b in zip(lexical,sem)]; mode='hybrid_embedding_graph'
    except Exception:
        mode='tfidf_graph_remote_unavailable'
    ranked=sorted(zip(nodes,lexical),key=lambda x:(-x[1],x[0]['id']))
    roots=list(dict.fromkeys([a for a in anchors if a in lookup]+[n['id'] for n,s in ranked[:k] if s>0]))[:limit]
    adj=defaultdict(list)
    for e in edges:
        adj[e['src']].append((e['dst'],e)); adj[e['dst']].append((e['src'],e))
    paths={i:[] for i in roots}; queue=deque((i,0) for i in roots)
    while queue and len(paths)<limit:
        u,d=queue.popleft()
        if d>=depth: continue
        for v,e in adj[u]:
            if v in paths: continue
            paths[v]=paths[u]+[e]; queue.append((v,d+1))
            if len(paths)>=limit: break
    return {'mode':mode,'roots':roots,'evidence':[dict(lookup[i],path=p) for i,p in paths.items()], 'relationships':[e for e in edges if e['src'] in paths and e['dst'] in paths]}

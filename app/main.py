import os, json, secrets, sqlite3, uuid
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException, Header, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from app.models import Scenario, GraphImport, Approval
from app.store import Store
from app.workflow import build_workflow

STATIC=Path(__file__).parent/'static'

def create_app(db_path=None, keys=None, seed_demo=None):
    production=os.getenv('APP_ENV','development')=='production'
    if keys is None:
        raw=os.getenv('CAMPAIGN_API_KEYS')
        if production and not raw: raise RuntimeError('Configure CAMPAIGN_API_KEYS in production')
        keys=json.loads(raw) if raw else {'demo-analyst':{'tenant':'demo','actor':'analyst','role':'analyst'},'demo-reviewer':{'tenant':'demo','actor':'reviewer','role':'reviewer'},'demo-admin':{'tenant':'demo','actor':'admin','role':'admin'}}
    if not keys or any(not k or not {'tenant','actor','role'}<=v.keys() or v['role'] not in {'analyst','reviewer','admin'} for k,v in keys.items()): raise RuntimeError('Invalid API key configuration')
    if production and any(len(k)<32 or k.startswith('demo-') for k in keys): raise RuntimeError('Production requires strong keys')
    seed_demo=(not production) if seed_demo is None else seed_demo
    store=Store(db_path or os.getenv('DB_PATH','data/campaign.db'))
    for v in keys.values(): store.init_tenant(v['tenant'],seed_demo)
    @asynccontextmanager
    async def lifespan(app):
        app.state.workflow=build_workflow(); yield
    app=FastAPI(title='CampaignGraph AI',version='1.0.0',lifespan=lifespan)
    app.mount('/static',StaticFiles(directory=STATIC),name='static')
    def principal(x_api_key:str=Header(default='')):
        match=next((v for k,v in keys.items() if secrets.compare_digest(k.encode(),x_api_key.encode())),None)
        if not match: raise HTTPException(401,'Invalid API key')
        return match
    def role(p,*roles):
        if p['role'] not in roles: raise HTTPException(403,'Insufficient permissions')
    @app.get('/',include_in_schema=False)
    def home(): return FileResponse(STATIC/'index.html')
    @app.get('/health')
    def health(): return {'status':'ok'}
    @app.get('/api/graph')
    def graph(p=Depends(principal)): return store.graph(p['tenant'])
    @app.post('/api/graph/import')
    def ingest(batch:GraphImport,p=Depends(principal)):
        role(p,'admin')
        try: store.ingest(p['tenant'],batch)
        except (sqlite3.IntegrityError,ValueError) as e: raise HTTPException(422,'Invalid graph references or quota exceeded') from e
        return {'nodes':len(batch.nodes),'edges':len(batch.edges)}
    @app.post('/api/simulations',status_code=201)
    def run(s:Scenario,req:Request,p=Depends(principal)):
        role(p,'analyst','admin')
        result=req.app.state.workflow.invoke({'scenario':s.model_dump(),'graph':store.graph(p['tenant']),'trace':[]})
        out={k:result[k] for k in ['scenario','audience','campaign','creative','governance','simulation','evaluation','recommendation','trace']}
        out.update(id=str(uuid.uuid4()),status=result['recommendation']['status'],created_by=p['actor'])
        store.save(p['tenant'],out,p['actor']); return out
    @app.get('/api/simulations')
    def history(p=Depends(principal)): return store.history(p['tenant'])
    @app.get('/api/simulations/{id}')
    def get(id:str,p=Depends(principal)):
        out=store.get(p['tenant'],id)
        if out is None: raise HTTPException(404,'Run not found')
        return out
    @app.post('/api/simulations/{id}/decision')
    def decision(id:str,body:Approval,p=Depends(principal)):
        role(p,'reviewer','admin'); out=store.get(p['tenant'],id)
        if not out: raise HTTPException(404,'Run not found')
        if out['created_by']==p['actor']: raise HTTPException(403,'Independent reviewer required')
        if not store.decide(p['tenant'],id,body.decision,p['actor'],body.reason): raise HTTPException(409,'Run not pending review')
        return {'id':id,'status':body.decision,'activation':False}
    @app.get('/api/simulations/{id}/audit')
    def audit(id:str,p=Depends(principal)):
        if not store.get(p['tenant'],id): raise HTTPException(404,'Run not found')
        return store.audit(p['tenant'],id)
    return app

app=create_app()

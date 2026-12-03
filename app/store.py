import sqlite3, json, os
from contextlib import contextmanager
from pathlib import Path
from app.models import GraphImport
from app.seed import demo_graph

class Store:
    def __init__(self,path):
        self.path=str(path)
        Path(self.path).parent.mkdir(parents=True,exist_ok=True)
        with self.connect() as c:
            c.executescript('''
            PRAGMA journal_mode=WAL;
            CREATE TABLE IF NOT EXISTS tenants (tenant TEXT PRIMARY KEY);
            CREATE TABLE IF NOT EXISTS nodes (tenant TEXT,id TEXT,data TEXT NOT NULL,PRIMARY KEY(tenant,id));
            CREATE TABLE IF NOT EXISTS edges (tenant TEXT,src TEXT,dst TEXT,relation TEXT,PRIMARY KEY(tenant,src,dst,relation),FOREIGN KEY(tenant,src) REFERENCES nodes(tenant,id),FOREIGN KEY(tenant,dst) REFERENCES nodes(tenant,id));
            CREATE TABLE IF NOT EXISTS runs (tenant TEXT,id TEXT,data TEXT NOT NULL,status TEXT NOT NULL,created TEXT DEFAULT CURRENT_TIMESTAMP,PRIMARY KEY(tenant,id));
            CREATE TABLE IF NOT EXISTS audit (seq INTEGER PRIMARY KEY AUTOINCREMENT,tenant TEXT,run_id TEXT,event TEXT,actor TEXT,detail TEXT,created TEXT DEFAULT CURRENT_TIMESTAMP);
            ''')
    @contextmanager
    def connect(self):
        c=sqlite3.connect(self.path,timeout=10)
        c.execute('PRAGMA foreign_keys=ON')
        try:
            with c: yield c
        finally: c.close()
    def init_tenant(self,tenant,seed=False):
        with self.connect() as c:
            added=c.execute('INSERT OR IGNORE INTO tenants VALUES (?)',(tenant,)).rowcount
            if added and seed: self._import(c,tenant,demo_graph())
    def _import(self,c,tenant,batch):
        for n in batch.nodes:
            c.execute('INSERT INTO nodes VALUES (?,?,?) ON CONFLICT(tenant,id) DO UPDATE SET data=excluded.data',(tenant,n.id,n.model_dump_json()))
        for e in batch.edges:
            c.execute('INSERT OR IGNORE INTO edges VALUES (?,?,?,?)',(tenant,e.src,e.dst,e.relation))
        count=c.execute('SELECT COUNT(*) FROM nodes WHERE tenant=?',(tenant,)).fetchone()[0]
        edges=c.execute('SELECT COUNT(*) FROM edges WHERE tenant=?',(tenant,)).fetchone()[0]
        if count>10000 or edges>50000: raise ValueError('Tenant graph quota exceeded')
    def ingest(self,tenant,batch:GraphImport):
        with self.connect() as c: self._import(c,tenant,batch)
    def graph(self,tenant):
        with self.connect() as c:
            c.execute('BEGIN')
            nodes=[json.loads(r[0]) for r in c.execute('SELECT data FROM nodes WHERE tenant=? ORDER BY id',(tenant,))]
            edges=[dict(src=a,dst=b,relation=r) for a,b,r in c.execute('SELECT src,dst,relation FROM edges WHERE tenant=? ORDER BY src,dst,relation',(tenant,))]
        return {'nodes':nodes,'edges':edges}
    def save(self,tenant,run,actor):
        with self.connect() as c:
            c.execute('INSERT INTO runs(tenant,id,data,status) VALUES (?,?,?,?)',(tenant,run['id'],json.dumps(run,allow_nan=False),run['status']))
            c.execute('INSERT INTO audit(tenant,run_id,event,actor,detail) VALUES (?,?,?,?,?)',(tenant,run['id'],'created',actor,run['status']))
    def get(self,tenant,id):
        with self.connect() as c:
            row=c.execute('SELECT data,status FROM runs WHERE tenant=? AND id=?',(tenant,id)).fetchone()
            if not row: return None
            data=json.loads(row[0]); data['status']=row[1]; return data
    def history(self,tenant):
        with self.connect() as c:
            return [dict(id=i,status=s,created=t,question=json.loads(d)['scenario']['question']) for i,s,t,d in c.execute('SELECT id,status,created,data FROM runs WHERE tenant=? ORDER BY created DESC,rowid DESC LIMIT 50',(tenant,))]
    def decide(self,tenant,id,decision,actor,reason):
        with self.connect() as c:
            changed=c.execute("UPDATE runs SET status=? WHERE tenant=? AND id=? AND status='pending_review'",(decision,tenant,id)).rowcount
            if changed: c.execute('INSERT INTO audit(tenant,run_id,event,actor,detail) VALUES (?,?,?,?,?)',(tenant,id,decision,actor,reason))
        return bool(changed)
    def audit(self,tenant,id):
        with self.connect() as c:
            return [dict(event=e,actor=a,detail=d,created=t) for e,a,d,t in c.execute('SELECT event,actor,detail,created FROM audit WHERE tenant=? AND run_id=? ORDER BY seq',(tenant,id))]

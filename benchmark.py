import tempfile,time,json
from pathlib import Path
from engine import Index
with tempfile.TemporaryDirectory() as t:
 i=Index(Path(t)/'test.db');start=time.perf_counter();stats=i.index('demo_repo');index_ms=(time.perf_counter()-start)*1000;cases=[('verify password','auth.py'),('login payload','routes.py'),('authenticate stored users','auth.py')];rr=[];recall=[];lat=[]
 for q,expected in cases:
  start=time.perf_counter();hits=i.search(q,3);lat.append((time.perf_counter()-start)*1000);rank=next((j+1 for j,h in enumerate(hits) if h['path']==expected),None);rr.append(1/rank if rank else 0);recall.append(bool(rank))
 print(json.dumps({'fixture_queries':len(cases),'index_ms':index_ms,'recall_at_3':sum(recall)/len(cases),'mrr':sum(rr)/len(cases),'mean_query_ms':sum(lat)/len(lat),'index':stats},indent=2))

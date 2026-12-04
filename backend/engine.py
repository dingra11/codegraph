"""Local Python code intelligence: AST, SQLite graph, hashed vector search and BM25."""
import ast,hashlib,math,re,sqlite3,collections,os
from pathlib import Path
from functools import lru_cache

@lru_cache(maxsize=1)
def embedding_model():
 from sentence_transformers import SentenceTransformer
 return SentenceTransformer(os.environ["EMBEDDING_MODEL"])

def neural_rank(docs,q):
 import faiss,numpy as np
 model=embedding_model();matrix=np.asarray(model.encode(docs,normalize_embeddings=True),dtype="float32");query=np.asarray(model.encode([q],normalize_embeddings=True),dtype="float32");idx=faiss.IndexFlatIP(matrix.shape[1]);idx.add(matrix);scores,ids=idx.search(query,len(docs));return [(float(s),int(i)) for s,i in zip(scores[0],ids[0]) if i>=0]
TOKEN=re.compile(r'[A-Za-z_][A-Za-z_0-9]*')
def words(s):
 out=[]
 for x in TOKEN.findall(s):
  out.append(x.lower());out.extend(p.lower() for p in re.findall(r'[A-Z]?[a-z]+|[A-Z]+(?=[A-Z]|$)|\d+',x.replace('_',' ')) if p.lower()!=x.lower())
 return out

def vec(s):
 d=collections.Counter();
 for w in words(s):
  h=int.from_bytes(hashlib.blake2b(w.encode(),digest_size=8).digest(),'big');d[h%2048]+=1 if h>>63 else -1
 n=math.sqrt(sum(v*v for v in d.values())) or 1;return {k:v/n for k,v in d.items()}

def parse(path,source):
 try:tree=ast.parse(source)
 except SyntaxError:return [],[]
 lines=source.splitlines();chunks=[];edges=[];module=path[:-3].replace('/','.');module=module.removesuffix('.__init__')
 def add(name,kind,node,start,end):
  id=f'{path}:{name}:{start}';chunks.append((id,path,name,kind,start,end,'\n'.join(lines[start-1:end])[:24000],module));return id
 root=add(module,'module',tree,1,max(1,min(len(lines),60)))
 def visit(node,parent,prefix):
  for child in ast.iter_child_nodes(node):
   if isinstance(child,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)):
    name=prefix+child.name;cid=add(name,'class' if isinstance(child,ast.ClassDef) else 'function',child,child.lineno,child.end_lineno);edges.append((parent,cid,'defines'));visit(child,cid,name+'.')
   elif isinstance(child,ast.Import):
    for alias in child.names:edges.append((parent,alias.name,'import'))
   elif isinstance(child,ast.ImportFrom):
    mod=child.module or ''
    if child.level:
     parts=module.split('.') if path.endswith('/__init__.py') else module.split('.')[:-1];parts=parts[:max(0,len(parts)-child.level+1)];mod='.'.join(parts+([mod] if mod else []))
    for alias in child.names:edges.append((parent,mod+'.'+alias.name if mod else alias.name,'import'))
   elif isinstance(child,ast.Call):
    if isinstance(child.func,ast.Name):edges.append((parent,child.func.id,'possible_call'))
    elif isinstance(child.func,ast.Attribute):edges.append((parent,child.func.attr,'possible_call'))
    visit(child,parent,prefix)
   else:visit(child,parent,prefix)
 visit(tree,root,'');return chunks,edges

class Index:
 def __init__(self,db):
  self.db=db
  with self.connect() as c:c.executescript('''CREATE TABLE IF NOT EXISTS files(path TEXT PRIMARY KEY,digest TEXT);CREATE TABLE IF NOT EXISTS chunks(id TEXT PRIMARY KEY,path TEXT,name TEXT,kind TEXT,start INT,end INT,source TEXT,module TEXT);CREATE TABLE IF NOT EXISTS edges(src TEXT,dst TEXT,kind TEXT);''')
 def connect(self):
  c=sqlite3.connect(self.db,timeout=10);c.row_factory=sqlite3.Row;return c
 def index(self,root):
  root=Path(root).resolve();assert root.is_dir();paths={}; skipped=0
  for base,dirs,files in os.walk(root,followlinks=False):
   dirs[:]=sorted(d for d in dirs if not d.startswith('.') and d not in {'venv','node_modules','__pycache__','vendor','build','dist'} and not (Path(base)/d).is_symlink())
   for f in sorted(files):
    p=Path(base)/f
    if p.suffix!='.py' or p.is_symlink() or f.startswith('.') or any(x in f.lower() for x in ('secret','credential','password','token','private_key')):continue
    if p.stat().st_size>256000:skipped+=1;continue
    if len(paths)>=1000:raise ValueError('repository exceeds 1000 Python files')
    raw=p.read_bytes()
    if b'-----BEGIN PRIVATE KEY-----' in raw or b'-----BEGIN RSA PRIVATE KEY-----' in raw:skipped+=1;continue
    try:source=raw.decode('utf-8')
    except UnicodeDecodeError:skipped+=1;continue
    paths[p.relative_to(root).as_posix()]=(hashlib.sha256(raw).hexdigest(),source)
  changed=0
  with self.connect() as c:
   previous={r['path']:r['digest'] for r in c.execute('SELECT * FROM files')}
   for path in set(previous)-set(paths):self.remove(c,path);changed+=1
   for path,(digest,source) in paths.items():
    if previous.get(path)==digest:continue
    self.remove(c,path);chunks,edges=parse(path,source);c.executemany('INSERT INTO chunks VALUES (?,?,?,?,?,?,?,?)',chunks);c.executemany('INSERT INTO edges VALUES (?,?,?)',edges);c.execute('INSERT INTO files VALUES (?,?)',(path,digest));changed+=1
   count=c.execute('SELECT count(*) FROM chunks').fetchone()[0]
  return {'files':len(paths),'changed':changed,'chunks':count,'skipped':skipped}
 def remove(self,c,path):
  c.execute('DELETE FROM edges WHERE src IN (SELECT id FROM chunks WHERE path=?)',(path,));c.execute('DELETE FROM chunks WHERE path=?',(path,));c.execute('DELETE FROM files WHERE path=?',(path,))
 def data(self):
  with self.connect() as c:rows=[dict(r) for r in c.execute('SELECT * FROM chunks')];edges=[tuple(r) for r in c.execute('SELECT * FROM edges')]
  byid={r['id']:r for r in rows};names=collections.defaultdict(list)
  for r in rows:
   for name in {r['name'],r['name'].split('.')[-1],r['module']+'.'+r['name']}:
    names[name].append(r['id'])
  resolved=[]
  for a,b,k in edges:
   targets=[b] if b in byid else names.get(b,[])
   for t in targets[:10]:
    if a!=t:resolved.append({'source':a,'target':t,'type':k})
  return rows,resolved
 def search(self,q,k=5):
  rows,edges=self.data()
  if not rows:return []
  docs=[r['name']+' '+r['name']+' '+r['path']+' '+r['source'] for r in rows];counts=[collections.Counter(words(d)) for d in docs];df=collections.Counter(w for c in counts for w in c);avg=sum(sum(c.values()) for c in counts)/len(rows) or 1;terms=set(words(q));qv=vec(q)
  lex=[];semantic=[]
  for i,(doc,c) in enumerate(zip(docs,counts)):
   score=sum(math.log(1+(len(rows)-df[w]+.5)/(df[w]+.5))*c[w]*2.2/(c[w]+1.2*(.25+.75*sum(c.values())/avg)) for w in terms if c[w]);lex.append((score,i));semantic.append((sum(qv.get(j,0)*v for j,v in vec(doc).items()),i))
  if os.getenv("EMBEDDING_MODEL"):semantic=neural_rank(docs,q)
  fused=collections.defaultdict(float)
  for ranking in (lex,semantic):
   for rank,(score,i) in enumerate(sorted(ranking,reverse=True)[:max(20,k*3)]):
    if score>0:fused[rows[i]['id']]+=1/(60+rank+1)
  seeds=set(sorted(fused,key=fused.get,reverse=True)[:k]);base=dict(fused)
  for edge in edges:
   a,b=edge['source'],edge['target']
   if a in seeds:fused[b]+=base[a]*.15
   if b in seeds:fused[a]+=base[b]*.10
  byid={r['id']:r for r in rows};return [{**byid[i],'score':round(fused[i],6)} for i in sorted(fused,key=lambda i:(-fused[i],i))[:k]]

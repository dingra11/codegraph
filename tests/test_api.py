import os,tempfile,sys,unittest
from pathlib import Path
from fastapi.testclient import TestClient
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
class API(unittest.TestCase):
 def test_api(self):
  with tempfile.TemporaryDirectory() as t:
   os.environ['DATA_DIR']=t;os.environ['REPO_ROOT']=str(Path('demo_repo').resolve())
   from app import app
   with TestClient(app) as c:
    self.assertEqual(c.post('/repositories',json={'path':'..'}).status_code,400);rid=c.post('/repositories',json={'path':'.'}).json()['id'];self.assertEqual(c.post(f'/repositories/{rid}/index').json()['files'],2);r=c.post('/query',json={'repository_id':rid,'question':'verify password'});self.assertEqual(r.status_code,200);self.assertTrue(r.json()['citations']);self.assertTrue(c.get(f'/repositories/{rid}/graph').json()['edges']);self.assertEqual(c.delete(f'/repositories/{rid}').status_code,200)
if __name__=='__main__':unittest.main()

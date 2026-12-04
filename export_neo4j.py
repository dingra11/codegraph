"""Optional graph export. Run only against a database you control."""
import argparse,os
from neo4j import GraphDatabase
from engine import Index
p=argparse.ArgumentParser();p.add_argument('sqlite_index');p.add_argument('--namespace',required=True);a=p.parse_args();nodes,edges=Index(a.sqlite_index).data();namespace=a.namespace
with GraphDatabase.driver(os.getenv('NEO4J_URI','bolt://localhost:7687'),auth=(os.getenv('NEO4J_USER','neo4j'),os.environ['NEO4J_PASSWORD'])) as driver:
 def replace(tx):
  tx.run('MATCH (n:CodeGraphSymbol {namespace:$ns}) DETACH DELETE n',ns=namespace).consume()
  tx.run('UNWIND $nodes AS n CREATE (:CodeGraphSymbol {namespace:$ns,id:n.id,name:n.name,path:n.path,kind:n.kind,start:n.start,end:n.end})',ns=namespace,nodes=[{k:v for k,v in n.items() if k!='source'} for n in nodes]).consume()
  tx.run('UNWIND $edges AS e MATCH (a:CodeGraphSymbol {namespace:$ns,id:e.source}),(b:CodeGraphSymbol {namespace:$ns,id:e.target}) CREATE (a)-[:CODE_EDGE {kind:e.type}]->(b)',ns=namespace,edges=edges).consume()
 with driver.session() as session:session.execute_write(replace)
print(f'Exported {len(nodes)} symbols and {len(edges)} edges to {namespace}')

import http.client
import json
from datetime import datetime,timezone,timedelta
from pathlib import Path
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from app import IncidentStore, handler_for, init_db, view, validate

BASE={"title":"Test","service":"Réseau","priority":"P2","assignee":"Équipe test","status":"Ouvert","description":"Contexte"}
class TestStore(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.db=Path(self.temp.name)/"test.db"
        init_db(self.db,False)
        self.store=IncidentStore(self.db)
    def tearDown(self): self.temp.cleanup()
    def test_create(self):
        i=self.store.create(BASE)
        self.assertEqual(i["title"],"Test")
        self.assertEqual(len(self.store.list()),1)
    def test_validation(self):
        with self.assertRaises(ValueError): validate(dict(BASE,priority="P0"))
        with self.assertRaises(ValueError): validate(dict(BASE,title=" "))
        with self.assertRaises(ValueError): validate(dict(BASE,extra="not allowed"))
    def test_resolve(self):
        i=self.store.create(BASE)
        updated=self.store.update(i["id"],dict(BASE,status="Résolu"))
        self.assertIsNotNone(updated["resolved_at"])
        self.assertIsNotNone(updated["resolution_hours"])
    def test_reopen(self):
        i=self.store.create(dict(BASE,status="Résolu"))
        updated=self.store.update(i["id"],BASE)
        self.assertIsNone(updated["resolved_at"])
        self.assertEqual(updated["created_at"],i["created_at"])
    def test_missing(self):
        self.assertIsNone(self.store.update(999,BASE))
    def test_sla(self):
        now=datetime(2026,1,1,10,tzinfo=timezone.utc)
        row=dict(BASE,created_at=(now-timedelta(hours=9)).isoformat(),resolved_at=None)
        self.assertTrue(view(row,now)["sla_breached"])
        self.assertFalse(view(dict(row,priority="P3"),now)["sla_breached"])
    def test_seed(self):
        init_db(self.db,True);init_db(self.db,True)
        self.assertEqual(len(self.store.list()),8)

class TestHTTP(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        db=Path(self.temp.name)/"http.db";init_db(db,False)
        self.server=ThreadingHTTPServer(("127.0.0.1",0),handler_for(IncidentStore(db),0))
        port=self.server.server_port
        self.server.RequestHandlerClass=handler_for(IncidentStore(db),port)
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
        self.port=port
    def tearDown(self):
        self.server.shutdown();self.server.server_close();self.thread.join();self.temp.cleanup()
    def call(self,method,path,data=None,headers=None):
        con=http.client.HTTPConnection("127.0.0.1",self.port,timeout=3)
        h={"Content-Type":"application/json",**(headers or {})}
        con.request(method,path,body=json.dumps(data).encode() if data is not None else None,headers=h)
        r=con.getresponse();body=r.read();con.close();return r.status,body
    def test_workflow(self):
        status,body=self.call("POST","/api/incidents",BASE)
        self.assertEqual(status,201)
        i=json.loads(body)
        status,body=self.call("PUT",f"/api/incidents/{i['id']}",dict(BASE,status="Résolu"))
        self.assertEqual(status,200)
        self.assertEqual(json.loads(body)["status"],"Résolu")
        status,body=self.call("GET","/api/incidents")
        self.assertEqual(len(json.loads(body)),1)
    def test_validation(self):
        self.assertEqual(self.call("POST","/api/incidents",dict(BASE,service="bad"))[0],400)
    def test_wrong_origin(self):
        self.assertEqual(self.call("POST","/api/incidents",BASE,{"Origin":"https://example.invalid"})[0],403)
    def test_wrong_host(self):
        self.assertEqual(self.call("GET","/api/incidents",headers={"Host":"example.invalid"})[0],403)
    def test_static(self):
        self.assertIn(b"InfraTrack",self.call("GET","/")[1])
        self.assertEqual(self.call("GET","/app.js")[0],200)

if __name__=="__main__": unittest.main()

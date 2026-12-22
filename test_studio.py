import io
import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from reportlab.pdfgen.canvas import Canvas
import api
from workspace import Workspace, chunks, samples
from retrieval import build, generate
from benchmark import report

class Studio(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/"test.sqlite"
        self.db = Workspace(self.path)
        self.enterContext(patch("api.db",return_value=self.db))
        self.client = self.enterContext(TestClient(api.app))

    def test_cache_and_restart(self):
        self.assertFalse(self.db.search("xylofoam","bm25"))
        self.db.update("notes.txt", b"xylofoam")
        self.assertEqual(self.db.search("xylofoam","bm25")[0][1],"notes.txt")
        self.assertTrue(Workspace(self.path).search("xylofoam","cosine"))
        self.db.update("notes.txt")
        self.assertFalse(self.db.search("xylofoam","bm25"))

    def test_rejections(self):
        for name,body in [("../a.md",b"x"),("x.exe",b"x"),("empty.txt",b" "),
                          ("fees.md",b"duplicate"),("huge.txt",b"x"*5242881)]:
            with self.assertRaises(ValueError):
                self.db.update(name,body)
        self.assertEqual(len(self.db.documents()),6)

    def test_chunks(self):
        rows = list(chunks("x.md",b"abc "*180))
        self.assertEqual([r[2] for r in rows],[0,80])
        self.assertEqual(len(rows[1][-1].split()),100)

    def test_search(self):
        for method in ["cosine","bm25","original"]:
            idx=build(samples(),method)
            self.assertEqual(idx.search("交易费用")[0][1],"fees.md")
            self.assertEqual(idx.search("replica crash recovery")[0][1],"recovery.md")
            self.assertEqual(idx.search("zzzzzzzz"),[])

    def test_benchmark(self):
        self.db.update("personal.txt",b"private")
        response=self.client.get("/api/benchmark")
        self.assertNotIn("personal.txt",response.text)
        data=response.json()
        self.assertEqual(len(data["cases"]),16)
        for result in data["results"]:
            self.assertEqual(len(result["ranks"]),16)
            self.assertLessEqual(result["top1"],result["mrr"])
            self.assertLessEqual(result["mrr"],result["hit3"])

    def test_origin(self):
        r=self.client.delete("/api/library?name=fees.md",headers={"origin":"https://example.org"})
        self.assertEqual(r.status_code,403)

    def test_model_payload(self):
        with patch("retrieval.urllib.request.build_opener") as factory:
            call=factory.return_value.open
            call.return_value.__enter__.return_value.read.return_value=b'{"response":"Text [1]"}'
            self.assertEqual(generate("query",[[1,"test",1,0,"passage text"]]),"Text [1]")
            self.assertIn(b"passage text",call.call_args.args[0].data)

    def test_pdf(self):
        buf=io.BytesIO()
        pdf=Canvas(buf)
        pdf.drawString(50,700,"First page")
        pdf.showPage()
        pdf.drawString(50,700,"Axolotl habitat")
        pdf.save()
        response=self.client.post("/api/library",files={"file":("animals.pdf",buf.getvalue())})
        self.assertEqual(response.status_code,200)
        hit=self.client.post("/api/search",json={"question":"Axolotl"}).json()["hits"][0]
        self.assertEqual(hit[1:3],["animals.pdf",2])

    def test_http(self):
        for asset in ["/","/style.css","/app.js"]:
            self.assertEqual(self.client.get(asset).status_code,200)
        self.assertEqual(len(self.client.get("/api/library").json()["docs"]),6)
        self.client.post("/api/library",files={"file":("test.txt",b"basilisk")})
        with patch("api.generate",side_effect=OSError):
            result=self.client.post("/api/search",json={"question":"basilisk","rag":True}).json()
            self.assertIn("warning",result)
            self.assertEqual(result["hits"][0][1],"test.txt")
        self.assertEqual(len(self.client.delete("/api/library?name=test.txt").json()["docs"]),6)

class Comparison(unittest.TestCase):
    def test_two_sources(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=Workspace(Path(tmp)/'case.db')
            for n in ['a.txt','b.txt']:
                db.update(n,b'shared discovery')
            self.assertEqual([r[1] for r in db.compare('shared','original',['a.txt','b.txt'])],['a.txt','b.txt'])

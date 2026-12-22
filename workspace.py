import sqlite3, io, re, os
from pathlib import Path
from threading import RLock
from contextlib import closing
from retrieval import terms,build

ROOT = Path(__file__).resolve().parent
LIMIT = 5*1024*1024

def chunks(name,content):
    if not re.fullmatch(r"[^/\\\x00-\x1f]{1,140}\.(pdf|txt|md)",name,re.I):
        raise ValueError("Choose a PDF, TXT or Markdown file.")
    if not 0<len(content)<=LIMIT:
        raise ValueError("File must be nonempty and at most 5 MiB.")
    if name.lower().endswith(".pdf"):
        from pypdf import PdfReader
        try:
            pdf = PdfReader(io.BytesIO(content))
            if pdf.is_encrypted or len(pdf.pages)>150:
                raise ValueError()
            pages = (p.extract_text() or "" for p in pdf.pages)
        except Exception:
            raise ValueError("Choose a valid unlocked PDF with at most 150 pages.")
    else:
        pages = [content.decode("utf-8-sig")]
    count = 0
    for page,text in enumerate(pages,1):
        count += len(text)
        if count>500000 or "\x00" in text:
            raise ValueError("Unsupported text or over 500,000 characters.")
        tokens = list(re.finditer(r"[\u3400-\u9fff]|[^\s\u3400-\u9fff]+",text))
        for offset in range(0,len(tokens),80):
            end = min(offset+100,len(tokens))
            passage = text[tokens[offset].start():tokens[end-1].end()]
            if terms(passage):
                yield name,page,offset,passage
            if end==len(tokens):
                break

def samples():
    return [row for f in sorted((ROOT/"docs").glob("*.md")) for row in chunks(f.name,f.read_bytes())]

class Workspace:
    def __init__(self,path):
        self.path = Path(path)
        self.path.parent.mkdir(exist_ok=True,parents=True)
        self.lock = RLock()
        self.indices = {}
        with closing(sqlite3.connect(path)) as db, db:
            if not db.execute("SELECT 1 FROM sqlite_master WHERE name='passages'").fetchone():
                db.execute("CREATE TABLE passages(name TEXT,page INTEGER,pos INTEGER,body TEXT,PRIMARY KEY(name,page,pos))")
                db.executemany("INSERT INTO passages VALUES(?,?,?,?)",samples())

    def documents(self):
        with closing(sqlite3.connect(self.path)) as db:
            return db.execute("SELECT name,count(*) FROM passages GROUP BY name ORDER BY name").fetchall()

    def update(self,name,content=None):
        rows = list(chunks(name,content)) if content is not None else []
        if content is not None and not rows:
            raise ValueError("No readable text. Scanned PDFs require OCR.")
        with self.lock, closing(sqlite3.connect(self.path)) as db, db:
            if rows:
                if db.execute("SELECT 1 FROM passages WHERE name=?",(name,)).fetchone():
                    raise ValueError("Filename exists. Rename it or remove the old copy.")
                db.executemany("INSERT INTO passages VALUES(?,?,?,?)",rows)
            else:
                db.execute("DELETE FROM passages WHERE name=?",(name,))
            self.indices.clear()

    def search(self,q,method):
        with self.lock:
            if method not in self.indices:
                with closing(sqlite3.connect(self.path)) as db:
                    rows = db.execute("SELECT * FROM passages ORDER BY name,page,pos").fetchall()
                if not rows:
                    return []
                self.indices[method] = build(rows,method)
            return self.indices[method].search(q,5)

    def compare(self,q,method,names):
        """Rank each source independently so longer documents cannot crowd out shorter ones."""
        hits=[]
        with self.lock, closing(sqlite3.connect(self.path)) as db:
            for name in dict.fromkeys(names):
                rows=db.execute("SELECT * FROM passages WHERE name=? ORDER BY page,pos",(name,)).fetchall()
                if rows:
                    hits.extend(build(rows,method).search(q,2))
        return hits

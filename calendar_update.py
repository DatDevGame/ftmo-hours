from pathlib import Path
from html.parser import HTMLParser
import datetime as dt, os, re, tempfile, urllib.request
from datetime import date, timedelta
URL="https://ftmo.com/en/trading-updates/"
SYMBOL="US100.cash"
DEST="FTMO_Holidays.csv"
MONTHS="jan feb mar apr may jun jul aug sep oct nov dec".split()
TARGET=re.compile(r"\b(?:us100\.cash|us (?:stock )?indices)\b",re.I)
DATE=r"(\d{1,2})\s+([A-Za-z]{3,9})(?:\s+(\d{4}))?"
def require(cond,msg):
    if not cond: raise ValueError(msg)
def normalize(s):
    return " ".join(s.replace(","," ").split())
def day(match,base=None):
    d,m,y=match.groups()
    require(y or base,"Missing year")
    num=MONTHS.index(m.lower()[:3])+1
    year=int(y) if y else base.year+int(base.month==12 and num==1)
    value=date(year,num,int(d))
    if base:require(-7<=(value-base).days<=35,"Outside announcement")
    return value
def close(s):
    s=normalize(s).lower().strip(" .")
    if s in {"","-","–","normal","regular","standard","regular hours"}:return None
    if re.fullmatch(r"closed(?: (?:all day|whole day|for the day))?",s):return 0
    m=re.fullmatch(r"(?:close[sd]?|closing|early close)(?: early)?(?: at)?\s+(\d{1,2}):(\d\d)(?:\s*(am|pm))?",s)
    require(m,"Unknown close time")
    h,v,ampm=m.groups();h=int(h);v=int(v)
    if ampm:
        require(1<=h<=12,"AM/PM")
        h=h%12+(12 if ampm=="pm" else 0)
    require(3<=h<24 and v<60,"Time outside limits")
    return h*60+v
class Notice(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts=[];self.tables=[];self.table=None;self.cell=None;self.hide=0
    def handle_starttag(self,tag,attrs):
        if tag in ("style","script","noscript","svg"):self.hide+=1
        if self.hide:return
        if tag=="table":
            require(self.table is None,"Nested table")
            self.table=[]
        elif self.table is not None:
            if tag=="tr":self.table.append([])
            if tag in ("th","td"):self.cell=[]
        elif tag in ("br","li","p","h1","h2","h3","div"):self.parts.append("\n")
    def handle_endtag(self,tag):
        if tag in ("style","script","noscript","svg"): self.hide=max(0,self.hide-1)
        if self.hide:return
        if self.table is not None:
            if tag in ("th","td"):
                require(self.table and self.cell is not None,"Broken row")
                self.table[-1].append(normalize(" ".join(self.cell)));self.cell=None
            if tag=="table":self.tables.append(self.table);self.table=None
        elif tag in ("li","p","h1","h2","h3","div"):self.parts.append("\n")
    def handle_data(self,data):
        if self.hide:return
        if self.cell is not None:self.cell.append(data)
        elif self.table is None:self.parts.append(data+" ")
    def result(self,today):
        lines=[normalize(s) for s in "".join(self.parts).splitlines() if normalize(s)]
        require(self.table is None and not self.hide,"Truncated notice")
        headings=[m for s in lines if (m:=re.fullmatch(r"Trading Update\s*[|–-]?\s*"+DATE,s,re.I))]
        require(headings and day(headings[0])==max(day(m) for m in headings),"Missing or ambiguous dated CFD update")
        pub=day(headings[0])
        require(date(2022,1,1)<=pub<=today,"Invalid or future notice")
        require(any(re.search(r"MetaTrader.*GMT\s*\+\s*[23]\b",s,re.I) for s in lines),"No MT5 timezone")
        events={};covered=False
        def record(d,v):
            nonlocal covered
            covered=True
            if v is not None:events[d]=min(events.get(d,1440),v)
        for table in self.tables:
            if not any(TARGET.search(" ".join(row)) for row in table):
                require(not any(re.search(r"\b(?:all (?:symbols|instruments)|US100|NASDAQ.?100)\b"," ".join(row),re.I) for row in table),"Unrecognized scope")
                continue
            cols=None
            for row in table:
                if not row:continue
                if re.search("symbol|instrument",row[0],re.I):
                    cols=[]
                    for cell in row[1:]:
                        m=re.fullmatch(r"(?:[A-Za-z]{3,9}\s+)?"+DATE,cell)
                        require(m,"Bad date column")
                        cols.append(day(m,pub))
                    require(cols and len(cols)==len(set(cols)),"Missing/duplicate dates")
                elif TARGET.search(" ".join(row)):
                    require(TARGET.search(row[0]) and cols and len(row)==len(cols)+1,"Incomplete table")
                    for d,value in zip(cols,row[1:]):record(d,close(value))
        context=None
        for s in lines:
            dates=list(re.finditer(DATE,s))
            if dates:context=dates[0] if len(dates)==1 and dates[0].group(3) else None
            if not TARGET.search(s):
                if re.search(r"\b(?:all (?:symbols|instruments)|every symbol)\b.*\b(?:closed?|closing)\b",s,re.I) and not (covered and "in the table" in s.lower()):
                    raise ValueError("Unverified general closure")
                continue
            require(context and len(re.findall(r"\d{1,2}:\d\d",s))<=1,"Ambiguous prose")
            v=re.search(r"\b(?:closed|close[sd]? early|closing early|close|closing)\b.*$",s,re.I)
            require(v,"Unverified instrument notice")
            record(day(context,pub),close(v.group()))
        # Unrelated notices count only with explicit confirmation of normal hours.
        normal=any(re.search(r"(?:no changes? to (?:the )?(?:standard )?trading hours|(?:symbols|instruments).*not listed.*(?:standard|normal|regular) trading hours)",s,re.I) for s in lines)
        require(covered or normal,"No verified coverage for US100")
        require(not re.search(r"\b(?:captcha|checking your browser|access denied)\b"," ".join(lines),re.I),"Challenge page")
        return pub,events
def parse(html,today):
    require(len(html)<4_000_000 and re.search(r"</html\s*>",html,re.I),"Incomplete HTML")
    x=Notice();x.feed(html);x.close()
    return x.result(today)
def stamp(d):return d.strftime("%Y.%m.%d")
def encode(pub,events,checked=None):
    require(len(events)<=128,"CSV too large")
    tag="HG2" if checked else "HG1"
    suffix=","+stamp(checked) if checked else ""
    data=f"{tag},{SYMBOL},{stamp(pub)},{len(events)}{suffix}\nDate,Symbol,Close\n"
    for d,v in sorted(events.items()):
        require(-7<=(d-pub).days<=35 and (v==0 or 180<=v<1440),"Bad row")
        when=f"{v//60:02d}:{v%60:02d}" if v else "CLOSED"
        data+=f"{stamp(d)},{SYMBOL},{when}\n"
    h=2166136261
    for b in data.encode("ascii"):h=((h^b)*16777619)&0xffffffff
    return (data+f"END,{h}\n").encode("ascii")
def unpack(raw):
    require(len(raw)<=8192,"Oversize")
    lines=raw.decode("ascii").replace("\r\n","\n").splitlines()
    head=lines[0].split(",")
    pub=date.fromisoformat(head[2].replace(".","-"))
    checked=date.fromisoformat(head[4].replace(".","-")) if head[0]=="HG2" else None
    require(date(2022,1,1)<=pub<date(2100,1,1) and (not checked or pub<=checked<date(2100,1,1)),"Invalid date")
    events={}
    for s in lines[2:-1]:
        d,symbol,t=s.split(",")
        events[date.fromisoformat(d.replace(".","-"))]=0 if t=="CLOSED" else close("close at "+t)
    require(encode(pub,events,checked).rstrip()==raw.replace(b"\r\n",b"\n").rstrip(b"\n"),"Bad checksum or columns")
    return pub,events,checked
def decode(raw):
    return unpack(raw)[:2]

VERIFIED="FTMO_Verified.csv"
def store(path,pub,events,today,checked=None):
    # An offline read is never a new verification. Bind the date to the rows.
    basis=checked or pub
    require(pub<=basis<=today<basis+timedelta(days=9),"Expired or future verification")
    require(checked or events,"Unverified empty schedule")
    merged=events.copy()
    archives=[path]
    if checked:archives.append(path.with_name(DEST))
    for cached in archives:
        if not cached.exists():continue
        prev,old,last=unpack(cached.read_bytes())
        require(pub>=prev and (not last or basis>=last),"Refuse rollback")
        for d,v in old.items():
            if d>=today:merged[d]=min(v,merged.get(d,1440))
    data=encode(pub,merged,checked)
    require(unpack(data)==(pub,merged,checked),"Round trip failure")
    temp=None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
            temp=Path(f.name);f.write(data);f.flush();os.fsync(f.fileno())
        os.replace(temp,path)
    finally:
        if temp:temp.unlink(missing_ok=True)
    return f"published={pub} checked={checked} events={len(merged)} expiry={basis+timedelta(days=9)} MT5"
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args):raise ValueError("Unexpected redirect")

def main():
    req=urllib.request.Request(URL,headers={"Accept":"text/html","Accept-Encoding":"identity","Cache-Control":"no-cache","User-Agent":"US100-public-hours/2.0"})
    with urllib.request.build_opener(NoRedirect).open(req,timeout=25) as page:
        require(page.status==200 and page.geturl()==URL and page.headers.get_content_type()=="text/html","Unexpected response")
        html=page.read(4_000_000)
        require(len(html)<4_000_000,"Oversize HTML")
    today=dt.datetime.now(dt.timezone.utc).date()
    pub,events=parse(html.decode("utf-8-sig"),today)
    print(store(Path(VERIFIED),pub,events,today,today))
    # Keep legacy clients on the actual date of publication.
    if events and (today-pub).days<=8:
        print(store(Path(DEST),pub,events,today))

if __name__=="__main__":
    main()

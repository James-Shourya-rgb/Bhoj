from contextlib import closing
import json, math, os, sqlite3, uuid
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = Path(__file__).parent
DB = ROOT / 'bhoj.sqlite'
from model import CURVE, forecast
MENU = [('Paneer tikka',.48),('Dal makhani',.46),('Veg biryani',.54),('Gulab jamun',.68)]

def start(demo=True, name='Aanya & Rohan', invited=500):
    return dict(name=name, invited=invited, demo=demo, passes=[], 
        history=[0,15,48,105,182,258,315] if demo else [0],
        diners=204 if demo else 0,
        dishes=[dict(name=n, rate=r, made=m if demo else 0, served=s if demo else 0)
                for (n,r),m,s in zip(MENU,[125,190,166,285],[96,83,101,127])])

def number(x,low,high):
    if type(x)!=int or not low<=x<=high:
        raise ValueError(f'Enter a whole number from {low} to {high}.')
    return x

def change(s,b):
    op=b.get('op')
    if op=='reset': return start()
    if op=='new':
        name=b.get('name')
        if not isinstance(name,str) or not 1<=len(name.strip())<=50: raise ValueError('Enter an event name.')
        return start(False,name.strip(),number(b.get('invited'),1,500))
    if 'discarded' in s: raise ValueError('This event is closed.')
    if op=='settings':
        bounds=dict(temp=(1,25),fog=(0,3),delay=(0,150),stations=(1,6),deadline=(0,180))
        s['settings']={k:number(b.get(k),*limits) for k,limits in bounds.items()}
        return s
    if op in ('budget','finish'):
        rows=b.get('rows')
        if not isinstance(rows,list) or len(rows)!=len(MENU): raise ValueError('Missing dish data.')
        if op=='finish':
            s['discarded']=[number(v,0,d['made']-d['served']) for d,v in zip(s['dishes'],rows)]
        else:
            for d,row in zip(s['dishes'],rows):
                if not isinstance(row,list) or len(row)!=3: raise ValueError('Invalid plan.')
                d['plan'],d['cost'],d['grams']=number(row[0],0,500),number(row[1],0,10000),number(row[2],1,5000)
        return s
    h=s['history']
    if op=='arrival':
        code=b.get('code')
        if code:
            if code in s['passes']: raise ValueError('Pass already used.')
            if code not in [f'BHOJ-{i:03}' for i in range(1,s['invited']+1)]: raise ValueError('Invalid pass.')
            s['passes'].append(code)
        if h[-1]>=s['invited']: raise ValueError('Guest limit reached.')
        h[-1]+=1 if code else number(b.get('count'),1,s['invited']-h[-1])
    elif op=='advance':
        if len(h)>=len(CURVE): raise ValueError('End of service window.')
        if s['demo']:
            h.append(min(500,h[-1]+[41,29,18,11,5,2][len(h)-7]))
            served=min(h[-1]-s['diners'],[50,50,45,35,25,16][len(h)-8])
            s['diners']+=served
            for d in s['dishes']:
                d['served']=min(d['made'],d['served']+round(served*d['rate']))
        else: h.append(h[-1])
    elif op=='diners':
        s['diners']+=number(b.get('count'),1,h[-1]-s['diners'])
    elif op in ('made','served'):
        d=s['dishes'][number(b.get('index'),0,len(MENU)-1)]
        limit=500 if op=='made' else min(s['diners'],d['made'])
        if limit<=d[op]: raise ValueError('Check diners and prepared stock first.')
        d[op]+=number(b.get('count'),1,limit-d[op])
    else: raise ValueError('Unknown action.')
    return s

def update(s,b):
    if b is not None:
        if not isinstance(b,dict) or b.get('version')!=s.get('version'):
            raise ValueError('Dashboard changed. Refresh and retry.')
        s=change(s,b)
    s['version']=uuid.uuid4().hex
    return s

def local(b):
    with closing(sqlite3.connect(DB)) as db, db:
        db.execute('CREATE TABLE IF NOT EXISTS event(id INTEGER PRIMARY KEY, data TEXT)')
        db.execute('BEGIN IMMEDIATE')
        row=db.execute('SELECT data FROM event WHERE id=1').fetchone()
        s=json.loads(row[0]) if row else start()
        if b is not None or not row:
            s=update(s,b)
            db.execute('INSERT OR REPLACE INTO event VALUES(1,?)',(json.dumps(s),))
        return forecast(s)

demo_table=None
from threading import Lock
db_lock=Lock()

def request_state(b):
    if demo_table is None: return dict(local(b),storage='SQLite')
    with db_lock: return dynamo(b,demo_table,'AWS DynamoDB Local')

def cloud(b):
    import boto3
    table=boto3.resource('dynamodb').Table(os.environ['TABLE'])
    return dynamo(b,table,'Amazon DynamoDB')

def dynamo(b,table,storage):
    key={'id':'active'}
    row=table.get_item(Key=key,ConsistentRead=True).get('Item')
    s=json.loads(row['data']) if row else start()
    if b is not None or not row:
        opts=dict(ConditionExpression='attribute_not_exists(id)')
        if row: opts=dict(ConditionExpression='rev = :v',ExpressionAttributeValues={':v':s['version']})
        s=update(s,b)
        try: table.put_item(Item=dict(**key,data=json.dumps(s),rev=s['version']),**opts)
        except table.meta.client.exceptions.ConditionalCheckFailedException:
            raise ValueError('Dashboard changed. Refresh and retry.')
        row=table.get_item(Key=key,ConsistentRead=True)['Item']
        s=json.loads(row['data'])
    return dict(forecast(s),storage=storage,table=table.name,revision=row['rev'])

def handler(event,context):
    import hmac
    path=event.get('rawPath','/api')
    assets={'/':'index.html','/app.js':'app.js','/passes.js':'passes.js','/style.css':'style.css'}
    if path in assets:
        name=assets[path]
        mime={'html':'text/html','js':'text/javascript','css':'text/css'}[name.split('.')[-1]]
        return {'statusCode':200,'headers':{'content-type':mime+'; charset=utf-8'},
                'body':(ROOT/'public'/name).read_text(encoding='utf8')}
    if path!='/api': return {'statusCode':404,'body':'Not found'}
    if not hmac.compare_digest(event['headers'].get('x-bhoj-key','').encode(),os.environ['ACCESS_KEY'].encode()):
        return {'statusCode':403,'body':'{"error":"Invalid access key"}'}
    try:
        result=cloud(json.loads(event['body']) if event.get('body') else None)
        return {'statusCode':200,'body':json.dumps(result)}
    except ValueError as e: return {'statusCode':400,'body':json.dumps(dict(error=str(e)))}

class Web(BaseHTTPRequestHandler):
    def reply(self,data,mime='application/json',status=200):
        self.send_response(status)
        self.send_header('Content-Type',mime)
        self.send_header('Cache-Control','no-store')
        self.end_headers()
        self.wfile.write(data)
    def do_GET(self):
        if self.path=='/api': return self.reply(json.dumps(request_state(None)).encode())
        path=self.path.strip('/') or 'index.html'
        if path not in ('index.html','app.js','style.css','passes.js'): return self.send_error(404)
        self.reply((ROOT/'public'/path).read_bytes(),{'html':'text/html','css':'text/css','js':'text/javascript'}[path.split('.')[-1]]+'; charset=utf-8')
    def do_POST(self):
        size=int(self.headers.get('Content-Length',0))
        if size>2000000 or self.headers.get_content_type()!='application/json': return self.send_error(400)
        try:
            raw=self.rfile.read(size)
            if self.path=='/decode':
                import cv2, numpy
                img=cv2.imdecode(numpy.frombuffer(raw,numpy.uint8),0)
                if img is None: raise ValueError('Invalid image.')
                result=dict(code=cv2.QRCodeDetector().detectAndDecode(img)[0])
            elif self.path=='/api': result=request_state(json.loads(raw))
            else: return self.send_error(404)
            self.reply(json.dumps(result).encode())
        except (ValueError,ImportError) as e: self.reply(json.dumps(dict(error=str(e))).encode(),status=400)

if __name__=='__main__':
    import sys,webbrowser
    http=ThreadingHTTPServer(('127.0.0.1',0 if '--open' in sys.argv else 8765),Web)
    url=f'http://127.0.0.1:{http.server_port}/'
    print('Bhoj running at',url)
    if '--open' in sys.argv: webbrowser.open(url)
    http.serve_forever()


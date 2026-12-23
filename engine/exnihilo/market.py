"""External evidence is inert data, never agent instructions. Explicit allowlist and budgets.
No external contact, payment, submission, credential forwarding or deployment.
"""
import hashlib,json,re,ssl,urllib.request,urllib.parse,time,datetime
from pathlib import Path
from html.parser import HTMLParser
from .engine import dump,digest
ALLOWED_KINDS={'procurement','price','issue','job','technical','customer','other'}
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a,**k):raise ValueError('redirect not permitted')
class Text(HTMLParser):
    def __init__(self):super().__init__();self.parts=[];self.skip=0
    def handle_starttag(self,tag,attrs):
        if tag in ('script','style'):self.skip+=1
    def handle_endtag(self,tag):
        if tag in ('script','style'):self.skip=max(0,self.skip-1)
    def handle_data(self,d):
        if not self.skip and d.strip():self.parts.append(d.strip())

def validate_url(url,hosts):
    p=urllib.parse.urlsplit(url)
    if p.scheme!='https' or p.hostname not in hosts or p.username or p.password or p.port not in (None,443) or p.fragment:raise ValueError('HTTPS allowlisted host required')
    # Restrict paths to curated public sources; no local/private hosts or arbitrary redirects.
    if p.hostname not in {'api.github.com','raw.githubusercontent.com','www.mongodb.com','aws.amazon.com','clickhouse.com','www.elastic.co','docs.edgedelta.com','data.cityofnewyork.us','api.open-meteo.com'}:raise ValueError('host outside built-in public allowlist')
    return p

def fetch(url,hosts,max_bytes=250000):
    validate_url(url,hosts)
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect(),urllib.request.HTTPSHandler(context=ssl.create_default_context()))
    req=urllib.request.Request(url,headers={'User-Agent':'EX-NIHILO-research/3.0','Accept':'application/json,text/plain,text/html'})
    with opener.open(req,timeout=8) as response:
        raw=response.read(max_bytes+1)
        if len(raw)>max_bytes:raise ValueError('source exceeds byte limit')
        return raw,response.headers.get_content_type()

def extract(raw,kind):
    txt=raw.decode('utf-8','replace')
    if kind=='text/html':
        p=Text();p.feed(txt);txt='\n'.join(p.parts)
    return txt

def add_source(engine,card,raw=None,content_type='text/plain',origin='operator_snapshot'):
    if card.get('kind') not in ALLOWED_KINDS or not isinstance(card.get('url'),str) or not isinstance(card.get('quote'),str) or not 8<=len(card['quote'])<=1000:raise ValueError('evidence card')
    p=urllib.parse.urlsplit(card['url'])
    if p.scheme not in ('http','https') or not p.hostname or p.username or p.password:raise ValueError('source URL')
    if raw is None:raise ValueError('snapshot required')
    if len(raw)>250000:raise ValueError('snapshot limit')
    text=extract(raw,content_type)
    if card['quote'] not in text:raise ValueError('quote absent')
    rec={**card,'origin':origin,'snapshot_sha256':hashlib.sha256(raw).hexdigest(),'snapshot_hex':raw.hex(),'source_status':'retrieved content, claims unverified' if origin=='https_fetch' else 'operator snapshot, origin not independently authenticated','recorded_at':datetime.datetime.now(datetime.timezone.utc).isoformat()}
    key=digest([card['url'],card['quote'],rec['snapshot_sha256']]);
    with engine.db:engine.db.execute('INSERT OR IGNORE INTO sources VALUES (?,?)',(key,dump(rec)))
    return key

def explore(engine,manifest,allow_network=False):
    path=Path(manifest).resolve();m=json.loads(path.read_text());sources=m['sources'];hosts=set(m.get('hosts',[]))
    if not isinstance(sources,list) or len(sources)>20:raise ValueError('source budget')
    result=[]
    for c in sources:
        try:
            if 'snapshot' in c:
                p=(path.parent/c['snapshot']).resolve()
                if not p.is_relative_to(path.parent) or p.stat().st_size>250000:raise ValueError('snapshot boundary')
                raw=p.read_bytes();typ=c.get('content_type','text/plain');origin='operator_snapshot'
            else:
                if not allow_network:raise ValueError('network not approved')
                raw,typ=fetch(c['url'],hosts);origin='https_fetch'
            # Unsupervised candidate extraction: keep exact sentences/lines with demand markers.
            if 'quote' in c:quotes=[c['quote']]
            else:
                text=extract(raw,typ);quotes=[s.strip() for s in re.split(r'(?<=[.!?])\s+|\n',text) if 15<=len(s.strip())<=500 and re.search(r'\b(cost|pricing|storage|compression|latency|memory|throughput|lossless|expensive|budget|performance)\b',s,re.I)][:8]
            ids=[add_source(engine,{k:v for k,v in c.items() if k not in ('snapshot','quote')}|{'quote':q},raw,typ,origin) for q in quotes]
            result.append({'url':c['url'],'ids':ids,'status':'processed'})
        except (ValueError,OSError,KeyError,urllib.error.URLError) as exc:result.append({'url':c.get('url'),'status':'failed','error':str(exc)})
    return result

def opportunities(engine,certificate):
    sources=[{'id':r['id'],**json.loads(r['payload'])} for r in engine.db.execute('SELECT * FROM sources ORDER BY id')]
    refs=[{k:s[k] for k in ('id','url','quote','kind','origin','snapshot_sha256','source_status')} for s in sources if re.search(r'compression|storage|data reduction|bytes',s['quote'],re.I)]
    candidates=[]
    for c in certificate['reports']:
        if c['metric']=='zlib' and c['direction']==-1:
            candidates.append({'trial':c['trial'],'hypothesis':'Reversible data preprocessor / codec evaluation service','technical_gate':c['compression_product_gate'],'source_evidence':refs,'buyer_hypothesis':'Teams paying for storage or data transfer; unverified buyer','pricing_models':['per dataset evaluation','subscription monitoring','share of independently measured savings'],'commercial_status':'UNVALIDATED','next_test':'Compare total storage and CPU costs against deployed codec on buyer-authorized data; seek paid pilot only after explicit human approval.'})
    return {'candidates':candidates,'market_status':'No verified buyer, willingness to pay, customer contact or revenue','warning':'Keyword-based match, not proof of demand; no autonomous business transactions.'}

def auto_explore(engine,allow_network=False,max_queries=3):
    """Construct bounded read-only public issue searches from actual effect niches.
    No LLM, no secret keys, no outbound messages. Results are unverified leads.
    """
    if not allow_network:raise ValueError('explicit network approval required')
    if type(max_queries)!=int or not 1<=max_queries<=5:raise ValueError('query budget')
    terms={'zlib':'compression storage','runs':'run length encoding','variation':'delta encoding','entropy':'entropy encoding','distinct':'dictionary encoding','zeros':'sparse compression'}
    rows=[dict(x) for x in engine.db.execute("SELECT key,score FROM effects WHERE key LIKE 'action:%' ORDER BY key")];chosen=[]
    for r in rows:
        k=r['key'].split(':')[1][:-1]
        if k in terms and k not in chosen:chosen.append(k)
    results=[]
    for k in chosen[:max_queries]:
        query=terms[k]+' is:issue is:open';url='https://api.github.com/search/issues?'+urllib.parse.urlencode({'q':query,'per_page':5,'sort':'updated'})
        try:
            raw,typ=fetch(url,{'api.github.com'});payload=json.loads(raw);ids=[]
            for item in payload.get('items',[])[:5]:
                title=item.get('title','');source=item.get('html_url','');p=urllib.parse.urlsplit(source)
                if p.scheme!='https' or p.hostname!='github.com' or not 8<=len(title)<=500:continue
                card={'url':source,'kind':'issue','quote':title,'query':query,'api_url':url,'api_response_sha256':hashlib.sha256(raw).hexdigest(),'related_metric':k}
                ids.append(add_source(engine,card,title.encode(),origin='https_fetch'))
            results.append({'query':query,'status':'processed','ids':ids})
        except (ValueError,OSError,KeyError,urllib.error.URLError) as exc:results.append({'query':query,'status':'failed','error':str(exc)})
    return results

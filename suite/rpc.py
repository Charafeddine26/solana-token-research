import asyncio, hashlib, json, time, urllib.error, urllib.parse, urllib.request
from email.utils import parsedate_to_datetime
from .store import atomic, dumps, setting, KEY_FILE, MAX_CREDITS, MAX_REQUESTS

COST={'getTransaction':1,'getTransactionsForAddress':10,'getSlot':1,'getBlockTime':1}
ATTEMPTS=4

class Halt(Exception): pass
class RequestFailed(Exception): pass

def retry_after(value, now):
    try:
        return max(0,float(value))
    except (TypeError,ValueError):
        try:
            return max(0,parsedate_to_datetime(value).timestamp()-now)
        except (TypeError,ValueError,OverflowError):
            return 0

def read_key():
    for line in KEY_FILE.read_text().splitlines():
        k,sep,v=line.strip().partition('=')
        if sep and k.strip()=='HELIUS_API_KEY' and v.strip().strip('"\''):
            return v.strip().strip('"\'')
    raise Halt('missing_backend_key')

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

class RPC:
    def __init__(self,db,key=None,transport=None,clock=time.time,sleep=asyncio.sleep,attempts=ATTEMPTS,reserve=None):
        self.db,self.key,self.clock,self.sleep=db,key,clock,sleep
        self.transport=transport or self.http
        self.lock=asyncio.Lock()
        self.attempts=attempts
        self.reserve=reserve

    async def http(self,method,params):
        def blocking():
            query=urllib.parse.urlencode({'api-key':self.key})
            req=urllib.request.Request('https://mainnet.helius-rpc.com/?'+query,
                    data=dumps({'jsonrpc':'2.0','id':1,'method':method,'params':params}).encode(),
                    headers={'Content-Type':'application/json'})
            try:
                with urllib.request.build_opener(NoRedirect()).open(req,timeout=18) as r:
                    code,header,body=r.status,r.headers.get('Retry-After'),r.read(32_000_001)
            except urllib.error.HTTPError as e:
                with e:
                    code,header,body=e.code,e.headers.get('Retry-After'),e.read(65_536)
            except (OSError,ValueError):
                return 0,None,None
            try:
                raw=body.decode().replace(self.key,'[REDACTED]')
                return code,header,json.loads(raw)
            except (ValueError,UnicodeError):
                return code,header,None
        return await asyncio.to_thread(blocking)

    async def call(self,method,params,*,unique=None,nullable=False):
        cost=COST[method]
        if method=='getTransactionsForAddress':
            limit=params[1].get('limit',0)
            mode=params[1].get('transactionDetails')
            if mode not in ('full','signatures') or not 0<limit<=(1000 if mode=='signatures' else 100):
                raise ValueError('Unbudgeted history request shape')
        request=dumps(params)
        key=hashlib.sha256((method+' '+request).encode()).hexdigest()
        if unique is not None:
            key=hashlib.sha256((key+' '+str(unique)).encode()).hexdigest()
        async with self.lock:
            row=self.db.execute('SELECT result,received FROM cache WHERE key=?',(key,)).fetchone()
            if row:
                return json.loads(row[0]),row[1],key
            while True:
                halt=setting(self.db,'halt')
                if halt:
                    raise Halt(halt)
                prior=self.db.execute('SELECT count(*),max(started) FROM usage WHERE key=?',(key,)).fetchone()
                if prior[0]>=self.attempts:
                    raise RequestFailed('persistent_retry_limit')
                last=self.db.execute('SELECT max(started) FROM usage').fetchone()[0] or 0
                delay=max(last+.501,float(setting(self.db,'retry_until') or 0),
                          (prior[1] or 0)+(2**(prior[0]-1) if prior[0] else 0))-self.clock()
                if delay>60:
                    raise Halt('provider_cooldown_resume_after_retry_until')
                if delay>0:
                    await self.sleep(delay)
                with atomic(self.db):
                    n,c=self.db.execute('SELECT count(*),coalesce(sum(credits),0) FROM usage').fetchone()
                    if self.reserve is not None:
                        attempt=self.reserve(method,key,cost)
                    elif n>=MAX_REQUESTS or c+cost>MAX_CREDITS:
                        setting(self.db,'halt','budget_exhausted')
                        attempt=None
                    else:
                        attempt=self.db.execute('INSERT INTO usage(method,key,started,credits,status) VALUES(?,?,?,?,?)',
                                       (method,key,self.clock(),cost,'reserved')).lastrowid
                if attempt is None:
                    raise Halt('budget_exhausted')
                status,header,payload=await self.transport(method,params)
                received=self.clock()
                payload=payload if isinstance(payload,dict) else {}
                error=payload.get('error') or {}
                error=error if isinstance(error,dict) else {}
                code=error.get('code')
                if not isinstance(code,int):
                    code=None
                msg=str(error.get('message','')).lower()
                halt=None
                if status in (401,403) or code in (401,403,-32401,-32403) or any(x in msg for x in ('api key','unauthorized','authentication')):
                    halt='authentication_or_access_denied'
                if status==402 or code==402 or any(x in msg for x in ('quota','credits exhausted','credit limit','usage limit','credits remaining','maximum credits','credit balance','insufficient credits')):
                    halt='provider_quota_exhausted'
                success=(status==200 and 'result' in payload and 'error' not in payload)
                result=payload.get('result')
                if method=='getTransactionsForAddress':
                    success=success and isinstance(result,dict) and isinstance(result.get('data'),list) and len(result['data'])<=limit
                elif method in ('getSlot','getBlockTime'):
                    success=success and type(result) is int
                else:
                    success=success and ((nullable and result is None) or
                                         (isinstance(result,dict) and 'transaction' in result))
                transient=not halt and (status in (0,408,425,429,500,502,503,504) or code in (429,-32005) or (status==200 and not error and not success))
                label='ok' if success else (halt or ('retry' if transient else 'rejected'))
                with atomic(self.db):
                    self.db.execute('UPDATE usage SET status=?,http_status=?,rpc_code=? WHERE id=?',(label,status,code,attempt))
                    if success:
                        self.db.execute('INSERT INTO cache VALUES(?,?,?,?,?,?)',(key,method,request,received,dumps(result),attempt))
                    if halt:
                        setting(self.db,'halt',halt)
                    if transient:
                        setting(self.db,'retry_until',max(float(setting(self.db,'retry_until') or 0),received+max(2**prior[0],retry_after(header,received))))
                if success:
                    return result,received,key
                if halt:
                    raise Halt(halt)
                if not transient:
                    raise RequestFailed(f'{method}: HTTP {status}, RPC {code}')

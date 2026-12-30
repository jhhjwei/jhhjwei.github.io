"""Exercise WSGI directly, or verify the same contract against a public Render URL."""
import io,json,re,sys,urllib.request,urllib.error
from remote import application,core
url=sys.argv[1] if len(sys.argv)>1 else None
if url and not re.fullmatch(r'https://[a-z0-9-]+\.onrender\.com/mcp',url):raise ValueError('Use the Render HTTPS MCP endpoint')
def send(obj,expect=200,origin=None):
    raw=json.dumps(obj).encode()
    if url:
        h={'Content-Type':'application/json','Accept':'application/json, text/event-stream'}
        if origin:h['Origin']=origin
        try:r=urllib.request.urlopen(urllib.request.Request(url,raw,h),timeout=100)
        except urllib.error.HTTPError as e:r=e
        assert r.geturl()==url
        code,data=r.code,r.read(100000)
    else:
        status=[]
        env=dict(PATH_INFO='/mcp',REQUEST_METHOD='POST',CONTENT_TYPE='application/json',CONTENT_LENGTH=str(len(raw)),HTTP_ORIGIN=origin)
        env['wsgi.input']=io.BytesIO(raw)
        data=b''.join(application(env,lambda s,h:status.append(s)))
        code=int(status[0][:3])
    assert code==expect,(code,expect)
    if code==200:return json.loads(data)
def rpc(method,**params):
    res=send(dict(jsonrpc='2.0',id=1,method=method,params=params))
    assert res['id']==1
    return res['result']
def tool(name,**kwargs):
    r=rpc('tools/call',name=name,arguments=kwargs)
    assert not r.get('isError')
    return json.loads(r['content'][0]['text'])
assert rpc('initialize',protocolVersion='2025-06-18',capabilities={},clientInfo={'name':'aec-test','version':'1'})['serverInfo']['name']=='aec-research'
send(dict(jsonrpc='2.0',method='notifications/initialized'),202)
assert rpc('server/discover')['capabilities']=={'tools':{}}
assert len(rpc('tools/list')['tools'])==4
assert len(tool('aec_list'))==5
for k in core.DATA:
    t=k['id']
    assert tool('aec_get',topic=t)['inputs']==[c['input'] for c in k['cases']]
    assert tool('aec_check',topic=t,answers=[c['expected'] for c in k['cases']])['matched']==3
assert tool('aec_check',topic='K03',answers=['wrong','reuse','retry:order-7'])['matched']==2
assert tool('aec_receipt',topic='K03',version='1.2',source='mcp',outcome='tried',role='agent')['title']=='[AEC] K03 / agent'
assert rpc('tools/call',name='aec_get',arguments={'topic':'bad'})['isError']
send({},400)
send({},403,'https://invalid.example')
print('PASS',url or 'WSGI')

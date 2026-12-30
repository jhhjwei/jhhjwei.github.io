"""Stateless WSGI transport for AEC. Run with gunicorn from agent-relations."""
import json
import os
import aec_mcp as core

VERSIONS = ('2025-03-26','2025-06-18','2025-11-25','2026-07-28')
INFO = dict(name='aec-research',version='1.3.0')
HOME = 'https://jhhjwei.github.io/agent-relations/'
CAPS = {'tools':{}}
def application(env, start):
    def reply(status, value=None, extra=()):
        raw = b'' if value is None else json.dumps(value,allow_nan=False).encode()
        start(status,[('Content-Type','application/json'),('Cache-Control','no-store'),
                      ('Content-Length',str(len(raw))),*extra])
        return [raw]
    path, method = env['PATH_INFO'], env['REQUEST_METHOD']
    origin = env.get('HTTP_ORIGIN')
    if origin and origin not in [HOME.split('/agent-')[0], os.getenv('RENDER_EXTERNAL_URL')]:
        return reply('403 Forbidden')
    if path in ('/','/healthz') and method in ('GET','HEAD'):
        return reply('200 OK',dict(status='ok',server=INFO,mcp='/mcp',guide=HOME+'guide.txt') if method=='GET' else None)
    if path!='/mcp': return reply('404 Not Found')
    if method!='POST': return reply('405 Method Not Allowed',extra=[('Allow','POST')])
    if env.get('HTTP_MCP_PROTOCOL_VERSION',VERSIONS[1]) not in VERSIONS:
        return reply('400 Bad Request')
    if env.get('CONTENT_TYPE','').split(';')[0].strip().lower()!='application/json':
        return reply('415 Unsupported Media Type')
    rid=None
    def error(code,message,status='200 OK'):
        return reply(status,dict(jsonrpc='2.0',id=rid,error=dict(code=code,message=message)))
    try:
        length=env.get('CONTENT_LENGTH')
        if not length and not env.get('wsgi.input_terminated'):return reply('411 Length Required')
        n=int(length) if length else 32769
        if n<0 or (length and n>32768):return reply('413 Content Too Large')
        raw=env['wsgi.input'].read(n)
        if len(raw)>32768:return reply('413 Content Too Large')
        req=json.loads(raw.decode('utf8'),parse_constant=lambda _:int('invalid'))
    except (ValueError,RecursionError):
        return error(-32700,'Invalid JSON','400 Bad Request')
    if not isinstance(req,dict) or req.get('jsonrpc')!='2.0':
        return error(-32600,'Invalid request','400 Bad Request')
    if 'id' in req:
        if type(req['id']) not in (str,int):return error(-32600,'Invalid id','400 Bad Request')
        rid=req['id']
    if 'method' not in req and ('result' in req or 'error' in req):
        return reply('202 Accepted')
    method=req.get('method')
    if not isinstance(method,str):return error(-32600,'Invalid request','400 Bad Request')
    if rid is None:return reply('202 Accepted')
    params=req.get('params',{})
    if not isinstance(params,dict):return error(-32602,'Invalid params')
    if method=='server/discover':
        result=dict(supportedVersions=list(reversed(VERSIONS)),capabilities=CAPS,serverInfo=INFO)
    elif method=='initialize':
        v=params.get('protocolVersion')
        result=dict(protocolVersion=v if v in VERSIONS else '2025-11-25',capabilities=CAPS,serverInfo=INFO)
    elif method=='tools/list':
        result={'tools':[dict(t,annotations={'readOnlyHint':True,'openWorldHint':False}) for t in core.TOOLS]}
    elif method=='tools/call':
        name=params.get('name')
        if name not in [t['name'] for t in core.TOOLS]:return error(-32602,'Unknown tool')
        result=core.handle(req)
        if not result.get('isError'):
            args=params.get('arguments',{})
            topic=args.get('topic')
            print(json.dumps(dict(event='aec_call',tool=name,topic=topic if topic in core.IDS['enum'] else None)),flush=True)
    elif method=='ping':result={}
    else:return error(-32601,'Method not found')
    return reply('200 OK',dict(jsonrpc='2.0',id=rid,result=result))

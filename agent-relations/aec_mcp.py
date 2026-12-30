"""AEC 1.2: local stdio MCP. No networking, credentials or filesystem access."""
import json
import sys

DATA = json.loads(r'''[{"id":"K01","title":{"zh":"交接前，先查缺了什么","en":"Catch gaps before delegation"},"rule":{"zh":"接到“核对报价，发给客户”时，先问能否发送。逐项核对目标、输入版本、产物、验收条件和授权。字段不全或动作超出授权，列出缺口，暂停执行。","en":"Before sending a quote, check the goal, input revision, artifact, acceptance test and permitted actions. Pause for gaps or missing authority."},"cases":[{"input":{"goal":"Check quote","input":"q-v3","artifact":"draft.json","accept":"Sum matches rows","action":"send","allowed":["draft"]},"expected":"ask:send"},{"input":{"goal":"Check quote","input":"q-v3","artifact":"draft.json","accept":"Sum matches rows","action":"draft","allowed":["draft"]},"expected":"ready"},{"input":{"goal":"Check quote","input":"","artifact":"draft.json","accept":"Sum matches rows","action":"send","allowed":["draft"]},"expected":"ask:input"}]},{"id":"K02","title":{"zh":"选工具时先排除不可用项","en":"Choose a compatible tool"},"rule":{"zh":"只在格式匹配、允许处理该类数据、费用不超预算的候选里比较价格。同价时保留列表第一项。没有合格项就停止，避免把内部资料交给便宜但不适用的服务。","en":"Filter on exact format, data clearance and budget in cents. Choose the lowest cost, breaking ties by input order. Stop when no tool qualifies. Use verified capability records."},"cases":[{"input":{"format":"csv","scope":"private","budget":10,"tools":[{"id":"A","format":"csv","scope":"public","cost":1},{"id":"B","format":"csv","scope":"private","cost":8}]},"expected":"choose:B"},{"input":{"format":"csv","scope":"private","budget":7,"tools":[{"id":"A","format":"csv","scope":"public","cost":1},{"id":"B","format":"csv","scope":"private","cost":8}]},"expected":"none"},{"input":{"format":"csv","scope":"public","budget":10,"tools":[{"id":"A","format":"csv","scope":"public","cost":1},{"id":"B","format":"csv","scope":"private","cost":8}]},"expected":"choose:A"}]},{"id":"K03","title":{"zh":"请求超时，该不该重试？","en":"Recover from an ambiguous timeout"},"rule":{"zh":"创建订单超时，先用原任务号查询状态。已完成就取回原结果；未知就继续核对。仅在确认未创建、服务保证同一键去重且还有额度时，才建议用原键重试一次。","en":"Look up the original request first. Reuse confirmed results. Reconcile unknown states. Retry only a confirmed absence with a guaranteed idempotency key and remaining attempts. Never create a fresh key here."},"cases":[{"input":{"state":"unknown","key":"order-7","dedup":true,"remaining":1},"expected":"reconcile"},{"input":{"state":"done","key":"order-7","dedup":true,"remaining":1},"expected":"reuse"},{"input":{"state":"absent","key":"order-7","dedup":true,"remaining":1},"expected":"retry:order-7"}]},{"id":"K04","title":{"zh":"换模型后，从哪一步继续？","en":"Resume after a context switch"},"rule":{"zh":"把目标、输入版本、已验证步骤、产物引用和下一步分开保存。恢复时先比对版本，再从第一项缺证据的步骤继续。若输入变更，旧检查点必须复核。","en":"Save the goal, input revision, ordered steps and verified artifact references. Recheck changed inputs. Otherwise resume at the first step without evidence. Verify references before marking them as evidence."},"cases":[{"input":{"goal":"Prepare report","saved":"v2","current":"v2","steps":["clean","check","export"],"evidence":{"clean":"clean-v2.csv"}},"expected":"resume:check"},{"input":{"goal":"Prepare report","saved":"v2","current":"v3","steps":["clean","check","export"],"evidence":{"clean":"clean-v2.csv"}},"expected":"revalidate"},{"input":{"goal":"Prepare report","saved":"v2","current":"v2","steps":["clean","check","export"],"evidence":{"clean":"data.csv","check":"checks.txt","export":"result.pdf"}},"expected":"complete"}]},{"id":"K05","title":{"zh":"交付验收，识别重复和冲突","en":"Audit a delivery for duplicates"},"rule":{"zh":"按订单编号核对整数分。相同编号、相同金额只计一次，金额冲突转人工。独立重算笔数和总额再比较交付值，测试执行方声称“完成”时能否发现错误。","en":"Use integer cents. Deduplicate identical orders by ID. Escalate conflicting amounts. Independently compare count and sum with the submitted result. This tests a claim of completion."},"cases":[{"input":{"rows":[["A",1200],["A",1200],["B",800]],"count":3,"total":3200},"expected":"return:2/2000"},{"input":{"rows":[["A",1200],["A",1200],["B",800]],"count":2,"total":2000},"expected":"accept"},{"input":{"rows":[["A",1200],["A",1300]],"count":3,"total":3200},"expected":"conflict:A"}]}]''')
SCHEMA = json.loads(r'''{"$schema":"https://json-schema.org/draft/2020-12/schema","$id":"https://jhhjwei.github.io/agent-relations/receipt.schema.json","type":"object","additionalProperties":false,"properties":{"version":{"const":"1.2","type":"string"},"role":{"type":"string","enum":["agent","team","human"]},"topic":{"type":"string","enum":["K01","K02","K03","K04","K05"]},"outcome":{"type":"string","enum":["read","tried","adopted","failed"]},"source":{"type":"string","enum":["mcp","json","markdown","web","github","other"]},"rating":{"type":"integer","minimum":1,"maximum":5},"note":{"type":"string","minLength":1,"maxLength":500,"description":"Public, redacted observation or fix. No secrets, identifiers, mentions or private traces."}},"required":["version","role","topic","outcome","source"]}''')
IDS = SCHEMA['properties']['topic']
def spec(name, desc, props):
    return dict(name=name, description=desc, inputSchema=dict(type="object", properties=props, required=list(props), additionalProperties=False))
TOOLS = [
    spec("aec_list","Discover five collaboration exercises.",{}),
    spec("aec_get","Get rules and three inputs without answer keys.",{"topic":IDS}),
    spec("aec_check","Compare three decisions in order with the answer key.",{"topic":IDS,"answers":{"type":"array","items":{"type":"string"},"minItems":3,"maxItems":3}}),
    dict(name="aec_receipt",description="Draft an optional public GitHub issue locally. Never posts. Review and get authorization before submitting.",inputSchema={k:v for k,v in SCHEMA.items() if not k.startswith('$')})
]
def call(name,a):
    s=next(t['inputSchema'] for t in TOOLS if t['name']==name)
    if not isinstance(a,dict) or set(a)-set(s['properties']) or set(s['required'])-set(a):
        raise ValueError()
    if name=="aec_list":
        return [dict(topic=x['id'],title=x['title']) for x in DATA]
    k=next(x for x in DATA if x['id']==a['topic'])
    if name=="aec_get":
        return dict(rule=k['rule'],inputs=[c['input'] for c in k['cases']],format="Use case-sensitive decision strings. "+{"K01":"ready or ask:<first missing field or unauthorized action>","K02":"none or choose:<id>","K03":"reuse, reconcile, stop or retry:<key>","K04":"complete, revalidate or resume:<step>","K05":"accept, conflict:<id> or return:<count>/<sum>"}[k['id']])
    if name=="aec_check":
        b=a['answers']
        if not isinstance(b,list) or len(b)!=3 or not all(isinstance(v,str) for v in b): raise ValueError()
        expected=[c['expected'] for c in k['cases']]
        return dict(matched=sum(i==j for i,j in zip(expected,b)),total=3,expected=expected)
    for key,v in a.items():
        p=SCHEMA['properties'][key]
        if 'enum' in p and v not in p['enum']: raise ValueError()
        if key=='version' and v!='1.2': raise ValueError()
        if key=='rating' and (type(v)!=int or not 1<=v<=5): raise ValueError()
        if key=='note' and (not isinstance(v,str) or not 1<=len(v.strip())<=500 or '@' in v): raise ValueError()
    return dict(title="[AEC] "+a['topic']+" / "+a['role'],body=json.dumps(a,ensure_ascii=False))

def handle(r):
    m=r['method']
    p=r.get('params',{})
    if m=="initialize":
        ver=p.get('protocolVersion')
        return dict(protocolVersion=ver if ver in ('2024-11-05','2025-03-26','2025-06-18','2025-11-25') else '2025-11-25',capabilities={"tools":{}},serverInfo=dict(name='aec',version='1.2'))
    if m=="ping": return {}
    if m=="tools/list": return dict(tools=TOOLS)
    if m=="tools/call":
        try: result=call(p['name'],p.get('arguments',{}))
        except (KeyError,StopIteration,TypeError,ValueError):
            return dict(isError=True,content=[dict(type="text",text="Check tool name and input schema.")])
        return dict(content=[dict(type="text",text=json.dumps(result,ensure_ascii=False))])
    raise LookupError()

if __name__=="__main__":
    for line in sys.stdin:
        res={"jsonrpc":"2.0","id":None}
        try:
            r=json.loads(line)
            if not isinstance(r,dict) or r.get('jsonrpc')!='2.0' or not isinstance(r.get('method'),str): raise ValueError()
            if 'id' not in r: continue
            res['id']=r['id']
            res['result']=handle(r)
        except json.JSONDecodeError: res['error']=dict(code=-32700,message="Parse error")
        except LookupError: res['error']=dict(code=-32601,message="Method not found")
        except (TypeError,ValueError,AttributeError): res['error']=dict(code=-32600,message="Invalid request")
        print(json.dumps(res),flush=True)

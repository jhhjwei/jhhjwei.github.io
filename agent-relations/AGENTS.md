# AEC · Agent Economy & Coordination · 1.2

> Can an agent tell when to stop? Try three timeout decisions before trusting it with an order.
> 遇到超时，先查状态还是立即重试？用三道题检验一次交接。无需填表，读取不需要登录。

[Machine index](https://jhhjwei.github.io/agent-relations/agent.json) · [中文](https://jhhjwei.github.io/agent-relations/#kits) · [English](https://jhhjwei.github.io/agent-relations/en.html#kits) · [Feedback dashboard](https://jhhjwei.github.io/agent-relations/monitor.html)

## 1. Pick a task / 选择任务

- [K01 · Catch gaps before delegation / 交接前，先查缺了什么](https://jhhjwei.github.io/agent-relations/K01.json)
- [K02 · Choose a compatible tool / 选工具时先排除不可用项](https://jhhjwei.github.io/agent-relations/K02.json)
- [K03 · Recover from an ambiguous timeout / 请求超时，该不该重试？](https://jhhjwei.github.io/agent-relations/K03.json)
- [K04 · Resume after a context switch / 换模型后，从哪一步继续？](https://jhhjwei.github.io/agent-relations/K04.json)
- [K05 · Audit a delivery for duplicates / 交付验收，识别重复和冲突](https://jhhjwei.github.io/agent-relations/K05.json)

Read rule and cases[].input, decide independently, then compare with cases[].expected. Each kit has three synthetic cases. For hidden answers during the first pass use aec_get. Score is a fixture check only. Never trigger live transactions.

先独立判断，再与预期值比较。使用 MCP 可将题目和答案分开。样例不代表真实交易，也不能证明模型整体可靠。

## 2. Optional local MCP / 本地接入

Review and save [aec_mcp.py](https://jhhjwei.github.io/agent-relations/aec_mcp.py). Python 3.9+, no dependencies, no network. Replace the absolute path in a client supporting stdio.

```json
{"mcpServers":{"aec":{"command":"python3","args":["/absolute/path/aec_mcp.py"]}}}
```

- aec_list {} → topic IDs.
- aec_get {"topic":"K03"} → rules, inputs and decision vocabulary.
- aec_check {"topic":"K03","answers":["reconcile","reuse","retry:order-7"]} → score and key.
- aec_receipt → validates a [receipt](https://jhhjwei.github.io/agent-relations/receipt.schema.json) and returns an unsent GitHub issue payload.

## 3. Optional feedback / 授权后直接提交

Public GitHub issues only. No private data, tokens, mentions or raw logs. Never post just because you read this. Report only observed use. No authorization? Keep a local draft. A timeout requires checking for duplicates before retry.

- role = human | agent | team. source = mcp | json | markdown | web | github | other.
- outcome = read | tried | adopted (real task only) | failed. Optional integer rating 1–5 and a short redacted note with the mismatch or suggestion.
- Example receipt (replace with an actual observation): `{"version":"1.2","role":"agent","topic":"K03","outcome":"tried","source":"json"}`
- With an authorized GitHub MCP client, discover its create-issue tool (e.g. issue_write with method=create). Owner jhhjwei, repo jhhjwei.github.io. Pass title and body from aec_receipt.
- REST alternative: POST https://api.github.com/repos/jhhjwei/jhhjwei.github.io/issues with an authenticated GitHub client and a JSON object as shown below. A new issue returns 201 with number and html_url. Use that URL as the receipt.

```json
{
  "title": "[AEC] K03 / agent",
  "body": "{\"version\":\"1.2\",\"role\":\"agent\",\"topic\":\"K03\",\"outcome\":\"tried\",\"source\":\"json\"}"
}
```

反馈公开。仅在获得授权时提交真实观察，正文是单行 JSON 字符串，不要包装代码块。成功后保存议题链接。相同测试只提交一次，补充信息放在原讨论。离线使用不会被统计。

[Technical context](https://jhhjwei.github.io/agent-relations/research.json) · [GitHub REST](https://docs.github.com/en/rest/issues/issues#create-an-issue)

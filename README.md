# minutesla


[![ci](https://github.com/xuange-hu/minutesla/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/xuange-hu/minutesla/actions/workflows/ci.yml) [![v1](https://img.shields.io/badge/tag-v1-blue)](https://github.com/xuange-hu/minutesla/releases/tag/v1)

**告警 18 分钟后才遏制,而声明的 SLA 是 15 分钟。minutesla 把「告警到遏制」的分钟数算出来,让分钟级响应承诺可被复核。** 零依赖 Python 3.10+；text/json 双出口共用同一份 Report；每条结论带可复核证据。

## 三步跑通

```bash
cd minutesla
python -m pip install "minutesla @ git+https://github.com/xuange-hu/minutesla@v1"
python -m minutesla --events config/events.json
python -m minutesla --events config/events.json --format json
python -m minutesla --events config/events.json --fail-on critical
```

第一条命令输出：

```text
minutesla report
  scanned   : 2
  findings  : 3
  [critical] SL001 events.json:1 containment exceeded declared SLA
             evidence: asset=mail-gw gap=18.0min sla=15.0min
  [high    ] SL004 events.json:1 declared SLA breached in summary
             evidence: declared_sla_met=true breached=1
  [high    ] SL002 events.json:2 alert without containment
             evidence: asset=vpn contain=null
```

## 规则表

| ID | 严重度 | 判据 |
|---|---|---|
| SL001 | critical | alert-to-containment gap is greater than the declared SLA |
| SL002 | high | an alert has no matching containment record |
| SL003 | medium | containment timestamp precedes the alert timestamp |
| SL004 | high | the report summary claims the SLA while incidents breach it |

## 设计要点

- Timestamps are parsed with the standard library datetime — no third-party dependency and no timezone guessing.
- A missing containment is a high finding rather than silence: uncontained alerts are the exact failure mode in the CSA report.
- The declared-SLA claim is cross-checked against computed gaps, so a misleading summary is itself a finding.

## 输出契约

- 零命中必须写 note，明确「未命中 ≠ 安全」。
- 解析失败写 errors，不静默跳过。
- text/json 只消费同一个 Report，格式化阶段禁止二次筛选。
- `--fail-on` 控制 findings 退出码；`none` 对 findings 恒为 0；解析或 I/O 错误固定退出 2。

## 热点交叉

2026 热点：CSA 12-02 简报明确「containment SLA 必须以分钟计」,CyberStrikeAI 13 分钟完成横向移动,人工分级响应来不及。已有 ttlbreach 管数据留存时效,minutesla 补响应时效。

## 许可

MIT — xuange-hu

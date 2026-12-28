# 怎么数

`events.csv` 每行一次，第一行是表头：

```
time,type,result,pressed,note
00:12:34,pass,ok,yes,右边 6 号
00:13:02,pass,lost,no,往中路传，对方先碰到
00:15:40,duel,safe,,没抢下，但拖到队友回来
00:18:21,pass,unclear,no,球出了镜头
```

| 列 | 可以填 | 意思 |
|---|---|---|
| type | pass | 传球，包括回传门将 |
| | carry | 带球时被断，或带球成功推进 |
| | duel | 争抢和防守 |
| | shot | 射门 |
| result（pass、carry） | ok / lost / unclear | 队友先碰到或成功推进 / 对方先碰到 / 看不清 |
| result（duel） | won / safe / lost / unclear | 抢到球 / 没抢到但没出危险 / 对手占了便宜 / 看不清 |
| result（shot） | goal / saved / off / unclear | 进 / 被扑 / 偏 / 看不清 |
| pressed | yes / no | 出球那一刻，对手在大约两米内，或正冲过来 |

- 一次争抢里连碰几下，只算一次。
- 传到之后队友再丢，算传到。
- 传到了但很危险，仍算传到，在 note 里写明。
- 换一个人数，边界上的可能差一两次，所以只看大的差别。
- 想比较两场，必须用同样的数法。

# 2027-01-02 数据途径
实际下载尝试，不把索引当数据。
| 数据 | 实际返回 | 判断 |
|---|---|---|
| [蒋家沟2025微震](https://www.ncdc.ac.cn/portal/metadata/5164622c-f19b-4517-a93d-501c52c5a132) / [人工运动要素](https://www.ncdc.ac.cn/portal/metadata/0224f512-ce6d-428f-883b-6f71bc4abf6f) | 503 / 502 | 发布目录有三场同日记录（7/19、24、29），未取得文件、位置与时钟，不联系或申请 |
| [Goulinping](https://zenodo.org/records/10773103) 51.3MB RAR | 403 | 4泥石流、3高含沙流、4水流，若可用应按流态区分而非11场泥石流；无波形，停止请求 |
| [Benford](https://zenodo.org/records/13373477) | API 403 | 不绕过 |
| [Nepal 2026](https://zenodo.org/records/22884627) | API 403 | 事后重建不自动等于前瞻预警 |
| [Chalk Cliffs](https://www.usgs.gov/data/debris-flow-monitoring-data-chalk-cliffs-colorado-usa-2014) / [ScienceBase](https://www.sciencebase.gov/catalog/item/5e30a148e4b0a79317d62738) | 元数据公开；JSON 403 | 3个水深站，但震动仅特定事件；停止请求 |
| [Moscardo](https://doi.pangaea.de/10.1594/PANGAEA.919673) | TSV HTTP200、1.26MB；论文表2、3 XLSX直接请求403；表3在公开论文PDF可见 | 实际下载及计算成功，在同一测段做水深代理，非原始地震信号或全部时段验证 |

以上错误是本次访问状态，不说明档案永远关闭。前期 Gadria 绝对波形时标错误、Flow-Bench 目录404、Mendeley 403 等结果见第三阶段A。独立标注和可用背景是停止门槛，不使用替代接口绕过任何拒绝。

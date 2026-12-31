# 第二阶段 B｜真实连续波形的灾害信号识别与延迟边界
2026-12-31。陈嘉庚的自然灾害预警研究。此为离线、事件标签层面的技术比较，不是灾害启动预测或下游实测警报。

## 结论
简单频谱逻辑回归相较传统能量比明显减少了候选背景报警，并增加了最终被识别的人工高置信信号段；**但识别更迟，不满足快速预警指标**，且测试集候选报警率超过预设校准预算，不能推荐作为预警器。拒绝以较高的最终检出率替代早期识别价值。

## 数据与方法
- 原始人工目录：[Kamper 等 2026，§3.1.2](https://nhess.copernicus.org/articles/26/2921/2026/)，[initial_catalog.csv](https://github.com/FKamper/seismic-isolation-forest/blob/main/catalogs/XP/initial_catalog.csv) Git blob `1c3a26272786e222c061cd57e7794b7769f8f441`。初始目录由 WSL 观测事件和波形交叉核验；不是后续使用算法扩充后的目录。ILL18 39段，27 high、5 medium、1 low、5 earthquake、1 rockfall。
- [SED 9S 真实 EHZ 100Hz 地震台资料](https://networks.seismo.ethz.ch/networks/9s/)，[FDSN 公共接口](https://www.seismo.ethz.ch/en/knowledge/earthquake-data-and-analysis-tools/waveform-data/)。计划62个UTC日期（31个事件或干扰日期、31个对照日期），61个取得数据，60个全日有效，1个部分有效，1个HTTP503未成功（2022-06-30）。共1463小时可评分波形；训练、校准、测试依年份分为2018–2019、2020、2021–2022。目录与波形同一地区；阶段1曾利用部分同年数据做不同目标，不能称整个档案是全新外部数据。
- 训练的时窗弱标签：1068正、61328负/背景。高置信信号段是识别目标，非独立灾害物理启动；目录未记录的时段仅为未证实背景，而非严格真阴性。地震和落石单列，不假定其能代表全部干扰。预设规则见 [PROTOCOL.md](PROTOCOL.md)。
- 三类对照：短/长时能量比、带功率比+能量比的正则逻辑回归、相同特征的孤立森林。均用过去数据，须连续两个30秒窗口超阈值且确认新触发；使用2020年选择阈值，目标候选背景触发率不高于0.05次/小时。冻结后只在2021–2022评测，不反复调参。

## 测试结果（2021–2022）
11个高置信段计划评估，10个实际可评分，1个数据缺失；共552小时有效观测，其中525.85小时为未标注且不在已知事件缓冲区的背景。

| 算法 | 可评分命中 | 5分钟内（全部11段） | 10分钟内（全部11段） | 背景候选触发 | 背景候选/小时 | 仅命中者中位延迟 |
|---|---:|---:|---:|---:|---:|---:|
| 能量比 | 5/10 | 4/11 | 5/11 | 82 | 0.156 | 2.5 min |
| 频谱逻辑回归 | 8/10 | 2/11 | 3/11 | 33 | 0.063 | 16.5 min |
| 孤立森林 | 0/10 | 0/11 | 0/11 | 0 | 0 | 无 |

孤立森林在校准预算下最优策略是永不触发，不能当作成功。逻辑回归比能量比少49次候选背景报警（59.8%），且两个算法共同命中的5段，逻辑回归全部更晚，配对中位差+180秒。其余3段新增命中也偏晚。唯一可评分的地震干扰段能量比触发、逻辑回归未触发；只有一段，不足以证明对地震普遍可靠。

![Stage 2B comparison](results/phase2b.svg)

**否决结论：** 未满足预设快速识别、低候选背景告警约束，现阶段不推荐该分类器作为预警决策。孤立森林未提供可用检测点；不在留出年份重新优化该阈值。分离快速初始检测和迟一点的确认是后续可检验方向，但必须在新的未参与设计的档案上测试，不能把已经看过的2021–2022结果当新独立验证。

## 复现
Python 3.12，依赖见 [requirements.txt](requirements.txt)。初始人工目录按上述 blob 版本由原仓库取得并在当前目录命名为 initial_catalog.csv；原始目录及波形均不再分发。依次运行：
```sh
python -m pip install -r requirements.txt
python acquire_continuous.py
python evaluate_continuous.py
python compare_latency.py
python plot.py
```
本次固定初始目录、窗口和获取状态后，重新计算结果文件 SHA256 一致。新的获取日期，档案可用性可能不同；须核对 [provenance.csv](results/provenance.csv) 的日期与 SHA256，不得由缺失数据推导设备失效。完整 [summary.json](results/summary.json)、[comparison.csv](results/comparison.csv)、[per_segment.csv](results/per_segment.csv)、[latency_audit.json](results/latency_audit.json) 及 [planned_days.csv](planned_days.csv)。

## 继续路线
第一阶段和第二阶段A中实际波前时间不一致，故不计算下游有效预警时间。下一阶段优先寻找真正的上游/下游独立参考对、连续观测及同一事件目录，然后验证在匹配背景报警水平下的及时识别率及到达时间误差，并测试不同地点部署的可迁移性。若无独立外部数据，明确止于离线技术边界，不作实时发布。

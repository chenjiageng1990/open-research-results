# 独立数据途径实际核验（2027-01-01）
| 来源 | 实际检查 | 当前判断 |
|---|---|---|
| [Gadria OSF](https://doi.org/10.17605/OSF.IO/N2Q4A) | 公共 OSF API HTTP200，3个MAT共67,990,153 bytes 全部取得且 SHA-256 与档案一致 | 水深时标可用；地震/次声24小时T与3小时样点不匹配；无法证明绝对提前量；仅1场 |
| [Flow-Bench geo v0.5 文档](https://github.com/Qi-Zhou-Geo/Flow-Bench/blob/geo/docs/v0dot5.md) | GitHub connector取得ReadMe.md及v0dot5.md；文档所列 xlsx 路径返回404；v0.5称包含164条、31流域，有未发表数据和原档案数据混合；较早v0.3档案限制访问 | 未得到目录，不使用阈值定义的参考标签作独立真值；不取已被拒绝的Illgraben站点数据 |
| [2025 蒋家沟及海螺沟 Mendeley](https://data.mendeley.com/datasets/ypsswybs9g/1) | 作者目录明确19场、1.76GB SAC压缩包、CC BY 4.0；公开文件列表API HTTP403 | 停止该端点；未核验波形或背景，不称可下载成功 |
| [蒋家沟2023–24地震数据](https://doi.org/10.12072/ncdc.ddfors.db6804.2025) | DOI实际请求HTTP503；[论文](https://essd.copernicus.org/articles/17/7331/2025/) §3.1.2说3个三分量站，并有2024-07-28示例；同期水深/视频见分档 | 503为暂时服务失败，不等同于无公开数据；可在后续有真实可用性变化时重试，不重复短时轮询 |
| [ESEC EarthScope](https://ds.iris.edu/ds/products/esec/) | HTTP200重定向产品门户，未找到或下载独立配对数据 | 只确认门户，未证明记录可用 |

下一轮候选（只确认了目录索引，未获取）：
- [Goulinping 11场公开数据](https://zenodo.org/records/10773103)，波形51.3MB，物理实验表77.1MB。需核实文件实际可取、时标、配对及许可。
- [2026-08-26尼泊尔冰岩崩塌—洪水事件](https://zenodo.org/records/22884627)，与本项目起始案例有关，已发表反演和三相仿真复现档案。是事后重建，不直接是独立、连续的预警测试；先核实波形时序及独立观察，不混合派生反演的时间和真值。
- [Benford's law as debris flow detector 的支持档案](https://zenodo.org/records/13373477)，有58场事件细节及随机森林源代码。先审计独立事件定义、数据背景与许可。

所有途径均保持原始档案来源与作者权属，未发布原始第三方文件。

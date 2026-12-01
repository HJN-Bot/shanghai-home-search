# 上海买房搜索（子项目）

这是 Jianan 和 JChord 一起看上海婚房用的资料包，由 Jimmy 从 [HJN-Bot/shanghai-home-search](https://github.com/HJN-Bot/shanghai-home-search) 的 `jimmy/housing-subproject` 分支整理，准备作为 `JChord85/Housing` 的一个子目录。

本目录可以单独复制或用 git subtree 放进 Housing 仓库，相对路径都按本目录为根来写。合并步骤见 [MERGE.md](MERGE.md)。

> 这份仓库目前是 **GitHub 公开仓库**。里面有预算、看过的小区和房源清单。两人共用没问题；如果以后不想公开，需要把源仓库改成私有。

## 先看什么

1. **标准和权重**：[criteria.md](criteria.md)（硬筛 + 加权方向）。建议权重待你们两人确认，表里留了两列空位。
2. **地图**：用手机或电脑浏览器打开 [map/index.html](map/index.html)。底图是高德，需要联网。绿 = 有核实通过的房源，橙 = 只有疑点，灰 = 已剔除。截图：`map/map.jpg`、`map/map-dahua.jpg`。
3. **候选和房源**：`data/communities.csv`、`data/listings.csv`，说明在 `listings.md`。
4. **需求原文和变更**：`notes/framework.md`。板块说明、二次核实、约看问题分别在 `notes/板块分析.md`、`notes/核实报告.md`、`notes/看房清单.md`。

## 按权重排序

在本目录下运行（只需系统自带的 Python 3，不用装包）：

```bash
python3 score.py
python3 score.py --csv data/rank.csv
```

你们把各自的权重填进 `weights.yaml` 的 `her_weight` / `his_weight` 之后：

```bash
python3 score.py --who her
python3 score.py --who him
```

- 权重定义：`weights.yaml`（建议权重合计 100）
- 预填分：`data/community_scores.csv`（1–5 分；空着 = 笔记里还没有依据，**没有编造**）
- 计分方法：硬筛先过滤；空分不按 0 惩罚，按已打分项重新归一成百分制。详见 `criteria.md` 第三节。

当前预填分只覆盖有书面依据的格子，学区、物业、得房率、噪音几乎全空。所以现在的排名是「已有证据下的建议排序」，不是最终决定。例如：申兴华庭因为环境、交通记录较好可能排在前面，但抓取时几乎没有在售目标户型；碧云天是已看并看中的锚点，但笔记写大华次新盘离地铁多在 900 米以上，交通分会被拉低。补分或改权重后，重新跑脚本即可。

**中环一号（三期）和水岸华府是同一片区**，请合并看，不要当成两个互斥选择。

## 目录

```
shanghai-home-search/
  README.md                 本说明
  MERGE.md                  如何并入 Housing 仓库
  criteria.md               硬筛、加权方向、建议权重、计分方法
  weights.yaml              权重（建议 / 她的 / 他的）
  score.py                  排序脚本（仅标准库）
  listings.md               房源明细
  data/
    communities.csv         候选小区
    listings.csv            在售房源与核实状态
    community_scores.csv    小区建议分（空 = 未知）
  notes/
    framework.md            需求与硬条件（事实源）
    板块分析.md
    核实报告.md
    看房清单.md
  map/
    index.html              可离线打开的地图页（底图需联网）
    map.jpg
    map-dahua.jpg
```

这里没有收录抓取用的临时脚本和网页缓存。

## 规则

- 房源必须带来源链接和抓取日期，不编造价格、面积、坐标或评分。
- 只做信息整理，不代替你们联系中介、不留电话。不登录贝壳、链家。
- 核验码请在「上海网上房地产」自行查询。约看前先确认房源真实在售。

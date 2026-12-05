# hare-rime

给 [紫毫 Hare](https://hareime.com)（iOS 上的 Rime 输入法）用的 Rime 方案仓库：**雾凇拼音全量词库 + 网络梗词库 + 每天自动更新的热搜词**。

紫毫可以直接把这个仓库当远程方案导入，并设成每天自动更新——仓库每天有新提交，手机上的词库就跟着更新。

| 内容 | 条数 | 说明 |
|---|---|---|
| `cn_dicts/base` `ext` `tencent` `8105` `others` | 约 187 万 | 雾凇拼音全量，和紫毫内置方案同源同量级（含腾讯词向量 98 万条） |
| `cn_dicts/meme.dict.yaml` | 514 | 网络梗、流行语、互联网黑话，人工整理，见 `data/memes.tsv` |
| `cn_dicts/hot.dict.yaml` | 每日 10–40 | 微博 / 百度 / 头条 / 抖音 / B站 热榜清洗后当天热词，保留 30 天滚动 |
| `cn_dicts/term_*.dict.yaml` | 2185 | 领域词库：船舶 259、海洋/水下/水声 157、工程数学与力学 183、编程运维 180、修图剪辑 146、番剧游戏 79、论文写作 54、校园职场生活 183、地名 547（国内，含学校与家乡区县）+ 403（国外） |
| `cn_dicts/term_place_wanxiang.dict.yaml` | 13,211 | 万象地名库，砍到县级及以上，去重后并入 |
| `cn_dicts/term_name_wanxiang.dict.yaml` | 24,810 | 万象名人、艺人名单 |
| `cn_dicts/wordfreq_wanxiang.dict.yaml` | 50,000 | 万象 3–4 字实词，只收主库没有的词（不改已有排序） |
| `en_dicts/cn_en_flypy.txt` | 1,747 | 中英混输（`A股`、`3D打印`、`USB接口`），含万象 mixed 294 条 |

合计约 **196 万条**。

方案只有一个：**雾凇拼音 · 小鹤双拼**（26 键全键盘）。全拼（`rime_ice`）和九宫格（`t9`）方案已从仓库删掉，文件更少、部署更快。

词库只存一份全拼码，双拼的拼写由方案在设备上编译时换算（`prism: double_pinyin_flypy`），所以热词、梗词对双拼自动生效，不需要另做一份双拼词库。

快捷输入与紫毫文档一致：`rq` 日期、`sj` 时间、`xq` 星期、`dt` 日期时间、`nl` 农历、`R1234` 大写金额、`U62fc` Unicode、`v`+首字母打符号。

---

## 在紫毫里导入

1. 确认仓库是公开的：`https://github.com/zhangzixin1221/hare-rime`。
2. 紫毫 App →「方案」→ 添加（+）→「从 GitHub 导入」。
3. 仓库填 `zhangzixin1221/hare-rime`，分支 `main`，配置目录留空（仓库根目录就是 Rime 配置目录）。
4. 导入后进方案详情，仓库里只有「雾凇拼音 · 小鹤双拼」一个方案，直接点「部署并启用」，等它编译完。首次要下载 40 多 MB 词库再编译，iOS 上通常 1–3 分钟，期间请让紫毫留在前台。
5. 同一个页面把「自动更新」设为**每天**。之后紫毫会在后台拉取新提交并重新部署。
6. iOS 设置 → 通用 → 键盘 → 键盘 → 紫毫 → 打开「允许完全访问」。不开这项，导入的方案不会生效。

> 导入的是独立方案，不动紫毫内置的雾凇拼音。想回退：切回内置「雾凇拼音」，把导入的仓库方案删掉即可。

验证（键位按小鹤双拼）：打 `gw li` 出「给力」、`ji ni td mw` 出「鸡你太美」、`jntm` 应在「鸡你太美」一类梗词上；再打当天热搜词的双拼码看是否在首位。

---

## 每天发生了什么

`.github/workflows/daily-hot.yml` 每天北京时间 06:10 跑一次：

1. `tools/gen_meme.py`：`data/memes.tsv` → `cn_dicts/meme.dict.yaml`（幂等，没改清单就不会产生 diff）。
2. `tools/gen_terms.py`：`data/terms/*.tsv` → `cn_dicts/term_*.dict.yaml`（同上，幂等）。
3. `tools/gen_hot.py`：抓 5 个热榜 → 清洗 → 注音 → 合并进滚动状态 `data/hot_state.tsv` → 重写 `cn_dicts/hot.dict.yaml`。
4. `tools/check_dicts.py`：校验列数、编码、权重、`import_tables` 与 schema 引用，出错就不提交。
5. 有变化才 commit + push；没变化就留空，手机上也不会白重部署一次。

热词权重固定按名次给（名次越前权重越高，6,000,000–9,500,000），同一个词的权重不随天数变化，避免每天整表重排。

万象派生的三份词库（地名、人名、词频）**不在每日任务里**，只在万象发新版时手动重建：

```bash
python tools/fetch_wanxiang.py          # 下载万象原始词库到 data/wanxiang/（不入库）
python tools/import_wanxiang.py         # 转成 cn_dicts/term_place_wanxiang 等三份
python tools/import_wanxiang_mixed.py   # 中英混输并入 en_dicts/cn_en_flypy.txt
```

手动跑一次：仓库 Actions 页 →「每日热词」→ Run workflow。

---

## 加词 / 改词

**加梗**：编辑 `data/memes.tsv`（每行 `词<TAB>分类`，只收纯汉字，2–12 字），然后本地 `python tools/gen_meme.py`，或等第二天定时任务，也可以在 Actions 里手动 Run 一次。

**加领域词/地名**：编辑 `data/terms/<文件>.tsv`（同样 `词<TAB>分类`），跑 `python tools/gen_terms.py`。地名分两个文件：`place_cn.tsv`（全国省市、名景、学校）、`place_world.tsv`（国外国家/首都/城市）。已在主词库里权重 ≥ 500 万的词会自动跳过，避免把常用词排序压下去；术语权重压在 500–300 万区间。删掉某一类就是删掉 `data/terms/` 里对应文件，再在 `rime_ice.dict.yaml` 的 `import_tables` 里注释掉那一行。

**改拼音**：`pypinyin` 对多音字偶有偏差，在 `data/pinyin_overrides.tsv` 里写 `词<TAB>全拼音节` 覆盖。

**加自己的短语**：改 `custom_phrase_double.txt`，每行 `词<TAB>双拼码<TAB>权重`，例如 `家庭地址<TAB>jxtpdz<TAB>100`（小鹤键位：ia→x、a→a）。改完重新部署即可，不需要联网。

**词库体积**：仓库文本 48.5 MB、压缩后约 16.4 MB。白天网络（~200 KB/s）约 70 秒下完；晚高峰可能只有 10–20 KB/s，就要 10 分钟以上——紫毫「检查更新」在这时会像没反应，属于网络问题不是仓库问题。

如果要缩到 10 MB，把腾讯词向量（98 万条三字以上词，权重固定 100，单占 1/3 体积）去掉：删除 `cn_dicts/tencent.dict.yaml`，并把 `rime_ice.dict.yaml` 里 `- cn_dicts/tencent` 注释掉。

---

## 本地构建

```bash
pip install -r requirements.txt
python tools/gen_meme.py      # 生成梗词库
python tools/gen_terms.py     # 生成领域词库
python tools/gen_hot.py       # 抓热搜、生成热词库（需要能访问外网）
python tools/check_dicts.py   # 自检，0 个错误才算过
```

`tools/gen_hot.py --dry-run` 只打印统计不写文件；`--date 2026-12-03` 可固定日期复现。

`data/hot_blacklist.txt` 是手写黑名单：一行一个词，命中就既不进热词库，也会从 `data/hot_state.tsv` 滚动池里删掉，避免 30 天内反复出现。

---

## 已知限制

- **热搜是新闻标题，不是词表。** 脚本把标题按标点/数字切成 2–8 字的段，用 jieba 词性剔掉带谓语的句子片段和数字量词残段，再丢掉现有词库里已有的词，只留新词；每天约 10–40 条能入词库，硬塞长标题只会让候选栏变脏。抓歪的词写进 `data/hot_blacklist.txt` 即可永久排除。
- **拉丁字母/数字梗收不了**（yyds、city不city、3Q 之类）。Rime 词典的编码必须是拼音，这类词要单独做英文/缩写方案，本仓库没做。
- **多音字**靠 pypinyin 词组注音，个别会错，用 `data/pinyin_overrides.tsv` 修。
- **部署开销**：首次编译全量词库比较久；之后每天只重编热词词典，通常几秒到十几秒。
- 热榜接口会变、会被限流。任一源失败只少那一份数据，五个源全挂则保留旧热词，不会把词库写坏。

---

## 许可与致谢

- 本仓库是 [iDvel/rime-ice](https://github.com/iDvel/rime-ice)（雾凇拼音）的衍生配置，按其 **GPL-3.0** 许可发布，`LICENSE` 为上游原文。
- 配置基线取自紫毫公布的 [雾凇拼音改动包](https://hareime.com/rime-ice)（上游版本 `iDvel/rime-ice@75e6572`），保证和 App 内键盘行为一致（去掉部件拆字、候选 5 个等）；词库数据已同步到 rime-ice 上游 2026-12 版本（`88bf44d`）。
- 热词抓取脚本与 `data/memes.tsv` 为本仓库原创，同样按 GPL-3.0 发布。
- 三份 `*_wanxiang.dict.yaml`、`data/pinyin_overrides_generated.tsv` 与 `cn_en_flypy.txt` 里的中英混输段由 [amzxyz/rime-wanxiang](https://github.com/amzxyz/rime-wanxiang) 的词库数据转换而来，原数据按 **CC BY 4.0** 发布；这里只取了地名、人名、多音字/错音表和 3–4 字词频子集，未整体分发其词库。
- 紫毫是 [hareime.com](https://hareime.com) 的作品，本仓库与作者无关，只是按它的公开导入格式做的方案。

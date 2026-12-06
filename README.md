# rime-dict

一套**通用**的 Rime 配置目录：**白霜拼音词库 + 白霜细胞词库 + 网络梗词库 + 每天自动更新的官媒事件词**，方案固定为**雾凇拼音 · 小鹤双拼**（26 键全键盘）。

仓库名只体现 Rime 和词库；内容和输入法前端无关：Windows 小狼毫、macOS 鼠须管、Linux fcitx5-rime / ibus-rime、安卓同文 / 小企鹅 / Hamster、iOS 紫毫 / iRime 都能直接使用。

仓库根目录就是 Rime「用户文件夹」的内容，不是构建产物——`build/`、`*.bin` 不入库，首次部署时由前端自己编译。词库由 GitHub Actions 每天提交一次，能自动更新的前端（手机端 App 一般都有）设成每天同步即可，桌面端用 `git pull` + 重新部署。

| 内容 | 条数 | 说明 |
|---|---|---|
| `cn_dicts/base` `ext` | 约 60 万 | 白霜拼音词库，雾凇衍生、7.45 亿字语料重算字频词频；权重已 ×20 对齐本仓库百万级体系，见 `tools/import_frost.py` |
| `cn_dicts/tencent.dict.yaml` | 98 万 | 腾讯词向量补充（权重固定 100） |
| `cn_dicts/cell_*.dict.yaml` | 84,391 | 白霜细胞词库：数理化 28,918、文学诗词 25,857、成语 15,514、历史 5,409、地名机构 4,090、地理 2,115、工业产品 1,152、热词 1,013、动物 323 |
| `cn_dicts/meme.dict.yaml` | 514 | 网络梗、流行语、互联网黑话，人工整理，见 `data/memes.tsv` |
| `cn_dicts/hot.dict.yaml` | 每日 20–60 | 新华网 / 人民网 / 中国新闻网 / 光明网 / 中国政府网 要闻里，多家同时报的核心事件词，保留 30 天滚动 |
| `cn_dicts/term_*.dict.yaml` | 2185 | 领域词库：船舶 259、海洋/水下/水声 157、工程数学与力学 183、编程运维 180、修图剪辑 146、番剧游戏 79、论文写作 54、校园职场生活 183、地名 547（国内，含学校与家乡区县）+ 403（国外） |
| `cn_dicts/term_place_wanxiang.dict.yaml` | 13,211 | 万象地名库，砍到县级及以上，去重后并入 |
| `cn_dicts/term_name_wanxiang.dict.yaml` | 24,810 | 万象名人、艺人名单 |
| `cn_dicts/wordfreq_wanxiang.dict.yaml` | 50,000 | 万象 3–4 字实词，只收主库没有的词（不改已有排序） |
| `en_dicts/cn_en_flypy.txt` | 1,747 | 中英混输（`A股`、`3D打印`、`USB接口`），含万象 mixed 294 条 |

合计约 **168 万条**（去重）。

方案只有一个：**雾凇拼音 · 小鹤双拼**的 schema（26 键全键盘），词库换成了白霜。全拼（`rime_ice`）和九宫格（`t9`）方案已从仓库删掉，文件更少、部署更快；需要全拼或九宫格的话，从 [iDvel/rime-ice](https://github.com/iDvel/rime-ice) 上游取回对应的 `*.schema.yaml`。

词库只存一份全拼码，双拼的拼写由方案在设备上编译时换算（`prism: double_pinyin_flypy`），所以热词、梗词对双拼自动生效，不需要另做一份双拼词库。

快捷输入（雾凇拼音默认映射）：`rq` 日期、`sj` 时间、`xq` 星期、`dt` 日期时间、`nl` 农历、`R1234` 大写金额、`U62fc` Unicode、`v`+首字母打符号。

---

## 支持的前端

| 平台 | 前端 | 使用方式 |
|---|---|---|
| Windows | 小狼毫 Weasel | 放进 `%APPDATA%\Rime` 后托盘菜单「重新部署」 |
| macOS | 鼠须管 Squirrel | 放进 `~/Library/Rime` 后菜单栏「重新部署」 |
| Linux | fcitx5-rime / ibus-rime | 放进用户目录后触发重新部署 |
| Android | 同文 Trime / 小企鹅 / Hamster | App 内导入，或放进 App 的用户目录再「部署」 |
| iOS | 紫毫 / iRime | App 内从 GitHub 导入仓库 |

前端需要支持 Lua：雾凇的日期、计算器、大写金额等功能都由 `lua/` 下的脚本实现，Rime 版本太老或精简版前端会缺这些功能（不影响基本输入）。

## 安装

### 桌面三平台（通用）

1. 备份现有 Rime 用户文件夹（整个目录改名即可），下面路径按前端区分：
   - Windows：`%APPDATA%\Rime`
   - macOS：`~/Library/Rime`
   - Linux fcitx5-rime：`~/.local/share/fcitx5/rime`；ibus-rime：`~/.config/ibus/rime`（各发行版可能不同，以实际配置为准）
2. 把本仓库的文件放进该目录（`git clone` 后把子目录里的内容挪到根目录，或下载 zip 解压覆盖）。
3. 重新部署：小狼毫在托盘图标右键 →「重新部署」，鼠须管在菜单栏 →「重新部署」，Linux 用 `fcitx5 -r` 或输入法设置里的重新部署。
4. 等编译完。首次要编译 40 多 MB 的全量词库，桌面通常 1–5 分钟，老机器更久；编译期间输入法可能没反应，属正常。
5. 方案选单（F4 或 Ctrl+反引号）里只剩「小鹤双拼」一个方案。

> 这套配置会覆盖同名文件（`default.yaml`、`double_pinyin_flypy.schema.yaml`、`rime_ice.dict.yaml` 等）。如果已经有自己的雾凇配置、只想换词库：备份后只拷 `cn_dicts/`、`en_dicts/`、`rime_ice.dict.yaml`，再把 schema 的 `translator/dictionary` 指到 `rime_ice`。

### iOS / 手机端

以紫毫（[hareime.com](https://hareime.com)）为例，它是手机端里对「从 GitHub 导入」支持最完整的：

1. 确认仓库是公开的：`https://github.com/zhangzixin1221/rime-dict`。
2. 紫毫 App →「方案」→ 添加（+）→「从 GitHub 导入」。
3. 仓库填 `zhangzixin1221/rime-dict`，分支 `main`，配置目录留空（仓库根目录就是 Rime 配置目录）。
4. 导入后进方案详情，仓库里只有「雾凇拼音 · 小鹤双拼」一个方案，直接点「部署并启用」，等它编译完。首次要下载 40 多 MB 词库再编译，iOS 上通常 1–3 分钟，期间请让紫毫留在前台。
5. 同一个页面把「自动更新」设为**每天**。之后紫毫会在后台拉取新提交并重新部署。
6. iOS 设置 → 通用 → 键盘 → 键盘 → 紫毫 → 打开「允许完全访问」。不开这项，导入的方案不会生效。

> 导入的是独立方案，不动紫毫内置的雾凇拼音。想回退：切回内置「雾凇拼音」，把导入的仓库方案删掉即可。

其他前端：App 里找「方案 / 部署 / 从 GitHub 订阅」入口，仓库填 `zhangzixin1221/rime-dict`、分支 `main`；没有这个入口的，把仓库文件放进 App 的用户目录再点「部署」。安卓端同样要下 40 多 MB 词库，首次编译比 iOS 慢一些。

验证（键位按小鹤双拼，任何前端都适用）：打 `gw li` 出「给力」、`ji ni td mw` 出「鸡你太美」，`jntm` 应落在「鸡你太美」一类梗词上；再打当天官媒事件词的双拼码看是否在前排。

### 自动更新

- 手机端（紫毫等）：在方案详情里把自动更新设为每天，App 会自己拉取并重新部署。
- 桌面端：Rime 没有内置的定时拉取。用系统计划任务（Windows 任务计划 / macOS launchd / Linux cron）每天执行 `git -C <用户文件夹> pull`，有更新再触发一次重新部署；没有新提交时可以跳过，避免白编译。

---

## 每天发生了什么

`.github/workflows/daily-hot.yml` 每天北京时间 06:10 跑一次：

1. `tools/gen_meme.py`：`data/memes.tsv` → `cn_dicts/meme.dict.yaml`（幂等，没改清单就不会产生 diff）。
2. `tools/gen_terms.py`：`data/terms/*.tsv` → `cn_dicts/term_*.dict.yaml`（同上，幂等）。
3. `tools/gen_hot.py`：抓 5 家官媒要闻 → 多源共识抽事件词 → 注音 → 合并进滚动状态 `data/hot_state.tsv` → 重写 `cn_dicts/hot.dict.yaml`。
4. `tools/check_dicts.py`：校验列数、编码、权重、`import_tables` 与 schema 引用，外带同码压制检查，出错就不提交。
5. 有变化才 commit + push；没变化就留空，前端也不会白重部署一次。

上面三个生成器写完文件都会自动调用 `tools/apply_priority.py`（同码压制，见下节），所以每日任务不需要额外步骤；`import_cells.py` / `import_wanxiang.py` / `import_frost.py` 也接上了，手动重建完词库不需要再补跑。

热词权重按「几家官媒同时报 + 页面名次」算（6,000,000–9,500,000），4 家同报的事件排在 2 家前面；同一个词当天权重固定，不随天数变化。

万象派生的三份词库（地名、人名、词频）**不在每日任务里**，只在万象发新版时手动重建：

```bash
python tools/fetch_wanxiang.py          # 下载万象原始词库到 data/wanxiang/（不入库）
python tools/import_wanxiang.py         # 转成 cn_dicts/term_place_wanxiang 等三份（结尾自动同码压制）
python tools/import_wanxiang_mixed.py   # 中英混输并入 en_dicts/cn_en_flypy.txt
```

白霜的词库（base/ext 与九个细胞词库）同样手动重建：

```bash
python tools/fetch_frost.py    # 下载白霜 base/ext 到 data/frost/raw/（不入库）
python tools/import_frost.py   # 权重 ×20，生成 cn_dicts/base、ext（结尾自动同码压制）
python tools/fetch_cells.py    # 下载白霜细胞词库到 data/cells/raw/（不入库）
python tools/import_cells.py   # 过滤、重赋权，生成 cn_dicts/cell_*（结尾自动同码压制）
```

细胞词库的取舍：白霜原表约 80% 的词权重是 0（自动凑数），短词只收权重 ≥ 1 的；4 字以上长术语同码竞争小，权重 0 也收；成语再过一遍新华字典成语表（`data/cells/idiom_whitelist.txt`）。遇到串类的词写进 `data/cells/blocklist.txt`，重跑 `import_cells.py` 即可排除。

手动跑一次：仓库 Actions 页 →「每日热词」→ Run workflow。

---

## 日常词优先（权重规则）

`base`/`ext`/`8105` 是白霜按 7.45 亿字语料算出来的词频；梗词、热词、术语、人名、地名这些词库则是**按分类统一塞一段高权重**（梗词 880 万、术语 500 万、细胞词库 100–450 万）。分类权重不看真实频率，同码时就会把日常词挤下去：

| 输入 | 压制前首选 | 压制后 |
| --- | --- | --- |
| `xpxp`（谢谢） | 谢燮（人名 214 万） | 谢谢 |
| `icui`（超市） | 超时（编程术语 500 万） | 超市 |
| `dsxi`（东西） | 董袭（人名 383 万） | 东西 |
| `hvyi`（会议） | 回忆（两者都在 base，属真实词频，保留） | 回忆 |

`tools/apply_priority.py` 的规则：

> 同一个编码里，只要 base 系词库有词、且它的权重 ≥ 该音节数 base 权重的 p90（即进了同长度前 10%），其余词库在该编码下的词条权重一律压到它的 90% 以下。

两个例外：`term_life`（校园/职场/生活用语，本身就是日常词）不参与压制；地名人名类词库里白霜语料本来就给了 ≥ 5000 权重的词也不压制（白霜的专名词频偏低但可用，`上海` 41,220、`北京` 455,780，压下去反而会把「上海」挤到「伤害」后面；只有白霜没收录或只给了凑数值的地名/人名才降）。

只降不升、幂等（改规则后要先 `git checkout -- cn_dicts` 还原，再重跑）。当前一共动 3356 条，占 168 万条的 0.2%。

用真机 librime（小狼毫 0.17.4 的 `rime.dll`）跑 166 个日常词/短语的「输入完整码后首选是否正确」：**106/166 → 163/166**；另一组 35 个领域词/梗词/城市名：**32/35 → 33/35**（没有回退）。剩下的 3 个日常词不中是 base 自身词频或 `term_life` 不压制导致的：她们/他们、回忆/会议、其中/期中。

改完或重建词库后本地验证：

```bash
python tools/apply_priority.py          # 压低
python tools/apply_priority.py --check  # 应输出“检查通过”
python tools/check_dicts.py             # 词典自检
```


---

## 加词 / 改词

**加梗**：编辑 `data/memes.tsv`（每行 `词<TAB>分类`，只收纯汉字，2–12 字），然后本地 `python tools/gen_meme.py`，或等第二天定时任务，也可以在 Actions 里手动 Run 一次。

**加领域词/地名**：编辑 `data/terms/<文件>.tsv`（同样 `词<TAB>分类`），跑 `python tools/gen_terms.py`。地名分两个文件：`place_cn.tsv`（全国省市、名景、学校）、`place_world.tsv`（国外国家/首都/城市）。已在主词库里权重 ≥ 500 万的词会自动跳过，避免把常用词排序压下去；术语权重压在 500–300 万区间。删掉某一类就是删掉 `data/terms/` 里对应文件，再在 `rime_ice.dict.yaml` 的 `import_tables` 里注释掉那一行。

**改拼音**：`pypinyin` 对多音字偶有偏差，在 `data/pinyin_overrides.tsv` 里写 `词<TAB>全拼音节` 覆盖。

**加自己的短语**：改 `custom_phrase_double.txt`，每行 `词<TAB>双拼码<TAB>权重`，例如 `家庭地址<TAB>jxtpdz<TAB>100`（小鹤键位：ia→x、a→a）。改完重新部署即可，不需要联网。

**词库体积**：仓库文本约 42 MB、压缩后约 14 MB。白天网络（~200 KB/s）约 70 秒下完；晚高峰可能只有 10–20 KB/s，就要 10 分钟以上——手机端「检查更新」在这时会像没反应，属于网络问题不是仓库问题。

如果要缩到 10 MB，把腾讯词向量（98 万条三字以上词，权重固定 100，单占 1/3 体积）去掉：删除 `cn_dicts/tencent.dict.yaml`，并把 `rime_ice.dict.yaml` 里 `- cn_dicts/tencent` 注释掉。

---

## 本地构建

```bash
pip install -r requirements.txt
python tools/gen_meme.py      # 生成梗词库
python tools/gen_terms.py     # 生成领域词库
python tools/gen_hot.py       # 抓官媒要闻、生成事件词库（需要能访问外网）
python tools/check_dicts.py   # 自检，0 个错误才算过
```

白霜底库与细胞词库不在每日任务里，发新版时手动跑 `fetch_frost.py` → `import_frost.py`、`fetch_cells.py` → `import_cells.py`，再跑一次 `check_dicts.py`。

`tools/gen_hot.py --dry-run` 只打印统计不写文件；`--date 2026-12-05`、`--sources xinhua,people` 可固定日期 / 只跑指定官媒复现。

`data/hot_stopwords.txt` 是通用公文词停用表（中国、发展、建设这类天天上标题的词），`data/hot_blacklist.txt` 是人工黑名单：一行一个词，命中就既不进热词库，也会从 `data/hot_state.tsv` 滚动池里删掉，避免 30 天内反复出现。

---

## 已知限制

- **官媒标题是新闻句子，不是词表。** 所以只做「多源共识」：同一个专名/名词性词条要在 ≥2 家官媒当天的要闻标题里出现才收（普通名词要 ≥3 家 + 至少 4 字，专名 ≥4 字起步），再用 jieba 词性剔掉动作词、半截词和通稿套话。每天约 20–60 条能入词库；硬塞长标题只会让候选栏变脏。抓歪的词写进 `data/hot_blacklist.txt` 即可永久排除。
- **只覆盖官媒会写的事件。** 娱乐八卦、明星绯闻、网络流行语基本不会进这个库（那部分靠 `meme.dict.yaml` 人工维护）；官媒用的是规范表述，网络新造词也很少出现。
- **拉丁字母/数字梗收不了**（yyds、city不city、3Q 之类）。Rime 词典的编码必须是拼音，这类词要单独做英文/缩写方案，本仓库没做。
- **多音字**靠 pypinyin 词组注音，个别会错，用 `data/pinyin_overrides.tsv` 修。
- **部署开销**：首次编译全量词库比较久；之后每天只重编热词词典，通常几秒到十几秒。
- **细胞词库是粗分类。** 白霜的 `cn_dicts_cell` 按主题粗分，个别词会串类（数理化表里混进过角色名）。遇到写进 `data/cells/blocklist.txt`，重跑 `import_cells.py` 永久排除。
- **桌面端不自动更新。** 手机端 App 有内置的每日同步；桌面端需要自己做计划任务拉取（见「自动更新」）。
- 官媒页面会改版、会被限流。任一源失败只少那一份数据（共识门槛自动变高，宁少不乱），全部源失败则保留旧热词，不会把词库写坏。

---

## 许可与致谢

- 本仓库是 [iDvel/rime-ice](https://github.com/iDvel/rime-ice)（雾凇拼音）的衍生配置，按其 **GPL-3.0** 许可发布，`LICENSE` 为上游原文。
- 方案配置的基线来自紫毫公开的 [雾凇拼音改动包](https://hareime.com/rime-ice)（上游版本 `iDvel/rime-ice@75e6572`）：去掉部件拆字、候选 5 个等。这份基线本身是标准 Rime 配置，不绑定任何前端。
- `cn_dicts/base`、`ext` 与九个 `cell_*` 词库来自 [gaboolic/rime-frost](https://github.com/gaboolic/rime-frost)（白霜拼音，GPL-3.0）。白霜用 7.45 亿字语料重算字频词频，[第三方评测](https://github.com/gaboolic/rime-schema-compare)（2026-11-30）整句正确率 75.0%、文字正确率 95.5%，挂万象模型后 82.95%/97.1%。本仓库把权重 ×20 以对齐自己的百万级体系，并按主题过滤了细胞词库，未整体分发其词库。
- 热词抓取脚本与 `data/memes.tsv` 为本仓库原创，同样按 GPL-3.0 发布。
- 三份 `*_wanxiang.dict.yaml`、`data/pinyin_overrides_generated.tsv` 与 `cn_en_flypy.txt` 里的中英混输段由 [amzxyz/rime-wanxiang](https://github.com/amzxyz/rime-wanxiang) 的词库数据转换而来，原数据按 **CC BY 4.0** 发布；这里只取了地名、人名、多音字/错音表和 3–4 字词频子集，未整体分发其词库。
- 紫毫是 [hareime.com](https://hareime.com) 的作品，本仓库与作者无关，只是借用了它的公开导入格式与配置基线。

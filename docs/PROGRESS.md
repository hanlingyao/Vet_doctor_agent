# 项目进度记录（截至 2026-12-28）

项目：宠物狗症状分诊 agent（Vet_doctor_agent）。本文用于第二天接着做，记录已完成的工作、规则约束、当前停点和下一步。

---

## 1. 项目是什么

主人输入文字描述或上传视频后，系统输出分诊等级：red（1 小时内就医）、yellow（24 小时内）、green（24 小时内不需要），附带理由和引用来源。

流程如下：

1. 视频用 OpenCV 抽帧，用 Whisper 转写语音。
2. 用 OpenAI gpt-4o-mini 生成病例摘要。
3. 用 Chroma 和 MiniLM 做 RAG 检索，知识库是 15 个兽医网页。
4. 用 Groq llama-3.3-70b 做分诊。
5. 输出经过以下安全护栏：
   - schema 校验
   - 禁用词正则
   - 自我修复循环
   - 降级兜底：失败时命中急症关键词就判 red，否则判 unknown
6. 前端用 Gradio。

---

## 2. 已完成（分支 `cleanup`，已 push 到 origin，没有 merge 到 main）

| commit | 内容 |
|---|---|
| `0450c86`、`6a89d26` | 早期修复：pipeline bug、安全过滤、重试条件，以及考虑安全的失败兜底 |
| `6130cd9` | **阶段 1：工程化**。把 Colab 原型拆成以下几部分：<br>• 模块：`modules/config.py`、`pipeline.py`、`triage.py`、`rag_store.py`<br>• 入口：`app.py`（Gradio）、`scripts/build_index.py`<br>• 测试：用假的 LLM 客户端，不需要 API key<br>• CI、README、requirements<br>• notebook 精简成 Colab 启动器 |
| `8d82f63` | **评估第 1 步**：<br>• 标注规范 v2.0<br>• RVC 兽医时限推导（`eval/rvc.py`，附测试）<br>• 数据下载脚本 `eval/download_data.py`（带 SHA-256 校验） |
| `a25b0ed` | **评估第 2 步**：<br>• 60 条 synthetic 病例<br>• PetQA 150 条候选（只存 ID）<br>• 本地标注工具<br>• 输入隔离测试 |
| `e99c6db` | **规范 v3.1（已冻结）**：<br>• 新增 `needs_vet` 标签<br>• PetQA 试标组 20 条<br>• synthetic 按 v3.1 重新检查 |

测试：89 个，全部通过（`.venv/bin/python -m pytest -q`）。

push 前做过两项检查：
- git 历史和 notebook 里都没有 API key。
- remote、分支和 README 地址都正常。

---

## 3. 评估数据现状

| 数据集 | 用途 | 数量 | 标签来源 | 状态 |
|---|---|---|---|---|
| Synthetic | 只用于 dev | 60（red 23 / yellow 14 / green 23） | 我按规范给出建议标签，你来审核 | `needs_review`，**等你审** |
| RVC（Farrow et al. 2026, PLoS ONE） | 只用于 test | 30（red 5 / yellow 16 / green 9） | 兽医共识时限（推导得到，字段 `vet_timeframe_derived`） | 已就绪，标签永不修改 |
| PetQA（humane-lab，只取狗的问题） | dev 和 test | 候选 150 条（只存 ID）：疑似 red 65 / 疑似 green 45 / 其他 40 | 兽医回答里明确给了时限的，按回答（`vet_answer`）；否则按规范（`guide`） | **未标注**；试标组 20 条排在最前 |

文件位置：
- 已 commit：
  - `eval/data/synthetic.jsonl`
  - `eval/data/petqa_candidates.jsonl`、`petqa_screening.jsonl`、`petqa_pilot.jsonl`
  - `eval/data/rvc_guide_labels_{v2,v3,v3.1}.jsonl`
- 不 commit（已加进 .gitignore）：
  - `eval/data/raw/`：原始数据，用 `python -m eval.download_data` 下载
  - `eval/data/generated/`：`python -m eval.rvc` 生成的 `rvc_cases.jsonl`
  - `eval/data/labels/`：标注结果。目前还没有任何标注
- 旧版 120 条 synthetic 方案已移到 repo 外：`~/Documents/Vet_doctor_agent_archive/eval_v1_synthetic_120/`

---

## 4. 标注规范（`eval/LABELING_GUIDE.md` v3.1，已冻结）

要点：

- **定义**：
  - red：1 小时内就医
  - yellow：24 小时内就医
  - green：24 小时内不需要（包括预约 1–2 周后就诊，以及在家观察）
  - needs_vet：信息足够，但规范判断不了；不进主要指标
- **来源原话怎么换算成等级**：
  - 写了 emergency 或 immediately → red
  - 写了 ASAP、promptly、same day → yellow
  - 「立刻打电话给兽医」→ yellow + `borderline`
  - 「联系兽医」但没给时限 → 不算说明了紧急程度，改按症状判
- **判定步骤**：
  1. 有 red 体征 → red
  2. 有 yellow 体征 → yellow
  3. 命中某条 green 规则，且没有升级体征 → green
  4. 明确写了精神和食欲正常 → green + `borderline`
  5. 缺少的信息会改变等级 → yellow + `insufficient_info`
  6. 都不满足 → `needs_vet`
- **「其他方面正常」**：文中没提到其他异常就算满足。没有明确写出时，标 green + `borderline` + `insufficient_info`。
- **规则**：red 有 R1–R27，yellow 有 Y1–Y13，常见轻症和慢性问题有 G1–G18，正常情况有 N1–N10。每条 red 和 yellow 规则都附来源原话，2026-12-28 逐条核对过。
- **年龄和基础病**：只加 `borderline`，不改等级。例外是幼犬、老年犬或有基础病的狗腹泻 → red。

**规范和 RVC 兽医结论的一致率**（都不是盲标）：

| 版本 | 一致率 | 说明 |
|---|---|---|
| v2.0 | 15/30 | 规范更紧急 15 条，没有更不紧急的 |
| v3.0 / v3.1 | 16/30 | 规范更紧急 9 条；更不紧急 4 条（4A、5A、8C、10C），是「没给时限就按症状判」带来的，**你已决定保留** |

兽医判 red 的 5 条，规范都判了 red。v3.0 是看过 RVC 结果之后修订的，所以这个一致率不是独立验证。复现命令：`python -m eval.rvc_agreement`

**当前分诊 prompt 和规范的差异**：已报告给你，但还没改，按计划在第 4 步处理。
- prompt 没有等级定义，也没有时限。
- red 标准只有 4 条。
- 任何癫痫都判 red。
- 有「不确定就说不确定」的指令，和规范的判法冲突。
- 降级兜底的关键词不全。

---

## 5. 必须遵守的规则（你定的）

1. PetQA 是 CC BY-NC-ND 许可：原文和改写都不能 commit，repo 只放 ID、标签和脚本。**不能替你给 PetQA 定标签。**
2. 分诊系统的输入只能是 `owner_text`，由 `tests/test_input_isolation.py` 保证。
3. RVC 的标签永不修改。规范已冻结，不再根据 RVC 修改。RVC 的病例和分歧不能用来写 prompt 或 few-shot。
4. 写 prompt 时只能依据规范的通用定义和 dev 上的错误。
5. test 集里 red 少于 40 条时要提醒你补，不能用 synthetic 凑。
6. 看过 test 结果后不能再调 prompt。只写真实跑出来的数字。
7. 报告时 synthetic、RVC、PetQA 分开算；PetQA 再按 `label_basis` 分开，以 `vet_answer` 组为主要结果。`borderline` 和 `insufficient_info` 的病例要分别给出包含和排除时的指标。
8. 只在你要求时 commit 或 push，只推 `cleanup` 分支，不 merge 到 main。

---

## 5.5 更新（2026-12-28 晚）：PetQA 改为从兽医回答中提取标签

- pilot 21 条（20 条试标组 + q_id 6563）已由你标完并 commit（`22256ff`）。其中 13 条经 AI 辅助修订。这 21 条只作 pilot，不进 test。
- PetQA 不再逐条手标，改用 `eval/vet_extract.py`：
  - 范围：test split 里狗的诊断类提问，去掉 pilot 后共 1015 条。
  - LLM 只读兽医回答，摘出说明就医时限的原句；有条件的说法和没给时限的不用。
  - 代码检查原句确实在回答里，再按 §1.1 换算成红黄绿。LLM 给的类别必须和代码换算的一致，同一条回答里的说法互相矛盾时整条不用。
  - 结果记为 `label_basis = vet_answer`，`label_method = llm_extracted`。
  - 默认模型 gpt-4.1-mini，和被测的分诊模型不同；新加了 22 个测试。
- 预计费用：全部 1015 条约 $0.33（gpt-4.1-mini）或 $0.12（gpt-4o-mini）；试跑 20 条不到 $0.01。
- **停在第 4 步**：试跑需要 `.env` 里的 `OPENAI_API_KEY`，现在还没有。
  - 试跑：`python -m eval.vet_extract --limit 20`
  - 全部：`python -m eval.vet_extract`
- 待做：
  - 第 5 步：报告总数和红黄绿各多少；green 少于 20 条直接告诉你。
  - 第 6 步：按颜色分层随机抽 40 条放进标注工具核对，不显示提取结果，不和 pilot 重复；一致率低于 90% 就停。
  - 第 7 步：README 如实说明标签来源。

## 6.（已过时）原停点：等你试标 20 条

```bash
cd ~/Documents/Vet_doctor_agent
.venv/bin/python -m eval.annotate        # 打开 http://127.0.0.1:7870
```

- PetQA 页最前面 20 条带「pilot」标记，就是试标组。工具只显示主人提问和兽医回答，不显示筛选时的疑似等级。
- 每条要选：
  - 标签：red / yellow / green / needs_vet / discard
  - 标签依据：`vet_answer` / `guide`
  - 标记：`borderline` / `insufficient_info` / `mt_puppy`
- 点「Save & next」会立即保存；翻页时也会自动保存。重新打开工具会从第一条未标注的开始。
- 备注会被 commit，**不要把 PetQA 原文粘进去**。
- Synthetic review 页用来审核 60 条 synthetic，可以选 reject。

## 7. 接下来

1. **你**：试标 20 条，然后告诉我遇到的问题（规则不清楚、`vet_answer` 不好判断等）。之后标完剩下的 130 条，再审 60 条 synthetic。
2. **第 3 步**（你确认后开始）：
   - 划分数据：dev = 审过的 synthetic + 30 条 PetQA；test = RVC 30 条 + 其余 PetQA（目标 90 条）。用固定种子，按标签分层，检查 dev/test 之间有没有重复或近似重复。
   - 报告 test 里 red/yellow/green 的数量，red 少于 40 时提醒你。
   - 写一条命令就能跑的评估脚本，输出：
     - 混淆矩阵，以及每个类别的 precision 和 recall
     - red 召回率和 95% 置信区间
     - 分诊偏低率和偏高率，red→green 单独列出
     - `within_12h` 被判成 green 的数量
     - 延迟、token 数和估算费用
     - unknown、API 失败、关键词兜底分别计数，都不算对
   - 先用假客户端跑通，再在 dev 上真实调用 3 条。
   - 【停 3】给你看数据分布、3 条真实结果，以及跑完整评估需要的调用次数和费用估算。
   - 真实调用需要在 `.env` 里配置 `OPENAI_API_KEY` 和 `GROQ_API_KEY`，现在本地还没有。
3. **第 4 步**：
   - 冻结当前 prompt 作为 baseline。在 dev 上分别跑有 RAG 和没有 RAG 两种配置，各 3 次，报告均值和方差。
   - 分析 dev 上的错误，减少 green 被判高的情况，few-shot 只能取自 dev，优先保证不降低 red 召回率。
   - 冻结最终版本，然后在 test 上跑 baseline、最终版、最终版去掉 RAG 三种配置，各 3 次。
   - 用真实数字写 README 的结果和局限。
   - 这次**不做** Recall@k、MMR、不同 chunk 大小和 LLM Judge。

## 8. 常用命令

```bash
.venv/bin/python -m pytest -q                         # 跑全部测试
.venv/bin/python -m eval.download_data                # 下载原始数据到 eval/data/raw/
.venv/bin/python -m eval.rvc                          # 生成 rvc_cases.jsonl
.venv/bin/python -m eval.rvc_agreement                # 规范与 RVC 的一致率（v2 / v3 / v3.1）
.venv/bin/python -m eval.annotate                     # 打开标注工具
.venv/bin/python scripts/build_index.py --rebuild     # 重建 RAG 索引
.venv/bin/python app.py                               # 启动分诊应用（需要 API key）
```

# JD-Driven Resume Tailor (中英双语一页简历生成)

这个项目是一个可扩展（scalable）的 GitHub 方案：
输入 **JD + 现有简历（支持 PDF / Word / Markdown / TXT）**，自动生成 **高度切题、结果导向、时间线一致** 的中英文一页简历，并可导出 **PDF / Word**。

## 1. 你提出的核心要求（转为可执行产品规则）

- **切题（JD 完整覆盖）**
  - 逐条抽取 JD 的关键词、职责、硬技能、软技能。
  - 每一条 JD requirement 必须映射到简历证据（项目/经历/成果），不能“空匹配”。
- **一致性（时间线无冲突）**
  - 所有经历必须通过时间校验：同一人全职经历不允许不合理重叠。
  - 新生成内容不得引入原简历不存在的公司、职位、时间。
- **Data-driven（结果导向）**
  - 每条 bullet 采用行动 + 方法 + 结果（最好有数字）结构。
  - 明确角色范围（owner / lead / IC / cross-functional）。
- **中英文智能生成 + 一页约束**
  - 先生成结构化“事实层”，再做中文和英文的双向对齐改写。
  - 英文与中文必须字段级一一对应（同一条成就同一个 `achievement_id`）。
  - 每条需求最多 3 行，能两行不三行；整体控制在一页。

## 2. 推荐的仓库结构

```text
.
├── README.md
├── schemas/
│   └── resume_v1.json
├── prompts/
│   └── system_resume_tailor.md
├── src/
│   ├── ingest_docs.py           # PDF/Word/TXT/MD 解析与标准化
│   ├── extract_jd.py            # JD 关键词与职责抽取
│   ├── map_evidence.py          # JD -> 简历证据映射
│   ├── timeline_validator.py    # 时间线冲突检测
│   ├── bullet_rewriter.py       # data-driven bullet 改写
│   ├── bilingual_aligner.py     # 中英对齐与长度控制
│   └── render_onepage.py        # 一页排版导出（pdf/docx/md）
├── tests/
│   ├── test_timeline.py
│   ├── test_alignment.py
│   └── test_jd_coverage.py
└── .github/workflows/ci.yml
```

## 3. 生成流水线（Production Pipeline）

1. **Ingest**
   - 输入：`JD` 与 `CV` 都支持 `pdf/docx/md/txt`。
   - 通过解析器标准化为内部结构：`jd_normalized.json` + `resume_master.json`。
2. **JD 结构化**
   - 把 JD 拆成 `must_have / nice_to_have / responsibilities / domain_keywords`。
3. **证据映射**
   - 在母版简历中为每个 JD 点找证据（project/impact/metric）。
   - 输出 `coverage_matrix`（覆盖率矩阵）。
4. **时间线校验**
   - 执行重叠规则，发现冲突就自动回退替换候选内容。
5. **结果导向重写**
   - 统一 bullet 语法：Action + Scope + Result（数字优先）。
6. **双语生成与对齐**
   - 先生成中文，再生成英文（或反向），以 `achievement_id` 对齐。
   - 对每条中文和英文做长度压缩，确保一页。
7. **评分与质检（Gating）**
   - `JD Coverage >= 0.9`
   - `Timeline Conflict = 0`
   - `Numeric Bullet Ratio >= 0.6`
   - `Bilingual Alignment Score >= 0.95`
8. **导出**
   - 默认导出：`resume_zh.pdf` / `resume_en.pdf`。
   - 可选导出：`resume_zh.docx` / `resume_en.docx` / `diff_report.md`。

## 4. 关键数据结构（建议）

- `ResumeMaster`: 事实仓库，不直接给面试官。
- `TailoredResume`: 针对某个 JD 生成的版本。
- `Achievement`: 带唯一 ID，支持中英互相映射。
- `EvidenceLink`: `jd_requirement_id -> achievement_id[]`。

详见 `schemas/resume_v1.json`。

## 5. 防止“看起来匹配但实际不真实”的机制

- 只允许在母版事实库内重组与压缩，不允许虚构新经历。
- 每个 bullet 必须可追溯到 source evidence。
- 对“缺证据的 JD 要求”明确标注 gap，而不是胡编。

## 6. 可扩展（Scale）方案

- **服务拆分**
  - `parser-service`（JD解析）
  - `matching-service`（检索与映射）
  - `generation-service`（LLM改写）
  - `validator-service`（时间线/对齐/长度）
- **文档处理**
  - 解析：`PyMuPDF`（PDF）、`python-docx`（DOCX）、可选 `mammoth`（DOCX->HTML）。
  - 导出：`WeasyPrint/Typst`（PDF）、`python-docx`（Word）。
- **存储**
  - PostgreSQL（结构化事实）
  - 对象存储（PDF/Docx）
  - 向量库（检索历史项目语句）
- **异步任务**
  - 用队列（Celery/RQ/Kafka）处理批量简历生成。
- **多租户与审计**
  - 记录每次生成输入、版本、模型、评分，支持回滚。

## 7. GitHub 落地路线图（4周 MVP）

- **Week 1**: schema + JD抽取 + timeline validator
- **Week 2**: evidence mapping + bullet rewriter
- **Week 3**: bilingual alignment + one-page renderer
- **Week 4**: 评分体系 + CI + 批量生成接口

## 8. 你可以立刻执行的最小闭环（MVP）

1. 先把你的母版简历整理为 `resume_master.json`（完整事实，不压缩）。
2. 对每个新 JD，运行 pipeline 得到中英文一页版本。
3. 查看 `diff_report.md`：
   - 哪些 JD 点被覆盖；
   - 哪些条目是新增/删除/压缩；
   - 是否存在时间线冲突。
4. 只人工审核高风险项（时间、数字、公司名）。

## 8.1 你现在就能怎么“上传 PDF”做演示

如果你是在聊天页面里测试，确实可能遇到文件大小、文件数量或格式限制。为了让产品可演示、可落地，建议分成 3 种上传路径：

1. **Chat 快速演示（最轻量）**
   - 用户在聊天里上传 `JD.pdf` + `CV.pdf`（若平台限制，先转 `txt/md` 也可）。
   - 后端统一调用 `ingest_docs.py` 做格式解析，再进入同一条生成流水线。
   - 适合 Demo，但不适合生产（受聊天平台限制）。

2. **Web 页面上传（推荐）**
   - 做一个简单页面：`拖拽上传 JD` + `拖拽上传 CV` + `选择导出格式（PDF/DOCX）`。
   - 后端通过对象存储（S3/R2/OSS）接收文件，拿到 `file_url` 后异步处理。
   - 这是最接近真实产品体验的方式，不受聊天窗口限制。

3. **API 上传（给 B 端/批量）**
   - `POST /v1/files` 上传 PDF/DOCX，返回 `file_id`。
   - `POST /v1/tailor` 传 `jd_file_id + cv_file_id + output_formats`。
   - `GET /v1/tasks/{task_id}` 轮询状态，完成后下载 `resume_zh.pdf / resume_en.pdf / docx`。

> 结论：聊天上传只是“体验入口”，真正的产品形态应该是 **Web 上传 + API**，这样用户才不会被聊天页面限制卡住。

## 8.2 5 分钟实际体验（本仓库已提供可运行 Web Demo）

如果你现在就要“真的上传 PDF 体验一次”，直接跑下面 3 步：

1. 安装依赖（建议 Python 3.10+）  
   `pip install streamlit pypdf python-docx`
2. 启动页面  
   `streamlit run src/demo_app.py`
3. 在浏览器上传 `JD.pdf` 和 `CV.pdf`，点击「开始生成（Demo）」。

你会立刻看到：
- `parse_report`（文件名、格式、字符数、解析告警）；
- 中英文 demo 输出（先验证“上传->解析->生成”链路是否跑通）。

> 注意：这个 Demo 重点是让你马上体验上传 PDF；真实版本再接入 `JD 覆盖率、时间线校验、一页压缩和中英强对齐`。

### 最小 API 设计（可直接放到 GitHub 项目里）

```text
POST /v1/files
  form-data: file=<JD.pdf|CV.docx>
  -> { file_id, filename, mime_type, size, storage_url }

POST /v1/tailor
  {
    "jd_file_id": "file_xxx",
    "cv_file_id": "file_yyy",
    "output_formats": ["pdf", "docx"],
    "language_pair": ["zh", "en"]
  }
  -> { task_id }

GET /v1/tasks/{task_id}
  -> {
       "status": "queued|running|done|failed",
       "artifacts": {
         "resume_zh_pdf": "...",
         "resume_en_pdf": "...",
         "resume_zh_docx": "...",
         "resume_en_docx": "...",
         "diff_report_md": "..."
       }
     }
```

## 9. Prompt 工程建议

- 使用“硬约束 + 打分回路”而不是一次性生成。
- 把模型输出限制为 JSON（先结构化再渲染）。
- 失败就重试：
  - 如果超过一页 -> 启用压缩器；
  - 如果 coverage 不够 -> 重新检索证据；
  - 如果时间冲突 -> 自动替换候选经历。

可参考 `prompts/system_resume_tailor.md`。

## 10. 成功指标（你可用于迭代）

- 面试邀约率（按 JD 匹配度分层）
- 招聘方反馈中的“relevant experience”命中率
- 人工修改时长（目标：< 10 分钟/份）
- 生成失败率（目标：< 3%）

---

如果你愿意，我下一步可以直接补一个可运行的 CLI：
`python -m src.main --jd jd.pdf --cv resume.docx --out out/ --export pdf,docx`，
并带上测试与示例输入。

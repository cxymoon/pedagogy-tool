<div align="center">

# Pedagogy

**让模型在教学中，学会更好地推理。**

[在线增强](https://cxymoon.github.io/pedagogy-tool/live.html) · [体验示例](https://cxymoon.github.io/pedagogy-tool/demo.html) · [文档](docs/index.md) · [研究来源](docs/research.md) · [English](README.md)

</div>

![项目首页](docs/assets/home.png)

一次恰当的提示，能让学生发现遗漏的条件；一个关键的追问，能让推理继续向前。Pedagogy 把课堂中的尝试、反馈与修正带入数据构建，为模型积累更丰富的解题经历。你可以跟随示例看一段教学，也可以带上自己的模型与题目，生成新的训练数据。

| | 直接增强 | 树增强 |
|---|---|---|
| 流程 | 初解 → 教学反馈 → 修订解答 | 通过 UCT 搜索比较自主继续、提示、检查和提问 |
| 查看 | 反馈与修订后的推理 | 实际节点、过程评分、访问次数、搜索轮次和选中路径 |
| 导出 | JSON、Alpaca、ShareGPT、Markdown | JSON、Alpaca、ShareGPT、Markdown |

## 在网页中真实增强

打开[在线增强工作台](https://cxymoon.github.io/pedagogy-tool/live.html)：

1. 填写兼容 OpenAI 的 **API URL、API Key 和模型名**。
2. 输入问题，可选填参考答案。
3. 选择**直接增强**或**树增强**，点击**开始增强**。
4. 查看生成过程，在“训练数据”中选择格式并下载。

生成流程在浏览器运行，请求发送到用户填写的模型接口，无需安装 Python。Key 只保留在当前页面，不进入浏览器存储、导出文件或 GitHub Actions；刷新页面后清除。

浏览器直连需要模型接口支持 CORS。若服务商不支持，项目方可以统一部署无状态代理，再向使用者提供代理地址。HTTPS 网页需要 HTTPS 接口或代理。详见[网页增强说明](docs/browser-generation.md)。

直接增强通常包含 4 次调用；树增强包含多次调用，可以调整搜索轮数、深度和单次响应 Token 上限。停止按钮会中断正在进行的网页请求。验证结论由模型给出，JSON 会记录是否提供参考答案及模型验证结果。

已加入 [6 道较难的保留集题目](docs/online-challenges.md)，可在工作台一键载入。建议先试[正四面体题](https://cxymoon.github.io/pedagogy-tool/live.html?mode=tree&challenge=tetrahedron&profile=original)：原教学搜索 20/20 轮通过验证，同预算纯自推搜索为 4/20。页面载入题目和复核参考后，由用户接口生成全新的交互。

![真实增强工作台](docs/assets/live.png)

输入表单运行在 **GitHub Pages 网站**。首次在 **Settings → Pages → Source** 选择 **GitHub Actions**，此后推送到 `main` 会自动构建并发布。[查看发布状态](https://github.com/cxymoon/pedagogy-tool/actions/workflows/pages.yml) · [部署说明](docs/deployment.md)。

## 查看示例

进入“示例演示”，选择增强方式和案例，用“下一步”查看教师如何介入、学生如何回应，以及这一轮推进了什么。阶段导航和侧边教学路径同步高亮；动作比较显示各分支的实际后续推理。完整搜索树、原始响应与训练导出均可展开，中英文切换保留进度。

内置 8 条历史案例：5 条树搜索和 3 条直接教学／讨论轨迹。示例可以离线查看；在线增强处理用户自己的题目并实际调用其 API。

## 本地运行与开发

Python 3.10 及以上，在仓库根目录执行：

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e .
make build
make serve
# http://127.0.0.1:8856
```

四个页面入口：

- `dist/index.html`：项目首页。
- `dist/live.html`：真实 API 增强与导出。
- `dist/demo.html`：逐步示例演示。
- `dist/docs.html`：中英文使用文档与论文引用。

也可以直接打开 HTML 文件；调用 API 仍取决于接口的跨域设置。`make serve` 同时提供可选的 `/api/chat` 无状态代理。

## 数据工具包

```bash
make examples
make smoke
make test
make verify
```

Python 工具包提供批量生成、格式转换、导出和汇总，网页使用者无需运行这些命令。命令与配置见[快速开始](docs/quickstart.md)。原生记录与 CLI 继续保留 `master`、`edumcts` 标识，以兼容已有数据。

## 仓库结构

- `web/`：首页、真实增强、示例演示、网页文档；`assets/generator.js` 为浏览器生成与树搜索实现。
- `pedagogy_tool/`：Python 数据流程；`web_server.py` 提供网页服务和可选代理。
- `configs/`、`examples/`：生成配置、题目、归档轨迹与来源证据。
- `site-content/`：中英文内容；`scripts/`：构建与浏览器检查。
- `docs/`：使用、研究来源、架构、开发、部署与验证。
- `docker/`、`.github/`、`tests/`：容器、CI、Pages 工作流和自动检查。

构建无需 Node.js 或在线资源 CDN。网页提示词从 Python 源码生成；浏览器树搜索为 UCT 策略的 JavaScript 移植版，导出的来源字段记录实现与版本。

两篇论文的网页链接见[研究来源](docs/research.md)，引用格式见 [CITATION.bib](CITATION.bib)。归档案例与代码来源见[数据来源](docs/PROVENANCE.md)和[第三方说明](docs/THIRD_PARTY.md)。

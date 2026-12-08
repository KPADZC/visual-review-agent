# 视觉审稿助手

面向品牌、海报和 AI 生成图像的视觉审稿助手。

## 第一版目标

上传设计图片，填写设计用途和目标用户，获取具体、可执行的审核意见。

## 审核模式

### 品牌与海报审核
检查信息层级、版式、字体、配色、品牌气质和目标用户适配度。

### AI 生图审美审核
检查构图、色彩、光影、材质和细节协调性，识别人物、文字和物体结构中的可见异常。

## 用户输入

- 一张设计图片（静态 PNG、JPG 或 WebP，最大 10 MB、3000 万像素）
- 审核模式
- 设计用途
- 目标用户
- 品牌风格要求（选填）

## 审核结果

1. 整体评价：传达效果和设计优点。
2. 优先修改的问题：最多 3 个，说明位置、表现和影响。
3. 具体修改方法：每个问题对应可执行的修改建议。

报告可以下载为 Markdown 文件。图片或简报发生变化时，旧报告会隐藏，需要重新审核。

## 审核原则

- 结合设计目的评价，区分客观问题与审美偏好。
- 保留有效的设计亮点，避免为了批评而批评。
- 只依据图片中可见的信息，不编造细节。
- 信息不足时说明不确定性。

## 本地启动（macOS）

需要 Python 3.11 或更高版本，以及可以调用视觉模型的 OpenAI API 密钥。

1. 在 GitHub 仓库的 `Code` 菜单选择 `Download ZIP`，解压到你方便使用的位置。
2. 打开终端，输入 `cd `（末尾有一个空格），把解压后的项目文件夹拖入终端，再按回车。
3. 按顺序执行：

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
open -e .env
```

4. 在打开的 `.env` 中，把 `replace-with-your-own-key` 替换为自己的密钥并保存。保留 `OPENAI_API_KEY=`，不要把真实密钥写进 `.env.example` 或提交到 GitHub。
5. 返回终端启动：

```bash
python -m streamlit run app.py
```

浏览器打开 `http://localhost:8501`。上传一张图片，填写用途与目标用户后，点击“开始审核”。点击时才会向配置的 API 服务发送请求并产生相应 API 用量费用。

停止应用：在终端按 `Control+C`。下次使用时，在项目文件夹打开终端并执行：

```bash
source .venv/bin/activate
python -m streamlit run app.py
```

修改 `.env` 后需要重启应用。默认只监听本机地址，供个人本地使用；部署为共享应用前需要另行配置访问控制。

## 使用 CloseAI

如果你使用的是 `platform.closeai-asia.com`，在本地 `.env` 中设置：

```dotenv
OPENAI_API_KEY=replace-with-your-own-key
OPENAI_BASE_URL=https://api.openai-proxy.org/v1
OPENAI_MODEL=gpt-6.2-sol
```

把密钥占位符替换为 CloseAI 的模型调用 API 密钥，模型名称需为你的 CloseAI 账号支持图片输入和 Responses API 的模型。默认模型能否使用仍需通过实际请求验证。

此处的 `OPENAI_` 是配置变量名称；连接 CloseAI 时，密钥应来自 CloseAI。后台登录页面网址不填入 `OPENAI_BASE_URL`。接口地址需要保留 `/v1` 后缀，见 [CloseAI 接口文档](https://doc.closeai-asia.com/tutorial/api/openai.html)。

保存后重启应用，侧栏会显示“当前 API 服务：CloseAI”。本应用会把图片、简报与请求凭据发送给配置的 API 服务；使用第三方服务时，其转发和数据处理遵循该服务的政策。

## 模型与数据处理

- 默认模型：`gpt-6.2-sol`。可在 `.env` 的 `OPENAI_MODEL` 或页面侧栏中更改为账号有权限使用、支持图片输入和 Responses API 的模型。当前账号权限需由实际请求验证。
- 使用 OpenAI 官方 Python SDK 和 Responses API 协议，按 Base64 图片输入方式发送图像，设置 `store=False`。`OPENAI_BASE_URL` 决定实际服务地址，未设置时默认 OpenAI 官方接口。地址需使用 HTTPS，且不含账号密码、查询参数或片段。
- 图片先校正方向、移除元数据，透明区域合成白底，长边缩至最多 2400 像素；页面显示的就是送审图片。
- 本应用不主动将上传图片或报告写入磁盘或数据库；报告保存在当前 Streamlit 会话。`store=False` 不等同于承诺 API 零数据留存，服务端数据处理遵循 OpenAI 的政策。
- API 密钥和接口地址从运行环境、`.env` 或 Streamlit Secrets 读取。`.gitignore` 已忽略本地密钥文件。
- 不自动重试 API 请求；出错后由用户决定是否重试。

## 常见问题

- **未找到 python3**：先安装 Python 3.11 或以上版本。
- **密钥验证失败**：检查 `.env` 的密钥，然后重启。
- **请求受限或额度不足**：检查 API 用量、额度和速率限制。
- **模型不存在或无权访问**：在侧栏填写账号可使用的视觉模型名称。
- **无法连接或超时**：检查运行应用的电脑能否连接 OpenAI API。
- **小字或细节判断不准确**：尝试上传更清晰的图或局部裁剪。此版本提供视觉建议，不替代印刷打样与正式文案校对。

## 项目文件

- `app.py`：上传、表单、错误提示与报告下载。
- `review.py`：图片处理与 OpenAI 请求。
- `api_config.py`：接口地址校验与服务名称识别。
- `review_prompt.txt`：两种模式共用的审核标准，可按自己的审美经验迭代。
- `.env.example`：无真实密钥的配置示例。
- `tests/`：图片处理、模拟 API 与页面启动检查。

安装依赖后，在项目目录运行检查：

```bash
python -m unittest discover -s tests -v
```

测试使用模拟 API 响应，不会调用真实模型。实际审核质量需要用自己的作品继续验证。

## 官方文档

- [OpenAI 图片输入](https://developers.openai.com/api/docs/guides/images-vision)
- [GPT-6.2 Sol](https://developers.openai.com/api/docs/models/gpt-6.2-sol)
- [Streamlit 安装与启动](https://docs.streamlit.io/get-started/installation/command-line)

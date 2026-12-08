"""Run with: python -m streamlit run app.py"""

import hashlib
import json
import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv
from openai import (APIConnectionError, APIStatusError, APITimeoutError,
                    AuthenticationError, OpenAI, RateLimitError)
from streamlit.errors import StreamlitSecretNotFoundError

from api_config import DEFAULT_BASE_URL, api_endpoint
from review import DEFAULT_MODEL, MODES, prepare_image, review_image

load_dotenv(Path(__file__).with_name(".env"))
st.set_page_config(page_title="视觉审稿助手", page_icon="🎨", layout="wide")


def setting(name, fallback=""):
    value = os.getenv(name)
    if value:
        return value
    try:
        return str(st.secrets.get(name, fallback))
    except StreamlitSecretNotFoundError:
        return fallback


st.title("视觉审稿助手")
st.write("给品牌、海报和 AI 生图一份有依据、能执行的修改建议。")
endpoint_error = None
try:
    base_url, provider = api_endpoint(setting("OPENAI_BASE_URL", DEFAULT_BASE_URL))
except ValueError as error:
    base_url, provider = "", "配置的 API 服务"
    endpoint_error = str(error)
with st.sidebar:
    st.subheader("模型设置")
    st.caption(f"当前 API 服务：{provider}")
    if endpoint_error:
        st.error(endpoint_error)
    model = st.text_input("模型名称", value=setting("OPENAI_MODEL", DEFAULT_MODEL))
    st.caption("使用你的 API 账号有权限调用、支持图片输入和 Responses 接口的模型。")
    key = setting("OPENAI_API_KEY")
    if key == "replace-with-your-own-key":
        key = ""
    if key:
        st.success("已读取 API 密钥，尚未验证连接")
    else:
        st.info("请按 README 配置本地 .env 文件，然后重启应用。")
    st.caption("本应用不主动将图片和报告写入磁盘或数据库；报告保留在当前会话中。")

left, right = st.columns([1, 1])
with left:
    uploaded = st.file_uploader("上传设计图", type=["png", "jpg", "jpeg", "webp"])
    image = None
    if uploaded is not None:
        try:
            image = prepare_image(uploaded.getvalue())
            st.image(image, caption="送审预览：透明区域以白底呈现，长边最多 2400 像素。",
                     width="stretch")
        except ValueError as error:
            st.error(str(error))
with right:
    mode = st.radio("审核模式", MODES)
    purpose = st.text_area("设计用途（必填）", placeholder="例如：咖啡品牌春季新品海报，用于门店和社交媒体。", max_chars=2000)
    audience = st.text_input("目标用户（必填）", placeholder="例如：喜欢独立咖啡文化的年轻上班族。", max_chars=1000)
    brand = st.text_area("品牌风格要求（选填）", placeholder="例如：温暖、简洁，有手工质感；保留现有品牌绿色。", max_chars=2000)

signature = hashlib.sha256((image or b"") + json.dumps(
    [mode, purpose, audience, brand, model, base_url], ensure_ascii=False).encode()).hexdigest()
if st.session_state.get("review_signature") != signature:
    st.session_state.pop("review_report", None)

st.caption(f"点击审核后，送审图片与填写的信息会发送给 {provider}，产生相应 API 用量费用。")
if st.button("开始审核", type="primary"):
    if image is None:
        st.warning("请先上传一张有效的设计图片。")
    elif not purpose.strip() or not audience.strip():
        st.warning("请填写设计用途和目标用户。")
    elif endpoint_error:
        st.warning(endpoint_error)
    elif not key:
        st.warning("请先配置 OPENAI_API_KEY 并重启应用。")
    elif not model.strip():
        st.warning("请填写模型名称。")
    else:
        st.session_state.pop("review_report", None)
        try:
            with st.spinner("正在观察画面并整理修改建议……"):
                with OpenAI(api_key=key, base_url=base_url,
                            timeout=120.0, max_retries=0) as client:
                    report = review_image(client, image, mode, purpose, audience, brand, model)
            st.session_state.review_report = report
            st.session_state.review_signature = signature
        except AuthenticationError:
            st.error(f"API 密钥验证失败，请确认密钥来自 {provider} 且仍然有效。")
        except RateLimitError:
            st.error(f"请求受限或 API 额度不足，请查看 {provider} 的用量与额度后重试。")
        except APITimeoutError:
            st.error("请求超时，请稍后重试。")
        except APIConnectionError:
            st.error(f"无法连接 {provider}，请检查接口地址和运行环境的网络连接。")
        except APIStatusError as error:
            st.error(f"{provider} 返回错误（HTTP {error.status_code}），请检查模型权限、模型名称或稍后重试。")
        except (ValueError, RuntimeError) as error:
            st.error(str(error))

if st.session_state.get("review_report"):
    st.divider()
    st.subheader("审核报告")
    st.markdown(st.session_state.review_report)
    st.download_button("下载审核报告（Markdown）", st.session_state.review_report,
                       file_name="视觉审核报告.md", mime="text/markdown")

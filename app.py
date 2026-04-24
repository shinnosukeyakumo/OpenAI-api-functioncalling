import json
import os

import streamlit as st
from dotenv import load_dotenv
from openai import OpenAI

from tools import TOOLS, execute_tool

load_dotenv()

# ──────────────────────────────────────────────
# ページ設定
# ──────────────────────────────────────────────

st.set_page_config(
    page_title="Function Calling チャット",
    page_icon="🤖",
    layout="wide",
)

# ──────────────────────────────────────────────
# セッション初期化
# ──────────────────────────────────────────────

if "messages" not in st.session_state:
    st.session_state.messages = []

if "tool_call_log" not in st.session_state:
    st.session_state.tool_call_log = []

# ──────────────────────────────────────────────
# OpenAI クライアント
# ──────────────────────────────────────────────

api_key = os.getenv("OPENAI_API_KEY", "")
client = OpenAI(api_key=api_key) if api_key else None

# ──────────────────────────────────────────────
# サイドバー
# ──────────────────────────────────────────────

with st.sidebar:
    st.title("🛠️ 使えるツール")

    tool_info = [
        ("🌤️ get_weather", "都市名を伝えると天気を教えます", "「東京の天気は？」"),
        ("🧮 calculate", "数式を計算します", "「123 × 456 は？」"),
        ("🕐 get_current_time", "現在時刻を返します", "「今何時？」「東京の現在時刻は？」"),
    ]

    for name, desc, example in tool_info:
        with st.expander(name):
            st.write(desc)
            st.caption(f"例: {example}")

    st.divider()

    st.subheader("📊 ツール呼び出し履歴")
    if st.session_state.tool_call_log:
        for log in st.session_state.tool_call_log[-10:]:
            st.markdown(f"- **{log['tool']}**（{log['args_summary']}）")
    else:
        st.caption("まだツールは呼ばれていません")

    st.divider()

    if st.button("🗑️ 会話をリセット", use_container_width=True):
        st.session_state.messages = []
        st.session_state.tool_call_log = []
        st.rerun()

# ──────────────────────────────────────────────
# メインエリア
# ──────────────────────────────────────────────

st.title("🤖 Function Calling チャット")
st.caption("OpenAI gpt-4o-mini + Function Calling デモ")

if not api_key:
    st.error("`.env` ファイルに `OPENAI_API_KEY` を設定してください。")
    st.stop()

# 会話履歴を表示
for msg in st.session_state.messages:
    role = msg["role"]
    if role == "user":
        with st.chat_message("user"):
            st.write(msg["content"])
    elif role == "assistant":
        content = msg.get("content")
        tool_calls = msg.get("tool_calls")
        if tool_calls:
            with st.chat_message("assistant"):
                for tc in tool_calls:
                    fn = tc["function"]
                    with st.expander(f"🔧 ツール呼び出し: `{fn['name']}`", expanded=False):
                        st.json(json.loads(fn["arguments"]))
        if content:
            with st.chat_message("assistant"):
                st.write(content)
    elif role == "tool":
        pass  # ツール結果は expander 内で表示済み

# ──────────────────────────────────────────────
# ユーザー入力処理
# ──────────────────────────────────────────────

if prompt := st.chat_input("メッセージを入力してください..."):
    # ユーザーメッセージを表示・追加
    with st.chat_message("user"):
        st.write(prompt)
    st.session_state.messages.append({"role": "user", "content": prompt})

    # API に渡すメッセージリスト（tool ロールは content のみに整形）
    def build_api_messages(messages):
        api_msgs = []
        for m in messages:
            role = m["role"]
            if role == "user":
                api_msgs.append({"role": "user", "content": m["content"]})
            elif role == "assistant":
                entry = {"role": "assistant"}
                if m.get("content"):
                    entry["content"] = m["content"]
                if m.get("tool_calls"):
                    entry["tool_calls"] = m["tool_calls"]
                api_msgs.append(entry)
            elif role == "tool":
                api_msgs.append({
                    "role": "tool",
                    "tool_call_id": m["tool_call_id"],
                    "content": m["content"],
                })
        return api_msgs

    with st.spinner("考え中..."):
        # Function Calling ループ
        while True:
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=build_api_messages(st.session_state.messages),
                tools=TOOLS,
                tool_choice="auto",
            )

            choice = response.choices[0]
            finish_reason = choice.finish_reason
            msg = choice.message

            if finish_reason == "tool_calls":
                # ツール呼び出しをセッションに保存
                tool_calls_data = [
                    {
                        "id": tc.id,
                        "type": "function",
                        "function": {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments,
                        },
                    }
                    for tc in msg.tool_calls
                ]
                st.session_state.messages.append(
                    {"role": "assistant", "content": msg.content, "tool_calls": tool_calls_data}
                )

                # 各ツールを実行
                for tc in msg.tool_calls:
                    fn_name = tc.function.name
                    fn_args = tc.function.arguments

                    # ツール実行
                    result = execute_tool(fn_name, fn_args)

                    # 履歴に記録
                    args_dict = json.loads(fn_args)
                    args_summary = ", ".join(f"{k}={v}" for k, v in args_dict.items())
                    st.session_state.tool_call_log.append(
                        {"tool": fn_name, "args_summary": args_summary or "引数なし"}
                    )

                    # ツール結果をメッセージに追加
                    st.session_state.messages.append(
                        {"role": "tool", "tool_call_id": tc.id, "content": result}
                    )

                    # ツール呼び出しを画面に表示
                    with st.chat_message("assistant"):
                        with st.expander(f"🔧 ツール呼び出し: `{fn_name}`", expanded=True):
                            st.write("**引数:**")
                            st.json(args_dict)
                            st.write("**結果:**")
                            st.json(json.loads(result))

            else:
                # 最終回答
                final_content = msg.content or ""
                st.session_state.messages.append(
                    {"role": "assistant", "content": final_content}
                )
                with st.chat_message("assistant"):
                    st.write(final_content)
                break

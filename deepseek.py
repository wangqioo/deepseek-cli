#!/usr/bin/env python3
"""
DeepSeek v4 调用脚本 — 模型选择 + 思考模式 + Markdown 渲染

依赖（仅 rich）:
  pip install rich

用法:
  python deepseek.py [选项] "问题"
  python deepseek.py          # 交互模式

选项:
  -m flash/pro        模型选择（默认 pro）
  -t                  开启思考模式
  -e low/medium/high  思考强度（默认 high，需配合 -t）

交互模式内置命令:
  /model flash|pro  /think on|off  /effort low|medium|high  exit
"""

import os
import sys
import json
import urllib.request

# ── Markdown 渲染（依赖 rich，无则降级为纯文本）──────────────────────────────
try:
    from rich.console import Console
    from rich.markdown import Markdown
    from rich.panel import Panel
    from rich.text import Text
    console = Console()
    HAS_RICH = True
except ImportError:
    HAS_RICH = False
    print("[提示] 安装 rich 可获得 Markdown 渲染: pip install rich\n",
          file=sys.stderr)

API_KEY = os.environ.get("DEEPSEEK_API_KEY", "sk-54d47d0943ca4472b33b2fe757c59a13")
API_URL = "https://api.deepseek.com/chat/completions"

MODELS = {
    "pro":   "deepseek-v4-pro",
    "flash": "deepseek-v4-flash",
}


def render(text: str, is_thinking: bool = False):
    """渲染最终输出。思考内容用灰色面板，正文用 Markdown。"""
    if not HAS_RICH:
        print(text)
        return
    if is_thinking:
        console.print(Panel(
            Text(text, style="dim"),
            title="[dim]思考过程[/dim]",
            border_style="dim",
            expand=False,
        ))
    else:
        console.print(Markdown(text))


def chat(messages: list, model: str, thinking: bool, effort: str) -> str:
    body = {
        "model": model,
        "messages": messages,
        "stream": True,
    }
    if thinking:
        body["thinking"] = {"type": "enabled"}
        body["reasoning_effort"] = effort

    req = urllib.request.Request(
        API_URL,
        data=json.dumps(body).encode(),
        headers={
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json",
        },
    )

    reasoning_buf = ""
    content_buf   = ""
    in_thinking   = False

    with urllib.request.urlopen(req) as resp:
        for raw in resp:
            line = raw.decode().strip()
            if not line.startswith("data:"):
                continue
            body_str = line[5:].strip()
            if body_str == "[DONE]":
                break
            chunk    = json.loads(body_str)
            delta    = chunk["choices"][0]["delta"]

            reasoning = delta.get("reasoning_content", "")
            content   = delta.get("content", "")

            if reasoning:
                if not in_thinking:
                    in_thinking = True
                    # 流式显示思考进度（纯文本，灰色）
                    if HAS_RICH:
                        console.print("\n[dim][ 思考中... ][/dim]")
                    else:
                        print("\n[思考中...]")
                if HAS_RICH:
                    console.print(Text(reasoning, style="dim"), end="")
                else:
                    print(reasoning, end="", flush=True)
                reasoning_buf += reasoning

            if content:
                if in_thinking:
                    # 思考结束，换行留白
                    in_thinking = False
                    print()
                # 流式阶段先原样打印，等收集完再用 rich 渲染
                # （rich Markdown 需完整文本才能正确解析）
                print(content, end="", flush=True)
                content_buf += content

    print()  # 换行

    # 流式结束后：用 rich 重新渲染完整 Markdown
    if HAS_RICH and content_buf:
        # 清除流式输出的那段原始文本（用光标上移覆盖）
        lines = content_buf.count("\n") + 1
        # ANSI: 上移 N 行 + 清屏到末尾
        sys.stdout.write(f"\033[{lines}A\033[J")
        sys.stdout.flush()
        render(content_buf)
    elif not HAS_RICH and content_buf:
        pass  # 已在流式阶段输出

    return content_buf


def parse_args(argv):
    model_key = "pro"
    thinking  = False
    effort    = "high"
    question_parts = []

    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg == "-m" and i + 1 < len(argv):
            m = argv[i + 1].lower()
            if m not in MODELS:
                sys.exit(f"未知模型 '{m}'，可选: {', '.join(MODELS)}")
            model_key = m
            i += 2
        elif arg == "-t":
            thinking = True
            i += 1
        elif arg == "-e" and i + 1 < len(argv):
            effort = argv[i + 1].lower()
            if effort not in ("low", "medium", "high"):
                sys.exit("thinking 强度须为 low / medium / high")
            i += 2
        else:
            question_parts.append(arg)
            i += 1

    return MODELS[model_key], thinking, effort, " ".join(question_parts)


def main():
    if not API_KEY:
        sys.exit("请先设置环境变量: export DEEPSEEK_API_KEY=your_key")

    model, thinking, effort, question = parse_args(sys.argv[1:])

    def mode_label():
        t = f"思考({effort}) " if thinking else ""
        return f"{t}{model}"

    # ── 单次模式 ──────────────────────────────────────────────────────────────
    if question:
        if HAS_RICH:
            console.print(f"\n[cyan][{mode_label()}][/cyan]\n")
        else:
            print(f"\n[{mode_label()}]\n")
        chat([{"role": "user", "content": question}], model, thinking, effort)
        return

    # ── 交互模式 ──────────────────────────────────────────────────────────────
    if HAS_RICH:
        console.print(f"[cyan]DeepSeek 交互模式[/cyan]  {mode_label()}")
        console.print("[dim]命令: /model flash|pro  /think on|off  /effort low|medium|high  exit[/dim]\n")
    else:
        print(f"DeepSeek 交互模式  {mode_label()}")
        print("命令: /model flash|pro  /think on|off  /effort low|medium|high  exit\n")

    history = []

    while True:
        try:
            user_input = input("你: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n再见！")
            break

        if not user_input:
            continue
        if user_input.lower() in ("exit", "quit", "q"):
            print("再见！")
            break

        # 运行时切换指令
        if user_input.startswith("/model "):
            key = user_input.split()[1].lower()
            if key in MODELS:
                model = MODELS[key]
                print(f"已切换模型: {model}")
            else:
                print(f"可选: {', '.join(MODELS)}")
            continue
        if user_input.startswith("/think "):
            thinking = user_input.split()[1].lower() == "on"
            print(f"思考模式: {'开启' if thinking else '关闭'}")
            continue
        if user_input.startswith("/effort "):
            effort = user_input.split()[1].lower()
            print(f"思考强度: {effort}")
            continue

        history.append({"role": "user", "content": user_input})
        if HAS_RICH:
            console.print(f"\n[cyan]AI ({model}):[/cyan]")
        else:
            print(f"\nAI ({model}):")

        reply = chat(history, model, thinking, effort)
        # reasoning_content 不写入历史（DeepSeek API 要求）
        history.append({"role": "assistant", "content": reply})
        print()


if __name__ == "__main__":
    main()

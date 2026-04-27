# DeepSeek CLI

A lightweight Python CLI for calling DeepSeek v4 locally, with model selection, thinking mode, and Markdown rendering.

## Features

- **Model selection** — switch between `deepseek-v4-pro` and `deepseek-v4-flash`
- **Thinking mode** — expose the model's reasoning process with adjustable effort (`low / medium / high`)
- **Markdown rendering** — responses are rendered with syntax highlighting, headers, code blocks, and more (via `rich`)
- **Interactive mode** — multi-turn conversation with runtime command switching
- **Zero heavy dependencies** — only `rich` required; degrades gracefully to plain text without it

## Requirements

```bash
pip install rich
```

## Usage

```bash
# Single question
python deepseek.py "Explain quantum entanglement"

# Use flash model (faster, cheaper)
python deepseek.py -m flash "Translate: hello world"

# Enable thinking mode
python deepseek.py -t "Prove the Pythagorean theorem"

# Thinking mode with low effort
python deepseek.py -t -e low "What is 1+1?"

# Interactive mode
python deepseek.py
```

## Options

| Flag | Description |
|---|---|
| `-m flash\|pro` | Model selection (default: `pro`) |
| `-t` | Enable thinking mode |
| `-e low\|medium\|high` | Thinking effort level (default: `high`) |

## Interactive Mode Commands

| Command | Description |
|---|---|
| `/model flash\|pro` | Switch model |
| `/think on\|off` | Toggle thinking mode |
| `/effort low\|medium\|high` | Change thinking effort |
| `exit` / `quit` / `q` | Exit |

## Configuration

Set your API key via environment variable (recommended):

```bash
export DEEPSEEK_API_KEY=your_key_here
```

Or edit the `API_KEY` variable directly in the script.

## License

MIT

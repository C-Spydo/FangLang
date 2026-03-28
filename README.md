# Fang

A minimal multi-runtime DSL that coordinates Python and PHP execution from a simple host language.

## Installation

### From GitHub (recommended)

1. **Prerequisites:** Python **3.10 or newer** (`python3 --version`).

2. **Clone and install** (editable install so `fang` points at this checkout):

```bash
git clone https://github.com/<your-org-or-user>/<repo>.git
cd Fang

# Optional but recommended: use a virtual environment
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

pip install -e .
```

3. **Verify:**

```bash
fang help
fang run examples/hello.fang
```

The `fang` command is available while the venv is activated (or wherever `pip` installed scripts — often `~/.local/bin` if you used `pip install --user`).

### Without cloning

If you publish the package to PyPI later, users could run `pip install fang-lang` instead; until then, cloning + `pip install -e .` is the path.

### pip index issues

If `pip install` fails because a corporate/private PyPI index is misconfigured, try:

```bash
pip install -e . --index-url https://pypi.org/simple/
```

### Editor support (VS Code / Cursor)

A sibling folder **`fang-vscode`** provides syntax highlighting for `.fang` files (including embedded `run python:` / `run php:` / etc.). Install the extension from that directory via **Developer: Install Extension from Location…**.

## Quick Start

```bash
# Run a program
fang run examples/hello.fang

# Start the interactive REPL
fang repl

# Show help
fang help
```

### REPL

`fang repl` starts an interactive session where you can type and run Fang code line by line. Variables persist across lines, and blocks (lines ending with `:`) prompt for indented continuation:

```
fang> x = 10
fang> chant x * 2
20
fang> if x > 5:
  ...     chant "big"
  ...
big
```

Type `exit` or `quit` to leave.

## Syntax

Fang uses **indentation-based blocks** with optional semicolons:

```
name = "Fang"
x = 10

chant "Hello, $name!"

if x > 5:
    chant "large"
else:
    chant "small"

for i in range(0, 5):
    chant i
```

### Variables

No `let` keyword needed. Optional type hints:

```
x = 10
name = "Alice"
count: int = 0
```

### Printing

`print` and `chant` are interchangeable:

```
print "hello"
chant "hello"
```

### String Interpolation

Use `$variable` inside strings. Supports dot access:

```
name = "World"
chant "Hello, $name!"
chant "Length: $name.length"
```

### Multi-line Strings

Triple quotes for multi-line:

```
text = """
First line
Second line
"""
```

### Inline Ternary

```
label = "big" if x > 10 else "small"
```

### Functions

```
def greet(name="World"):
    chant "Hello, $name!"

greet("Fang")
greet()
```

`def` and `function` are interchangeable.

### Arrow Functions

```
double = n => n * 2
add = (a, b) => a + b
```

### Collections — map, filter, reduce

```
nums = [1, 2, 3, 4, 5]

doubled = nums.map(n => n * 2)
evens = nums.filter(n => n % 2 == 0)
total = nums.reduce((acc, n) => acc + n, 0)
```

### Shorthand Operators

```
x += 5
x -= 1
x *= 2
x /= 3
x %= 2
```

### Key/Value Iteration

```
config = {"host": "localhost", "port": 8080}
for key, value in config:
    chant "$key = $value"
```

## Embedded Runtimes

Bridge to **Python**, **JavaScript**, **Ruby**, or **PHP** with `run` blocks. Host variables are automatically passed in, and results flow back seamlessly:

```
nums = [1, 2, 3]

// Python
squares = run python:
    return [n ** 2 for n in nums]

// JavaScript (also: run js)
doubled = run javascript:
    return nums.map(n => n * 2)

// Ruby (also: run rb)
total = run ruby:
    return nums.reduce(:+)

// PHP
sum = run php:
    $result = array_sum($nums);
    return $result;
```

Data flows between runtimes via JSON — the result of one `run` block can be used in another.

## Data Types

All values are JSON-compatible: `number`, `string`, `boolean`, `list`, `object`, `null`.

## Built-in Functions

| Function | Description |
|---|---|
| `range(start, end)` | Generate a list of integers |
| `len(value)` | Length of string, list, or object |
| `str(value)` | Convert to string |
| `int(value)` | Convert to integer |
| `float(value)` | Convert to float |
| `type(value)` | Get type name |
| `push(list, item)` | Append to list |
| `keys(object)` | Get object keys |
| `values(object)` | Get object values |

## Methods

**Lists:** `map`, `filter`, `reduce`, `push`, `pop`, `join`, `contains`, `sort`, `reverse`, `slice`, `length`

**Strings:** `upper`, `lower`, `trim`, `split`, `contains`, `replace`, `starts_with`, `ends_with`, `length`

**Objects:** `keys`, `values`, `has`, `get`

## Architecture

```
Source → Lexer → Tokens → Parser → AST → Interpreter
                 (INDENT/                     ↓
                  DEDENT/              Foreign Bridge
                  NEWLINE)               ↙       ↘
                                 Python  JS  Ruby  PHP
                                   (subprocess runners)
```

## Project Structure

```
Fang/
├── run.py               # Alternate entry point (python3 run.py ...)
├── pyproject.toml        # Package config (pip install -e .)
├── fang/
│   ├── __init__.py
│   ├── lexer.py          # Indentation-aware tokenizer
│   ├── parser.py         # Recursive descent parser
│   ├── ast_nodes.py      # AST node types
│   ├── interpreter.py    # Tree-walk interpreter
│   ├── bridge.py         # Python/JS/Ruby/PHP subprocess bridge
│   ├── cli.py            # CLI runner & REPL
│   └── errors.py         # Error types
├── examples/
│   ├── hello.fang        # Basics: variables, functions, ternary
│   ├── bridge.fang       # Python bridge demo
│   ├── collections.fang  # map/filter/reduce, arrow functions
│   ├── objects.fang      # Objects, multi-line strings
│   └── multi_runtime.fang # Python + JS + Ruby cross-runtime demo
└── README.md
```

## Requirements

- Python 3.10+
- `python3` on PATH (for `run python` blocks)
- `node` on PATH (for `run javascript` / `run js` blocks, optional)
- `ruby` on PATH (for `run ruby` / `run rb` blocks, optional)
- `php` on PATH (for `run php` blocks, optional)

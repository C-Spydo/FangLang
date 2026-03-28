# Fang

**Multiple languages, one file, one program.**

Fang is a small **host language** that **coordinates execution across multiple languages**. You write orchestration, control flow, and data here; when another runtime’s libraries or syntax fit better, you call it in **`run … :` blocks**, with variables passed in and values returned over a **JSON** bridge.

**Supported embedded runtimes** (each needs the matching command on your `PATH`):


| Language   | `run` syntax                   | Command   |
| ---------- | ------------------------------ | --------- |
| Python     | `run python:`                  | `python3` |
| JavaScript | `run javascript:` or `run js:` | `node`    |
| Ruby       | `run ruby:` or `run rb:`       | `ruby`    |
| PHP        | `run php:`                     | `php`     |


**Implementation:** Fang is **Python-based**—the lexer, parser, tree-walk interpreter, CLI, and subprocess bridges all run on **Python 3.10+**. Embedded blocks still invoke each language’s own interpreter (`python3`, `node`, etc.) as separate processes.

## Installation

Install from source today; **`pip install fang-lang` via PyPI is planned soon** (same package name as in `pyproject.toml`).

1. **Prerequisites:** Python **3.10 or newer** (`python3 --version`).
2. **Clone and install** (editable install so the `fang` CLI points at this checkout):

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

### pip index issues

If `pip install` fails because a corporate/private PyPI index is misconfigured, try:

```bash
pip install -e . --index-url https://pypi.org/simple/
```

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

Host variables are passed into each block and return values flow back. Example:

```
nums = [1, 2, 3]

squares = run python:
    return [n ** 2 for n in nums]

doubled = run javascript:
    return nums.map(n => n * 2)

total = run ruby:
    return nums.reduce(:+)

sum = run php:
    $result = array_sum($nums);
    return $result;
```

Data moves between steps as JSON-compatible values, so the output of one `run` block can feed the next.

## Data Types

All values are JSON-compatible: `number`, `string`, `boolean`, `list`, `object`, `null`.

## Built-in Functions


| Function            | Description                       |
| ------------------- | --------------------------------- |
| `range(start, end)` | Generate a list of integers       |
| `len(value)`        | Length of string, list, or object |
| `str(value)`        | Convert to string                 |
| `int(value)`        | Convert to integer                |
| `float(value)`      | Convert to float                  |
| `type(value)`       | Get type name                     |
| `push(list, item)`  | Append to list                    |
| `keys(object)`      | Get object keys                   |
| `values(object)`    | Get object values                 |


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

## Requirements

- Python 3.10+
- `python3` on PATH (for `run python` blocks)
- `node` on PATH (for `run javascript` / `run js` blocks, optional)
- `ruby` on PATH (for `run ruby` / `run rb` blocks, optional)
- `php` on PATH (for `run php` blocks, optional)



## Why build Fang?

Honestly, this is an **experiment**. It may grow into something more—or it may stay a playground. Either way, it was worth trying.

In a past role I was an **engineering manager** leading teams across several stacks—mostly **Java**, **Python**, and **PHP**. I stayed hands-on, so I got used to jumping from unblocking something in PHP to debugging Python to reviewing Java. I enjoyed it. The hard part was **context switching**.

On intense days, I’d move from Java to Python and catch myself typing **Java syntax inside Python**. Sometimes it took minutes to see what was wrong—usually funny in hindsight, rarely funny in the moment. I used to wonder: *what if that Java-ish Python actually ran?* Or **PHP and Python in the same file**, for real?

In **2016**, at a university hackathon, our team got **JavaScript running inside Java** (the details are fuzzy now) to solve a niche problem—we placed and won prizes. That idea stuck: **multiple languages, one place**.

Fang is those threads combined: coordination without splitting everything into separate repos and processes by hand. I’d wanted to try something like this for years. With a lot of **AI assistance** and a bout of **insomnia**, I finally built the first version on the night of **27–28 March 2026**.

If you read this far: thanks—and feel free to say hello on [X](https://x.com/c-spydo) or [LinkedIn](https://www.linkedin.com/in/c-spydo/). (Links are also under **[Credits](#credits)**.)

Cheers,  
Samson

## Credits

Fang is created and maintained by **Samson Okemakinde**.

- GitHub: [@C-Spydo](https://github.com/C-Spydo)
- X (Twitter): [@c-spydo](https://x.com/c-spydo)
- LinkedIn: [c-spydo](https://www.linkedin.com/in/c-spydo/)


import json
import subprocess
import textwrap
from .errors import BridgeError


def _serialize_env(env: dict) -> str:
    serializable = {}
    for k, v in env.items():
        if isinstance(v, (int, float, str, bool, list, dict)) or v is None:
            serializable[k] = v
    return json.dumps(serializable)


def run_python(code: str, env: dict, line: int = 0) -> object:
    env_json = _serialize_env(env)

    var_injections = []
    for k in env:
        var_injections.append(f'{k} = __env__.get("{k}")')
    inject_block = "\n".join(var_injections)

    clean_code = textwrap.dedent(code)
    indented_code = textwrap.indent(clean_code, "    ")

    wrapper = (
        f"import json as __json__\n"
        f"__env__ = __json__.loads('''{env_json}''')\n"
        f"{inject_block}\n"
        f"def __fang_run__():\n"
        f"{indented_code}\n"
        f"__result__ = __fang_run__()\n"
        f'print(__json__.dumps({{"__fang_result__": __result__}}))\n'
    )

    try:
        result = subprocess.run(
            ["python3", "-c", wrapper],
            capture_output=True, text=True, timeout=30,
        )
    except FileNotFoundError:
        raise BridgeError("python3 not found on PATH", line)
    except subprocess.TimeoutExpired:
        raise BridgeError("Python execution timed out (30s)", line)

    if result.returncode != 0:
        stderr = result.stderr.strip()
        raise BridgeError(f"Python error: {stderr}", line)

    stdout = result.stdout.strip()
    if not stdout:
        raise BridgeError("Python block returned no output (missing return?)", line)

    try:
        last_line = stdout.splitlines()[-1]
        data = json.loads(last_line)
        return data["__fang_result__"]
    except (json.JSONDecodeError, KeyError):
        raise BridgeError(f"Failed to parse Python result: {stdout!r}", line)


def run_php(code: str, env: dict, line: int = 0) -> object:
    env_json = _serialize_env(env)

    var_injections = []
    for k in env:
        var_injections.append(f'${k} = $__env__["{k}"];')
    inject_block = "\n".join(var_injections)

    fang_return = (
        "function __fang_return__($v) {"
        ' echo json_encode(["__fang_result__" => $v]); exit(0); }'
    )

    processed_code = code.replace("return ", "__fang_return__(") 
    if "return" in code:
        last_return = processed_code.rfind("__fang_return__(")
        if last_return != -1:
            rest = processed_code[last_return:]
            semicolon = rest.find(";")
            if semicolon != -1:
                processed_code = (
                    processed_code[:last_return + len("__fang_return__(")]
                    + rest[len("__fang_return__("):semicolon]
                    + ");"
                    + rest[semicolon + 1:]
                )

    # php -r expects raw PHP — do not use <?php (it is parsed as invalid markup)
    wrapper = (
        f"$__env__ = json_decode('{env_json}', true);\n"
        f"{inject_block}\n"
        f"{fang_return}\n"
        f"{processed_code}\n"
    )

    try:
        result = subprocess.run(
            ["php", "-r", wrapper],
            capture_output=True, text=True, timeout=30,
        )
    except FileNotFoundError:
        raise BridgeError("php not found on PATH", line)
    except subprocess.TimeoutExpired:
        raise BridgeError("PHP execution timed out (30s)", line)

    if result.returncode != 0:
        stderr = result.stderr.strip()
        raise BridgeError(f"PHP error: {stderr}", line)

    stdout = result.stdout.strip()
    if not stdout:
        raise BridgeError("PHP block returned no output (missing return?)", line)

    try:
        last_line = stdout.splitlines()[-1]
        data = json.loads(last_line)
        return data["__fang_result__"]
    except (json.JSONDecodeError, KeyError):
        raise BridgeError(f"Failed to parse PHP result: {stdout!r}", line)


def run_javascript(code: str, env: dict, line: int = 0) -> object:
    env_json = _serialize_env(env)

    var_injections = []
    for k in env:
        var_injections.append(f"const {k} = __env__[{json.dumps(k)}];")
    inject_block = "\n".join(var_injections)

    clean_code = textwrap.dedent(code)

    wrapper = (
        f"const __env__ = JSON.parse('{env_json}');\n"
        f"{inject_block}\n"
        f"function __fang_run__() {{\n"
        f"{textwrap.indent(clean_code, '  ')}\n"
        f"}}\n"
        f"const __result__ = __fang_run__();\n"
        f'process.stdout.write(JSON.stringify({{"__fang_result__": __result__}}));\n'
    )

    try:
        result = subprocess.run(
            ["node", "-e", wrapper],
            capture_output=True, text=True, timeout=30,
        )
    except FileNotFoundError:
        raise BridgeError("node not found on PATH (install Node.js)", line)
    except subprocess.TimeoutExpired:
        raise BridgeError("JavaScript execution timed out (30s)", line)

    if result.returncode != 0:
        stderr = result.stderr.strip()
        raise BridgeError(f"JavaScript error: {stderr}", line)

    stdout = result.stdout.strip()
    if not stdout:
        raise BridgeError("JavaScript block returned no output (missing return?)", line)

    try:
        last_line = stdout.splitlines()[-1]
        data = json.loads(last_line)
        return data["__fang_result__"]
    except (json.JSONDecodeError, KeyError):
        raise BridgeError(f"Failed to parse JavaScript result: {stdout!r}", line)


def run_ruby(code: str, env: dict, line: int = 0) -> object:
    env_json = _serialize_env(env)

    var_injections = []
    for k in env:
        var_injections.append(f'{k} = __env__["{k}"]')
    inject_block = "\n".join(var_injections)

    clean_code = textwrap.dedent(code)
    indented_code = textwrap.indent(clean_code, "  ")

    wrapper = (
        f"require 'json'\n"
        f"__env__ = JSON.parse('{env_json}')\n"
        f"{inject_block}\n"
        f"__fang_run__ = lambda {{\n"
        f"{indented_code}\n"
        f"}}\n"
        f"__result__ = __fang_run__.call\n"
        f'puts JSON.generate({{"__fang_result__" => __result__}})\n'
    )

    try:
        result = subprocess.run(
            ["ruby", "-e", wrapper],
            capture_output=True, text=True, timeout=30,
        )
    except FileNotFoundError:
        raise BridgeError("ruby not found on PATH", line)
    except subprocess.TimeoutExpired:
        raise BridgeError("Ruby execution timed out (30s)", line)

    if result.returncode != 0:
        stderr = result.stderr.strip()
        raise BridgeError(f"Ruby error: {stderr}", line)

    stdout = result.stdout.strip()
    if not stdout:
        raise BridgeError("Ruby block returned no output (missing return?)", line)

    try:
        last_line = stdout.splitlines()[-1]
        data = json.loads(last_line)
        return data["__fang_result__"]
    except (json.JSONDecodeError, KeyError):
        raise BridgeError(f"Failed to parse Ruby result: {stdout!r}", line)

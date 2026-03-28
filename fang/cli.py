import sys
import os
from .parser import parse_source
from .interpreter import Interpreter
from .errors import FangError


def run_file(path: str):
    if not os.path.isfile(path):
        print(f"Error: File not found: {path}", file=sys.stderr)
        sys.exit(1)

    with open(path, "r") as f:
        source = f.read()

    run_source(source, path)


def run_source(source: str, filename: str = "<stdin>"):
    try:
        program = parse_source(source)
        interpreter = Interpreter()
        interpreter.run(program)
    except FangError as e:
        print(f"[{filename}] {e}", file=sys.stderr)
        sys.exit(1)


def repl():
    print("Fang REPL v0.1.0  (type 'exit' to quit)")
    interpreter = Interpreter()
    while True:
        try:
            line = input("fang> ")
        except (EOFError, KeyboardInterrupt):
            print()
            break

        line = line.strip()
        if not line:
            continue
        if line in ("exit", "quit"):
            break

        source = line
        while source.rstrip().endswith(":"):
            try:
                cont = input("  ... ")
            except (EOFError, KeyboardInterrupt):
                print()
                break
            if not cont.strip():
                break
            source += "\n" + cont

        try:
            program = parse_source(source)
            interpreter.run(program)
        except FangError as e:
            print(f"Error: {e}", file=sys.stderr)


def main():
    if len(sys.argv) < 2:
        repl()
        return

    cmd = sys.argv[1]

    if cmd == "run":
        if len(sys.argv) < 3:
            print("Usage: fang run <file.fang>", file=sys.stderr)
            sys.exit(1)
        run_file(sys.argv[2])

    elif cmd == "repl":
        repl()

    elif cmd in ("-h", "--help", "help"):
        print("Fang — Minimal Multi-Runtime DSL\n")
        print("Usage:")
        print("  fang run <file.fang>   Run a Fang program")
        print("  fang repl              Start interactive REPL")
        print("  fang help              Show this help message")

    else:
        if os.path.isfile(cmd):
            run_file(cmd)
        else:
            print(f"Unknown command: {cmd}", file=sys.stderr)
            print("Usage: fang run <file.fang>", file=sys.stderr)
            sys.exit(1)


if __name__ == "__main__":
    main()

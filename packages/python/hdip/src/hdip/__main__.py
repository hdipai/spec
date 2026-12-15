import sys
from . import parse, write, render


def main():
    if len(sys.argv) < 2:
        print('usage: python -m hdip "<HDIP line>"')
        return 2
    ins = parse(sys.argv[1])
    print(write(ins))
    print(render(ins))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

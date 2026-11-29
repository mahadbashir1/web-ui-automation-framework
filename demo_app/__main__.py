"""Run the QA Shop demo application:  python -m demo_app [--host HOST] [--port PORT]"""

import argparse

from demo_app import create_app


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the QA Shop demo application")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=5000)
    args = parser.parse_args()
    create_app().run(host=args.host, port=args.port, debug=False)


if __name__ == "__main__":
    main()

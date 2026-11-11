"""Explicit local demo bootstrap: python -m app.demo."""
import argparse

from .main import create_app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=5005)
    parser.add_argument("--db", default=".runtime/demo.sqlite")
    args = parser.parse_args()
    print(f"Open http://127.0.0.1:{args.port}/demo (creates your own demo session)")
    create_app(test_api=True, db_path=args.db).run(host="127.0.0.1", port=args.port, debug=False)


if __name__ == "__main__":
    main()

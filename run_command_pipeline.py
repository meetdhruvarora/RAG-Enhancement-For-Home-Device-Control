"""
CLI runner for the command processing pipeline.
Allows running single commands or batch from sample file.
"""
import argparse
import json
import logging
from pathlib import Path

from command_pipeline import CommandPipeline

# Configure logging to see agent activity
logging.basicConfig(
    level=logging.INFO,  # Set to DEBUG for even more detail
    format='%(asctime)s | %(name)s | %(levelname)s | %(message)s',
    datefmt='%H:%M:%S'
)

SAMPLE_FILE = "Mixed_Commands_Sample (1).txt"


def run_single(command: str):
    pipeline = CommandPipeline()
    try:
        result = pipeline.process_command(command)
    finally:
        pipeline.close()

    print("\n=== Action Plan ===")
    print(json.dumps(result.__dict__, indent=2, default=_serialize))


def run_sample(file_path: str):
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Sample file not found: {file_path}")

    pipeline = CommandPipeline()
    try:
        commands = []
        current = {}
        with path.open("r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line == "{":
                    current = {}
                elif line == "}":
                    if current:
                        commands.append(current)
                else:
                    if ":" in line:
                        key, value = line.split(":", 1)
                        key = key.strip().strip('"')
                        value = value.strip().strip('",')
                        current[key] = value

        for idx, cmd in enumerate(commands, 1):
            command_text = cmd.get("command")
            if not command_text:
                continue

            print("\n" + "=" * 80)
            print(f"Command #{idx}: {command_text}")
            print("=" * 80)

            try:
                result = pipeline.process_command(command_text)
                print(json.dumps(result.__dict__, indent=2, default=_serialize))
            except Exception as exc:
                print(f"Error processing command: {exc}")
    finally:
        pipeline.close()


def _serialize(obj):
    if isinstance(obj, set):
        return list(obj)
    return obj


def main():
    parser = argparse.ArgumentParser(description="Run Knowledge Graph command pipeline")
    parser.add_argument("--command", help="Single command to process")
    parser.add_argument("--sample", action="store_true", help="Run sample commands file")
    parser.add_argument("--file", default=SAMPLE_FILE, help="Path to sample file")

    args = parser.parse_args()

    if args.command:
        run_single(args.command)
    else:
        run_sample(args.file)


if __name__ == "__main__":
    main()


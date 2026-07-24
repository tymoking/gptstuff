#!/usr/bin/env python3
"""
Bland AI outbound call runner.

Places a single outbound call via the Bland AI API using a task/prompt that
directs the AI agent to gather specific information from the person who answers.

The API key is NEVER hard-coded. It is read from the BLAND_API_KEY environment
variable (or a local .env file). Nothing secret is committed to the repo.

Usage:
    export BLAND_API_KEY="your_key"        # do this in your own terminal
    python3 bland_call.py                  # uses the built-in Tesla-disclosure task
    python3 bland_call.py --dry-run        # print the payload, place no call
    python3 bland_call.py --phone "+15137459111" --task-file mytask.txt

Exit codes:
    0  call placed (or dry run OK)
    1  configuration/usage error (e.g. missing API key)
    2  API request failed
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request

BLAND_CALLS_URL = "https://api.bland.ai/v1/calls"

# Default target + task for the Tesla Cincinnati damage-disclosure call.
DEFAULT_PHONE = "+15137459111"  # Tesla Cincinnati, (513) 745-9111

DEFAULT_TASK = """\
You are an automated assistant calling on behalf of a prospective buyer who is \
considering a used vehicle listed by this Tesla location. Right at the start of \
the conversation, clearly disclose that you are an automated AI assistant \
calling on behalf of a customer, and ask to speak with someone who can answer \
questions about a specific used vehicle's condition and history.

Your goal is to gather the following information about the vehicle that carries a \
disclosed $4,225 damage note. Ask about each item and note the answers:

1. The exact cause of the $4,225 damage disclosure.
2. Which specific panels or components were affected.
3. Whether each affected area has been repaired or is still unrepaired.
4. Whether photos of the damage and/or repairs are available, and how they can \
be sent to the buyer.
5. Whether a repair estimate or invoice exists, and how a copy can be provided.
6. The full 17-character VIN of the vehicle.
7. Whether they can provide the damage disclosure in writing (email) before the \
buyer commits to anything.

Important constraints — do NOT do any of the following under any circumstances:
- Do not place an order.
- Do not reserve or put a hold on the vehicle.
- Do not authorize, offer, or agree to any payment, deposit, or reservation fee.

If the agent pushes for a deposit or reservation, politely decline and explain \
the buyer wants the written disclosure and documentation first. Be courteous and \
professional. If they cannot answer a question, ask for the best contact (name, \
email, direct line) who can, and confirm the best email to send the written \
disclosure and photos to. Thank them before ending the call.\
"""

DEFAULT_FIRST_SENTENCE = (
    "Hi, this is an automated assistant calling on behalf of a customer who's "
    "interested in one of your used vehicles — do you have a moment to "
    "answer a few questions about a specific car's condition and history?"
)


def load_dotenv(path: str = ".env") -> None:
    """Minimal .env loader so the key can live in a local, gitignored file."""
    if not os.path.isfile(path):
        return
    with open(path, "r", encoding="utf-8") as fh:
        for raw in fh:
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            # Do not clobber a value already set in the real environment.
            os.environ.setdefault(key, value)


def build_payload(args: argparse.Namespace) -> dict:
    task = DEFAULT_TASK
    if args.task_file:
        with open(args.task_file, "r", encoding="utf-8") as fh:
            task = fh.read()

    payload = {
        "phone_number": args.phone,
        "task": task,
        "voice": args.voice,
        "first_sentence": args.first_sentence,
        "wait_for_greeting": True,
        "record": args.record,
        "max_duration": args.max_duration,
    }
    if args.from_number:
        payload["from"] = args.from_number
    return payload


def place_call(payload: dict, api_key: str) -> dict:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        BLAND_CALLS_URL,
        data=data,
        method="POST",
        headers={
            "authorization": api_key,
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        body = resp.read().decode("utf-8")
    return json.loads(body)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phone", default=DEFAULT_PHONE,
                        help="E.164 phone number to call (default: Tesla Cincinnati).")
    parser.add_argument("--from-number", default=os.environ.get("BLAND_FROM_NUMBER"),
                        help="Caller ID / from number (optional).")
    parser.add_argument("--voice", default=os.environ.get("BLAND_VOICE", "nat"),
                        help="Bland voice id (default: nat).")
    parser.add_argument("--task-file",
                        help="Path to a text file with a custom task/prompt.")
    parser.add_argument("--first-sentence", default=DEFAULT_FIRST_SENTENCE,
                        help="Opening line (includes the AI disclosure by default).")
    parser.add_argument("--max-duration", type=int, default=12,
                        help="Max call length in minutes (default: 12).")
    parser.add_argument("--no-record", dest="record", action="store_false",
                        help="Disable call recording (recording is on by default).")
    parser.add_argument("--dry-run", action="store_true",
                        help="Print the payload and exit without placing a call.")
    parser.set_defaults(record=True)
    args = parser.parse_args(argv)

    load_dotenv()
    payload = build_payload(args)

    if args.dry_run:
        print("DRY RUN — no call will be placed. Payload:")
        print(json.dumps(payload, indent=2))
        return 0

    api_key = os.environ.get("BLAND_API_KEY")
    if not api_key:
        sys.stderr.write(
            "ERROR: BLAND_API_KEY is not set.\n"
            "Set it in your own terminal (do not paste it into chat):\n"
            '    export BLAND_API_KEY="your_bland_api_key_here"\n'
            "or put it in a local .env file (see .env.example). "
            "Then re-run this script.\n"
        )
        return 1

    print(f"Placing call to {args.phone} ...")
    try:
        result = place_call(payload, api_key)
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")
        sys.stderr.write(f"ERROR: Bland API returned HTTP {exc.code}: {detail}\n")
        return 2
    except urllib.error.URLError as exc:
        sys.stderr.write(f"ERROR: could not reach Bland API: {exc.reason}\n")
        return 2

    print(json.dumps(result, indent=2))
    if result.get("status") == "success" or result.get("call_id"):
        print(f"\nCall queued. call_id: {result.get('call_id', 'unknown')}")
        return 0
    sys.stderr.write("Bland API responded but did not confirm success.\n")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())

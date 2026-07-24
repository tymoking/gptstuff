# Bland outbound call runner

A small, dependency-free Python script that places a single outbound call via
the [Bland AI](https://www.bland.ai/) API. It's preconfigured for a used-vehicle
damage-disclosure call to Tesla Cincinnati, but the target and prompt are
configurable.

The Bland API key is **never** hard-coded or committed. It's read from the
`BLAND_API_KEY` environment variable (or a local, gitignored `.env` file).

## Setup

You run this from **your own terminal** with **your own key** — never paste the
key into a chat.

```bash
# 1. Set your key in your shell (recommended)
export BLAND_API_KEY="your_bland_api_key_here"

# ...or copy the template and edit the file (it's gitignored)
cp .env.example .env
# then edit .env and put your key in it
```

## Run

```bash
# Preview the exact payload without placing a call
python3 bland_call.py --dry-run

# Place the call (Tesla Cincinnati, damage-disclosure task)
python3 bland_call.py
```

No pip install needed — it uses only the Python standard library.

## What the call asks for

The built-in task directs the AI agent to open by **disclosing that it's an
automated assistant calling on behalf of a customer**, then gather:

- exact cause of the $4,225 damage disclosure
- affected panels/components
- repaired vs. unrepaired status
- photos
- repair estimate/invoice
- full 17-character VIN
- written disclosure (email) before any deposit/reservation

It explicitly instructs the agent **not** to place an order, reserve the car, or
authorize any payment.

## Options

```
--phone            Number to call in E.164 (default: +15137459111)
--from-number      Caller ID / from number (or BLAND_FROM_NUMBER)
--voice            Bland voice id (default: nat, or BLAND_VOICE)
--task-file FILE   Use a custom prompt from a text file instead of the default
--first-sentence   Override the opening line (default includes the AI disclosure)
--max-duration N   Max call length in minutes (default: 12)
--no-record        Disable call recording (on by default)
--dry-run          Print the payload and exit without calling
```

## Notes before you place it

- **AI-voice disclosure.** The default opening line and task both state that the
  caller is an automated assistant. Automated/AI voice calls are regulated
  (FCC/TCPA and various state laws); keeping the disclosure in place is the
  honest and safer default. Change it only if you know it's appropriate for your
  situation.
- **Recording.** Recording is on by default. Ohio is a one-party-consent state
  for recording, but confirm this fits your use before relying on it.
- **What dealers will actually share.** A dealership may decline to give a VIN
  or detailed damage docs to an unverified or automated caller. Asking for the
  written disclosure to be emailed is often the most reliable path.

"""Test the CivIA Runpod worker with its French-pivot translation pipeline."""

import argparse
import os
import re
import time
from pathlib import Path

import requests
from dotenv import load_dotenv


LANGUAGES = ("fr", "ln", "sw")
DEFAULT_QUESTION = "Bonjour, peux-tu m'aider a trouver la demarche que je dois suivre ?"


def run_pipeline(payload, *, timeout=300):
    load_dotenv(Path(__file__).resolve().with_name(".env"), encoding="utf-8-sig")
    settings = {name: os.getenv(name, "").strip() for name in ("RUNPOD_ENDPOINT_ID", "RUNPOD_API_KEY")}
    missing = [name for name, value in settings.items() if not value]
    if missing:
        raise RuntimeError(f"Missing Runpod configuration in .env or the shell: {', '.join(missing)}.")

    endpoint = settings["RUNPOD_ENDPOINT_ID"]
    if not re.fullmatch(r"[A-Za-z0-9_-]+", endpoint):
        raise RuntimeError("RUNPOD_ENDPOINT_ID must contain the endpoint ID, not a URL.")
    base_url = f"https://api.runpod.ai/v2/{endpoint}"
    deadline = time.monotonic() + timeout
    with requests.Session() as session:
        session.headers["Authorization"] = f"Bearer {settings['RUNPOD_API_KEY']}"
        response = session.post(f"{base_url}/run", json={"input": payload}, timeout=min(timeout, 15))
        response.raise_for_status()
        job = response.json()
        job_id = job.get("id")
        while job.get("status") in {"IN_QUEUE", "IN_PROGRESS"}:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError(f"Runpod job {job_id} was still {job['status']} after {timeout:g} seconds.")
            if not isinstance(job_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", job_id):
                raise RuntimeError("Runpod did not return a valid job ID.")
            time.sleep(min(2, remaining))
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError(f"Runpod job {job_id} was still {job['status']} after {timeout:g} seconds.")
            response = session.get(f"{base_url}/status/{job_id}", timeout=min(remaining, 15))
            response.raise_for_status()
            job = response.json()

    if job.get("status") != "COMPLETED":
        raise RuntimeError(f"Runpod job {job_id} ended with status {job.get('status', 'unknown')}.")
    output = job.get("output")
    if not isinstance(output, dict) or not isinstance(output.get("text"), str):
        raise RuntimeError("The endpoint did not return a CivIA reply. Check the deployed worker and job logs.")
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question", nargs="?", default=DEFAULT_QUESTION)
    parser.add_argument("--language", choices=LANGUAGES, default="fr")
    parser.add_argument("--timeout", type=int, default=300, help="Maximum wait for the Runpod job, in seconds.")
    args = parser.parse_args()
    if args.timeout <= 0:
        parser.error("--timeout must be positive.")
    try:
        output = run_pipeline({"task": "chat", "text": args.question, "language": args.language}, timeout=args.timeout)
    except requests.HTTPError as exc:
        parser.exit(1, f"Runpod returned HTTP {exc.response.status_code}. Check the endpoint and API key.\n")
    except requests.RequestException:
        parser.exit(1, "Could not complete the request to Runpod.\n")
    except (RuntimeError, TimeoutError) as exc:
        parser.exit(1, f"{exc}\n")
    print(output["text"])


if __name__ == "__main__":
    main()

import argparse
import base64
import http.client
import json
import mimetypes
import re
import sys
import tempfile
import time
import uuid
from pathlib import Path
from urllib import error, request

from live_api_cases import CASES


RETRYABLE_EXCEPTIONS = (
    error.URLError,
    http.client.RemoteDisconnected,
    ConnectionResetError,
    TimeoutError,
)
MAX_REQUEST_ATTEMPTS = 5
RETRY_DELAY_SECONDS = 2


def build_multipart_body(fields: dict[str, str], file_field: str, file_name: str, file_bytes: bytes) -> tuple[bytes, str]:
    boundary = f"privatrace-{uuid.uuid4().hex}"
    content_type = mimetypes.guess_type(file_name)[0] or "application/octet-stream"
    body = bytearray()

    for name, value in fields.items():
        body.extend(f"--{boundary}\r\n".encode("utf-8"))
        body.extend(f'Content-Disposition: form-data; name="{name}"\r\n\r\n'.encode("utf-8"))
        body.extend(str(value).encode("utf-8"))
        body.extend(b"\r\n")

    body.extend(f"--{boundary}\r\n".encode("utf-8"))
    body.extend(
        f'Content-Disposition: form-data; name="{file_field}"; filename="{file_name}"\r\n'.encode("utf-8")
    )
    body.extend(f"Content-Type: {content_type}\r\n\r\n".encode("utf-8"))
    body.extend(file_bytes)
    body.extend(b"\r\n")
    body.extend(f"--{boundary}--\r\n".encode("utf-8"))
    return bytes(body), boundary


def post_multipart(url: str, fields: dict[str, str], file_path: Path) -> dict:
    file_bytes = file_path.read_bytes()
    body, boundary = build_multipart_body(fields, "file", file_path.name, file_bytes)
    def do_request() -> dict:
        req = request.Request(
            url,
            data=body,
            headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
            method="POST",
        )
        with request.urlopen(req, timeout=60) as response:
            return json.loads(response.read().decode("utf-8"))

    return request_with_retry(do_request)


def post_json(url: str, payload: dict) -> dict:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    def do_request() -> dict:
        req = request.Request(
            url,
            data=body,
            headers={"Content-Type": "application/json; charset=utf-8"},
            method="POST",
        )
        with request.urlopen(req, timeout=60) as response:
            return json.loads(response.read().decode("utf-8"))

    return request_with_retry(do_request)


def request_with_retry(operation):
    last_error = None
    for attempt in range(1, MAX_REQUEST_ATTEMPTS + 1):
        try:
            return operation()
        except RETRYABLE_EXCEPTIONS as exc:
            last_error = exc
            if attempt == MAX_REQUEST_ATTEMPTS:
                raise
            time.sleep(RETRY_DELAY_SECONDS)
    raise last_error


def normalize_entity(entity_type: str) -> str:
    if entity_type.startswith("EMAIL"):
        return "EMAIL"
    if entity_type.startswith("PHONE"):
        return "PHONE"
    return entity_type


def expected_tokens_present(redacted_text: str, required_entities: set[str]) -> bool:
    token_patterns = {
        "PERSON": r"\{PERSON(?:_\d+)?\}",
        "EMAIL": r"\{EMAIL(?:_ADDRESS)?(?:_\d+)?\}",
        "PHONE": r"\{PHONE(?:_NUMBER)?(?:_\d+)?\}",
    }
    for entity in required_entities:
        pattern = token_patterns.get(entity, rf"\{{{entity}(?:_\d+)?\}}")
        if not re.search(pattern, redacted_text):
            return False
    return True


def write_fixture(temp_dir: Path, case: dict) -> Path:
    file_path = temp_dir / case["filename"]
    if case["content_type"] == "text":
        file_path.write_text(case["content"], encoding="utf-8")
    else:
        encoded = case["fixture_file"].read_text(encoding="utf-8").strip()
        file_path.write_bytes(base64.b64decode(encoded))
    return file_path


def run_case(api_base: str, case: dict, temp_dir: Path) -> dict:
    file_path = write_fixture(temp_dir, case)
    analyze_data = post_multipart(f"{api_base}/analyze", {"language": case["language"]}, file_path)
    redact_data = post_json(
        f"{api_base}/redact",
        {
            "file_id": analyze_data["file_id"],
            "filename": analyze_data["filename"],
            "text": analyze_data["text"],
            "pii_map": analyze_data.get("pii_map", []),
            "language": case["language"],
            "save_to_s3": False,
            "coords": analyze_data.get("coords", []),
        },
    )

    detected_entities = {normalize_entity(item["entity_type"]) for item in analyze_data.get("pii_map", [])}
    pii_count = len(analyze_data.get("pii_map", []))
    has_required_entities = case["required_entities"].issubset(detected_entities)
    has_expected_tokens = expected_tokens_present(redact_data.get("redacted_text", ""), case["required_entities"])
    requires_coords = case.get("requires_coords", False)
    has_coords = True if not requires_coords else bool(analyze_data.get("coords"))
    passed = (
        redact_data.get("status") == "Success"
        and pii_count >= case["min_pii"]
        and has_required_entities
        and has_expected_tokens
        and has_coords
    )

    return {
        "id": case["id"],
        "language": case["language"],
        "content_type": case["content_type"],
        "filename": case["filename"],
        "pii_count": pii_count,
        "detected_entities": sorted(detected_entities),
        "required_entities": sorted(case["required_entities"]),
        "redact_status": redact_data.get("status"),
        "has_coords": has_coords,
        "passed": passed,
        "analyze_preview": analyze_data.get("text", "")[:120],
        "redacted_preview": redact_data.get("redacted_text", "")[:120],
    }


def select_cases(language: str, content_type: str) -> list[dict]:
    selected = []
    for case in CASES:
        if language != "all" and case["language"] != language:
            continue
        if content_type != "all" and case["content_type"] != content_type:
            continue
        selected.append(case)
    return selected


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run live PrivaTrace API smoke tests for English/Hindi text, image, and document flows."
    )
    parser.add_argument("--api-base", default="http://localhost:8001/api", help="Base URL for the PrivaTrace API")
    parser.add_argument("--language", choices=["en", "hi", "all"], default="all")
    parser.add_argument("--content-type", choices=["text", "image", "document", "all"], default="all")
    parser.add_argument(
        "--output",
        default=str(Path(__file__).with_name("live_api_test_summary.json")),
        help="Path for the JSON summary output",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    cases = select_cases(args.language, args.content_type)
    if not cases:
        print("No test cases matched the selected filters.")
        return 1

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    try:
        with tempfile.TemporaryDirectory(prefix="privatrace-live-tests-") as temp_dir_name:
            temp_dir = Path(temp_dir_name)
            results = [run_case(args.api_base, case, temp_dir) for case in cases]
    except error.HTTPError as exc:
        sys.stderr.write(f"HTTP error from API: {exc.code} {exc.reason}\n")
        if exc.fp:
            sys.stderr.write(exc.fp.read().decode("utf-8", errors="replace") + "\n")
        return 1
    except error.URLError as exc:
        sys.stderr.write(f"Failed to reach API: {exc.reason}\n")
        return 1

    summary = {
        "api_base": args.api_base,
        "language": args.language,
        "content_type": args.content_type,
        "total": len(results),
        "passed": sum(1 for item in results if item["passed"]),
        "failed": sum(1 for item in results if not item["passed"]),
        "results": results,
    }
    output_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Wrote summary to {output_path}")
    for item in results:
        status = "PASS" if item["passed"] else "FAIL"
        entities = ",".join(item["detected_entities"])
        print(
            f"[{status}] {item['language']} {item['content_type']} {item['filename']} | "
            f"pii={item['pii_count']} | entities={entities} | coords={item['has_coords']} | "
            f"redact={item['redact_status']}"
        )

    return 0 if summary["failed"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
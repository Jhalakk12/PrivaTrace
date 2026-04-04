import argparse
import json
import mimetypes
import sys
import tempfile
import uuid
from pathlib import Path
from urllib import error, request


FIXTURES = [
    {
        "language": "en",
        "filename": "profile.txt",
        "content": "Name: John Carter\nEmail: john.carter@example.com\nPhone: +1 415 555 0199\nAddress: 221B Baker Street, London\nEmployee ID: EMP-2048\n",
        "min_pii": 5,
    },
    {
        "language": "en",
        "filename": "summary.md",
        "content": "# Patient Summary\nPatient: Sarah Mitchell\nDOB: 1993-04-12\nContact: sarah.mitchell@demohealth.org\nMobile: 202-555-0147\nPolicy: HLT-77821\n",
        "min_pii": 4,
    },
    {
        "language": "en",
        "filename": "contacts.csv",
        "content": "name,email,phone,account\nMichael Reed,michael.reed@bankmail.com,646-555-0132,AC-778899\nAva Lewis,ava.lewis@bankmail.com,646-555-0177,AC-991144\n",
        "min_pii": 8,
    },
    {
        "language": "en",
        "filename": "vendor.html",
        "content": "<html><body><h1>Vendor Record</h1><p>Contact person: Emily Stone</p><p>Email: emily.stone@supplyhub.io</p><p>Office: 917-555-0166</p><p>GST Ref: GST-US-8821</p></body></html>\n",
        "min_pii": 3,
    },
    {
        "language": "en",
        "filename": "record.json",
        "content": "{\n  \"customer\": \"Daniel Brooks\",\n  \"email\": \"daniel.brooks@northwind.test\",\n  \"phone\": \"303-555-0191\",\n  \"passport\": \"P1234567\"\n}\n",
        "min_pii": 4,
    },
    {
        "language": "hi",
        "filename": "profile.txt",
        "content": "नाम: अमित शर्मा\nईमेल: amit.sharma@example.in\nफोन: 9876543210\nपता: लखनऊ, उत्तर प्रदेश\nकर्मचारी आईडी: EMP-HI-104\n",
        "min_pii": 4,
    },
    {
        "language": "hi",
        "filename": "summary.md",
        "content": "# रोगी सारांश\nरोगी: सीमा वर्मा\nजन्म तिथि: 12-04-1993\nईमेल: seema.verma@health.in\nमोबाइल: 9123456780\nपॉलिसी: HLT-HI-77821\n",
        "min_pii": 4,
    },
    {
        "language": "hi",
        "filename": "contacts.csv",
        "content": "नाम,ईमेल,फोन,खाता\nराहुल मेहता,rahul.mehta@bank.in,9988776655,AC-HI-778899\nनेहा सिंह,neha.singh@bank.in,9876501234,AC-HI-991144\n",
        "min_pii": 6,
    },
    {
        "language": "hi",
        "filename": "vendor.html",
        "content": "<html><body><h1>विक्रेता रिकॉर्ड</h1><p>संपर्क व्यक्ति: पूजा गुप्ता</p><p>ईमेल: pooja.gupta@supply.in</p><p>ऑफिस: 9810012345</p><p>जीएसटी संदर्भ: GST-HI-8821</p></body></html>\n",
        "min_pii": 4,
    },
    {
        "language": "hi",
        "filename": "record.json",
        "content": "{\n  \"ग्राहक\": \"विकास मिश्रा\",\n  \"ईमेल\": \"vikas.mishra@northwind.in\",\n  \"फोन\": \"9090909090\",\n  \"आधार\": \"2345-6789-9012\"\n}\n",
        "min_pii": 4,
    },
]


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
    req = request.Request(
        url,
        data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST",
    )
    with request.urlopen(req, timeout=60) as response:
        return json.loads(response.read().decode("utf-8"))


def post_json(url: str, payload: dict) -> dict:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    with request.urlopen(req, timeout=60) as response:
        return json.loads(response.read().decode("utf-8"))


def run_case(api_base: str, fixture: dict, temp_dir: Path) -> dict:
    language = fixture["language"]
    file_dir = temp_dir / language
    file_dir.mkdir(parents=True, exist_ok=True)
    file_path = file_dir / fixture["filename"]
    file_path.write_text(fixture["content"], encoding="utf-8")

    analyze_data = post_multipart(f"{api_base}/analyze", {"language": language}, file_path)
    redact_data = post_json(
        f"{api_base}/redact",
        {
            "file_id": analyze_data["file_id"],
            "filename": analyze_data["filename"],
            "text": analyze_data["text"],
            "pii_map": analyze_data.get("pii_map", []),
            "language": language,
            "save_to_s3": False,
            "coords": analyze_data.get("coords", []),
        },
    )

    pii_count = len(analyze_data.get("pii_map", []))
    passed = redact_data.get("status") == "Success" and pii_count >= fixture["min_pii"]
    return {
        "language": language,
        "file": fixture["filename"],
        "expected_min_pii": fixture["min_pii"],
        "pii_count": pii_count,
        "redact_status": redact_data.get("status"),
        "passed": passed,
        "extracted_preview": analyze_data.get("text", "")[:100],
        "redacted_preview": redact_data.get("redacted_text", "")[:100],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the PrivaTrace English/Hindi regression batch against the live API.")
    parser.add_argument("--api-base", default="http://localhost:8001/api", help="Base URL for the PrivaTrace API")
    parser.add_argument(
        "--output",
        default=str(Path(__file__).with_name("regression_batch_summary.json")),
        help="Path for the JSON summary output",
    )
    args = parser.parse_args()

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    try:
        with tempfile.TemporaryDirectory(prefix="privatrace-regression-") as temp_dir_name:
            temp_dir = Path(temp_dir_name)
            results = [run_case(args.api_base, fixture, temp_dir) for fixture in FIXTURES]
    except error.HTTPError as exc:
        sys.stderr.write(f"HTTP error from API: {exc.code} {exc.reason}\n")
        if exc.fp:
            sys.stderr.write(exc.fp.read().decode("utf-8", errors="replace") + "\n")
        return 1
    except error.URLError as exc:
        sys.stderr.write(f"Failed to reach API: {exc.reason}\n")
        return 1

    summary = {
        "total": len(results),
        "passed": sum(1 for item in results if item["passed"]),
        "failed": sum(1 for item in results if not item["passed"]),
        "results": results,
    }
    output_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Wrote summary to {output_path}")
    for item in results:
        status = "PASS" if item["passed"] else "FAIL"
        print(
            f"[{status}] {item['language']} {item['file']} | pii={item['pii_count']} "
            f"expected>={item['expected_min_pii']} | redact={item['redact_status']}"
        )

    return 0 if summary["failed"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
import os
import boto3
from botocore.exceptions import NoCredentialsError
from dotenv import load_dotenv
from logger import get_logger

log = get_logger(__name__)

load_dotenv()

class StorageService:
    def __init__(self, bucket_name: str = None):
        self.bucket_name = bucket_name or os.getenv("AWS_S3_BUCKET")
        
        # Configure additional args for boto3
        client_kwargs = {
            "aws_access_key_id": os.getenv("AWS_ACCESS_KEY", "test"),
            "aws_secret_access_key": os.getenv("AWS_SECRET_KEY", "test"),
            "region_name": os.getenv("AWS_REGION", "us-east-1"),
        }
        
        endpoint_url = os.getenv("AWS_ENDPOINT_URL")
        if endpoint_url:
            client_kwargs["endpoint_url"] = endpoint_url
            
        self.s3 = boto3.client("s3", **client_kwargs)

    def upload_to_s3(self, local_file_path: str, s3_file_name: str, metadata: dict = None) -> bool:
        """
        Upload the file to the specified S3 bucket.
        Pass `metadata` as a dict of string key-value pairs to attach as S3
        user-defined object metadata (e.g. {"detected_language": "hi"}).
        """
        try:
            extra_args = {}
            if metadata:
                # S3 requires all metadata values to be strings
                extra_args["Metadata"] = {k: str(v) for k, v in metadata.items()}
            self.s3.upload_file(local_file_path, self.bucket_name, s3_file_name,
                                ExtraArgs=extra_args if extra_args else None)
            return True
        except Exception as e:
            log.error("s3_upload_failed", extra={"event_action": "s3_upload", "event_outcome": "failure", "file_name": local_file_path, "s3_key": s3_file_name, "error_message": str(e)})
            return False

    def download_from_s3(self, s3_file_name: str, local_file_path: str) -> bool:
        """
        Download a file from S3 to process it locally.
        """
        try:
            self.s3.download_file(self.bucket_name, s3_file_name, local_file_path)
            return True
        except Exception as e:
            log.error("s3_download_failed", extra={"event_action": "s3_download", "event_outcome": "failure", "s3_key": s3_file_name, "error_message": str(e)})
            return False

    @staticmethod
    def get_redacted_filename(original_filename: str) -> str:
        """
        Apply the 'redacted_' prefix to the file name.
        """
        return f"redacted_{original_filename}"

    def generate_presigned_url(self, s3_key: str, expiry: int = 3600) -> str:
        """
        Generate a presigned S3 URL for downloading a private object.
        Default expiry is 1 hour.
        """
        try:
            url = self.s3.generate_presigned_url(
                "get_object",
                Params={"Bucket": self.bucket_name, "Key": s3_key},
                ExpiresIn=expiry,
            )
            # IMPORTANT: For LocalStack, boto3 will generate a URL starting with http://localstack:4566
            # We need to replace "localstack" with "localhost" so the user's browser outside the docker network can resolve it.
            if "localstack:4566" in url:
                url = url.replace("localstack:4566", "localhost:4566")
            return url
        except Exception as e:
            log.error("s3_presign_failed", extra={"event_action": "s3_presign", "event_outcome": "failure", "s3_key": s3_key, "error_message": str(e)})
            return ""

    def list_s3_files(self, prefix: str = "") -> list:
        """
        List files in S3 for batch processing.
        """
        try:
            response = self.s3.list_objects_v2(Bucket=self.bucket_name, Prefix=prefix)
            return [obj["Key"] for obj in response.get("Contents", [])]
        except Exception as e:
            log.error("s3_list_failed", extra={"event_action": "s3_list", "event_outcome": "failure", "error_message": str(e)})
            return []


import os
import boto3
from botocore.exceptions import ClientError, BotoCoreError

AWS_PROFILE = "attendance-demo"
AWS_REGION = "ap-south-1"
S3_BUCKET = "face-attendance-demo-akash-2026"


def get_s3_client():
    """Create an S3 client using the restricted IAM role."""
    session = boto3.Session(
        profile_name=AWS_PROFILE,
        region_name=AWS_REGION
    )
    return session.client("s3")

def upload_bytes(file_content, object_key, content_type="text/csv"):
    """Upload in-memory content to the private S3 bucket."""
    if not isinstance(file_content, bytes):
        raise TypeError("file_content must be bytes")

    try:
        s3 = get_s3_client()

        s3.put_object(
            Bucket=S3_BUCKET,
            Key=object_key,
            Body=file_content,
            ContentType=content_type,
            ServerSideEncryption="AES256"
        )

        return True

    except (ClientError, BotoCoreError) as error:
        print(f"S3 upload failed: {error}")
        return False


def upload_file(file_path, object_key):
    """Upload a local file to the private attendance S3 bucket."""
    if not os.path.isfile(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")

    try:
        s3 = get_s3_client()

        s3.upload_file(
            file_path,
            S3_BUCKET,
            object_key,
            ExtraArgs={
                "ServerSideEncryption": "AES256"
            }
        )

        return True

    except (ClientError, BotoCoreError) as error:
        print(f"S3 upload failed: {error}")
        return False

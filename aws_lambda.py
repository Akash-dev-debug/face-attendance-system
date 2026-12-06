import json
import boto3

AWS_PROFILE = "attendance-demo"
AWS_REGION = "ap-south-1"
FUNCTION_NAME = "FaceAttendanceSummary"


def invoke_attendance_summary():
    """
    Invoke the AWS Lambda function and return its attendance summary.
    """

    session = boto3.Session(
        profile_name=AWS_PROFILE,
        region_name=AWS_REGION
    )

    lambda_client = session.client("lambda")

    response = lambda_client.invoke(
        FunctionName=FUNCTION_NAME,
        InvocationType="RequestResponse",
        Payload=json.dumps({}).encode("utf-8")
    )

    payload = json.loads(
        response["Payload"].read().decode("utf-8")
    )

    if response.get("FunctionError"):
        raise RuntimeError(
            payload.get("errorMessage", "Lambda execution failed")
        )

    status_code = payload.get("statusCode", 500)
    body = payload.get("body", {})

    if isinstance(body, str):
        body = json.loads(body)

    if status_code != 200 or not body.get("success"):
        raise RuntimeError(
            body.get("message", "Unable to retrieve attendance summary")
        )

    return body
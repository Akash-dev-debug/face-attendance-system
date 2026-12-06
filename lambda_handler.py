
import json
import os
import boto3
from boto3.dynamodb.conditions import Attr
from botocore.exceptions import BotoCoreError, ClientError

AWS_REGION = os.environ.get("AWS_REGION", "ap-south-1")
TABLE_NAME = os.environ.get(
    "DYNAMODB_TABLE",
    "FaceAttendanceDemoRecords"
)


def scan_records(table, record_type):
    """Retrieve all records of a specified type from DynamoDB."""
    items = []

    response = table.scan(
        FilterExpression=Attr("record_type").eq(record_type)
    )
    items.extend(response.get("Items", []))

    while "LastEvaluatedKey" in response:
        response = table.scan(
            FilterExpression=Attr("record_type").eq(record_type),
            ExclusiveStartKey=response["LastEvaluatedKey"]
        )
        items.extend(response.get("Items", []))

    return items


def lambda_handler(event, context):
    """Generate an attendance summary from DynamoDB."""
    try:
        dynamodb = boto3.resource(
            "dynamodb",
            region_name=AWS_REGION
        )
        table = dynamodb.Table(TABLE_NAME)

        students = scan_records(table, "STUDENT")
        attendance = scan_records(table, "ATTENDANCE")

        department_wise_attendance = {}

        for record in attendance:
            department = record.get("department", "Unknown")
            department_wise_attendance[department] = (
                department_wise_attendance.get(department, 0) + 1
            )

        result = {
            "success": True,
            "total_students": len(students),
            "total_attendance_records": len(attendance),
            "department_wise_attendance": department_wise_attendance
        }

        return {
            "statusCode": 200,
            "body": json.dumps(result)
        }

    except (BotoCoreError, ClientError) as error:
        return {
            "statusCode": 500,
            "body": json.dumps({
                "success": False,
                "message": str(error)
            })
        }

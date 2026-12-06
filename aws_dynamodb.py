import boto3
from botocore.exceptions import BotoCoreError, ClientError
from decimal import Decimal

AWS_PROFILE = "attendance-demo"
AWS_REGION = "ap-south-1"
TABLE_NAME = "FaceAttendanceDemoRecords"


def get_table():
    session = boto3.Session(
        profile_name=AWS_PROFILE,
        region_name=AWS_REGION
    )
    dynamodb = session.resource("dynamodb")
    return dynamodb.Table(TABLE_NAME)


def check_table():
    try:
        table = get_table()
        response = table.meta.client.describe_table(
            TableName=TABLE_NAME
        )
        return response["Table"]["TableStatus"]

    except (BotoCoreError, ClientError) as error:
        print(f"DynamoDB connection error: {error}")
        raise


def save_student(user_id, name, reg_no, department, created_at):
    try:
        table = get_table()

        table.put_item(
            Item={
                "record_id": f"STUDENT#{user_id}",
                "record_type": "STUDENT",
                "user_id": str(user_id),
                "name": name,
                "reg_no": reg_no,
                "department": department,
                "created_at": str(created_at)
            }
        )
        return True

    except (BotoCoreError, ClientError) as error:
        print(f"Student cloud sync failed: {error}")
        return False


def save_attendance(
    user_id, name, reg_no, department,
    date, time, confidence
):
    try:
        table = get_table()

        table.put_item(
            Item={
                "record_id": f"ATTENDANCE#{user_id}#{date}",
                "record_type": "ATTENDANCE",
                "user_id": str(user_id),
                "name": name,
                "reg_no": reg_no,
                "department": department,
                "date": str(date),
                "time": str(time),
                "confidence": Decimal(str(confidence))
            }
        )
        return True

    except (BotoCoreError, ClientError) as error:
        print(f"Attendance cloud sync failed: {error}")
        return False
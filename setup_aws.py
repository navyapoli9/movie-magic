"""Provision Amazon DynamoDB tables, Amazon SNS topic, and seed sample movies using Boto3."""

import boto3
from botocore.exceptions import ClientError

from aws_service import _to_decimal
from config import Config
from sample_data import SAMPLE_MOVIES


def create_table_if_missing(dynamodb_client, params):
    table_name = params["TableName"]
    try:
        dynamodb_client.describe_table(TableName=table_name)
        print("[OK] DynamoDB table already exists: {}".format(table_name))
        return False
    except ClientError as exc:
        if exc.response["Error"]["Code"] != "ResourceNotFoundException":
            raise

    print("[..] Creating DynamoDB table: {}".format(table_name))
    dynamodb_client.create_table(**params)
    waiter = dynamodb_client.get_waiter("table_exists")
    waiter.wait(TableName=table_name)
    print("[OK] Created DynamoDB table: {}".format(table_name))
    return True


def setup_aws_resources():
    cfg = Config()
    dynamo_kwargs = {"region_name": cfg.AWS_REGION}
    if cfg.DYNAMODB_ENDPOINT_URL:
        dynamo_kwargs["endpoint_url"] = cfg.DYNAMODB_ENDPOINT_URL

    dynamodb_client = boto3.client("dynamodb", **dynamo_kwargs)
    dynamodb_resource = boto3.resource("dynamodb", **dynamo_kwargs)
    sns_client = boto3.client("sns", region_name=cfg.AWS_REGION)

    # 1. Users Table
    create_table_if_missing(
        dynamodb_client,
        {
            "TableName": cfg.DYNAMODB_USERS_TABLE,
            "KeySchema": [{"AttributeName": "email", "KeyType": "HASH"}],
            "AttributeDefinitions": [{"AttributeName": "email", "AttributeType": "S"}],
            "BillingMode": "PAY_PER_REQUEST",
        },
    )

    # 2. Movies Table
    create_table_if_missing(
        dynamodb_client,
        {
            "TableName": cfg.DYNAMODB_MOVIES_TABLE,
            "KeySchema": [{"AttributeName": "movie_id", "KeyType": "HASH"}],
            "AttributeDefinitions": [{"AttributeName": "movie_id", "AttributeType": "S"}],
            "BillingMode": "PAY_PER_REQUEST",
        },
    )

    # 3. Bookings Table (with GSIs for user booking history & showtime seat lookups)
    create_table_if_missing(
        dynamodb_client,
        {
            "TableName": cfg.DYNAMODB_BOOKINGS_TABLE,
            "KeySchema": [{"AttributeName": "booking_id", "KeyType": "HASH"}],
            "AttributeDefinitions": [
                {"AttributeName": "booking_id", "AttributeType": "S"},
                {"AttributeName": "user_email", "AttributeType": "S"},
                {"AttributeName": "created_at", "AttributeType": "S"},
                {"AttributeName": "show_key", "AttributeType": "S"},
            ],
            "GlobalSecondaryIndexes": [
                {
                    "IndexName": "UserEmailIndex",
                    "KeySchema": [
                        {"AttributeName": "user_email", "KeyType": "HASH"},
                        {"AttributeName": "created_at", "KeyType": "RANGE"},
                    ],
                    "Projection": {"ProjectionType": "ALL"},
                },
                {
                    "IndexName": "ShowSlotIndex",
                    "KeySchema": [
                        {"AttributeName": "show_key", "KeyType": "HASH"},
                    ],
                    "Projection": {"ProjectionType": "ALL"},
                },
            ],
            "BillingMode": "PAY_PER_REQUEST",
        },
    )

    # 4. Seed Sample Movies
    movies_table = dynamodb_resource.Table(cfg.DYNAMODB_MOVIES_TABLE)
    with movies_table.batch_writer() as batch:
        for movie in SAMPLE_MOVIES:
            batch.put_item(Item=_to_decimal(movie))
    print("[OK] Seeded {} sample movies into {}".format(len(SAMPLE_MOVIES), cfg.DYNAMODB_MOVIES_TABLE))

    # 5. Create SNS Topic
    topic_name = "MovieMagicBookingNotifications"
    sns_resp = sns_client.create_topic(Name=topic_name)
    topic_arn = sns_resp["TopicArn"]
    print("[OK] Amazon SNS Topic ready: {}".format(topic_arn))
    print("\nAdd this to your .env file:")
    print("SNS_TOPIC_ARN={}".format(topic_arn))


if __name__ == "__main__":
    setup_aws_resources()

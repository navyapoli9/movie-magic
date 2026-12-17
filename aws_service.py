"""AWS DynamoDB and Amazon SNS service layer (with local JSON mode for offline testing)."""

import json
import os
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Dict, List, Optional

from config import Config
from sample_data import SAMPLE_MOVIES

try:
    import boto3
    from boto3.dynamodb.conditions import Key
    from botocore.exceptions import ClientError, NoCredentialsError
    BOTO3_AVAILABLE = True
except ImportError:
    boto3 = None
    Key = None
    ClientError = Exception
    NoCredentialsError = Exception
    BOTO3_AVAILABLE = False


def _to_decimal(obj: Any) -> Any:
    """Recursively convert floats to Decimal for DynamoDB compatibility."""
    if isinstance(obj, float):
        return Decimal(str(round(obj, 2)))
    if isinstance(obj, dict):
        return {k: _to_decimal(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_to_decimal(v) for v in obj]
    return obj


def _from_decimal(obj: Any) -> Any:
    """Recursively convert DynamoDB Decimal values back to int/float."""
    if isinstance(obj, Decimal):
        if obj % 1 == 0:
            return int(obj)
        return float(obj)
    if isinstance(obj, dict):
        return {k: _from_decimal(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_from_decimal(v) for v in obj]
    return obj


def make_show_key(movie_id: str, theatre: str, show_date: str, show_time: str) -> str:
    """Build deterministic partition key for a movie showtime slot."""
    return "{}#{}#{}#{}".format(movie_id, theatre, show_date, show_time)


class LocalDataStore:
    """JSON-backed local datastore emulating DynamoDB + SNS when STORAGE_MODE=local."""

    def __init__(self, db_path: str):
        self.db_path = db_path
        self._ensure_initialized()

    def _ensure_initialized(self) -> None:
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        if not os.path.exists(self.db_path):
            initial = {
                "users": {},
                "movies": {m["movie_id"]: m for m in SAMPLE_MOVIES},
                "bookings": {},
                "sns_log": [],
            }
            self._write(initial)
        else:
            data = self._read()
            if not data.get("movies"):
                data["movies"] = {m["movie_id"]: m for m in SAMPLE_MOVIES}
                self._write(data)

    def _read(self) -> Dict[str, Any]:
        with open(self.db_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def _write(self, data: Dict[str, Any]) -> None:
        with open(self.db_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    def get_user(self, email: str) -> Optional[Dict[str, Any]]:
        data = self._read()
        return data["users"].get(email.lower().strip())

    def create_user(self, user_item: Dict[str, Any]) -> bool:
        data = self._read()
        email = user_item["email"].lower().strip()
        if email in data["users"]:
            return False
        data["users"][email] = user_item
        self._write(data)
        return True

    def list_movies(self) -> List[Dict[str, Any]]:
        data = self._read()
        return list(data["movies"].values())

    def get_movie(self, movie_id: str) -> Optional[Dict[str, Any]]:
        data = self._read()
        return data["movies"].get(movie_id)

    def seed_movies(self, movies: List[Dict[str, Any]]) -> int:
        data = self._read()
        for movie in movies:
            data["movies"][movie["movie_id"]] = movie
        self._write(data)
        return len(movies)

    def get_booked_seats(self, show_key: str) -> List[str]:
        data = self._read()
        seats = []
        for booking in data["bookings"].values():
            if booking.get("show_key") == show_key and booking.get("status") == "CONFIRMED":
                seats.extend(booking.get("seats", []))
        return sorted(set(seats))

    def create_booking(self, booking_item: Dict[str, Any]) -> Dict[str, Any]:
        data = self._read()
        show_key = booking_item["show_key"]
        taken = set()
        for existing in data["bookings"].values():
            if existing.get("show_key") == show_key and existing.get("status") == "CONFIRMED":
                taken.update(existing.get("seats", []))

        overlap = set(booking_item["seats"]).intersection(taken)
        if overlap:
            raise ValueError(
                "Seats already booked: {}".format(", ".join(sorted(overlap)))
            )

        data["bookings"][booking_item["booking_id"]] = booking_item
        self._write(data)
        return booking_item

    def get_booking(self, booking_id: str) -> Optional[Dict[str, Any]]:
        data = self._read()
        return data["bookings"].get(booking_id)

    def get_user_bookings(self, email: str) -> List[Dict[str, Any]]:
        data = self._read()
        target = email.lower().strip()
        items = [
            b for b in data["bookings"].values()
            if b.get("user_email", "").lower() == target
        ]
        items.sort(key=lambda x: x.get("created_at", ""), reverse=True)
        return items

    def log_sns_email(self, subject: str, message: str, email: str) -> Dict[str, Any]:
        data = self._read()
        msg_id = "local-sns-{}".format(uuid.uuid4().hex[:12])
        data.setdefault("sns_log", []).append({
            "message_id": msg_id,
            "recipient": email,
            "subject": subject,
            "message": message,
            "sent_at": datetime.now(timezone.utc).isoformat(),
        })
        self._write(data)
        return {
            "sent": True,
            "mode": "local",
            "message_id": msg_id,
            "detail": "Simulated Amazon SNS email recorded locally (STORAGE_MODE=local).",
        }


class AWSService:
    """Unified service interfacing with Amazon DynamoDB & Amazon SNS via Boto3."""

    def __init__(self, config: Config):
        self.config = config
        self.mode = config.STORAGE_MODE
        self.local_store = None
        self.dynamodb = None
        self.sns = None

        if self.mode == "local":
            self.local_store = LocalDataStore(config.LOCAL_DB_PATH)
        else:
            if not BOTO3_AVAILABLE:
                raise RuntimeError(
                    "boto3 is required when STORAGE_MODE='aws'. Install boto3 or set STORAGE_MODE=local."
                )
            dynamo_kwargs = {"region_name": config.AWS_REGION}
            if config.DYNAMODB_ENDPOINT_URL:
                dynamo_kwargs["endpoint_url"] = config.DYNAMODB_ENDPOINT_URL

            self.dynamodb = boto3.resource("dynamodb", **dynamo_kwargs)
            self.sns = boto3.client("sns", region_name=config.AWS_REGION)

            self.users_table = self.dynamodb.Table(config.DYNAMODB_USERS_TABLE)
            self.movies_table = self.dynamodb.Table(config.DYNAMODB_MOVIES_TABLE)
            self.bookings_table = self.dynamodb.Table(config.DYNAMODB_BOOKINGS_TABLE)

    # ------------------------------------------------------------------
    # Users
    # ------------------------------------------------------------------
    def get_user(self, email: str) -> Optional[Dict[str, Any]]:
        clean_email = email.lower().strip()
        if self.mode == "local":
            return self.local_store.get_user(clean_email)

        resp = self.users_table.get_item(Key={"email": clean_email})
        item = resp.get("Item")
        return _from_decimal(item) if item else None

    def create_user(self, name: str, email: str, password_hash: str) -> bool:
        clean_email = email.lower().strip()
        user_item = {
            "email": clean_email,
            "name": name.strip(),
            "password_hash": password_hash,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }

        if self.mode == "local":
            return self.local_store.create_user(user_item)

        try:
            self.users_table.put_item(
                Item=_to_decimal(user_item),
                ConditionExpression="attribute_not_exists(email)",
            )
            return True
        except ClientError as exc:
            if exc.response["Error"]["Code"] == "ConditionalCheckFailedException":
                return False
            raise

    def subscribe_user_to_sns(self, email: str) -> Dict[str, Any]:
        """Subscribe a newly registered user's email to the Movie Magic SNS topic."""
        if self.mode == "local":
            return {
                "subscribed": True,
                "mode": "local",
                "detail": "SNS email subscription simulated in local mode.",
            }

        if not self.config.SNS_TOPIC_ARN:
            return {
                "subscribed": False,
                "mode": "aws",
                "detail": "SNS_TOPIC_ARN is not configured.",
            }

        try:
            resp = self.sns.subscribe(
                TopicArn=self.config.SNS_TOPIC_ARN,
                Protocol="email",
                Endpoint=email.lower().strip(),
            )
            return {
                "subscribed": True,
                "mode": "aws",
                "subscription_arn": resp.get("SubscriptionArn", "pending confirmation"),
                "detail": "Confirmation email sent by Amazon SNS.",
            }
        except Exception as exc:
            return {
                "subscribed": False,
                "mode": "aws",
                "detail": str(exc),
            }

    # ------------------------------------------------------------------
    # Movies
    # ------------------------------------------------------------------
    def list_movies(self) -> List[Dict[str, Any]]:
        if self.mode == "local":
            movies = self.local_store.list_movies()
        else:
            resp = self.movies_table.scan()
            items = resp.get("Items", [])
            while "LastEvaluatedKey" in resp:
                resp = self.movies_table.scan(ExclusiveStartKey=resp["LastEvaluatedKey"])
                items.extend(resp.get("Items", []))
            movies = [_from_decimal(item) for item in items]

        movies.sort(key=lambda m: m.get("movie_id", ""))
        return movies

    def get_movie(self, movie_id: str) -> Optional[Dict[str, Any]]:
        if self.mode == "local":
            return self.local_store.get_movie(movie_id)

        resp = self.movies_table.get_item(Key={"movie_id": movie_id})
        item = resp.get("Item")
        return _from_decimal(item) if item else None

    def seed_movies_if_empty(self) -> int:
        """Ensure sample movies exist in DynamoDB if the table is empty."""
        if self.mode == "local":
            if not self.local_store.list_movies():
                return self.local_store.seed_movies(SAMPLE_MOVIES)
            return 0

        existing = self.movies_table.scan(Limit=1).get("Items", [])
        if existing:
            return 0

        with self.movies_table.batch_writer() as batch:
            for movie in SAMPLE_MOVIES:
                batch.put_item(Item=_to_decimal(movie))
        return len(SAMPLE_MOVIES)

    # ------------------------------------------------------------------
    # Bookings & Seat Availability
    # ------------------------------------------------------------------
    def get_booked_seats(
        self, movie_id: str, theatre: str, show_date: str, show_time: str
    ) -> List[str]:
        show_key = make_show_key(movie_id, theatre, show_date, show_time)
        if self.mode == "local":
            return self.local_store.get_booked_seats(show_key)

        items = []
        try:
            resp = self.bookings_table.query(
                IndexName="ShowSlotIndex",
                KeyConditionExpression=Key("show_key").eq(show_key),
            )
            items = resp.get("Items", [])
        except ClientError:
            # Fallback to scan if GSI wasn't provisioned yet
            from boto3.dynamodb.conditions import Attr
            resp = self.bookings_table.scan(
                FilterExpression=Attr("show_key").eq(show_key)
            )
            items = resp.get("Items", [])

        booked = set()
        for item in items:
            if item.get("status") == "CONFIRMED":
                booked.update(item.get("seats", []))
        return sorted(booked)

    def create_booking(self, booking_data: Dict[str, Any]) -> Dict[str, Any]:
        show_key = make_show_key(
            booking_data["movie_id"],
            booking_data["theatre"],
            booking_data["show_date"],
            booking_data["show_time"],
        )
        booking_item = dict(booking_data)
        booking_item["show_key"] = show_key
        booking_item["status"] = "CONFIRMED"
        booking_item["created_at"] = datetime.now(timezone.utc).isoformat()

        if self.mode == "local":
            return self.local_store.create_booking(booking_item)

        # Verify seats are still free before writing
        already_booked = set(
            self.get_booked_seats(
                booking_data["movie_id"],
                booking_data["theatre"],
                booking_data["show_date"],
                booking_data["show_time"],
            )
        )
        overlap = set(booking_data["seats"]).intersection(already_booked)
        if overlap:
            raise ValueError(
                "Seats already booked: {}".format(", ".join(sorted(overlap)))
            )

        self.bookings_table.put_item(
            Item=_to_decimal(booking_item),
            ConditionExpression="attribute_not_exists(booking_id)",
        )
        return booking_item

    def get_booking(self, booking_id: str) -> Optional[Dict[str, Any]]:
        if self.mode == "local":
            return self.local_store.get_booking(booking_id)

        resp = self.bookings_table.get_item(Key={"booking_id": booking_id})
        item = resp.get("Item")
        return _from_decimal(item) if item else None

    def get_user_bookings(self, email: str) -> List[Dict[str, Any]]:
        clean_email = email.lower().strip()
        if self.mode == "local":
            return self.local_store.get_user_bookings(clean_email)

        try:
            resp = self.bookings_table.query(
                IndexName="UserEmailIndex",
                KeyConditionExpression=Key("user_email").eq(clean_email),
                ScanIndexForward=False,
            )
            items = resp.get("Items", [])
        except ClientError:
            from boto3.dynamodb.conditions import Attr
            resp = self.bookings_table.scan(
                FilterExpression=Attr("user_email").eq(clean_email)
            )
            items = resp.get("Items", [])

        bookings = [_from_decimal(item) for item in items]
        bookings.sort(key=lambda b: b.get("created_at", ""), reverse=True)
        return bookings

    # ------------------------------------------------------------------
    # Amazon SNS Confirmation Emails
    # ------------------------------------------------------------------
    def send_booking_confirmation_email(self, booking: Dict[str, Any]) -> Dict[str, Any]:
        subject = "Movie Magic Booking Confirmed - {}".format(booking["booking_id"])
        seats_str = ", ".join(booking.get("seats", []))
        message = (
            "Hello {user_name},\n\n"
            "Thank you for booking with Movie Magic! Your tickets are confirmed.\n\n"
            "----------------------------------------\n"
            "BOOKING CONFIRMATION\n"
            "----------------------------------------\n"
            "Booking ID   : {booking_id}\n"
            "Movie        : {movie_title}\n"
            "Theatre      : {theatre}\n"
            "Date         : {show_date}\n"
            "Show Time    : {show_time}\n"
            "Seats        : {seats}\n"
            "Tickets      : {ticket_count}\n"
            "Total Paid   : ${total_price:.2f}\n"
            "Status       : {status}\n"
            "----------------------------------------\n\n"
            "Please arrive 15 minutes before showtime and present your Booking ID at the kiosk.\n\n"
            "Enjoy the show!\n"
            "Movie Magic Cinema Team\n"
        ).format(
            user_name=booking.get("user_name", "Movie Lover"),
            booking_id=booking["booking_id"],
            movie_title=booking["movie_title"],
            theatre=booking["theatre"],
            show_date=booking["show_date"],
            show_time=booking["show_time"],
            seats=seats_str,
            ticket_count=len(booking.get("seats", [])),
            total_price=float(booking.get("total_price", 0)),
            status=booking.get("status", "CONFIRMED"),
        )

        if self.mode == "local":
            return self.local_store.log_sns_email(
                subject, message, booking.get("user_email", "")
            )

        if not self.config.SNS_TOPIC_ARN:
            return {
                "sent": False,
                "mode": "aws",
                "detail": "SNS_TOPIC_ARN not set; booking saved in DynamoDB without SNS email.",
            }

        try:
            resp = self.sns.publish(
                TopicArn=self.config.SNS_TOPIC_ARN,
                Subject=subject[:100],
                Message=message,
                MessageAttributes={
                    "user_email": {
                        "DataType": "String",
                        "StringValue": booking.get("user_email", ""),
                    },
                    "booking_id": {
                        "DataType": "String",
                        "StringValue": booking["booking_id"],
                    },
                },
            )
            return {
                "sent": True,
                "mode": "aws",
                "message_id": resp.get("MessageId"),
                "detail": "Booking confirmation published to Amazon SNS.",
            }
        except (ClientError, NoCredentialsError, Exception) as exc:
            return {
                "sent": False,
                "mode": "aws",
                "detail": "SNS publish warning: {}".format(exc),
            }

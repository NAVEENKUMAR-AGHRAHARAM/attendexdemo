"""
Notification Service — Kafka Consumer
Listens to all 8 event topics and dispatches notifications via FCM, email, SMS.
"""
import asyncio
import json
import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Optional

import httpx
from aiokafka import AIOKafkaConsumer
import structlog

logger = structlog.get_logger()

KAFKA_BOOTSTRAP = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "kafka1:9092,kafka2:9093,kafka3:9094")
FCM_SERVICE_ACCOUNT = os.getenv("FCM_SERVICE_ACCOUNT_JSON", "/app/secrets/firebase-service-account.json")
SMTP_HOST = os.getenv("SMTP_HOST", "mailhog")
SMTP_PORT = int(os.getenv("SMTP_PORT", "1025"))
SMTP_FROM = os.getenv("SMTP_FROM", "noreply@attendx.local")

TOPICS = [
    "employee.created",
    "attendance.checked_in",
    "attendance.exception",
    "performance.review_submitted",
    "performance.goal_completed",
    "leave.requested",
    "leave.approved",
    "leave.rejected",
    "recognition.created",
]


class NotificationDispatcher:
    """Handles notification dispatch via FCM and email."""

    async def send_email(
        self,
        to_email: str,
        subject: str,
        body: str,
        html: bool = False,
    ) -> bool:
        """Send email via SMTP."""
        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = SMTP_FROM
            msg["To"] = to_email
            mime_type = "html" if html else "plain"
            msg.attach(MIMEText(body, mime_type))

            smtp_user = os.getenv("SMTP_USER", "")
            smtp_pass = os.getenv("SMTP_PASSWORD", "")
            tls = os.getenv("SMTP_TLS", "false").lower() == "true"

            with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
                if tls:
                    server.starttls()
                if smtp_user:
                    server.login(smtp_user, smtp_pass)
                server.send_message(msg)

            logger.info("Email sent", to=to_email, subject=subject)
            return True
        except Exception as e:
            logger.error("Email send failed", to=to_email, error=str(e))
            return False

    async def send_push(
        self,
        device_token: str,
        title: str,
        body: str,
        data: Optional[dict] = None,
    ) -> bool:
        """Send push notification via Firebase Cloud Messaging."""
        try:
            import firebase_admin
            from firebase_admin import credentials, messaging

            if not firebase_admin._apps:
                cred = credentials.Certificate(FCM_SERVICE_ACCOUNT)
                firebase_admin.initialize_app(cred)

            message = messaging.Message(
                notification=messaging.Notification(title=title, body=body),
                data={k: str(v) for k, v in (data or {}).items()},
                token=device_token,
            )
            response = messaging.send(message)
            logger.info("Push notification sent", message_id=response)
            return True
        except Exception as e:
            logger.warning("FCM push failed", error=str(e))
            return False


class KafkaNotificationConsumer:
    """Kafka consumer that processes notification events."""

    def __init__(self):
        self.dispatcher = NotificationDispatcher()
        self.consumer: Optional[AIOKafkaConsumer] = None

    async def start(self):
        self.consumer = AIOKafkaConsumer(
            *TOPICS,
            bootstrap_servers=KAFKA_BOOTSTRAP,
            group_id="notification-service",
            auto_offset_reset="earliest",
            value_deserializer=lambda m: json.loads(m.decode("utf-8")),
            enable_auto_commit=True,
        )
        await self.consumer.start()
        logger.info("Kafka consumer started", topics=TOPICS)

    async def stop(self):
        if self.consumer:
            await self.consumer.stop()

    async def consume_loop(self):
        """Main event consumption loop."""
        async for msg in self.consumer:
            try:
                event = msg.value
                event_type = event.get("event_type")
                payload = event.get("payload", {})
                logger.info("Processing event", event_type=event_type)
                await self._handle_event(event_type, payload)
            except Exception as e:
                logger.error("Event processing error", error=str(e))

    async def _handle_event(self, event_type: str, payload: dict):
        """Route event to the correct handler."""
        handlers = {
            "employee.created": self._handle_employee_created,
            "attendance.checked_in": self._handle_attendance_checked_in,
            "attendance.exception": self._handle_attendance_exception,
            "performance.review_submitted": self._handle_review_submitted,
            "leave.requested": self._handle_leave_requested,
            "leave.approved": self._handle_leave_approved,
            "leave.rejected": self._handle_leave_rejected,
            "recognition.created": self._handle_recognition_created,
        }
        handler = handlers.get(event_type)
        if handler:
            await handler(payload)

    async def _handle_employee_created(self, payload: dict):
        """Send welcome email to new employee."""
        email = payload.get("email")
        first_name = payload.get("first_name", "Employee")
        if email:
            subject = "Welcome to AttendX — Your account is ready"
            body = f"""
            <h2>Welcome to AttendX, {first_name}!</h2>
            <p>Your account has been created. Please check your email for login credentials.</p>
            <p>Download the AttendX mobile app to get started.</p>
            """
            await self.dispatcher.send_email(email, subject, body, html=True)

    async def _handle_attendance_checked_in(self, payload: dict):
        """Send check-in confirmation push to employee."""
        employee_id = payload.get("employee_id")
        check_in_time = payload.get("check_in", "")[:16]
        mode = payload.get("verification_type", "")
        status = payload.get("attendance_status", "PRESENT")

        # In production: look up device token from DB
        device_token = await self._get_device_token(employee_id)
        if device_token:
            await self.dispatcher.send_push(
                device_token=device_token,
                title="✅ Check-in Confirmed",
                body=f"Checked in at {check_in_time} via {mode}. Status: {status}",
                data={"type": "ATTENDANCE_CHECKIN", "employee_id": employee_id},
            )

    async def _handle_attendance_exception(self, payload: dict):
        """Alert manager about attendance exception (LATE, ABSENT)."""
        employee_id = payload.get("employee_id")
        exception_type = payload.get("exception_type", "LATE")

        manager_device_token = await self._get_manager_device_token(employee_id)
        if manager_device_token:
            await self.dispatcher.send_push(
                device_token=manager_device_token,
                title=f"⚠️ Attendance Exception: {exception_type}",
                body=f"Employee attendance exception: {exception_type}",
                data={"type": "ATTENDANCE_EXCEPTION", "employee_id": employee_id},
            )

    async def _handle_review_submitted(self, payload: dict):
        """Notify employee that their performance review was submitted."""
        employee_id = payload.get("employee_id")
        reviewer_name = payload.get("reviewer_name", "Your manager")
        score = payload.get("score", "")

        device_token = await self._get_device_token(employee_id)
        if device_token:
            await self.dispatcher.send_push(
                device_token=device_token,
                title="📊 Performance Review Submitted",
                body=f"{reviewer_name} has submitted your performance review.",
                data={"type": "REVIEW_SUBMITTED", "score": str(score)},
            )

    async def _handle_leave_requested(self, payload: dict):
        """Notify manager about pending leave request."""
        employee_id = payload.get("employee_id")
        from_date = payload.get("from_date", "")
        leave_type = payload.get("leave_type_name", "Leave")

        manager_token = await self._get_manager_device_token(employee_id)
        if manager_token:
            await self.dispatcher.send_push(
                device_token=manager_token,
                title="📋 Leave Request Pending",
                body=f"Employee has requested {leave_type} from {from_date}. Please review.",
                data={"type": "LEAVE_REQUESTED"},
            )

    async def _handle_leave_approved(self, payload: dict):
        """Notify employee that leave was approved."""
        employee_id = payload.get("employee_id")
        device_token = await self._get_device_token(employee_id)
        if device_token:
            await self.dispatcher.send_push(
                device_token=device_token,
                title="✅ Leave Approved",
                body="Your leave request has been approved.",
                data={"type": "LEAVE_APPROVED"},
            )

    async def _handle_leave_rejected(self, payload: dict):
        """Notify employee that leave was rejected."""
        employee_id = payload.get("employee_id")
        reason = payload.get("rejection_reason", "")
        device_token = await self._get_device_token(employee_id)
        if device_token:
            await self.dispatcher.send_push(
                device_token=device_token,
                title="❌ Leave Request Rejected",
                body=f"Your leave request was rejected. Reason: {reason}",
                data={"type": "LEAVE_REJECTED"},
            )

    async def _handle_recognition_created(self, payload: dict):
        """Notify employee about received recognition."""
        receiver_id = payload.get("receiver_employee_id")
        giver_name = payload.get("giver_name", "A colleague")
        category = payload.get("category_name", "Recognition")
        points = payload.get("points", 0)

        device_token = await self._get_device_token(receiver_id)
        if device_token:
            await self.dispatcher.send_push(
                device_token=device_token,
                title=f"🏆 {giver_name} recognized you!",
                body=f"You received {points} points for {category}!",
                data={"type": "RECOGNITION", "points": str(points)},
            )

    async def _get_device_token(self, employee_id: str) -> Optional[str]:
        """Look up FCM device token from push_notification table."""
        # In production, query DB for latest device token
        # For now, return None (graceful no-op if token unavailable)
        return None

    async def _get_manager_device_token(self, employee_id: str) -> Optional[str]:
        """Look up manager's FCM device token."""
        return None

"""
AttendX Shared Kafka Producer
Publishes domain events to Kafka topics.
"""
import json
import os
from typing import Any, Dict, Optional
from datetime import datetime, timezone
import uuid

from aiokafka import AIOKafkaProducer
import structlog

logger = structlog.get_logger()

KAFKA_BOOTSTRAP_SERVERS = os.getenv(
    "KAFKA_BOOTSTRAP_SERVERS", "kafka1:9092,kafka2:9093,kafka3:9094"
)

# Topic definitions — every topic the platform uses
TOPICS = {
    # Employee
    "employee.created": "employee.created",
    "employee.updated": "employee.updated",
    "employee.deactivated": "employee.deactivated",
    # Attendance
    "attendance.checked_in": "attendance.checked_in",
    "attendance.checked_out": "attendance.checked_out",
    "attendance.exception": "attendance.exception",
    "attendance.correction_requested": "attendance.correction_requested",
    # Performance
    "performance.goal_completed": "performance.goal_completed",
    "performance.review_submitted": "performance.review_submitted",
    # Leave
    "leave.requested": "leave.requested",
    "leave.approved": "leave.approved",
    "leave.rejected": "leave.rejected",
    "leave.cancelled": "leave.cancelled",
    # Recognition
    "recognition.created": "recognition.created",
    # Notifications (internal)
    "notification.send": "notification.send",
}

_producer: Optional[AIOKafkaProducer] = None


async def get_producer() -> AIOKafkaProducer:
    """Get or create the singleton Kafka producer."""
    global _producer
    if _producer is None:
        _producer = AIOKafkaProducer(
            bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
            value_serializer=lambda v: json.dumps(v, default=str).encode("utf-8"),
            key_serializer=lambda k: k.encode("utf-8") if k else None,
            acks="all",  # Wait for all ISR acknowledgment
            compression_type="gzip",
            max_batch_size=16384,
            linger_ms=10,
        )
        await _producer.start()
        logger.info("Kafka producer started", bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS)
    return _producer


async def stop_producer():
    global _producer
    if _producer:
        await _producer.stop()
        _producer = None


async def publish_event(
    topic: str,
    event_type: str,
    payload: Dict[str, Any],
    key: Optional[str] = None,
    tenant_id: Optional[str] = None,
    organization_id: Optional[str] = None,
):
    """
    Publish a domain event to Kafka.

    Args:
        topic: Kafka topic name
        event_type: Event type identifier (e.g., 'employee.created')
        payload: Event data dictionary
        key: Optional Kafka partition key (e.g., employee_id)
        tenant_id: Tenant context for multi-tenancy
        organization_id: Organization context
    """
    producer = await get_producer()

    envelope = {
        "event_id": str(uuid.uuid4()),
        "event_type": event_type,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "tenant_id": tenant_id,
        "organization_id": organization_id,
        "payload": payload,
    }

    try:
        await producer.send_and_wait(
            topic,
            value=envelope,
            key=key,
        )
        logger.info(
            "Event published",
            topic=topic,
            event_type=event_type,
            key=key,
        )
    except Exception as e:
        logger.error(
            "Failed to publish event",
            topic=topic,
            event_type=event_type,
            error=str(e),
        )
        raise


# Convenience event publishers

async def publish_employee_created(employee_data: Dict, tenant_id: str, org_id: str):
    await publish_event(
        topic=TOPICS["employee.created"],
        event_type="employee.created",
        payload=employee_data,
        key=employee_data.get("employee_id"),
        tenant_id=tenant_id,
        organization_id=org_id,
    )


async def publish_employee_updated(employee_id: str, changes: Dict, tenant_id: str, org_id: str):
    await publish_event(
        topic=TOPICS["employee.updated"],
        event_type="employee.updated",
        payload={"employee_id": employee_id, "changes": changes},
        key=employee_id,
        tenant_id=tenant_id,
        organization_id=org_id,
    )


async def publish_attendance_checked_in(attendance_data: Dict, tenant_id: str, org_id: str):
    await publish_event(
        topic=TOPICS["attendance.checked_in"],
        event_type="attendance.checked_in",
        payload=attendance_data,
        key=attendance_data.get("employee_id"),
        tenant_id=tenant_id,
        organization_id=org_id,
    )


async def publish_attendance_exception(exception_data: Dict, tenant_id: str, org_id: str):
    await publish_event(
        topic=TOPICS["attendance.exception"],
        event_type="attendance.exception",
        payload=exception_data,
        key=exception_data.get("employee_id"),
        tenant_id=tenant_id,
        organization_id=org_id,
    )


async def publish_leave_requested(leave_data: Dict, tenant_id: str, org_id: str):
    await publish_event(
        topic=TOPICS["leave.requested"],
        event_type="leave.requested",
        payload=leave_data,
        key=leave_data.get("employee_id"),
        tenant_id=tenant_id,
        organization_id=org_id,
    )


async def publish_leave_approved(leave_data: Dict, tenant_id: str, org_id: str):
    await publish_event(
        topic=TOPICS["leave.approved"],
        event_type="leave.approved",
        payload=leave_data,
        key=leave_data.get("employee_id"),
        tenant_id=tenant_id,
        organization_id=org_id,
    )


async def publish_recognition_created(recognition_data: Dict, tenant_id: str, org_id: str):
    await publish_event(
        topic=TOPICS["recognition.created"],
        event_type="recognition.created",
        payload=recognition_data,
        key=recognition_data.get("receiver_employee_id"),
        tenant_id=tenant_id,
        organization_id=org_id,
    )


async def publish_review_submitted(review_data: Dict, tenant_id: str, org_id: str):
    await publish_event(
        topic=TOPICS["performance.review_submitted"],
        event_type="performance.review_submitted",
        payload=review_data,
        key=review_data.get("employee_id"),
        tenant_id=tenant_id,
        organization_id=org_id,
    )

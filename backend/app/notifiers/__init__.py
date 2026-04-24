"""Notification adapters (in-app, email, telegram, sms-stub) + dispatcher."""
from app.notifiers.base import Notifier, NotificationPayload
from app.notifiers.dispatcher import dispatch_alert

__all__ = ["Notifier", "NotificationPayload", "dispatch_alert"]

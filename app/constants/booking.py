from enum import Enum


class BookingStatus(str, Enum):
    Pending = "Pending"
    Confirmed = "Confirmed"
    Rejected = "Rejected"
    Cancelled = "Cancelled"
    Completed = "Completed"

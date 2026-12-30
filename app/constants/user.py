from enum import Enum


class UserRole(str, Enum):
    Admin = "Admin"
    Provider = "Provider"
    Customer = "Customer"

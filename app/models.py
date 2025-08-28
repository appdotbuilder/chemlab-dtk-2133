from sqlmodel import SQLModel, Field, Relationship, JSON, Column
from datetime import datetime
from typing import Optional, List, Dict, Any
from enum import Enum
import uuid


# Enums
class UserRole(str, Enum):
    ADMIN = "admin"
    KEPALA_LAB = "kepala_lab"
    LABORAN = "laboran"
    DOSEN = "dosen"
    MAHASISWA = "mahasiswa"


class LoanStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    HEAD_APPROVAL_NEEDED = "head_approval_needed"
    HEAD_APPROVED = "head_approved"
    REJECTED = "rejected"
    IN_USE = "in_use"
    RETURNED = "returned"
    OVERDUE = "overdue"


class EquipmentStatus(str, Enum):
    AVAILABLE = "available"
    IN_USE = "in_use"
    MAINTENANCE = "maintenance"
    DAMAGED = "damaged"
    RETIRED = "retired"


class MaintenanceType(str, Enum):
    SCHEDULED = "scheduled"
    REPAIR = "repair"
    CALIBRATION = "calibration"
    CLEANING = "cleaning"


class NotificationType(str, Enum):
    REGISTRATION_PENDING = "registration_pending"
    REGISTRATION_VERIFIED = "registration_verified"
    LOAN_REQUESTED = "loan_requested"
    LOAN_APPROVED = "loan_approved"
    LOAN_HEAD_APPROVED = "loan_head_approved"
    LOAN_REJECTED = "loan_rejected"
    LOAN_DUE = "loan_due"
    LOAN_OVERDUE = "loan_overdue"
    PASSWORD_RESET = "password_reset"
    EQUIPMENT_MAINTENANCE = "equipment_maintenance"


# Persistent models (stored in database)
class User(SQLModel, table=True):
    __tablename__ = "users"  # type: ignore[assignment]

    id: Optional[str] = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    name: str = Field(max_length=100)
    email: str = Field(unique=True, max_length=255)
    role: UserRole = Field(default=UserRole.MAHASISWA)
    password_hash: str = Field(max_length=255)
    is_active: bool = Field(default=True)
    is_verified: bool = Field(default=False)
    npm: Optional[str] = Field(default=None, max_length=20)  # Nomor Pokok Mahasiswa
    nip: Optional[str] = Field(default=None, max_length=20)  # Nomor Induk Pegawai
    phone: Optional[str] = Field(default=None, max_length=20)
    lab_id: Optional[str] = Field(default=None, foreign_key="labs.id")
    must_change_password: bool = Field(default=False)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    lab: Optional["Lab"] = Relationship(back_populates="users")
    loans_requested: List["Loan"] = Relationship(
        back_populates="requestor", sa_relationship_kwargs={"foreign_keys": "[Loan.requestor_id]"}
    )
    loans_approved: List["Loan"] = Relationship(
        back_populates="approved_by", sa_relationship_kwargs={"foreign_keys": "[Loan.approved_by_id]"}
    )
    loans_head_approved: List["Loan"] = Relationship(
        back_populates="head_approved_by", sa_relationship_kwargs={"foreign_keys": "[Loan.head_approved_by_id]"}
    )
    notifications: List["Notification"] = Relationship(back_populates="user")
    audit_logs: List["AuditLog"] = Relationship(back_populates="user")
    training_certificates: List["TrainingCertificate"] = Relationship(back_populates="user")


class Lab(SQLModel, table=True):
    __tablename__ = "labs"  # type: ignore[assignment]

    id: Optional[str] = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    name: str = Field(max_length=100)
    code: str = Field(unique=True, max_length=20)
    description: str = Field(default="", max_length=500)
    location: str = Field(max_length=200)
    capacity: int = Field(default=0)
    operating_hours: str = Field(default="", max_length=100)  # e.g., "08:00-17:00"
    contact_phone: Optional[str] = Field(default=None, max_length=20)
    contact_email: Optional[str] = Field(default=None, max_length=255)
    kepala_lab_id: Optional[str] = Field(default=None, foreign_key="users.id")
    image_url: Optional[str] = Field(default=None, max_length=500)
    documents: Dict[str, Any] = Field(default={}, sa_column=Column(JSON))  # SOPs, rules PDFs
    is_active: bool = Field(default=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    users: List[User] = Relationship(back_populates="lab")
    equipment: List["Equipment"] = Relationship(back_populates="lab")
    kepala_lab: Optional[User] = Relationship(sa_relationship_kwargs={"foreign_keys": "[Lab.kepala_lab_id]"})


class Equipment(SQLModel, table=True):
    __tablename__ = "equipment"  # type: ignore[assignment]

    id: Optional[str] = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    name: str = Field(max_length=200)
    code: str = Field(unique=True, max_length=50)
    description: str = Field(default="", max_length=1000)
    lab_id: str = Field(foreign_key="labs.id")
    category: str = Field(max_length=100)
    brand: Optional[str] = Field(default=None, max_length=100)
    model: Optional[str] = Field(default=None, max_length=100)
    serial_number: Optional[str] = Field(default=None, max_length=100)
    purchase_date: Optional[datetime] = Field(default=None)
    purchase_price: Optional[float] = Field(default=None)
    status: EquipmentStatus = Field(default=EquipmentStatus.AVAILABLE)
    specifications: Dict[str, Any] = Field(default={}, sa_column=Column(JSON))
    image_url: Optional[str] = Field(default=None, max_length=500)
    image_gallery: List[str] = Field(default=[], sa_column=Column(JSON))
    manual_url: Optional[str] = Field(default=None, max_length=500)  # PDF manual
    needs_head_approval: bool = Field(default=False)
    qr_code_url: Optional[str] = Field(default=None, max_length=500)
    is_active: bool = Field(default=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    lab: Lab = Relationship(back_populates="equipment")
    loans: List["Loan"] = Relationship(back_populates="equipment")
    maintenance_records: List["Maintenance"] = Relationship(back_populates="equipment")


class Loan(SQLModel, table=True):
    __tablename__ = "loans"  # type: ignore[assignment]

    id: Optional[str] = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    equipment_id: str = Field(foreign_key="equipment.id")
    requestor_id: str = Field(foreign_key="users.id")
    start_time: datetime
    end_time: datetime
    purpose: str = Field(max_length=500)
    course: Optional[str] = Field(default=None, max_length=100)
    project: Optional[str] = Field(default=None, max_length=200)
    supervisor: Optional[str] = Field(default=None, max_length=100)
    jsa_file_url: str = Field(max_length=500)  # Mandatory JSA PDF
    status: LoanStatus = Field(default=LoanStatus.PENDING)
    approved_by_id: Optional[str] = Field(default=None, foreign_key="users.id")
    approved_at: Optional[datetime] = Field(default=None)
    approval_notes: Optional[str] = Field(default=None, max_length=500)
    head_approved_by_id: Optional[str] = Field(default=None, foreign_key="users.id")
    head_approved_at: Optional[datetime] = Field(default=None)
    head_approval_notes: Optional[str] = Field(default=None, max_length=500)
    rejection_reason: Optional[str] = Field(default=None, max_length=500)
    checkout_time: Optional[datetime] = Field(default=None)
    checkout_condition: Optional[str] = Field(default=None, max_length=500)
    checkout_photos: List[str] = Field(default=[], sa_column=Column(JSON))
    checkin_time: Optional[datetime] = Field(default=None)
    checkin_condition: Optional[str] = Field(default=None, max_length=500)
    checkin_photos: List[str] = Field(default=[], sa_column=Column(JSON))
    damage_report: Optional[str] = Field(default=None, max_length=1000)
    damage_cost: Optional[float] = Field(default=None)
    is_late: bool = Field(default=False)
    late_return_notes: Optional[str] = Field(default=None, max_length=500)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    equipment: Equipment = Relationship(back_populates="loans")
    requestor: User = Relationship(
        back_populates="loans_requested", sa_relationship_kwargs={"foreign_keys": "[Loan.requestor_id]"}
    )
    approved_by: Optional[User] = Relationship(
        back_populates="loans_approved", sa_relationship_kwargs={"foreign_keys": "[Loan.approved_by_id]"}
    )
    head_approved_by: Optional[User] = Relationship(
        back_populates="loans_head_approved", sa_relationship_kwargs={"foreign_keys": "[Loan.head_approved_by_id]"}
    )


class Maintenance(SQLModel, table=True):
    __tablename__ = "maintenance"  # type: ignore[assignment]

    id: Optional[str] = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    equipment_id: str = Field(foreign_key="equipment.id")
    maintenance_type: MaintenanceType
    scheduled_date: datetime
    completed_date: Optional[datetime] = Field(default=None)
    performed_by: str = Field(max_length=100)
    description: str = Field(max_length=1000)
    notes: Optional[str] = Field(default=None, max_length=1000)
    cost: Optional[float] = Field(default=None)
    parts_replaced: List[str] = Field(default=[], sa_column=Column(JSON))
    next_maintenance_date: Optional[datetime] = Field(default=None)
    is_completed: bool = Field(default=False)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    equipment: Equipment = Relationship(back_populates="maintenance_records")


class Notification(SQLModel, table=True):
    __tablename__ = "notifications"  # type: ignore[assignment]

    id: Optional[str] = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    user_id: str = Field(foreign_key="users.id")
    notification_type: NotificationType
    title: str = Field(max_length=200)
    message: str = Field(max_length=1000)
    data: Dict[str, Any] = Field(default={}, sa_column=Column(JSON))  # Additional context data
    is_read: bool = Field(default=False)
    read_at: Optional[datetime] = Field(default=None)
    created_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    user: User = Relationship(back_populates="notifications")


class AuditLog(SQLModel, table=True):
    __tablename__ = "audit_logs"  # type: ignore[assignment]

    id: Optional[str] = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    user_id: Optional[str] = Field(default=None, foreign_key="users.id")
    action: str = Field(max_length=100)
    entity_type: str = Field(max_length=50)  # table name
    entity_id: Optional[str] = Field(default=None)
    changes: Dict[str, Any] = Field(default={}, sa_column=Column(JSON))
    ip_address: Optional[str] = Field(default=None, max_length=45)
    user_agent: Optional[str] = Field(default=None, max_length=500)
    created_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    user: Optional[User] = Relationship(back_populates="audit_logs")


class Settings(SQLModel, table=True):
    __tablename__ = "settings"  # type: ignore[assignment]

    id: Optional[str] = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    key: str = Field(unique=True, max_length=100)
    value: str = Field(max_length=10000)  # For Markdown content
    description: Optional[str] = Field(default=None, max_length=500)
    is_public: bool = Field(default=False)  # Public settings can be accessed without auth
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class TrainingCertificate(SQLModel, table=True):
    __tablename__ = "training_certificates"  # type: ignore[assignment]

    id: Optional[str] = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    user_id: str = Field(foreign_key="users.id")
    equipment_id: Optional[str] = Field(default=None, foreign_key="equipment.id")
    lab_id: Optional[str] = Field(default=None, foreign_key="labs.id")
    certificate_name: str = Field(max_length=200)
    training_provider: str = Field(max_length=200)
    issue_date: datetime
    expiry_date: Optional[datetime] = Field(default=None)
    certificate_url: Optional[str] = Field(default=None, max_length=500)
    is_valid: bool = Field(default=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    user: User = Relationship(back_populates="training_certificates")
    equipment: Optional[Equipment] = Relationship(
        sa_relationship_kwargs={"foreign_keys": "[TrainingCertificate.equipment_id]"}
    )
    lab: Optional[Lab] = Relationship(sa_relationship_kwargs={"foreign_keys": "[TrainingCertificate.lab_id]"})


# Non-persistent schemas (for validation, forms, API requests/responses)
class UserCreate(SQLModel, table=False):
    name: str = Field(max_length=100)
    email: str = Field(max_length=255)
    role: UserRole = Field(default=UserRole.MAHASISWA)
    npm: Optional[str] = Field(default=None, max_length=20)
    nip: Optional[str] = Field(default=None, max_length=20)
    phone: Optional[str] = Field(default=None, max_length=20)
    lab_id: Optional[str] = Field(default=None)


class UserRegisterStudent(SQLModel, table=False):
    name: str = Field(max_length=100)
    email: str = Field(max_length=255)
    password: str = Field(min_length=8, max_length=100)
    npm: str = Field(max_length=20)
    phone: Optional[str] = Field(default=None, max_length=20)


class UserUpdate(SQLModel, table=False):
    name: Optional[str] = Field(default=None, max_length=100)
    phone: Optional[str] = Field(default=None, max_length=20)
    lab_id: Optional[str] = Field(default=None)


class UserLogin(SQLModel, table=False):
    email: str = Field(max_length=255)
    password: str = Field(min_length=1, max_length=100)


class UserPasswordReset(SQLModel, table=False):
    user_id: str
    new_password: str = Field(min_length=8, max_length=100)


class LabCreate(SQLModel, table=False):
    name: str = Field(max_length=100)
    code: str = Field(max_length=20)
    description: str = Field(default="", max_length=500)
    location: str = Field(max_length=200)
    capacity: int = Field(default=0)
    operating_hours: str = Field(default="", max_length=100)
    contact_phone: Optional[str] = Field(default=None, max_length=20)
    contact_email: Optional[str] = Field(default=None, max_length=255)
    kepala_lab_id: Optional[str] = Field(default=None)


class LabUpdate(SQLModel, table=False):
    name: Optional[str] = Field(default=None, max_length=100)
    description: Optional[str] = Field(default=None, max_length=500)
    location: Optional[str] = Field(default=None, max_length=200)
    capacity: Optional[int] = Field(default=None)
    operating_hours: Optional[str] = Field(default=None, max_length=100)
    contact_phone: Optional[str] = Field(default=None, max_length=20)
    contact_email: Optional[str] = Field(default=None, max_length=255)
    kepala_lab_id: Optional[str] = Field(default=None)


class EquipmentCreate(SQLModel, table=False):
    name: str = Field(max_length=200)
    code: str = Field(max_length=50)
    description: str = Field(default="", max_length=1000)
    lab_id: str
    category: str = Field(max_length=100)
    brand: Optional[str] = Field(default=None, max_length=100)
    model: Optional[str] = Field(default=None, max_length=100)
    serial_number: Optional[str] = Field(default=None, max_length=100)
    purchase_date: Optional[datetime] = Field(default=None)
    purchase_price: Optional[float] = Field(default=None)
    specifications: Dict[str, Any] = Field(default={})
    needs_head_approval: bool = Field(default=False)


class EquipmentUpdate(SQLModel, table=False):
    name: Optional[str] = Field(default=None, max_length=200)
    description: Optional[str] = Field(default=None, max_length=1000)
    category: Optional[str] = Field(default=None, max_length=100)
    brand: Optional[str] = Field(default=None, max_length=100)
    model: Optional[str] = Field(default=None, max_length=100)
    serial_number: Optional[str] = Field(default=None, max_length=100)
    purchase_date: Optional[datetime] = Field(default=None)
    purchase_price: Optional[float] = Field(default=None)
    status: Optional[EquipmentStatus] = Field(default=None)
    specifications: Optional[Dict[str, Any]] = Field(default=None)
    needs_head_approval: Optional[bool] = Field(default=None)


class LoanCreate(SQLModel, table=False):
    equipment_id: str
    start_time: datetime
    end_time: datetime
    purpose: str = Field(max_length=500)
    course: Optional[str] = Field(default=None, max_length=100)
    project: Optional[str] = Field(default=None, max_length=200)
    supervisor: Optional[str] = Field(default=None, max_length=100)


class LoanApproval(SQLModel, table=False):
    approval_notes: Optional[str] = Field(default=None, max_length=500)


class LoanRejection(SQLModel, table=False):
    rejection_reason: str = Field(max_length=500)


class LoanCheckout(SQLModel, table=False):
    checkout_condition: str = Field(max_length=500)


class LoanCheckin(SQLModel, table=False):
    checkin_condition: str = Field(max_length=500)
    damage_report: Optional[str] = Field(default=None, max_length=1000)
    damage_cost: Optional[float] = Field(default=None)


class MaintenanceCreate(SQLModel, table=False):
    equipment_id: str
    maintenance_type: MaintenanceType
    scheduled_date: datetime
    performed_by: str = Field(max_length=100)
    description: str = Field(max_length=1000)
    cost: Optional[float] = Field(default=None)
    next_maintenance_date: Optional[datetime] = Field(default=None)


class MaintenanceUpdate(SQLModel, table=False):
    completed_date: Optional[datetime] = Field(default=None)
    notes: Optional[str] = Field(default=None, max_length=1000)
    cost: Optional[float] = Field(default=None)
    parts_replaced: Optional[List[str]] = Field(default=None)
    next_maintenance_date: Optional[datetime] = Field(default=None)
    is_completed: Optional[bool] = Field(default=None)


class NotificationCreate(SQLModel, table=False):
    user_id: str
    notification_type: NotificationType
    title: str = Field(max_length=200)
    message: str = Field(max_length=1000)
    data: Dict[str, Any] = Field(default={})


class SettingsUpdate(SQLModel, table=False):
    value: str = Field(max_length=10000)


class TrainingCertificateCreate(SQLModel, table=False):
    user_id: str
    equipment_id: Optional[str] = Field(default=None)
    lab_id: Optional[str] = Field(default=None)
    certificate_name: str = Field(max_length=200)
    training_provider: str = Field(max_length=200)
    issue_date: datetime
    expiry_date: Optional[datetime] = Field(default=None)


# Response schemas
class UserResponse(SQLModel, table=False):
    id: str
    name: str
    email: str
    role: UserRole
    is_active: bool
    is_verified: bool
    npm: Optional[str] = None
    nip: Optional[str] = None
    phone: Optional[str] = None
    lab_id: Optional[str] = None
    must_change_password: bool
    created_at: str  # ISO format


class LabResponse(SQLModel, table=False):
    id: str
    name: str
    code: str
    description: str
    location: str
    capacity: int
    operating_hours: str
    contact_phone: Optional[str] = None
    contact_email: Optional[str] = None
    kepala_lab_id: Optional[str] = None
    image_url: Optional[str] = None
    is_active: bool
    created_at: str


class EquipmentResponse(SQLModel, table=False):
    id: str
    name: str
    code: str
    description: str
    lab_id: str
    category: str
    brand: Optional[str] = None
    model: Optional[str] = None
    serial_number: Optional[str] = None
    status: EquipmentStatus
    specifications: Dict[str, Any]
    image_url: Optional[str] = None
    manual_url: Optional[str] = None
    needs_head_approval: bool
    qr_code_url: Optional[str] = None
    is_active: bool
    created_at: str


class LoanResponse(SQLModel, table=False):
    id: str
    equipment_id: str
    requestor_id: str
    start_time: str
    end_time: str
    purpose: str
    course: Optional[str] = None
    project: Optional[str] = None
    supervisor: Optional[str] = None
    status: LoanStatus
    approved_by_id: Optional[str] = None
    approved_at: Optional[str] = None
    approval_notes: Optional[str] = None
    head_approved_by_id: Optional[str] = None
    head_approved_at: Optional[str] = None
    rejection_reason: Optional[str] = None
    is_late: bool
    created_at: str


class NotificationResponse(SQLModel, table=False):
    id: str
    notification_type: NotificationType
    title: str
    message: str
    data: Dict[str, Any]
    is_read: bool
    read_at: Optional[str] = None
    created_at: str

#!/usr/bin/env python3
"""
Seed data script for Compliance Operations Platform
Creates 15 realistic Indian clients and 100 mixed compliance tasks
"""

import asyncio
import uuid
from datetime import datetime, timedelta
import random

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from app.models.models import (
    User, UserRole, Client, EntityType,
    ComplianceTask, TaskType, TaskFrequency, TaskPriority, TaskStatus
)
from app.core.security import get_password_hash
from app.core.config import get_settings

settings = get_settings()

# Sample data
INDIAN_CLIENTS = [
    {"company_name": "TechVision Solutions Pvt Ltd", "gstin": "27AABCU9603R1ZM", "pan": "AABCU9603R", "entity_type": EntityType.PVT_LTD, "contact_person": "Raj Sharma", "contact_email": "raj@techvision.in", "contact_phone": "+91 9876543210"},
    {"company_name": "Apex Consultants LLP", "gstin": "29AABCA3456K1ZN", "pan": "AABCA3456K", "entity_type": EntityType.LLP, "contact_person": "Priya Menon", "contact_email": "priya@apexllp.in", "contact_phone": "+91 9876543211"},
    {"company_name": "GreenEarth Industries", "gstin": "19AAHCG5678L1ZY", "pan": "AAHCG5678L", "entity_type": EntityType.PVT_LTD, "contact_person": "Vikram Singh", "contact_email": "vikram@greenearth.com", "contact_phone": "+91 9876543212"},
    {"company_name": "SmartAccounts Partnership", "gstin": "07AAKFS9012M1ZP", "pan": "AAKFS9012M", "entity_type": EntityType.PARTNERSHIP, "contact_person": "Anita Desai", "contact_email": "anita@smartaccounts.in", "contact_phone": "+91 9876543213"},
    {"company_name": "Digital Waves Prop", "gstin": "36AABCD1234N1ZQ", "pan": "AABCD1234N", "entity_type": EntityType.PROP, "contact_person": "Karthik Nair", "contact_email": "karthik@digitalwaves.in", "contact_phone": "+91 9876543214"},
    {"company_name": "Sunrise Exports Pvt Ltd", "gstin": "24AABCS5678R1ZS", "pan": "AABCS5678R", "entity_type": EntityType.PVT_LTD, "contact_person": "Meera Patel", "contact_email": "meera@sunriseexports.com", "contact_phone": "+91 9876543215"},
    {"company_name": "Quantum Tech Solutions", "gstin": "07AABCT1234U1ZT", "pan": "AABCT1234U", "entity_type": EntityType.PVT_LTD, "contact_person": "Sanjay Gupta", "contact_email": "sanjay@quantumtech.in", "contact_phone": "+91 9876543216"},
    {"company_name": "BlueSky Ventures LLP", "gstin": "29AABCD5678V1ZW", "pan": "AABCD5678V", "entity_type": EntityType.LLP, "contact_person": "Rohini Iyer", "contact_email": "rohini@blueskyllp.in", "contact_phone": "+91 9876543217"},
    {"company_name": "Mighty Builders Pvt Ltd", "gstin": "27AABCE9012W1ZX", "pan": "AABCE9012W", "entity_type": EntityType.PVT_LTD, "contact_person": "Arjun Reddy", "contact_email": "arjun@mightybuilders.com", "contact_phone": "+91 9876543218"},
    {"company_name": "Wellness First Healthcare", "gstin": "33AABCF3456Y1ZY", "pan": "AABCF3456Y", "entity_type": EntityType.PVT_LTD, "contact_person": "Dr. Lakshmi", "contact_email": "dr.lakshmi@wellnessfirst.in", "contact_phone": "+91 9876543219"},
    {"company_name": "Global Trade Connect", "gstin": "19AABCG7890A1ZB", "pan": "AABCG7890A", "entity_type": EntityType.PARTNERSHIP, "contact_person": "Naveen Kumar", "contact_email": "naveen@globaltrade.in", "contact_phone": "+91 9876543220"},
    {"company_name": "Prime Logistics Pvt Ltd", "gstin": "27AABCH1234C1ZD", "pan": "AABCH1234C", "entity_type": EntityType.PVT_LTD, "contact_person": "Suresh Babu", "contact_email": "suresh@primelogistics.com", "contact_phone": "+91 9876543221"},
    {"company_name": "Creative Designs Studio", "gstin": "09AABCI5678E1ZF", "pan": "AABCI5678E", "entity_type": EntityType.PROP, "contact_person": "Pooja Sharma", "contact_email": "pooja@creativedesigns.in", "contact_phone": "+91 9876543222"},
    {"company_name": "Financial Hub LLP", "gstin": "29AABCJ9012G1ZH", "pan": "AABCJ9012G", "entity_type": EntityType.LLP, "contact_person": "Rajesh Khanna", "contact_email": "rajesh@financialhubllp.in", "contact_phone": "+91 9876543223"},
    {"company_name": "Urban Infra Developers", "gstin": "24AABCK3456J1ZK", "pan": "AABCK3456J", "entity_type": EntityType.PVT_LTD, "contact_person": "Deepak Agarwal", "contact_email": "deepak@urbaninfra.com", "contact_phone": "+91 9876543224"},
]

TASK_TEMPLATES = {
    TaskType.GST: [
        {"task_name": "GSTR-1 Filing", "description": "Monthly GST outward supplies return"},
        {"task_name": "GSTR-3B Filing", "description": "Monthly GST summary return with tax payment"},
        {"task_name": "GSTR-9 Filing", "description": "Annual GST return"},
        {"task_name": "GSTR-9C Filing", "description": "Reconciliation statement for audits"},
    ],
    TaskType.INCOME_TAX: [
        {"task_name": "TDS Quarterly Return", "description": "Quarterly TDS deposit and return"},
        {"task_name": "Advance Tax Computation", "description": "Calculate and pay advance tax"},
        {"task_name": "Tax Audit Report", "description": "Section 44AB tax audit compliance"},
        {"task_name": "Income Tax Return Filing", "description": "Annual ITR filing"},
    ],
    TaskType.ROC: [
        {"task_name": "AOC-4 Filing", "description": "Financial statements filing"},
        {"task_name": "MGT-7 Filing", "description": "Annual return filing"},
        {"task_name": "DIR-3 KYC", "description": "Director KYC verification"},
        {"task_name": "INC-27 Filing", "description": "Change in capital structure"},
    ],
    TaskType.AUDIT: [
        {"task_name": "Statutory Audit", "description": "Annual statutory audit"},
        {"task_name": "Internal Audit", "description": "Quarterly internal audit"},
        {"task_name": "Tax Audit", "description": "Income tax audit"},
        {"task_name": "GST Audit", "description": "GST compliance audit"},
    ],
}


async def create_seed_data():
    """Create seed data in the database"""
    
    # Create async engine
    engine = create_async_engine(settings.database_url, echo=True)
    async_session_maker = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    
    async with async_session_maker() as session:
        # Check if data already exists
        result = await session.execute(select(User).limit(1))
        if result.scalar_one_or_none():
            print("Data already exists. Skipping seed.")
            return
        
        # Create admin user
        admin = User(
            id=uuid.UUID("00000000-0000-0000-0000-000000000001"),
            email="admin@complianceops.in",
            password_hash=get_password_hash("admin123"),
            full_name="System Admin",
            role=UserRole.ADMIN,
            is_active=True,
        )
        session.add(admin)
        
        # Create staff users
        staff_users = [
            User(
                id=uuid.UUID("00000000-0000-0000-0000-000000000010"),
                email="ca.ramesh@complianceops.in",
                password_hash=get_password_hash("staff123"),
                full_name="Ramesh Kumar CA",
                role=UserRole.STAFF,
                is_active=True,
            ),
            User(
                id=uuid.UUID("00000000-0000-0000-0000-000000000011"),
                email="cs.sneha@complianceops.in",
                password_hash=get_password_hash("staff123"),
                full_name="Sneha Sharma CS",
                role=UserRole.STAFF,
                is_active=True,
            ),
            User(
                id=uuid.UUID("00000000-0000-0000-0000-000000000012"),
                email="accounts.priya@complianceops.in",
                password_hash=get_password_hash("staff123"),
                full_name="Priya Nair",
                role=UserRole.STAFF,
                is_active=True,
            ),
        ]
        for staff in staff_users:
            session.add(staff)
        
        await session.flush()
        
        # Create clients
        clients = []
        for i, client_data in enumerate(INDIAN_CLIENTS):
            client = Client(
                id=uuid.UUID(f"00000000-0000-0000-0001-{i+1:04d}"),
                company_name=client_data["company_name"],
                gstin=client_data["gstin"],
                pan=client_data["pan"],
                entity_type=client_data["entity_type"],
                contact_person=client_data["contact_person"],
                contact_email=client_data["contact_email"],
                contact_phone=client_data["contact_phone"],
                created_by=admin.id,
            )
            session.add(client)
            clients.append(client)
        
        await session.flush()
        
        # Create tasks
        tasks = []
        today = datetime.utcnow()
        
        # Staff user IDs for assignment
        staff_ids = [s.id for s in staff_users]
        
        # Create 100 mixed compliance tasks
        task_id = 1
        for _ in range(100):
            # Random client
            client = random.choice(clients)
            
            # Random task type and template
            task_type = random.choice(list(TASK_TEMPLATES.keys()))
            template = random.choice(TASK_TEMPLATES[task_type])
            
            # Random due date (some past, some future)
            days_offset = random.randint(-60, 60)
            due_date = today + timedelta(days=days_offset)
            
            # Determine status based on due date
            if days_offset < 0:
                # Past due
                if random.random() < 0.7:
                    status = TaskStatus.OVERDUE
                else:
                    status = random.choice([TaskStatus.COMPLETED, TaskStatus.PENDING])
            elif days_offset == 0:
                status = random.choice([TaskStatus.PENDING, TaskStatus.IN_PROGRESS])
            else:
                # Future
                if random.random() < 0.2:
                    status = random.choice([TaskStatus.COMPLETED, TaskStatus.IN_PROGRESS])
                else:
                    status = TaskStatus.PENDING
            
            # Random frequency
            frequency = random.choice(list(TaskFrequency))
            
            # Random priority
            priority = random.choice(list(TaskPriority))
            
            # Random assignment (70% chance of assignment)
            assigned_to = random.choice(staff_ids) if random.random() < 0.7 else None
            
            # Completed_at if status is completed
            completed_at = None
            if status == TaskStatus.COMPLETED:
                completed_at = due_date - timedelta(days=random.randint(1, 7))
            
            task = ComplianceTask(
                id=uuid.UUID(f"00000000-0000-0000-0002-{task_id:04d}"),
                client_id=client.id,
                task_type=task_type,
                task_name=template["task_name"],
                description=template["description"],
                due_date=due_date,
                frequency=frequency,
                priority=priority,
                status=status,
                assigned_to=assigned_to,
                completed_at=completed_at,
            )
            session.add(task)
            tasks.append(task)
            task_id += 1
        
        await session.commit()
        
        print(f"✅ Created 1 admin user (email: admin@complianceops.in, password: admin123)")
        print(f"✅ Created {len(staff_users)} staff users")
        print(f"✅ Created {len(clients)} clients")
        print(f"✅ Created {len(tasks)} compliance tasks")
        print("\n📝 Login credentials:")
        print("   Admin: admin@complianceops.in / admin123")
        print("   Staff: ca.ramesh@complianceops.in / staff123")


if __name__ == "__main__":
    asyncio.run(create_seed_data())

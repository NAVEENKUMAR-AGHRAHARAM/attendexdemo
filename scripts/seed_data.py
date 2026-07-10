"""
Seed Data Script
Populates initial database state (Tenants, Orgs, Policies, Admin User, Shifts).
"""
import asyncio
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

from shared.db.base import Base
from shared.db.models.tenant_org import Tenant, Organization, Branch
from shared.db.models.employee import Employee, Department, Designation
from shared.db.models.attendance import Shift

DATABASE_URL = "postgresql+asyncpg://postgres:postgres@localhost:5432/attendx"

async def seed():
    engine = create_async_engine(DATABASE_URL)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    
    async with async_session() as db:
        # Create tenant
        tenant = Tenant(tenant_name="Default Tenant", domain="attendx.local")
        db.add(tenant)
        await db.flush()
        
        # Create org
        org = Organization(tenant_id=tenant.tenant_id, org_name="Acme Corp", industry="Tech")
        db.add(org)
        await db.flush()

        # Create branch
        branch = Branch(organization_id=org.organization_id, branch_name="HQ - New York")
        db.add(branch)
        await db.flush()

        # Create department
        dept = Department(organization_id=org.organization_id, department_name="Engineering")
        db.add(dept)
        await db.flush()
        
        # Create designation
        desig = Designation(department_id=dept.department_id, title="Software Engineer")
        db.add(desig)
        await db.flush()

        # Create Shift
        shift = Shift(organization_id=org.organization_id, shift_name="Morning Shift", start_time="09:00", end_time="17:00")
        db.add(shift)
        await db.flush()

        # Create Admin Employee
        admin = Employee(
            tenant_id=tenant.tenant_id,
            organization_id=org.organization_id,
            branch_id=branch.branch_id,
            department_id=dept.department_id,
            designation_id=desig.designation_id,
            employee_code="EMP-001",
            first_name="Admin",
            last_name="User",
            email="admin@attendx.local",
            role="SUPER_ADMIN",
            status="ACTIVE",
        )
        db.add(admin)
        await db.commit()
        
        print("Seed data inserted successfully!")

if __name__ == "__main__":
    asyncio.run(seed())

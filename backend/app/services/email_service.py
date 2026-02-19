import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import List, Dict, Any, Optional
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.models.models import ComplianceTask, Client, Reminder

settings = get_settings()


class EmailService:
    def __init__(self, smtp_host: str, smtp_port: int, smtp_user: str, smtp_password: str):
        self.smtp_host = smtp_host
        self.smtp_port = smtp_port
        self.smtp_user = smtp_user
        self.smtp_password = smtp_password
    
    def send_email(
        self,
        to_email: str,
        subject: str,
        body: str,
    ) -> bool:
        """Send an email"""
        try:
            msg = MIMEMultipart()
            msg["From"] = self.smtp_user
            msg["To"] = to_email
            msg["Subject"] = subject
            
            msg.attach(MIMEText(body, "html"))
            
            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                server.starttls()
                server.login(self.smtp_user, self.smtp_password)
                server.send_message(msg)
            
            return True
        except Exception as e:
            print(f"Error sending email: {e}")
            return False
    
    def generate_reminder_email(
        self,
        client: Client,
        task: ComplianceTask,
    ) -> Dict[str, str]:
        """Generate a professional reminder email"""
        subject = f"Reminder: {task.task_name} - Due on {task.due_date.strftime('%d %b %Y')}"
        
        priority_colors = {
            "Low": "#22c55e",
            "Medium": "#eab308",
            "High": "#f97316",
            "Critical": "#ef4444",
        }
        
        body = f"""
        <html>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <div style="background: linear-gradient(135deg, #0ea5e9, #0284c7); color: white; padding: 20px; border-radius: 8px 8px 0 0;">
                    <h2 style="margin: 0;">Compliance Reminder</h2>
                </div>
                <div style="background: #f9fafb; padding: 20px; border: 1px solid #e5e7eb; border-top: none;">
                    <p>Dear {client.contact_person},</p>
                    
                    <p>This is a friendly reminder regarding the following compliance matter:</p>
                    
                    <div style="background: white; padding: 15px; border-radius: 8px; margin: 15px 0; border-left: 4px solid {priority_colors.get(task.priority.value, '#0ea5e9')};">
                        <table style="width: 100%;">
                            <tr>
                                <td style="padding: 5px 0; color: #6b7280;">Company:</td>
                                <td style="font-weight: bold;">{client.company_name}</td>
                            </tr>
                            <tr>
                                <td style="padding: 5px 0; color: #6b7280;">Task:</td>
                                <td style="font-weight: bold;">{task.task_name}</td>
                            </tr>
                            <tr>
                                <td style="padding: 5px 0; color: #6b7280;">Type:</td>
                                <td>{task.task_type.value}</td>
                            </tr>
                            <tr>
                                <td style="padding: 5px 0; color: #6b7280;">Due Date:</td>
                                <td style="color: #dc2626; font-weight: bold;">{task.due_date.strftime('%d %b %Y')}</td>
                            </tr>
                            <tr>
                                <td style="padding: 5px 0; color: #6b7280;">Priority:</td>
                                <td><span style="background: {priority_colors.get(task.priority.value, '#0ea5e9')}; color: white; padding: 2px 8px; border-radius: 4px; font-size: 12px;">{task.priority.value}</span></td>
                            </tr>
                        </table>
                    </div>
                    
                    <p>Please ensure this compliance requirement is addressed on time to avoid penalties.</p>
                    
                    <p style="margin-top: 20px;">
                        <a href="#" style="background: #0ea5e9; color: white; padding: 10px 20px; text-decoration: none; border-radius: 6px;">View Details</a>
                    </p>
                    
                    <hr style="border: none; border-top: 1px solid #e5e7eb; margin: 20px 0;">
                    
                    <p style="color: #6b7280; font-size: 12px;">
                        This is an automated reminder from your Compliance Operations Platform.<br>
                        If you have already completed this task, please ignore this reminder.
                    </p>
                </div>
            </div>
        </body>
        </html>
        """
        
        return {"subject": subject, "body": body}


async def generate_ai_reminder_content(
    task: ComplianceTask,
    client: Client,
) -> str:
    """Use AI to generate a personalized reminder"""
    from app.services.ai_service import ai_service
    
    if not ai_service.client:
        return f"Reminder: {task.task_name} for {client.company_name} is due on {task.due_date.strftime('%d %b %Y')}"
    
    prompt = f"""Generate a professional email reminder for the following compliance task:

Client: {client.company_name}
Contact: {client.contact_person}
Task: {task.task_name}
Type: {task.task_type.value}
Due Date: {task.due_date.strftime('%d %b %Y')}
Priority: {task.priority.value}

Write a polite, professional reminder email. Keep it concise but comprehensive. Include:
1. Subject line
2. Greeting
3. Task details
4. Call to action
5. Professional closing

Format as HTML email template."""
    
    try:
        response = await ai_service.client.chat.completions.create(
            model="llama-3.1-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=500,
        )
        return response.choices[0].message.content
    except Exception:
        return f"Reminder: {task.task_name} for {client.company_name} is due on {task.due_date.strftime('%d %b %Y')}"


async def create_reminder(
    db: AsyncSession,
    task_id: str,
    generated_content: str,
) -> Reminder:
    """Create a reminder record"""
    reminder = Reminder(
        task_id=task_id,
        generated_content=generated_content,
    )
    db.add(reminder)
    await db.flush()
    return reminder


async def send_reminder(
    db: AsyncSession,
    reminder_id: str,
    smtp_config: Dict[str, str],
) -> bool:
    """Send a reminder email"""
    # Get reminder with task details
    result = await db.execute(
        select(Reminder, ComplianceTask, Client)
        .join(ComplianceTask, Reminder.task_id == ComplianceTask.id)
        .join(Client, ComplianceTask.client_id == Client.id)
        .where(Reminder.id == reminder_id)
    )
    
    row = result.first()
    if not row:
        return False
    
    reminder, task, client = row
    
    email_service = EmailService(
        smtp_host=smtp_config["smtp_host"],
        smtp_port=smtp_config["smtp_port"],
        smtp_user=smtp_config["smtp_user"],
        smtp_password=smtp_config["smtp_password"],
    )
    
    success = email_service.send_email(
        to_email=client.contact_email,
        subject=f"Reminder: {task.task_name}",
        body=reminder.generated_content or f"Reminder for {task.task_name}",
    )
    
    if success:
        reminder.is_approved = True
        reminder.sent_at = datetime.utcnow()
        await db.flush()
    
    return success

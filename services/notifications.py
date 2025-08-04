# services/notifications.py
import os
import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Optional, Dict, Any
import httpx
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

class NotificationService:
    def __init__(self):
        self._load_config()
    
    def _load_config(self):
        """Load configuration from environment variables"""
        # Email configuration
        self.smtp_server = os.getenv("SMTP_SERVER", "smtp.gmail.com")
        self.smtp_port = int(os.getenv("SMTP_PORT", "587"))
        self.admin_email = os.getenv("ADMIN_EMAIL", "admin@instifier.com")
        self.email_password = os.getenv("EMAIL_PASSWORD")
        self.email_username = os.getenv("EMAIL_USERNAME")
        
        # WhatsApp Business API configuration
        self.whatsapp_token = os.getenv("WHATSAPP_TOKEN")
        self.whatsapp_phone_id = os.getenv("WHATSAPP_PHONE_ID")
        self.admin_whatsapp = os.getenv("ADMIN_WHATSAPP_NUMBER")
    
    def reload_config(self):
        """Reload configuration - useful after settings update"""
        self._load_config()
        
    async def send_email_notification(self, subject: str, body: str, to_email: Optional[str] = None) -> bool:
        """Send email notification to admin"""
        if not self.email_username or not self.email_password:
            logger.warning("Email credentials not configured")
            return False
            
        try:
            recipient = to_email or self.admin_email
            
            msg = MIMEMultipart()
            msg['From'] = self.email_username
            msg['To'] = recipient
            msg['Subject'] = subject
            
            msg.attach(MIMEText(body, 'html'))
            
            server = smtplib.SMTP(self.smtp_server, self.smtp_port)
            server.starttls()
            server.login(self.email_username, self.email_password)
            
            text = msg.as_string()
            server.sendmail(self.email_username, recipient, text)
            server.quit()
            
            logger.info(f"Email notification sent successfully to {recipient}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send email notification: {e}")
            return False
    
    async def send_whatsapp_notification(self, message: str) -> bool:
        """Send WhatsApp Business notification to admin"""
        if not self.whatsapp_token or not self.whatsapp_phone_id or not self.admin_whatsapp:
            logger.warning("WhatsApp Business API credentials not configured")
            return False
            
        try:
            url = f"https://graph.facebook.com/v18.0/{self.whatsapp_phone_id}/messages"
            
            headers = {
                "Authorization": f"Bearer {self.whatsapp_token}",
                "Content-Type": "application/json"
            }
            
            data = {
                "messaging_product": "whatsapp",
                "to": self.admin_whatsapp,
                "type": "text",
                "text": {"body": message}
            }
            
            async with httpx.AsyncClient() as client:
                response = await client.post(url, json=data, headers=headers)
                
            if response.status_code == 200:
                logger.info("WhatsApp notification sent successfully")
                return True
            else:
                logger.error(f"WhatsApp notification failed: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"Failed to send WhatsApp notification: {e}")
            return False
    
    async def notify_new_user_registration(self, user_email: str, user_name: Optional[str] = None) -> None:
        """Notify admin about new user registration"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # Email notification
        email_subject = "🎉 New User Registration - Instifier"
        email_body = f"""
        <html>
        <body>
            <h2>New User Registration Alert</h2>
            <p>A new user has registered on Instifier platform:</p>
            <ul>
                <li><strong>Email:</strong> {user_email}</li>
                <li><strong>Name:</strong> {user_name or 'Not provided'}</li>
                <li><strong>Registration Time:</strong> {timestamp}</li>
            </ul>
            <p>You can view and manage this user from the admin dashboard.</p>
            <br>
            <p>Best regards,<br>Instifier Notification System</p>
        </body>
        </html>
        """
        
        # WhatsApp notification
        whatsapp_message = f"""
🎉 *New User Registration*

📧 Email: {user_email}
👤 Name: {user_name or 'Not provided'}
🕒 Time: {timestamp}

Check the admin dashboard for more details.
        """.strip()
        
        # Send both notifications
        await self.send_email_notification(email_subject, email_body)
        await self.send_whatsapp_notification(whatsapp_message)
    
    async def notify_new_order(self, order_data: Dict[str, Any]) -> None:
        """Notify admin about new order placement"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # Format order items
        items_html = ""
        items_text = ""
        total_price = order_data.get('total_price', 0)
        
        for item in order_data.get('items', []):
            creator_id = item.get('creator_id', 'Unknown')
            option = item.get('option', 'Unknown')
            price = item.get('price', 0)
            
            items_html += f"<li>{creator_id} - {option} (₹{price})</li>"
            items_text += f"• {creator_id} - {option} (₹{price})\n"
        
        # Email notification
        email_subject = "💰 New Order Placed - Instifier"
        email_body = f"""
        <html>
        <body>
            <h2>New Order Alert</h2>
            <p>A new order has been placed on Instifier:</p>
            <ul>
                <li><strong>Order ID:</strong> {order_data.get('order_id', 'N/A')}</li>
                <li><strong>Customer:</strong> {order_data.get('user_email', 'Unknown')}</li>
                <li><strong>Total Price:</strong> ₹{total_price}</li>
                <li><strong>Order Time:</strong> {timestamp}</li>
            </ul>
            
            <h3>Order Items:</h3>
            <ul>
                {items_html}
            </ul>
            
            <p>Please process this order in the admin dashboard.</p>
            <br>
            <p>Best regards,<br>Instifier Notification System</p>
        </body>
        </html>
        """
        
        # WhatsApp notification
        whatsapp_message = f"""
💰 *New Order Placed*

🆔 Order ID: {order_data.get('order_id', 'N/A')}
👤 Customer: {order_data.get('user_email', 'Unknown')}
💵 Total: ₹{total_price}
🕒 Time: {timestamp}

📦 Items:
{items_text}

Check admin dashboard to process the order.
        """.strip()
        
        # Send both notifications
        await self.send_email_notification(email_subject, email_body)
        await self.send_whatsapp_notification(whatsapp_message)
    
    async def send_cart_update_alert(self, user_email: str, item_count: int):
        """Send notification when user updates their cart"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        email_subject = f"Cart Update - {user_email}"
        email_body = f"""
        <h2>Cart Update Notification</h2>
        <p>A user has updated their cart with creator selections.</p>
        <p><strong>User:</strong> {user_email}</p>
        <p><strong>Total Items:</strong> {item_count}</p>
        <p><strong>Time:</strong> {timestamp}</p>
        <p>Check the admin dashboard to view the cart details.</p>
        """
        
        whatsapp_message = f"""
🛒 CART UPDATE ALERT

👤 User: {user_email}
📊 Items: {item_count}
🕒 Time: {timestamp}

User has updated their cart with creator selections. Check admin dashboard for details.
        """.strip()
        
        # Send both notifications
        await self.send_email_notification(email_subject, email_body)
        await self.send_whatsapp_notification(whatsapp_message)

# Global instance
notification_service = NotificationService()

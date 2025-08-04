# Notification System Setup Guide

This document explains how to set up the notification system for Instifier that sends alerts to admin when new users register or orders are placed.

## Features

- **Email Notifications**: Sends HTML formatted emails to admin
- **WhatsApp Business Notifications**: Sends WhatsApp messages to admin (optional)
- **Automatic Triggers**: 
  - New user registration
  - New order placement

## Email Setup

### 1. Gmail Setup (Recommended)

1. Enable 2-Factor Authentication on your Gmail account
2. Generate an App Password:
   - Go to Google Account settings
   - Security → 2-Step Verification → App passwords
   - Generate a password for "Mail"
3. Update your `.env` file:

```env
ADMIN_EMAIL="your-admin-email@gmail.com"
EMAIL_USERNAME="your-gmail@gmail.com"
EMAIL_PASSWORD="your-16-char-app-password"
SMTP_SERVER="smtp.gmail.com"
SMTP_PORT="587"
```

### 2. Other Email Providers

For other providers, update the SMTP settings accordingly:

**Outlook/Hotmail:**
```env
SMTP_SERVER="smtp-mail.outlook.com"
SMTP_PORT="587"
```

**Yahoo:**
```env
SMTP_SERVER="smtp.mail.yahoo.com"
SMTP_PORT="587"
```

## WhatsApp Business API Setup (Optional)

### 1. Create WhatsApp Business Account

1. Go to [Facebook Developers](https://developers.facebook.com/)
2. Create a new app and add WhatsApp Business API
3. Get your access token and phone number ID

### 2. Update Environment Variables

```env
WHATSAPP_TOKEN="your-permanent-access-token"
WHATSAPP_PHONE_ID="your-phone-number-id"
ADMIN_WHATSAPP_NUMBER="admin-whatsapp-number-with-country-code"
```

Note: WhatsApp Business API requires approval and may have costs associated.

## Testing the System

### Test New User Registration

```bash
curl -X POST "http://localhost:8000/auth/signup" \
  -H "Content-Type: application/json" \
  -d '{"email": "test@example.com", "password": "testpass123"}'
```

### Test Order Placement

1. First, register and login to get a token
2. Add items to cart
3. Checkout:

```bash
curl -X POST "http://localhost:8000/cart/checkout" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

## Notification Templates

### New User Registration Email
- Subject: "🎉 New User Registration - Instifier"
- Contains: User email, registration time
- Format: HTML

### New Order Email
- Subject: "💰 New Order Placed - Instifier"
- Contains: Order ID, customer email, items, total price
- Format: HTML

### WhatsApp Messages
- Formatted for mobile viewing
- Contains essential information only
- Uses emojis for better readability

## API Endpoints

### Cart Endpoints
- `POST /cart/add` - Add items to cart
- `GET /cart/view` - View cart items
- `POST /cart/checkout` - Process checkout and create order
- `GET /cart/orders` - Get user's order history

### Auth Endpoints (Updated)
- `POST /auth/signup` - Register new user (triggers notification)
- `POST /auth/login` - User login

## Troubleshooting

### Email Issues
1. Check Gmail app password is correct
2. Verify 2FA is enabled
3. Check spam folder for test emails
4. Ensure SMTP settings are correct

### WhatsApp Issues
1. Verify WhatsApp Business API is approved
2. Check phone number format (include country code)
3. Ensure sufficient credits in WhatsApp Business account

### General Issues
1. Check environment variables are loaded correctly
2. Review application logs for detailed error messages
3. Verify database connections are working

## Logs

The system logs notification attempts. Check logs for:
```
INFO - Email notification sent successfully
INFO - WhatsApp notification sent successfully
ERROR - Failed to send notification: [error details]
```

## Security Notes

1. Keep email passwords secure
2. Use app passwords, not regular passwords
3. WhatsApp tokens should be kept confidential
4. Consider using environment-specific configurations
5. Monitor notification usage to avoid spam

## Cost Considerations

- **Email**: Usually free for reasonable volumes
- **WhatsApp Business**: Charges per message after free tier
- Consider implementing rate limiting for high-volume scenarios

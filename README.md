# Instifier

A comprehensive Instagram creator marketplace platform with automated notifications.

## Features

- **Instagram Creator Scraping**: Automated profile data collection
- **Creator Marketplace**: Browse and filter Instagram creators
- **Shopping Cart**: Add creators to cart with different service options
- **Order Management**: Complete order processing system
- **Admin Dashboard**: Comprehensive admin panel for managing creators and orders
- **🆕 Real-time Notifications**: Email and WhatsApp alerts for admin

## Notification System

The platform includes an advanced notification system that automatically alerts administrators about:

- **New User Registrations**: Get notified when new users sign up
- **New Orders**: Instant alerts when customers place orders
- **Email & WhatsApp Support**: Dual-channel notification delivery

### Quick Setup

1. Configure email notifications in `.env`:
```env
ADMIN_EMAIL="your-admin@email.com"
EMAIL_USERNAME="your-email@gmail.com"
EMAIL_PASSWORD="your-app-password"
```

2. (Optional) Set up WhatsApp Business API:
```env
WHATSAPP_TOKEN="your-token"
WHATSAPP_PHONE_ID="your-phone-id"
ADMIN_WHATSAPP_NUMBER="your-number"
```

3. Test notifications from the admin dashboard at `/admin/notifications`

For detailed setup instructions, see [NOTIFICATION_SETUP.md](./NOTIFICATION_SETUP.md)

## API Endpoints

### Authentication
- `POST /auth/signup` - Register new user (triggers notification)
- `POST /auth/login` - User login

### Shopping Cart
- `POST /cart/add` - Add items to cart
- `GET /cart/view` - View cart items
- `POST /cart/checkout` - Process checkout (triggers notification)
- `GET /cart/orders` - View order history

### Admin
- `GET /admin/creators` - Manage creators
- `GET /admin/orders` - View all orders
- `GET /admin/notification-status` - Check notification setup
- `POST /admin/test-notifications` - Test notification system

## Getting Started

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Set up environment variables in `.env`

3. Run the application:
```bash
uvicorn main:app --reload
```

4. Access the admin dashboard at `http://localhost:8000/admin`

## Testing

Test the notification system:
```bash
python test_notifications.py
```

## Technologies

- **Backend**: FastAPI, MongoDB, Playwright
- **Frontend**: Next.js, TypeScript, Tailwind CSS
- **Notifications**: SMTP (Email), WhatsApp Business API
- **Scraping**: Instagram API + DOM fallback


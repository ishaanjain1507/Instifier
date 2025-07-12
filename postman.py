from postman_collection import Collection, Folder, Request, Url, Header, Body, Auth

# Base URL
base_url = "http://localhost:8000"

# Authorization header
auth_header = Header(key="Authorization", value="Bearer {{token}}")

# Create folders
auth_folder = Folder(name="Auth")
cart_folder = Folder(name="Cart")
admin_folder = Folder(name="Admin")
creator_folder = Folder(name="Creators")
general_folder = Folder(name="General")

# Auth requests
auth_folder.item.append(Request(
    name="Signup",
    method="POST",
    url=Url(raw=f"{base_url}/auth/signup"),
    body=Body(mode="raw", raw='{\n  "email": "test@example.com",\n  "password": "password"\n}', options={"raw": {"language": "json"}}),
    header=[Header(key="Content-Type", value="application/json")]
))
auth_folder.item.append(Request(
    name="Login",
    method="POST",
    url=Url(raw=f"{base_url}/auth/login"),
    body=Body(mode="raw", raw='{\n  "email": "test@example.com",\n  "password": "password"\n}', options={"raw": {"language": "json"}}),
    header=[Header(key="Content-Type", value="application/json")]
))
auth_folder.item.append(Request(
    name="Get Current User",
    method="GET",
    url=Url(raw=f"{base_url}/auth/me"),
    header=[auth_header]
))
auth_folder.item.append(Request(
    name="Promote to Admin",
    method="POST",
    url=Url(raw=f"{base_url}/auth/promote?email=test@example.com"),
    header=[auth_header]
))

# Cart requests
cart_folder.item.append(Request(
    name="Add to Cart",
    method="POST",
    url=Url(raw=f"{base_url}/cart/add"),
    body=Body(mode="raw", raw='{\n  "items": [\n    {\n      "creator_id": "123",\n      "option": "2story"\n    }\n  ]\n}', options={"raw": {"language": "json"}}),
    header=[Header(key="Content-Type", value="application/json"), auth_header]
))
cart_folder.item.append(Request(
    name="View Cart",
    method="GET",
    url=Url(raw=f"{base_url}/cart/view"),
    header=[auth_header]
))

# Admin requests
admin_folder.item.append(Request(
    name="Get All Orders",
    method="GET",
    url=Url(raw=f"{base_url}/admin/orders"),
    header=[auth_header]
))
admin_folder.item.append(Request(
    name="Get All Creators (Admin)",
    method="GET",
    url=Url(raw=f"{base_url}/admin/creators"),
    header=[auth_header]
))
admin_folder.item.append(Request(
    name="Update Creator (Admin)",
    method="PUT",
    url=Url(raw=f"{base_url}/admin/creators/<creator_id>"),
    body=Body(mode="raw", raw='{\n  "price_2_story": 500,\n  "price_reel_story": 1000\n}', options={"raw": {"language": "json"}}),
    header=[Header(key="Content-Type", value="application/json"), auth_header]
))
admin_folder.item.append(Request(
    name="Upload Excel",
    method="POST",
    url=Url(raw=f"{base_url}/admin/creators/upload-excel"),
    header=[auth_header, Header(key="Content-Type", value="multipart/form-data")],
    body=Body(mode="formdata", formdata=[{"key": "file", "type": "file", "src": ["Vavada luck.xlsx"]}])
))

# Creators (general) requests
creator_folder.item.append(Request(
    name="Get All Creators",
    method="GET",
    url=Url(raw=f"{base_url}/creators/all")
))
creator_folder.item.append(Request(
    name="Get Creator by Username",
    method="GET",
    url=Url(raw=f"{base_url}/creators/profile/{username}")
))
creator_folder.item.append(Request(
    name="Get Creator by ID",
    method="GET",
    url=Url(raw=f"{base_url}/creators/profile/id/<creator_id>")
))
creator_folder.item.append(Request(
    name="Filter Creators",
    method="GET",
    url=Url(raw=f"{base_url}/?min_followers=1000&max_followers=100000")
))

# Scraper/Session requests
general_folder.item.append(Request(
    name="Scrape Profile",
    method="POST",
    url=Url(raw=f"{base_url}/scrape/<username>"),
    header=[Header(key="Content-Type", value="application/json")]
))
general_folder.item.append(Request(
    name="Refresh IG Session",
    method="POST",
    url=Url(raw=f"{base_url}/refresh-session?username=xxx&password=yyy"),
    header=[Header(key="Content-Type", value="application/json")]
))

# Create collection and add folders
collection = Collection(
    info={"name": "Instifier API", "_postman_id": "instifier-api", "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"},
    item=[auth_folder, cart_folder, admin_folder, creator_folder, general_folder]
)

# Export as JSON
import json
collection_json = json.dumps(collection.dict(), indent=2)
collection_json[:1000]  # show preview

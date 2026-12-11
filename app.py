"""GEOPRAM TECHNOLOGIES website: public site, verified forms, M-Pesa donations, admin console.
Runs on Vercel (api/index.py imports `app`) or locally with `python app.py`."""
import os, re, io, csv, math, copy, json, hmac, time, base64, hashlib, secrets, smtplib, ssl, html as H
from datetime import datetime, date, timedelta, timezone
from email.message import EmailMessage
from functools import wraps
from urllib.parse import urlparse, urlunparse

import requests
from bson import ObjectId
from bson.errors import InvalidId
from flask import Blueprint, Flask, Response, g, jsonify, redirect, render_template, request, session
from itsdangerous import BadSignature, URLSafeTimedSerializer
from pymongo import MongoClient, ReturnDocument
from pymongo.errors import DuplicateKeyError
from werkzeug.exceptions import HTTPException

ROOT = os.path.dirname(os.path.abspath(__file__))


def env(k, d=""):
    return (os.environ.get(k) or d).strip()


APP_ENV = env("APP_ENV", "development")
PROD = APP_ENV == "production"
SECRET_KEY, TOKEN_SECRET = env("SECRET_KEY"), env("TOKEN_SECRET")
if PROD and (len(SECRET_KEY) < 32 or len(TOKEN_SECRET) < 32):
    raise RuntimeError("Set SECRET_KEY and TOKEN_SECRET (32+ characters each) in production.")
SECRET_KEY = SECRET_KEY or "dev-secret-key-not-for-production-0123456789"
TOKEN_SECRET = TOKEN_SECRET or "dev-token-secret-not-for-production-0123456789"

_m = re.fullmatch(r"([+-])(\d{2}):?(\d{2})", env("TIMEZONE_OFFSET", "+03:00"))
TZ = timezone((1 if not _m or _m[1] == "+" else -1) * timedelta(hours=int(_m[2]) if _m else 3, minutes=int(_m[3]) if _m else 0))
BASE_URL = env("PUBLIC_BASE_URL").rstrip("/")
ADMIN_ROUTE = "/" + (env("ADMIN_ROUTE", "/gp-admin").strip("/") or "gp-admin")
ADMIN_EMAILS = {e.strip().lower() for e in env("ADMIN_EMAILS").split(",") if e.strip()}
ADMIN_HOURS = float(env("ADMIN_SESSION_HOURS", "8") or 8)
OTP_TTL = int(env("OTP_TTL_MINUTES", "10") or 10)

app = Flask(__name__, static_folder=os.path.join(ROOT, "static"), template_folder=os.path.join(ROOT, "templates"))
app.config.update(
    SECRET_KEY=SECRET_KEY, SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=PROD, SESSION_COOKIE_NAME="gp_admin", PERMANENT_SESSION_LIFETIME=timedelta(hours=ADMIN_HOURS),
    MAX_CONTENT_LENGTH=2 * 1024 * 1024, SEND_FILE_MAX_AGE_DEFAULT=3600, JSON_SORT_KEYS=False,
)


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def local_now():
    return datetime.now(TZ)


def to_local(dt):
    return dt.replace(tzinfo=timezone.utc).astimezone(TZ)


# ------------------------------------------------------------------ database
_client, _idx = None, False


def db():
    global _client, _idx
    if _client is None:
        uri = env("DATABASE_URL") or env("MONGODB_URI")
        if not uri:
            if PROD:
                raise RuntimeError("DATABASE_URL is not set")
            import mongomock  # local development only
            _client = mongomock.MongoClient()
        else:
            _client = MongoClient(uri, serverSelectionTimeoutMS=8000, maxPoolSize=3)
    d = _client[(env("DATABASE_NAME") or env("MONGODB_DB") or "GEOPRAM-TECH")]
    if not _idx:
        _idx = True
        try:
            d.otps.create_index("expires_at", expireAfterSeconds=0)
            d.rl.create_index("expires_at", expireAfterSeconds=0)
            d.submissions.create_index("created")
            d.payments.create_index("pid", unique=True)
            d.payments.create_index("checkout_id")
            d.activity.create_index("expires_at", expireAfterSeconds=0)
            d.logins.create_index("expires_at", expireAfterSeconds=0)
            d.uv.create_index("expires_at", expireAfterSeconds=0)
            d.versions.create_index("created")
        except Exception as e:  # indexes are an optimisation only
            app.logger.warning("index setup: %s", e)
    return d


# ------------------------------------------------------------------ default content
HIRE = "https://hire.geopram-technologies.co.ke/"
ICONS = {
    "web": '<rect x="3" y="4" width="18" height="14" rx="2"/><path d="M3 8h18M8 21h8M12 18v3"/><path d="M8 14l2.5-3 2 2 3.5-4"/>',
    "db": '<ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v6c0 1.7 3.6 3 8 3s8-1.3 8-3V5"/><path d="M4 11v6c0 1.7 3.6 3 8 3s8-1.3 8-3v-6"/>',
    "analysis": '<path d="M3 3v18h18"/><path d="M7 15l4-4 3 3 5-6"/><circle cx="19" cy="8" r="1.4"/>',
    "remote": '<rect x="9" y="9" width="6" height="6" rx="1"/><path d="M2 10.5h5v3H2zM17 10.5h5v3h-5zM12 15v3"/><path d="M8.5 21a3.5 3.5 0 0 1 7 0"/>',
    "ai": '<path d="M12 2a4 4 0 0 1 4 4v1a3 3 0 0 1 2 5.2A3.5 3.5 0 0 1 15 18h-1v3h-4v-3H9a3.5 3.5 0 0 1-3-5.8A3 3 0 0 1 8 7V6a4 4 0 0 1 4-4z"/><path d="M12 6v12"/>',
    "people": '<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20a6.5 6.5 0 0 1 13 0"/><circle cx="17.5" cy="9" r="2.5"/><path d="M16 14.2a5 5 0 0 1 6 4.8"/>',
}
COUNTRY_CODES = [("+254", "KE"), ("+255", "TZ"), ("+256", "UG"), ("+250", "RW"), ("+257", "BI"), ("+211", "SS"), ("+251", "ET"),
                 ("+243", "CD"), ("+27", "ZA"), ("+234", "NG"), ("+233", "GH"), ("+20", "EG"), ("+44", "UK"), ("+1", "US/CA"),
                 ("+49", "DE"), ("+33", "FR"), ("+971", "AE"), ("+966", "SA"), ("+91", "IN"), ("+86", "CN")]
CC_SET = {c for c, _ in COUNTRY_CODES}

# (group, [(key, label, type s=line l=paragraph, default)])
TEXTS = [
    ("Branding & search engines", [
        ("logo_url", "Logo image (link, or a file in /static)", "s", "/static/logo.png"),
        ("hero_image", "Hero picture on the landing page (link, or a file in /static)", "s", "/static/hero.webp"),
        ("seo_title", "Browser tab title", "s", "GEOPRAM TECHNOLOGIES | GIS Web Apps, Spatial Data & AI"),
        ("seo_desc", "Search engine description", "l", "GEOPRAM TECHNOLOGIES develops GIS web applications and spatial databases, sources and analyses geospatial data for decision-making, and applies AI to location data. Survey equipment hire available."),
    ]),
    ("Hero (top of the page)", [
        ("hero_eyebrow", "Small label", "s", "GIS • Spatial Data • AI"),
        ("hero_title", "Headline", "s", "Mapping a brighter future"),
        ("hero_accent", "Headline highlight (shown in red)", "s", "together."),
        ("hero_sub", "Intro paragraph", "l", "We develop GIS web applications and spatial databases, source and analyse geospatial data for better decisions, and put AI to work on location data."),
        ("hero_cta1", "Main button text", "s", "Explore our services"),
        ("hero_cta2", "Second button text", "s", "Hire survey equipment"),
        ("hero_cta2_url", "Second button link", "s", HIRE),
        ("hero_tags", "Tags (comma separated)", "s", "GIS Solutions, Geospatial Analytics, Remote Sensing, Geo-Intelligence"),
    ]),
    ("Services section", [
        ("services_eyebrow", "Small label", "s", "What we do"),
        ("services_title", "Heading", "s", "Geospatial solutions, built end to end"),
        ("services_lead", "Intro", "l", "From raw data to a live web map your team can use, we handle the full spatial workflow."),
    ]),
    ("How we work section", [
        ("process_eyebrow", "Small label", "s", "How we work"),
        ("process_title", "Heading", "s", "From question to map"),
    ]),
    ("Projects section", [
        ("projects_eyebrow", "Small label", "s", "Our work"),
        ("projects_title", "Heading", "s", "Selected projects"),
        ("projects_lead", "Intro", "l", "Web GIS, 3D and data products we have built."),
    ]),
    ("Content blocks (headings)", [
        ("logos_title", "Client logos heading", "s", "Trusted by"),
        ("news_eyebrow", "News: small label", "s", "News & updates"),
        ("news_title", "News: heading", "s", "Latest from GEOPRAM"),
        ("testi_eyebrow", "Testimonials: small label", "s", "Testimonials"),
        ("testi_title", "Testimonials: heading", "s", "What our clients say"),
        ("faq_eyebrow", "FAQ: small label", "s", "FAQ"),
        ("faq_title", "FAQ: heading", "s", "Frequently asked questions"),
    ]),
    ("Equipment hire band", [
        ("hire_title", "Heading", "s", "Need survey equipment for your next job?"),
        ("hire_text", "Text", "l", "Hire survey instruments and field gear from GEOPRAM. Browse what’s available, pay a commitment fee with M-Pesa, and we confirm your booking."),
        ("hire_tags", "Tags (comma separated)", "s", "Survey instruments, Field gear, M-Pesa payments, Expert hire"),
        ("hire_btn", "Button text", "s", "Go to GEOPRAM Hire →"),
        ("hire_url", "Button link", "s", HIRE),
    ]),
    ("About", [
        ("about_eyebrow", "Small label", "s", "About us"),
        ("about_title", "Heading", "s", "A Kenyan geospatial technology company"),
        ("about_text", "Paragraph", "l", "GEOPRAM TECHNOLOGIES is a registered Kenyan business. We combine GIS, remote sensing, web development and AI to help people and organisations understand place and make better decisions."),
        ("about_points", "Bullet points (one per line)", "l", "GIS web apps and spatial databases built to your needs\nData sourcing and analysis for decision-making\nAI applied to geospatial problems\nSurvey equipment and expert hire"),
        ("about_quote", "Quote card text", "s", "Mapping a brighter future together."),
    ]),
    ("Contact details", [
        ("contact_title", "Heading", "s", "Let’s talk about your project"),
        ("contact_lead", "Intro", "l", "Tell us what you need and we’ll get back to you."),
        ("email", "Email", "s", "info@geopramtech.co.ke"),
        ("phone", "Phone (as shown)", "s", "0702 781 490"),
        ("phone_tel", "Phone (international, for tap-to-call)", "s", "+254702781490"),
        ("whatsapp", "WhatsApp number (digits only, with country code)", "s", "254702781490"),
        ("website", "Website", "s", "geopramtech.co.ke"),
    ]),
    ("Support & service forms (footer)", [
        ("donate_btn", "Support button text", "s", "Support / Donate"),
        ("donate_title", "Support form heading", "s", "Support GEOPRAM"),
        ("donate_intro", "Support form intro", "l", "Your contribution helps us keep building open, useful geospatial tools. Pay securely with M-Pesa."),
        ("donate_min", "Smallest amount (KES)", "s", "10"),
        ("apply_btn", "Apply button text", "s", "Apply for a service"),
        ("apply_title", "Apply form heading", "s", "Apply for a service"),
        ("apply_intro", "Apply form intro", "l", "Tell us what you need. We’ll review your request and reply by email or phone."),
        ("footer_text", "Footer description", "l", "GIS web apps, spatial databases, geospatial analysis and AI. Mapping a brighter future together."),
    ]),
]
DEFAULT_TEXTS = {k: d for _, fs in TEXTS for k, _l, _t, d in fs}
TEXT_TYPES = {k: t for _, fs in TEXTS for k, _l, t, _d in fs}

SECTION_PLACES = ["after_hero", "after_services", "after_projects", "after_about", "before_footer"]
LIST_SCHEMAS = {  # (key, label, type, [options]) types: s line, l paragraph, c code, b yes/no, d date, sel
    "services": [("icon", "Icon", "sel", list(ICONS)), ("title", "Title", "s"), ("desc", "Description", "l"), ("enabled", "Show", "b")],
    "steps": [("title", "Title", "s"), ("desc", "Description", "l"), ("enabled", "Show", "b")],
    "projects": [("title", "Name", "s"), ("kind", "Category", "s"), ("desc", "Description", "l"), ("stack", "Tags (comma separated)", "s"),
                 ("url", "Link (https://…)", "s"), ("btn", "Button text", "s"),
                 ("status", "Status (live = link works, soon = shown without link, hidden = removed)", "sel", ["live", "soon", "hidden"])],
    "sections": [("title", "Heading", "s"), ("eyebrow", "Small label", "s"), ("place", "Where on the page", "sel", SECTION_PLACES),
                 ("body", "Content (HTML allowed)", "c"), ("enabled", "Show", "b")],
    "nav_links": [("label", "Label", "s"), ("href", "Link", "s"), ("enabled", "Show", "b")],
    "footer_links": [("label", "Label", "s"), ("href", "Link", "s"), ("enabled", "Show", "b")],
    "ads": [("title", "Title", "s"), ("text", "Text", "l"), ("image", "Image link (https://…)", "s"), ("url", "Click-through link", "s"),
            ("cta", "Button text", "s"), ("placement", "Placement", "sel", ["card", "banner", "popup"]),
            ("start", "Start date", "d"), ("end", "End date", "d"), ("enabled", "Live", "b")],
    "news": [("title", "Headline", "s"), ("date", "Date", "d"), ("body", "Short text", "l"), ("image", "Image link (https://…, optional)", "s"),
             ("url", "Read-more link (optional)", "s"), ("enabled", "Show", "b")],
    "testimonials": [("name", "Person", "s"), ("role", "Role / company", "s"), ("quote", "What they said", "l"), ("enabled", "Show", "b")],
    "logos": [("name", "Client name", "s"), ("image", "Logo image link (https://… or /static/…)", "s"), ("url", "Website (optional)", "s"), ("enabled", "Show", "b")],
    "faqs": [("q", "Question", "s"), ("a", "Answer", "l"), ("enabled", "Show", "b")],
    "announcements": [("text", "Message (e.g. We’re closed 25 Dec to 2 Jan)", "s"), ("link_text", "Link text (optional)", "s"), ("url", "Link (optional)", "s"),
                      ("style", "Look", "sel", ["info", "notice", "promo"]), ("start", "Show from", "d"), ("end", "Hide after", "d"),
                      ("dismissible", "Visitors can close it", "b"), ("enabled", "Live", "b")],
    "holidays": [("name", "Name", "s"), ("effect", "Effect", "sel", ["pop", "balloons", "snow", "confetti", "greeting"]),
                 ("start", "Start date", "d"), ("end", "End date", "d"), ("greeting", "Greeting shown to visitors", "s"),
                 ("yearly", "Repeat every year", "b"), ("enabled", "On", "b")],
    "overlays": [("name", "Name (e.g. Christmas balloons)", "s"), ("start", "Start date", "d"), ("end", "End date", "d"),
                 ("html", "HTML / CSS / JS shown over the page (transparent, clicks pass through)", "c"), ("enabled", "Live", "b")],
}
LIST_CAPS = {"sections": 30, "overlays": 20, "holidays": 40, "announcements": 20}
DEFAULT_LISTS = {
    "services": [
        {"icon": "web", "title": "GIS Web Applications", "desc": "Interactive web maps and dashboards that let people explore, search and act on spatial data in the browser.", "enabled": True},
        {"icon": "db", "title": "Spatial Databases", "desc": "Well-structured geodatabases that keep your location data organised, secure and ready for analysis.", "enabled": True},
        {"icon": "analysis", "title": "Data Sourcing & Analysis", "desc": "We find, clean and analyse geospatial data so you can make decisions backed by evidence.", "enabled": True},
        {"icon": "remote", "title": "Remote Sensing", "desc": "Turning satellite and aerial imagery into maps and insight, such as land use and land cover change.", "enabled": True},
        {"icon": "ai", "title": "AI in GIS", "desc": "Applying machine learning and AI to spatial problems to classify, predict and find patterns in location data.", "enabled": True},
        {"icon": "people", "title": "Experts on Demand", "desc": "Book a GIS expert, GIS consultant, web developer, designer, or a GIS & remote sensing tutor for your task.", "enabled": True},
    ],
    "steps": [
        {"title": "Understand", "desc": "We start with your question, your area and the decision you need to make.", "enabled": True},
        {"title": "Source data", "desc": "We gather and prepare the right spatial data: field, imagery or existing records.", "enabled": True},
        {"title": "Analyse & build", "desc": "We run the analysis and build the database, map or web app around it.", "enabled": True},
        {"title": "Deliver", "desc": "You get a working product online, with support as you use it.", "enabled": True},
    ],
    "projects": [
        {"title": "DeKUT 3D Navigator", "kind": "Campus navigation", "desc": "A campus navigation web app for Dedan Kimathi University of Technology, with real 3D building models.", "stack": "MapLibre, Flask, M-Pesa", "url": "https://dekut-navigator.vercel.app", "btn": "Open live app →", "status": "live"},
        {"title": "GEOPRAM Hire", "kind": "Equipment hire", "desc": "Browse and book survey instruments and field gear, and pay your commitment fee with M-Pesa.", "stack": "Flask, M-Pesa", "url": HIRE, "btn": "Open live app →", "status": "live"},
        {"title": "Geopram Dukani", "kind": "Marketplace", "desc": "An online marketplace built by GEOPRAM.", "stack": "E-commerce, Web", "url": "https://dukani.geopram-technologies.co.ke/", "btn": "Open live app →", "status": "live"},
        {"title": "CIRCULINK", "kind": "Circular marketplace", "desc": "A circular material marketplace that connects recoverable materials with people and businesses that can reuse them. Built with friends at M-Hub 2026, Nyeri.", "stack": "Marketplace, Pickups, Payments", "url": "https://circulink002.vercel.app/", "btn": "Open live app →", "status": "live"},
        {"title": "EcoGuard", "kind": "Environment", "desc": "A web app for mapping urban environmental stress.", "stack": "Web app, Urban", "url": "https://eco-g001.vercel.app/", "btn": "Open live app →", "status": "live"},
        {"title": "KIMATHI Furniture", "kind": "E-commerce", "desc": "An online store for solid-wood furniture made in a Kimathi, Nyeri workshop. Order, pay with M-Pesa and track your item.", "stack": "E-commerce, M-Pesa, Web", "url": "https://kimathi-furniture.vercel.app/", "btn": "Open live app →", "status": "live"},
        {"title": "GEOPRAM 3D Modeler", "kind": "3D modelling", "desc": "Our CAD-style web tool with 3D and 2D models of DeKUT buildings, including Freedom Hall, the Resource Centre and the School of Engineering, made from drone photos.", "stack": "3D, Drone imagery, Web", "url": "", "btn": "Open live app →", "status": "soon"},
        {"title": "Nkubu LULC Explorer", "kind": "Land use change", "desc": "A web GIS viewer of land use and land cover change in Nkubu Municipality, Meru, from 1985 to 2024.", "stack": "Remote sensing, Web GIS", "url": "", "btn": "Open live app →", "status": "soon"},
        {"title": "Stony Athi GWPZ Web App", "kind": "Groundwater", "desc": "Groundwater potential zones for the Stony Athi river basin, mapped with a machine-learning (MLP) model for 1995, 2005, 2015 and 2025.", "stack": "AI / ML, Web GIS", "url": "", "btn": "Open live app →", "status": "soon"},
    ],
    "sections": [],
    "nav_links": [
        {"label": "Services", "href": "#services", "enabled": True}, {"label": "Projects", "href": "#projects", "enabled": True},
        {"label": "Equipment Hire", "href": "#hire", "enabled": True}, {"label": "About", "href": "#about", "enabled": True},
    ],
    "footer_links": [
        {"label": "Services", "href": "#services", "enabled": True}, {"label": "Projects", "href": "#projects", "enabled": True},
        {"label": "Equipment Hire", "href": HIRE, "enabled": True}, {"label": "About", "href": "#about", "enabled": True},
        {"label": "Partner with us", "href": HIRE, "enabled": True},
    ],
    "ads": [],
    "overlays": [],
    "news": [], "testimonials": [], "logos": [], "announcements": [],
    "faqs": [
        {"q": "What does GEOPRAM TECHNOLOGIES do?", "a": "We build GIS web applications and spatial databases, source and analyse geospatial data, and apply AI to location data. We also hire out survey equipment.", "enabled": True},
        {"q": "How do I pay or support GEOPRAM?", "a": "Use the Support button in the footer and pay with M-Pesa. You will get a prompt on your phone and an email receipt.", "enabled": True},
        {"q": "How do I request a service or a quote?", "a": "Use the Apply for a service form or the contact form. Tell us your area, goals and timeline and we will reply by email or phone.", "enabled": True},
    ],
    "holidays": [
        {"name": "Christmas & New Year", "effect": "pop", "start": "2026-12-15", "end": "2027-01-05", "greeting": "Happy Holidays from GEOPRAM TECHNOLOGIES!", "yearly": True, "enabled": True},
    ],
}


def _merge(doc):
    saved = doc.get("texts") or {}
    out = {"texts": {k: (saved[k] if k in saved else d) for k, d in DEFAULT_TEXTS.items()}}
    for p, d in DEFAULT_LISTS.items():
        out[p] = doc[p] if isinstance(doc.get(p), list) else copy.deepcopy(d)
    return out


def get_site(draft=False):
    """Live content, or (draft=True) the unpublished draft when one exists."""
    try:
        doc = (draft and db().site.find_one({"_id": "draft"})) or db().site.find_one({"_id": "site"}) or {}
    except Exception as e:
        app.logger.error("site load failed: %s", e)
        doc = {}
    return _merge(doc)


def has_draft():
    try:
        return db().site.find_one({"_id": "draft"}, {"_id": 1}) is not None
    except Exception:
        return False


# ------------------------------------------------------------------ helpers
class ApiError(Exception):
    def __init__(self, msg, code=400):
        self.msg, self.code = msg, code


def s(v, n=200):
    return re.sub(r"\s+", " ", str(v if v is not None else "")).strip()[:n]


def ml(v, n=3000):
    return str(v if v is not None else "").replace("\r", "").strip()[:n]


EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-']{1,64}@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")


def jbody():
    d = request.get_json(silent=True)
    return d if isinstance(d, dict) else {}


def client_ip():
    return (request.headers.get("x-forwarded-for", "").split(",")[0].strip() or request.remote_addr or "?")[:45]


def hit(key, limit, window):
    """Fixed-window rate limit stored in the database. True while under the limit."""
    c, now = db().rl, utcnow()
    r = c.find_one({"_id": key})
    if r and r["expires_at"] < now:
        c.delete_one({"_id": key})
        r = None
    if not r:
        try:
            c.insert_one({"_id": key, "n": 1, "expires_at": now + timedelta(seconds=window)})
            return True
        except DuplicateKeyError:
            pass
    r = c.find_one_and_update({"_id": key}, {"$inc": {"n": 1}}, return_document=ReturnDocument.AFTER)
    return bool(r) and r["n"] <= limit


def limit(key, n, window, msg="Too many attempts. Please try again later."):
    if not hit(key, n, window):
        raise ApiError(msg, 429)


def safe_url(u, image=False):
    u = (u or "").strip()
    if image:
        return u if re.match(r"^https?://", u, re.I) else ""
    return u if (re.match(r"^(https?://|mailto:|tel:|#)", u, re.I) or (u.startswith("/") and not u.startswith("//"))) else ""


def norm_phone(cc, no):
    cc, no = s(cc, 6), re.sub(r"[\s\-().]", "", str(no or ""))
    if cc not in CC_SET:
        raise ApiError("Please choose your country code.")
    if no.startswith("+"):
        raise ApiError("Enter your number without the country code. Choose the code from the list.")
    if no.startswith(cc[1:]) and len(no) > len(cc) + 6:
        no = no[len(cc) - 1:]
    no = no.lstrip("0")
    ok = re.fullmatch(r"[17]\d{8}", no) if cc == "+254" else re.fullmatch(r"\d{6,12}", no)
    if not ok:
        raise ApiError("That phone number doesn’t look valid for " + cc + ".")
    return cc + no


# ------------------------------------------------------------------ email + OTP
def mail_card(title, inner):
    return ('<div style="font-family:Arial,sans-serif;max-width:560px;margin:auto;border:1px solid #e6e6ea;border-radius:12px;overflow:hidden">'
            '<div style="background:#0d0d0f;color:#fff;padding:18px 22px;font-size:18px"><b>GEO<span style="color:#e30613">PRAM</span></b> TECHNOLOGIES</div>'
            f'<div style="padding:22px;color:#222;font-size:15px;line-height:1.55"><h2 style="margin:0 0 12px;font-size:18px">{H.escape(title)}</h2>{inner}</div>'
            '<div style="background:#f6f6f8;color:#777;padding:12px 22px;font-size:12px">Mapping a brighter future together.</div></div>')


def send_mail(to, subject, inner, title=None, reply_to=None, attachments=None):
    to = [to] if isinstance(to, str) else list(to)
    body = mail_card(title or subject, inner)
    user, pw = env("SMTP_USERNAME"), env("SMTP_PASSWORD")
    plain = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", inner)).strip()
    if not (user and pw):
        app.logger.warning("SMTP not configured. Email to %s | %s | %s", to, subject, plain[:400])
        return not PROD
    msg = EmailMessage()
    msg["Subject"], msg["To"] = subject, ", ".join(to)
    msg["From"] = f"GEOPRAM TECHNOLOGIES <{env('SMTP_FROM') or user}>"
    if reply_to:
        msg["Reply-To"] = reply_to
    msg.set_content(plain)
    msg.add_alternative(body, subtype="html")
    for fname, data, mime in (attachments or []):
        mt, st = mime.split("/", 1)
        msg.add_attachment(data, maintype=mt, subtype=st, filename=fname)
    try:
        with smtplib.SMTP(env("SMTP_HOST", "smtp.gmail.com"), int(env("SMTP_PORT", "587")), timeout=15) as srv:
            srv.starttls(context=ssl.create_default_context())
            srv.login(user, pw)
            srv.send_message(msg)
        return True
    except Exception as e:
        app.logger.error("email failed: %s", e)
        return False


def _h(email, purpose, code):
    return hmac.new(TOKEN_SECRET.encode(), f"{purpose}|{email}|{code}".encode(), hashlib.sha256).hexdigest()


def issue_otp(email, purpose):
    k = f"{purpose}:{email}"
    old = db().otps.find_one({"_id": k})
    if old and (utcnow() - old["sent"]).total_seconds() < 30:
        raise ApiError("Please wait 30 seconds before asking for another code.", 429)
    code = f"{secrets.randbelow(10 ** 6):06d}"
    db().otps.replace_one({"_id": k}, {"_id": k, "h": _h(email, purpose, code), "attempts": 0, "sent": utcnow(),
                                       "expires_at": utcnow() + timedelta(minutes=OTP_TTL)}, upsert=True)
    return code


def check_otp(email, purpose, code):
    k = f"{purpose}:{email}"
    d = db().otps.find_one({"_id": k})
    if not d or d["expires_at"] < utcnow():
        return False
    if d["attempts"] >= 5:
        db().otps.delete_one({"_id": k})
        return False
    db().otps.update_one({"_id": k}, {"$inc": {"attempts": 1}})
    if hmac.compare_digest(d["h"], _h(email, purpose, s(code, 10))):
        db().otps.delete_one({"_id": k})
        return True
    return False


def otp_mail(email, code, who):
    return send_mail(email, f"Your GEOPRAM {who} code: {code}",
                     f'<p>Your verification code is</p><p style="font-size:30px;letter-spacing:6px;margin:8px 0"><b>{code}</b></p>'
                     f"<p>It expires in {OTP_TTL} minutes. If you didn’t ask for it, you can ignore this email.</p>", "Verify your email")


vser = URLSafeTimedSerializer(TOKEN_SECRET, salt="gp-verified-email")


def guard(d, phone=False):
    """Honeypot + verified email (+ phone with country code). Returns (email, phone)."""
    if d.get("hp"):
        raise ApiError("Rejected.", 400)
    email = s(d.get("email"), 120).lower()
    try:
        tok = vser.loads(str(d.get("token") or ""), max_age=1800)
    except BadSignature:
        raise ApiError("Please verify your email with the code first.", 403)
    if tok.get("e") != email or not EMAIL_RE.match(email):
        raise ApiError("Please verify your email with the code first.", 403)
    return email, (norm_phone(d.get("cc"), d.get("phone")) if phone else "")


def notify_admins(subject, inner, title, reply_to=None):
    if ADMIN_EMAILS:
        send_mail(sorted(ADMIN_EMAILS), subject, inner, title, reply_to)


def rows_html(fields):
    return '<table style="border-collapse:collapse;font-size:14px">' + "".join(
        f'<tr><td style="padding:4px 14px 4px 0;color:#777;vertical-align:top">{H.escape(k)}</td><td style="padding:4px 0">{H.escape(str(v)).replace(chr(10), "<br>")}</td></tr>'
        for k, v in fields.items() if v not in (None, "")) + "</table>"


def store(kind, label, fields, confirm_text):
    db().submissions.insert_one({"type": kind, "status": "new", "created": utcnow(), "ip": client_ip(), **fields})
    notify_admins(f"[GEOPRAM] New {label} from {fields['name']}", rows_html(fields), f"New {label}", fields["email"])
    send_mail(fields["email"], f"We received your {label}", f"<p>Hi {H.escape(fields['name'])},</p><p>{confirm_text}</p>{rows_html(fields)}", f"Thanks, {fields['name']}")


# ------------------------------------------------------------------ M-Pesa
MP = lambda: env("MPESA_BASE_URL", "https://api.safaricom.co.ke").rstrip("/")  # noqa: E731
_tok = {"v": None, "exp": 0}
FRIENDLY = {1: "Insufficient M-Pesa balance.", 2001: "Wrong M-Pesa PIN was entered.", 1032: "You cancelled the request.",
            1037: "The M-Pesa prompt timed out. Please try again.", 1019: "The request expired. Please try again.",
            1025: "The M-Pesa prompt could not be sent. Please try again.", 2006: "This M-Pesa account is locked. Contact Safaricom."}


def mpesa_ready():
    return all([env("DARAJA_CONSUMER_KEY") or env("MPESA_CONSUMER_KEY"), env("DARAJA_CONSUMER_SECRET") or env("MPESA_CONSUMER_SECRET"),
                env("MPESA_SHORTCODE"), env("MPESA_TILL_NUMBER"), env("MPESA_PASSKEY"), len(env("MPESA_CALLBACK_SECRET")) >= 16])


def callback_url():
    u = env("MPESA_CALLBACK_URL")
    if not (u.startswith("https://") and "..." not in u):
        u = f"{BASE_URL}/api/pay/callback/{env('MPESA_CALLBACK_SECRET')}"
    p = urlparse(u)
    return urlunparse(p._replace(netloc=p.netloc.lower()))


def daraja_token():
    if _tok["v"] and _tok["exp"] > time.time() + 60:
        return _tok["v"]
    key = env("DARAJA_CONSUMER_KEY") or env("MPESA_CONSUMER_KEY")
    sec = env("DARAJA_CONSUMER_SECRET") or env("MPESA_CONSUMER_SECRET")
    r = requests.get(f"{MP()}/oauth/v1/generate?grant_type=client_credentials", auth=(key, sec), timeout=15)
    r.raise_for_status()
    j = r.json()
    _tok.update(v=j["access_token"], exp=time.time() + int(j.get("expires_in", 3000)))
    return _tok["v"]


def _stk_auth():
    ts = local_now().strftime("%Y%m%d%H%M%S")
    pw = base64.b64encode(f"{env('MPESA_SHORTCODE')}{env('MPESA_PASSKEY')}{ts}".encode()).decode()
    return ts, pw


def stk_push(phone, amount, ref, desc):
    ts, pw = _stk_auth()
    body = {"BusinessShortCode": env("MPESA_SHORTCODE"), "Password": pw, "Timestamp": ts,
            "TransactionType": env("DARAJA_TRANSACTION_TYPE", "CustomerBuyGoodsOnline"), "Amount": int(amount),
            "PartyA": phone.lstrip("+"), "PartyB": env("MPESA_TILL_NUMBER"), "PhoneNumber": phone.lstrip("+"),
            "CallBackURL": callback_url(), "AccountReference": (ref or env("DARAJA_ACCOUNT_REFERENCE", "GEOPRAM"))[:12],
            "TransactionDesc": desc[:20]}
    r = requests.post(f"{MP()}/mpesa/stkpush/v1/processrequest", json=body, headers={"Authorization": "Bearer " + daraja_token()}, timeout=25)
    try:
        return r.json()
    except ValueError:
        return {"errorMessage": f"M-Pesa returned HTTP {r.status_code}"}


def stk_query(checkout_id):
    ts, pw = _stk_auth()
    r = requests.post(f"{MP()}/mpesa/stkpushquery/v1/query", headers={"Authorization": "Bearer " + daraja_token()}, timeout=20,
                      json={"BusinessShortCode": env("MPESA_SHORTCODE"), "Password": pw, "Timestamp": ts, "CheckoutRequestID": checkout_id})
    return r.json()


def finalize(p, code, desc, receipt=None, paid=None, from_status=("pending",)):
    status = "success" if code == 0 else "cancelled" if code == 1032 else "failed"
    msg = "Payment received." if code == 0 else FRIENDLY.get(code, (desc or "The payment did not go through.")[:140])
    r = db().payments.update_one({"_id": p["_id"], "status": {"$in": list(from_status)}}, {"$set": {
        "status": status, "result_code": code, "result_desc": msg, "receipt": receipt, "updated": utcnow(),
        **({"amount": int(paid)} if paid else {})}})
    if r.modified_count and status == "success":
        amt = int(paid or p["amount"])
        notify_admins(f"[GEOPRAM] Donation received: KES {amt}", rows_html({"Name": "Anonymous" if p.get("anonymous") else p["name"], "Email": p["email"], "Phone": p["phone"], "Amount": f"KES {amt}", "M-Pesa receipt": receipt, "Message": p.get("message")}), "New donation")
        send_mail(p["email"], "Thank you for supporting GEOPRAM", f"<p>Hi {H.escape(p['name'])},</p><p>We received your support of <b>KES {amt}</b>. Asante sana!</p>" + rows_html({"M-Pesa receipt": receipt, "Phone": p["phone"]}), "Payment received")


# ------------------------------------------------------------------ public routes
@app.before_request
def _origin_check():
    if request.method == "POST" and not request.path.startswith("/api/pay/callback") and not request.path.startswith("/api/mpesa/callback"):
        o = request.headers.get("Origin")
        if o and urlparse(o).netloc.lower() != request.host.lower():
            return jsonify(ok=False, error="Blocked cross-site request."), 403


@app.after_request
def _headers(r):
    r.headers.setdefault("X-Content-Type-Options", "nosniff")
    r.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    r.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    if request.path.startswith("/api/") or request.path.startswith(ADMIN_ROUTE):
        r.headers["Cache-Control"] = "no-store"
        if request.path.startswith(ADMIN_ROUTE):
            r.headers["X-Robots-Tag"] = "noindex, nofollow"
    return r


@app.errorhandler(ApiError)
def _api_error(e):
    return jsonify(ok=False, error=e.msg), e.code


@app.errorhandler(Exception)
def _any_error(e):
    if isinstance(e, HTTPException):
        if request.path.startswith("/api/") or request.path.startswith(ADMIN_ROUTE + "/api/"):
            return jsonify(ok=False, error=e.description), e.code
        return (render_template("404.html"), 404) if e.code == 404 else (e.description, e.code)
    app.logger.exception("unhandled: %s", e)
    return (jsonify(ok=False, error="Server error. Please try again."), 500) if request.path.startswith("/api/") else ("Server error", 500)


def active(i, today):
    return bool(i.get("enabled")) and (not i.get("start") or i["start"] <= today) and (not i.get("end") or i["end"] >= today)


def _md(s_):
    return (int(s_[5:7]), int(s_[8:10]))


def hol_active(h, today):
    """True when the holiday is switched on and today falls inside its dates (yearly ones ignore the year)."""
    if not h.get("enabled") or not h.get("start") or not h.get("end"):
        return False
    if not h.get("yearly"):
        return h["start"] <= today <= h["end"]
    try:
        a, b, c = _md(h["start"]), _md(h["end"]), _md(today)
    except ValueError:
        return False
    return (a <= c <= b) if a <= b else (c >= a or c <= b)


EFFECTS = {
    "balloons": """<style>.gpb{position:fixed;bottom:-140px;width:44px;height:56px;border-radius:50% 50% 48% 48%;opacity:.88;animation:gpb linear infinite}.gpb:after{content:"";position:absolute;left:50%;top:100%;height:46px;border-left:1px solid rgba(0,0,0,.3)}@keyframes gpb{to{transform:translate(28px,-130vh)}}</style>
<script>(function(){var c=['#e30613','#f0b54a','#25d366','#3b82f6','#a855f7','#ec4899'],h='';for(var i=0;i<18;i++)h+='<i class="gpb" style="left:'+(Math.random()*94)+'%;background:'+c[i%6]+';animation-duration:'+(9+Math.random()*10)+'s;animation-delay:-'+(Math.random()*12)+'s"></i>';document.currentScript.insertAdjacentHTML('afterend',h)})()</script>""",
    "snow": """<style>.gps{position:fixed;top:-30px;color:#d6ecff;text-shadow:0 0 4px rgba(0,0,0,.4);animation:gps linear infinite}@keyframes gps{to{transform:translate(40px,110vh) rotate(360deg)}}</style>
<script>(function(){var h='';for(var i=0;i<40;i++)h+='<i class="gps" style="left:'+(Math.random()*100)+'%;font-size:'+(10+Math.random()*16)+'px;animation-duration:'+(7+Math.random()*9)+'s;animation-delay:-'+(Math.random()*12)+'s">❄</i>';document.currentScript.insertAdjacentHTML('afterend',h)})()</script>""",
    "confetti": """<style>.gpc{position:fixed;top:-20px;width:9px;height:14px;opacity:.9;animation:gpc linear infinite}@keyframes gpc{to{transform:translate(60px,110vh) rotate(720deg)}}</style>
<script>(function(){var c=['#e30613','#f0b54a','#25d366','#3b82f6','#a855f7','#ec4899'],h='';for(var i=0;i<60;i++)h+='<i class="gpc" style="left:'+(Math.random()*100)+'%;background:'+c[i%6]+';animation-duration:'+(4+Math.random()*6)+'s;animation-delay:-'+(Math.random()*8)+'s"></i>';document.currentScript.insertAdjacentHTML('afterend',h)})()</script>""",
}


def greeting_html(text):
    return ('<style>@keyframes gpg{0%{opacity:0;transform:translate(-50%,-10px)}10%,85%{opacity:1;transform:translate(-50%,0)}100%{opacity:0;transform:translate(-50%,-10px)}}</style>'
            '<div style="position:fixed;top:96px;left:50%;transform:translateX(-50%);background:rgba(13,13,15,.88);color:#fff;padding:10px 22px;border-radius:99px;font:600 15px system-ui,sans-serif;'
            'border:2px solid #f0b54a;box-shadow:0 8px 24px rgba(0,0,0,.3);max-width:92vw;text-align:center;animation:gpg 9s ease forwards">🎉 ' + H.escape(text) + '</div>')


def eid_dates(gy):
    """Approximate Eid dates (tabular Islamic calendar). The real day depends on moon sighting, so admins adjust them."""
    def isl2greg(y, m, d):
        jd = d + math.ceil(29.5 * (m - 1)) + (y - 1) * 354 + (3 + 11 * y) // 30 + 1948440 - 1
        return date.fromordinal(jd - 1721425)
    out = {}
    for hy in range(int((gy - 622) * 1.0307) - 1, int((gy - 622) * 1.0307) + 3):
        for key, (m, d) in (("fitr", (10, 1)), ("adha", (12, 10))):
            dt = isl2greg(hy, m, d)
            if dt.year == gy:
                out[key] = dt
    return out


def easter(y):
    a, b, c = y % 19, y // 100, y % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g_ = (b - f + 1) // 3
    h_ = (19 * a + b - d - g_ + 15) % 30
    i, k = c // 4, c % 4
    l_ = (32 + 2 * e + 2 * i - h_ - k) % 7
    m = (a + 11 * h_ + 22 * l_) // 451
    mo, da = divmod(h_ + l_ - 7 * m + 114, 31)
    return date(y, mo, da + 1)


def holiday_presets(year):
    iso = lambda d_: d_.isoformat()  # noqa: E731
    e, ed = easter(year), eid_dates(year)
    P = [
        {"name": "Christmas & New Year", "effect": "pop", "start": f"{year}-12-15", "end": f"{year + 1}-01-05", "greeting": "Happy Holidays from GEOPRAM TECHNOLOGIES!", "yearly": True, "note": "15 Dec to 5 Jan"},
        {"name": "Easter", "effect": "confetti", "start": iso(e - timedelta(days=2)), "end": iso(e + timedelta(days=1)), "greeting": "Happy Easter from GEOPRAM TECHNOLOGIES!", "yearly": False, "note": "Good Friday to Easter Monday"},
        {"name": "Madaraka Day", "effect": "confetti", "start": f"{year}-05-31", "end": f"{year}-06-01", "greeting": "Happy Madaraka Day, Kenya! 🇰🇪", "yearly": True, "note": "1 June"},
        {"name": "Mashujaa Day", "effect": "greeting", "start": f"{year}-10-19", "end": f"{year}-10-20", "greeting": "Happy Mashujaa Day, Kenya! 🇰🇪", "yearly": True, "note": "20 October"},
        {"name": "Jamhuri Day", "effect": "confetti", "start": f"{year}-12-11", "end": f"{year}-12-12", "greeting": "Happy Jamhuri Day, Kenya! 🇰🇪", "yearly": True, "note": "12 December"},
    ]
    if "fitr" in ed:
        P.append({"name": "Eid al-Fitr", "effect": "balloons", "start": iso(ed["fitr"] - timedelta(days=1)), "end": iso(ed["fitr"] + timedelta(days=2)), "greeting": "Eid Mubarak from GEOPRAM TECHNOLOGIES!", "yearly": False, "note": "Approximate. Check the moon-sighting date"})
    if "adha" in ed:
        P.append({"name": "Eid al-Adha", "effect": "balloons", "start": iso(ed["adha"] - timedelta(days=1)), "end": iso(ed["adha"] + timedelta(days=2)), "greeting": "Eid Mubarak from GEOPRAM TECHNOLOGIES!", "yearly": False, "note": "Approximate. Check the moon-sighting date"})
    return P


def public_context(site, preview=False):
    now = local_now()
    today = now.strftime("%Y-%m-%d")
    ads = [a for a in site["ads"] if active(a, today)]
    live_h = [h for h in site["holidays"] if hol_active(h, today)]
    pop = next((h for h in live_h if h["effect"] == "pop"), None)
    overlays = [o["html"] for o in site["overlays"] if active(o, today)]
    for h in live_h:
        if h["effect"] in EFFECTS:
            overlays.append(EFFECTS[h["effect"]])
        if h["effect"] != "pop" and h.get("greeting"):
            overlays.append(greeting_html(h["greeting"]))
    try:
        dmin = max(1, int(site["texts"]["donate_min"]))
    except ValueError:
        dmin = 10
    ann = next((a for a in site["announcements"] if active(a, today) and a.get("text")), None)
    on = lambda k: [x for x in site[k] if x.get("enabled")]  # noqa: E731
    faqs = [f for f in on("faqs") if f.get("q") and f.get("a")]
    ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": f["q"], "acceptedAnswer": {"@type": "Answer", "text": f["a"]}} for f in faqs]} if faqs else None
    news = sorted(on("news"), key=lambda n: n.get("date") or "", reverse=True) if all(n.get("date") for n in on("news")) else on("news")
    return dict(site=site, T=site["texts"], icons=ICONS, ccs=COUNTRY_CODES, donate_min=dmin, preview=preview, ann=ann,
                banner=next((a for a in ads if a["placement"] == "banner"), None), popup=next((a for a in ads if a["placement"] == "popup"), None),
                cards=[a for a in ads if a["placement"] == "card"], overlays=overlays, holiday=bool(pop),
                holiday_greeting=(pop or {}).get("greeting") or site["texts"].get("holiday_greeting", ""),
                news=news, testimonials=on("testimonials"), logos=[x for x in on("logos") if x.get("image")], faqs=faqs, faq_ld=ld)


@app.get("/")
def index():
    preview = request.args.get("preview") == "1" and is_admin()
    ctx = public_context(get_site(draft=preview), preview)
    resp = app.make_response(render_template("index.html", **ctx))
    if preview:
        resp.headers["Cache-Control"] = "no-store"
        resp.headers["X-Robots-Tag"] = "noindex, nofollow"
    return resp


@app.get("/healthz")
def healthz():
    return {"ok": True}


@app.post("/api/otp/send")
def otp_send():
    email = s(jbody().get("email"), 120).lower()
    if not EMAIL_RE.match(email):
        raise ApiError("Enter a valid email address.")
    limit("otp-ip:" + client_ip(), 12, 3600)
    limit("otp-em:" + email, 5, 3600)
    if not otp_mail(email, issue_otp(email, "public"), "verification"):
        raise ApiError("We couldn’t send the code right now. Please try again shortly.", 502)
    return {"ok": True}


@app.post("/api/otp/verify")
def otp_verify():
    d = jbody()
    email = s(d.get("email"), 120).lower()
    limit("otpv-ip:" + client_ip(), 20, 3600)
    if not EMAIL_RE.match(email) or not check_otp(email, "public", d.get("code")):
        raise ApiError("That code is wrong or has expired.", 400)
    return {"ok": True, "token": vser.dumps({"e": email})}


@app.post("/api/contact")
def contact():
    d = jbody()
    email, _ = guard(d)
    limit("form-ip:" + client_ip(), 10, 3600)
    name, msg = s(d.get("name"), 80), ml(d.get("msg"), 3000)
    if len(name) < 2 or len(msg) < 5:
        raise ApiError("Please enter your name and a message.")
    phone = norm_phone(d.get("cc"), d.get("phone")) if d.get("phone") else ""
    store("contact", "message", {"name": name, "email": email, "phone": phone, "service": s(d.get("service"), 80), "message": msg},
          "Thanks for getting in touch. We’ve received your message and will reply soon.")
    return {"ok": True}


@app.post("/api/apply")
def apply_service():
    d = jbody()
    email, phone = guard(d, phone=True)
    limit("form-ip:" + client_ip(), 10, 3600)
    name, svc, desc = s(d.get("name"), 80), s(d.get("service"), 80), ml(d.get("details"), 3000)
    if len(name) < 2 or len(svc) < 2 or len(desc) < 10:
        raise ApiError("Please fill in your name, the service and a short description (10+ characters).")
    store("service", "service request", {"name": name, "email": email, "phone": phone, "organisation": s(d.get("org"), 120), "location": s(d.get("location"), 120),
                                         "service": svc, "budget": s(d.get("budget"), 60), "deadline": s(d.get("deadline"), 40), "details": desc},
          "Your service request has been received. Our team will review it and contact you.")
    return {"ok": True}


@app.post("/api/pay/start")
def pay_start():
    d = jbody()
    email, phone = guard(d, phone=True)
    name = s(d.get("name"), 80)
    try:
        dmin = max(1, int(get_site()["texts"]["donate_min"]))
    except ValueError:
        dmin = 10
    try:
        amount = int(float(d.get("amount")))
    except (TypeError, ValueError):
        raise ApiError("Enter an amount in KES.")
    if len(name) < 2:
        raise ApiError("Please enter your name.")
    if not dmin <= amount <= 150000:
        raise ApiError(f"Amount must be between KES {dmin} and KES 150,000.")
    if not phone.startswith("+254"):
        raise ApiError("M-Pesa payments need a Kenyan number (+254). From abroad, please use the contact form and we’ll help.")
    if not mpesa_ready():
        raise ApiError("Payments are not available right now. Please try again later.", 503)
    limit("pay-ip:" + client_ip(), 8, 3600)
    limit("pay-ph:" + phone, 5, 3600)
    p = {"pid": secrets.token_urlsafe(12), "name": name, "email": email, "phone": phone, "amount": amount, "status": "pending",
         "anonymous": bool(d.get("anonymous")), "message": ml(d.get("message"), 300), "created": utcnow(), "ip": client_ip()}
    db().payments.insert_one(p)
    try:
        res = stk_push(phone, amount, "GEOPRAM", "Support GEOPRAM")
    except Exception as e:
        app.logger.error("stk push failed: %s", e)
        db().payments.update_one({"pid": p["pid"]}, {"$set": {"status": "failed", "result_desc": "Could not reach M-Pesa."}})
        raise ApiError("We couldn’t reach M-Pesa. Please try again in a moment.", 502)
    if str(res.get("ResponseCode")) != "0":
        db().payments.update_one({"pid": p["pid"]}, {"$set": {"status": "failed", "result_desc": s(res.get("errorMessage") or res.get("CustomerMessage") or "Request rejected", 160)}})
        raise ApiError(s(res.get("CustomerMessage") or res.get("errorMessage") or "M-Pesa rejected the request.", 160), 502)
    db().payments.update_one({"pid": p["pid"]}, {"$set": {"checkout_id": res.get("CheckoutRequestID"), "merchant_id": res.get("MerchantRequestID")}})
    return {"ok": True, "pid": p["pid"]}


@app.get("/api/pay/status/<pid>")
def pay_status(pid):
    c = db().payments
    p = c.find_one({"pid": s(pid, 40)})
    if not p:
        raise ApiError("Payment not found.", 404)
    now = utcnow()
    if p["status"] == "pending" and p.get("checkout_id") and (now - p["created"]).total_seconds() >= 20 \
            and (not p.get("last_query") or (now - p["last_query"]).total_seconds() >= 10):
        c.update_one({"pid": pid}, {"$set": {"last_query": now}})
        try:
            q = stk_query(p["checkout_id"])
            if q.get("ResultCode") is not None and "errorCode" not in q:
                finalize(p, int(q["ResultCode"]), q.get("ResultDesc", ""))
        except Exception as e:
            app.logger.info("stk query: %s", e)
        p = c.find_one({"pid": pid})
    return {"ok": True, "status": p["status"], "message": p.get("result_desc"), "receipt": p.get("receipt"), "amount": p["amount"]}


@app.post("/api/pay/callback/<secret>")
@app.post("/api/mpesa/callback/<secret>")
def pay_callback(secret):
    want = env("MPESA_CALLBACK_SECRET")
    if len(want) < 16 or not hmac.compare_digest(secret, want):
        return jsonify(error="not found"), 404
    try:
        cb = (request.get_json(force=True, silent=True) or {})["Body"]["stkCallback"]
        p = db().payments.find_one({"checkout_id": cb["CheckoutRequestID"]})
        if p:
            meta = {i.get("Name"): i.get("Value") for i in (cb.get("CallbackMetadata") or {}).get("Item", [])}
            finalize(p, int(cb["ResultCode"]), cb.get("ResultDesc", ""), meta.get("MpesaReceiptNumber"), meta.get("Amount"))
    except Exception as e:
        app.logger.error("callback parse: %s", e)
    return jsonify(ResultCode=0, ResultDesc="Accepted")


# ------------------------------------------------------------------ visitor analytics (first-party, no cookies, no IP stored)
CLICKS = {"whatsapp": "WhatsApp", "hire": "Hire equipment", "email": "Email", "call": "Phone call", "donate": "Support / Donate", "apply": "Apply for service",
          "contact_form": "Contact form sent", "project": "Project link", "ad": "Ad / offer", "get_in_touch": "Get in touch", "news": "News link", "other": "Other link"}
SECTIONS = {"home", "services", "process", "projects", "offers", "news", "hire", "about", "testimonials", "faq", "contact"}
BOT_RE = re.compile(r"bot|crawl|spider|slurp|preview|headless|lighthouse|curl|wget|python-requests|monitor|uptime|facebookexternalhit|whatsapp", re.I)
REF_NAMES = {"l.facebook.com": "facebook.com", "m.facebook.com": "facebook.com", "lm.facebook.com": "facebook.com", "t.co": "x.com", "l.instagram.com": "instagram.com",
             "com.google.android.gm": "gmail", "mail.google.com": "gmail", "android-app": "android app"}
DOT = "\u00b7"


def stat_key(v, n=40):
    return re.sub(r"[^a-z0-9_\-\u00b7:]", "", str(v).lower().replace(".", DOT))[:n] or "x"


def unkey(k):
    return k.replace(DOT, ".")


@app.post("/api/t")
def track():
    d = jbody()
    ua = request.headers.get("User-Agent", "")
    if not ua or BOT_RE.search(ua) or is_admin():
        return ("", 204)
    if not hit("trk:" + client_ip(), 240, 3600):
        return ("", 204)
    kind, name = d.get("k"), s(d.get("n"), 30)
    inc = {}
    if kind == "view":
        inc["views"] = 1
        inc["pages.home"] = 1
        day = local_now().strftime("%Y-%m-%d")
        vid = hashlib.sha256(f"{TOKEN_SECRET}|{day}|{client_ip()}|{ua}".encode()).hexdigest()[:24]
        try:
            db().uv.insert_one({"_id": vid, "expires_at": utcnow() + timedelta(hours=40)})
            inc["uniques"] = 1
            host = urlparse(str(d.get("ref") or "")).netloc.lower().split(":")[0].removeprefix("www.")
            src = s(d.get("src"), 30).lower()
            if src:
                ref = src
            elif not host or host == request.host.lower().split(":")[0].removeprefix("www."):
                ref = "direct"
            else:
                ref = REF_NAMES.get(host, host)
            inc["refs." + stat_key(ref)] = 1
            cc = (request.headers.get("x-vercel-ip-country") or request.headers.get("cf-ipcountry") or "xx").upper()[:2]
            inc["countries." + stat_key(cc, 2)] = 1
            inc["devices." + ("tablet" if re.search(r"iPad|Tablet", ua) else "mobile" if re.search(r"Mobi|Android|iPhone", ua) else "desktop")] = 1
        except DuplicateKeyError:
            pass
    elif kind == "click" and name in CLICKS:
        inc["clicks." + name] = 1
    elif kind == "sec" and name in SECTIONS:
        inc["secs." + name] = 1
    if inc:
        try:
            db().stats.update_one({"_id": local_now().strftime("%Y-%m-%d")}, {"$inc": inc}, upsert=True)
        except Exception as e:
            app.logger.info("track: %s", e)
    return ("", 204)


# ------------------------------------------------------------------ admin console
ROLES = {
    "owner": {"label": "Owner", "desc": "Everything, including team, backups and security.", "perms": {"inbox", "payments", "content", "publish", "analytics", "backup", "team"}},
    "editor": {"label": "Editor", "desc": "Edit and publish page content, see analytics. No payments, team or backups.", "perms": {"content", "publish", "analytics"}},
    "support": {"label": "Bookings & payments", "desc": "Handle messages, service requests and M-Pesa payments. Cannot change text, prices or the site.", "perms": {"inbox", "payments"}},
    "viewer": {"label": "Viewer", "desc": "Look at analytics only.", "perms": {"analytics"}},
}
adm = Blueprint("adm", __name__, url_prefix=ADMIN_ROUTE)
PARTS = ["texts"] + list(LIST_SCHEMAS)


def current_admin():
    """Return {'email','role','name','perms'} for the signed-in admin, re-checked against the database on every call."""
    if "_adm" in g:
        return g._adm
    g._adm = None
    em = session.get("admin")
    if not em or session.get("exp", 0) <= time.time():
        return None
    try:
        st = db().admin_state.find_one({"_id": em})
        if st and session.get("iat", 0) < st.get("revoked_before", 0):
            return None
        if em in ADMIN_EMAILS:
            role, name = "owner", em
        else:
            a = db().admins.find_one({"email": em})
            if not a or not a.get("active", True):
                return None
            role, name = a.get("role", "viewer"), a.get("name") or em
    except Exception as e:
        app.logger.error("admin lookup: %s", e)
        return None
    if role not in ROLES:
        return None
    g._adm = {"email": em, "role": role, "name": name, "perms": sorted(ROLES[role]["perms"])}
    return g._adm


def is_admin():
    return current_admin() is not None


def can_sign_in(email):
    if email in ADMIN_EMAILS:
        return True
    a = db().admins.find_one({"email": email})
    return bool(a and a.get("active", True))


def need(perm=None):
    def deco(f):
        @wraps(f)
        def w(*a, **k):
            me = current_admin()
            if not me:
                return jsonify(ok=False, error="Please sign in again."), 401
            if perm and perm not in me["perms"]:
                return jsonify(ok=False, error="Your role doesn't allow that."), 403
            return f(*a, **k)
        return w
    return deco


def log_act(action, detail=""):
    me = current_admin() or {}
    try:
        db().activity.insert_one({"time": utcnow(), "who": me.get("email", "system"), "role": me.get("role", ""), "action": action, "detail": s(detail, 300),
                                  "ip": client_ip(), "expires_at": utcnow() + timedelta(days=365)})
    except Exception as e:
        app.logger.warning("activity log: %s", e)


@adm.before_request
def _csrf():
    if request.method in ("POST", "PUT", "PATCH", "DELETE") and request.endpoint not in ("adm.login_send", "adm.login_verify"):
        if not is_admin() or not hmac.compare_digest(request.headers.get("X-CSRF", ""), session.get("csrf", "")):
            return jsonify(ok=False, error="Session expired. Reload the page."), 403


@adm.get("/", strict_slashes=False)
def home():
    me = current_admin()
    if not me:
        return render_template("admin_login.html", base=ADMIN_ROUTE)
    return render_template("admin.html", base=ADMIN_ROUTE, csrf=session["csrf"], me=me, role_label=ROLES[me["role"]]["label"])


# ---- sign-in with lockout
@adm.post("/api/login/send")
def login_send():
    email = s(jbody().get("email"), 120).lower()
    limit("adm-ip:" + client_ip(), 10, 3600)
    if EMAIL_RE.match(email) and can_sign_in(email):
        if is_locked(email):
            raise ApiError("This account is locked for a while after too many wrong codes. Try again later.", 423)
        limit("adm-em:" + email, 6, 3600)
        if not otp_mail(email, issue_otp(email, "admin"), "admin sign-in"):
            raise ApiError("Could not send the code. Check the SMTP settings.", 502)
    return {"ok": True}  # same answer for unknown emails


LOCK_AFTER, LOCK_MINUTES = 5, 30


def is_locked(email):
    r = db().rl.find_one({"_id": "adm-lock:" + email})
    return bool(r and r["expires_at"] > utcnow())


def record_login(email, ok, note=""):
    try:
        db().logins.insert_one({"email": email, "ok": ok, "note": note, "time": utcnow(), "ip": client_ip(), "ua": s(request.headers.get("User-Agent"), 160),
                                "expires_at": utcnow() + timedelta(days=120)})
    except Exception as e:
        app.logger.warning("login log: %s", e)


@adm.post("/api/login/verify")
def login_verify():
    d = jbody()
    email = s(d.get("email"), 120).lower()
    limit("admv-ip:" + client_ip(), 15, 3600)
    known = EMAIL_RE.match(email) and can_sign_in(email)
    if is_locked(email):
        raise ApiError("Too many wrong codes. This account is locked for " + str(LOCK_MINUTES) + " minutes.", 423)
    if not known or not check_otp(email, "admin", d.get("code")):
        if hit("adm-fail:" + email, LOCK_AFTER - 1, 900) is False:  # the 5th wrong code inside 15 minutes locks the account
            db().rl.replace_one({"_id": "adm-lock:" + email}, {"_id": "adm-lock:" + email, "n": 1, "expires_at": utcnow() + timedelta(minutes=LOCK_MINUTES)}, upsert=True)
            if known:
                record_login(email, False, "locked after repeated wrong codes")
                send_mail(email, "[GEOPRAM] Admin sign-in locked", f"<p>There were {LOCK_AFTER} wrong sign-in codes in a row from IP {H.escape(client_ip())}. Sign-in is paused for {LOCK_MINUTES} minutes.</p><p>If this wasn’t you, open Security in the admin and use “Sign out of all devices”.</p>", "Sign-in locked")
        elif known:
            record_login(email, False, "wrong code")
        raise ApiError("That code is wrong or has expired.", 400)
    db().rl.delete_one({"_id": "adm-fail:" + email})
    session.clear()
    session.permanent = True
    session.update(admin=email, exp=time.time() + ADMIN_HOURS * 3600, iat=time.time(), csrf=secrets.token_urlsafe(24))
    g.pop("_adm", None)
    record_login(email, True)
    log_act("Signed in")
    return {"ok": True}


@adm.post("/api/logout")
def logout():
    session.clear()
    return {"ok": True}


def out_doc(d):
    r = {}
    for k, v in d.items():
        r[k] = str(v) if isinstance(v, ObjectId) else to_local(v).strftime("%Y-%m-%d %H:%M") if isinstance(v, datetime) else v
    r["id"] = r.pop("_id")
    return r


# ---- overview
@adm.get("/api/stats")
@need()
def stats():
    me = current_admin()
    P = set(me["perms"])
    out = {"ok": True, "me": me, "roles": {k: {"label": v["label"], "desc": v["desc"]} for k, v in ROLES.items()}}
    if "inbox" in P:
        sub = db().submissions
        out.update(new=sub.count_documents({"status": "new"}), contact=sub.count_documents({"type": "contact"}), service=sub.count_documents({"type": "service"}),
                   recent=[out_doc(x) for x in sub.find().sort("created", -1).limit(6)])
    if "payments" in P:
        raised = list(db().payments.aggregate([{"$match": {"status": "success"}}, {"$group": {"_id": None, "t": {"$sum": "$amount"}, "n": {"$sum": 1}}}]))
        out.update(raised=raised[0]["t"] if raised else 0, donations=raised[0]["n"] if raised else 0,
                   stuck=db().payments.count_documents({"status": "pending", "created": {"$lt": utcnow() - timedelta(minutes=5)}}))
    if "analytics" in P:
        days = [(local_now() - timedelta(days=i)).strftime("%Y-%m-%d") for i in range(7)]
        docs = list(db().stats.find({"_id": {"$in": days}}))
        out.update(views7=sum(x.get("views", 0) for x in docs), uniques7=sum(x.get("uniques", 0) for x in docs))
    if "content" in P:
        today = local_now().strftime("%Y-%m-%d")
        site = get_site()
        out.update(ads=sum(active(a, today) for a in site["ads"]), live_holidays=sum(hol_active(h, today) for h in site["holidays"]),
                   announcement=any(active(a, today) for a in site["announcements"]))
    return out


# ---- content (drafts, preview, publish, versions)
def changed_parts():
    live, dr = get_site(), get_site(draft=True)
    return [p for p in PARTS if live[p] != dr[p]] if has_draft() else []


@adm.get("/api/site")
@need("content")
def site_get():
    me = current_admin()
    return {"ok": True, "site": get_site(draft=True), "draft": {"exists": has_draft(), "changed": changed_parts()}, "schemas": LIST_SCHEMAS,
            "texts": [{"group": g_, "fields": [{"k": k, "l": l, "t": t_} for k, l, t_, _d in fs]} for g_, fs in TEXTS], "me": me,
            "presets": {str(y): holiday_presets(y) for y in (local_now().year, local_now().year + 1)}}


def ensure_draft():
    if not has_draft():
        live = db().site.find_one({"_id": "site"}) or {}
        db().site.replace_one({"_id": "draft"}, {**{k: v for k, v in live.items() if k != "_id"}, "_id": "draft"}, upsert=True)


def clean_item(part, raw):
    out = {}
    for f in LIST_SCHEMAS[part]:
        k, t_, v = f[0], f[2], (raw or {}).get(f[0])
        if t_ == "b":
            out[k] = bool(v)
        elif t_ == "s":
            out[k] = s(v, 300)
        elif t_ == "l":
            out[k] = ml(v, 1500)
        elif t_ == "c":
            out[k] = str(v or "")[:60000]
        elif t_ == "d":
            out[k] = v if re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(v or "")) else ""
        elif t_ == "sel":
            out[k] = v if v in f[3] else f[3][0]
        if k in ("url", "href", "image") and out[k]:
            out[k] = safe_url(out[k], k == "image" and part != "logos")
    return out


def clean_texts(raw):
    val = {k: (s(raw[k], 400) if TEXT_TYPES[k] == "s" else ml(raw[k], 4000)) for k in DEFAULT_TEXTS if k in raw}
    for k in ("logo_url", "hero_image"):
        if k in val and val[k]:
            val[k] = safe_url(val[k]) or DEFAULT_TEXTS[k]
    for k in ("hero_cta2_url", "hire_url"):
        if k in val:
            val[k] = safe_url(val[k]) or HIRE
    return val


def draft_reply(msg=None):
    return {"ok": True, "site": get_site(draft=True), "draft": {"exists": has_draft(), "changed": changed_parts()}, **({"msg": msg} if msg else {})}


@adm.put("/api/site/<part>")
@need("content")
def site_put(part):
    d = jbody()
    if part != "texts" and part not in LIST_SCHEMAS:
        raise ApiError("Unknown part.", 404)
    ensure_draft()
    if part == "texts":
        cur = (db().site.find_one({"_id": "draft"}) or {}).get("texts", {})
        db().site.update_one({"_id": "draft"}, {"$set": {"texts": {**cur, **clean_texts(d.get("texts") or {})}}})
    else:
        items = [clean_item(part, i) for i in (d.get("items") or [])[:LIST_CAPS.get(part, 60)] if isinstance(i, dict)]
        db().site.update_one({"_id": "draft"}, {"$set": {part: items}})
    log_act("Saved draft", part)
    return draft_reply()


@adm.post("/api/site/<part>/reset")
@need("content")
def site_reset(part):
    if part not in LIST_SCHEMAS and part != "texts":
        raise ApiError("Unknown part.", 404)
    ensure_draft()
    db().site.update_one({"_id": "draft"}, {"$unset": {part: ""}})
    log_act("Restored defaults in draft", part)
    return draft_reply()


def snapshot(note, doc=None):
    doc = doc if doc is not None else (db().site.find_one({"_id": "site"}) or {})
    me = current_admin() or {}
    db().versions.insert_one({"created": utcnow(), "by": me.get("email", "system"), "note": s(note, 120), "data": {k: v for k, v in doc.items() if k != "_id"}})
    old = list(db().versions.find({}, {"_id": 1}).sort("created", -1).skip(40))
    if old:
        db().versions.delete_many({"_id": {"$in": [o["_id"] for o in old]}})


@adm.post("/api/publish")
@need("publish")
def publish():
    dr = db().site.find_one({"_id": "draft"})
    if not dr:
        raise ApiError("There are no unpublished changes.")
    if db().versions.count_documents({}) == 0:
        snapshot("Original (before first publish)")
    parts = changed_parts()
    data = {k: v for k, v in dr.items() if k != "_id"}
    db().site.replace_one({"_id": "site"}, {**data, "_id": "site"}, upsert=True)
    db().site.delete_one({"_id": "draft"})
    snapshot("Published: " + (", ".join(parts) or "no changes"), data)
    log_act("Published", ", ".join(parts))
    return draft_reply("Published. Your changes are live.")


@adm.post("/api/discard")
@need("content")
def discard():
    db().site.delete_one({"_id": "draft"})
    log_act("Discarded draft")
    return draft_reply("Draft discarded.")


@adm.get("/api/versions")
@need("publish")
def versions():
    return {"ok": True, "items": [{"id": str(v["_id"]), "when": to_local(v["created"]).strftime("%Y-%m-%d %H:%M"), "by": v.get("by"), "note": v.get("note")}
                                  for v in db().versions.find({}, {"data": 0}).sort("created", -1).limit(40)]}


@adm.post("/api/versions/<vid>/restore")
@need("publish")
def version_restore(vid):
    v = db().versions.find_one({"_id": oid(vid)})
    if not v:
        raise ApiError("Version not found.", 404)
    snapshot("Before restoring an older version")
    db().site.replace_one({"_id": "site"}, {**v["data"], "_id": "site"}, upsert=True)
    db().site.delete_one({"_id": "draft"})
    snapshot("Restored version from " + to_local(v["created"]).strftime("%Y-%m-%d %H:%M"), v["data"])
    log_act("Restored an earlier version", v.get("note", ""))
    return draft_reply("Restored. That version is live now.")


def oid(v):
    try:
        return ObjectId(v)
    except (InvalidId, TypeError):
        raise ApiError("Not found.", 404)


# ---- inbox
@adm.get("/api/inbox")
@need("inbox")
def inbox():
    q = {k: request.args[k] for k in ("type", "status") if request.args.get(k) in ("contact", "service", "new", "read", "done")}
    return {"ok": True, "items": [out_doc(x) for x in db().submissions.find(q).sort("created", -1).limit(200)]}


@adm.patch("/api/inbox/<i>")
@need("inbox")
def inbox_set(i):
    st = jbody().get("status")
    if st not in ("new", "read", "done"):
        raise ApiError("Bad status.")
    db().submissions.update_one({"_id": oid(i)}, {"$set": {"status": st}})
    return {"ok": True}


@adm.delete("/api/inbox/<i>")
@need("inbox")
def inbox_del(i):
    db().submissions.delete_one({"_id": oid(i)})
    log_act("Deleted a message")
    return {"ok": True}


# ---- M-Pesa payments
def lc2utc(day, end=False):
    try:
        dt = datetime.strptime(day, "%Y-%m-%d")
    except ValueError:
        return None
    dt = dt + timedelta(days=1) if end else dt
    return dt - TZ.utcoffset(None)


def pay_filter(a):
    q = {}
    if a.get("status") in ("pending", "success", "failed", "cancelled"):
        q["status"] = a["status"]
    lo, hi = lc2utc(a.get("from", "")), lc2utc(a.get("to", ""), True)
    if lo or hi:
        q["created"] = {**({"$gte": lo} if lo else {}), **({"$lt": hi} if hi else {})}
    term = s(a.get("q"), 60)
    if term:
        digits = re.sub(r"\D", "", term)
        ors = [{f: {"$regex": re.escape(term), "$options": "i"}} for f in ("receipt", "name", "email", "pid", "checkout_id")]
        if len(digits) >= 5:
            ors.append({"phone": {"$regex": re.escape(digits[-9:])}})
        q["$or"] = ors
    return q


def pay_row(x):
    r = out_doc({k: v for k, v in x.items() if k not in ("ip", "last_query")})
    r["age_min"] = int((utcnow() - x["created"]).total_seconds() // 60) if x.get("status") == "pending" else 0
    return r


@adm.get("/api/payments")
@need("payments")
def payments():
    q, c = pay_filter(request.args), db().payments
    try:
        page = max(1, int(request.args.get("page", 1)))
    except ValueError:
        page = 1
    per = 25
    total = c.count_documents(q)
    agg = list(c.aggregate([{"$match": q}, {"$group": {"_id": "$status", "n": {"$sum": 1}, "amt": {"$sum": "$amount"}}}]))
    by = {r["_id"]: {"n": r["n"], "amt": r["amt"]} for r in agg}
    return {"ok": True, "total": total, "page": page, "pages": max(1, -(-total // per)), "by": by,
            "items": [pay_row(x) for x in c.find(q).sort("created", -1).skip((page - 1) * per).limit(per)]}


def csv_safe(v):
    v = "" if v is None else str(v)
    return "'" + v if v[:1] in ("=", "+", "-", "@", "\t", "\r") else v


PAY_COLS = [("Date", "created"), ("Name", "name"), ("Email", "email"), ("Phone", "phone"), ("Amount (KES)", "amount"), ("Status", "status"),
            ("M-Pesa receipt", "receipt"), ("Note", "result_desc"), ("Message", "message"), ("Payment ID", "pid")]


def pay_table(q, cap=10000):
    rows = [pay_row(x) for x in db().payments.find(q).sort("created", -1).limit(cap)]
    return [[r.get(k, "") if k == "amount" else csv_safe(r.get(k, "")) for _l, k in PAY_COLS] for r in rows]


def xlsx_bytes(sheets):
    """sheets: [(title, headers, rows)] -> .xlsx bytes."""
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    wb = Workbook()
    wb.remove(wb.active)
    for title, head, rows in sheets:
        ws = wb.create_sheet(re.sub(r"[\[\]:*?/\\]", "", title)[:31] or "Sheet")
        ws.append(head)
        for c in ws[1]:
            c.font, c.fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="0D0D0F")
        for r in rows:
            ws.append([x if isinstance(x, (int, float)) else str(x if x is not None else "")[:32000] for x in r])
        for i, h in enumerate(head, 1):
            width = max([len(str(h))] + [min(len(str(r[i - 1])), 60) for r in rows[:200] if i - 1 < len(r)])
            ws.column_dimensions[ws.cell(1, i).column_letter].width = min(max(10, width + 2), 62)
        ws.freeze_panes = "A2"
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


@adm.get("/api/payments/export")
@need("payments")
def payments_export():
    fmt = "xlsx" if request.args.get("fmt") == "xlsx" else "csv"
    rows, head = pay_table(pay_filter(request.args)), [l for l, _k in PAY_COLS]
    stamp = local_now().strftime("%Y-%m-%d")
    log_act("Exported payments", fmt)
    if fmt == "xlsx":
        return Response(xlsx_bytes([("M-Pesa payments", head, rows)]), mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        headers={"Content-Disposition": f"attachment; filename=geopram-payments-{stamp}.xlsx"})
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(head)
    w.writerows(rows)
    return Response("\ufeff" + buf.getvalue(), mimetype="text/csv; charset=utf-8", headers={"Content-Disposition": f"attachment; filename=geopram-payments-{stamp}.csv"})


@adm.post("/api/payments/<pid>/recheck")
@need("payments")
def payment_recheck(pid):
    p = db().payments.find_one({"pid": s(pid, 40)})
    if not p:
        raise ApiError("Payment not found.", 404)
    if p["status"] == "success":
        return {"ok": True, "status": "success", "msg": "Already marked as paid."}
    if not p.get("checkout_id"):
        raise ApiError("This payment never reached M-Pesa, so there is nothing to check. Use Retry instead.")
    if not mpesa_ready():
        raise ApiError("M-Pesa is not configured.", 503)
    limit("adm-rc:" + pid, 12, 3600, "Too many checks on this payment. Try again later.")
    try:
        q = stk_query(p["checkout_id"])
    except Exception as e:
        app.logger.error("recheck: %s", e)
        raise ApiError("Couldn’t reach M-Pesa. Try again in a minute.", 502)
    if q.get("ResultCode") is None or "errorCode" in q:
        return {"ok": True, "status": p["status"], "msg": s(q.get("errorMessage") or "M-Pesa is still processing this payment. Check again in a minute.", 160)}
    finalize(p, int(q["ResultCode"]), q.get("ResultDesc", ""), from_status=("pending", "failed", "cancelled"))
    p = db().payments.find_one({"pid": p["pid"]})
    log_act("Re-checked payment", f"{p['phone']} KES {p['amount']} -> {p['status']}")
    return {"ok": True, "status": p["status"], "msg": p.get("result_desc") or p["status"]}


@adm.post("/api/payments/<pid>/retry")
@need("payments")
def payment_retry(pid):
    o = db().payments.find_one({"pid": s(pid, 40)})
    if not o:
        raise ApiError("Payment not found.", 404)
    if o["status"] == "success":
        raise ApiError("That payment already succeeded.")
    if not mpesa_ready():
        raise ApiError("M-Pesa is not configured.", 503)
    limit("adm-retry:" + o["pid"], 3, 3600, "This payment was retried too many times.")
    p = {"pid": secrets.token_urlsafe(12), "name": o["name"], "email": o["email"], "phone": o["phone"], "amount": o["amount"], "status": "pending", "anonymous": o.get("anonymous", False),
         "message": o.get("message", ""), "created": utcnow(), "ip": client_ip(), "retry_of": o["pid"]}
    db().payments.insert_one(p)
    try:
        res = stk_push(p["phone"], p["amount"], "GEOPRAM", "Support GEOPRAM")
    except Exception as e:
        app.logger.error("retry push: %s", e)
        db().payments.update_one({"pid": p["pid"]}, {"$set": {"status": "failed", "result_desc": "Could not reach M-Pesa."}})
        raise ApiError("Couldn’t reach M-Pesa. Try again shortly.", 502)
    if str(res.get("ResponseCode")) != "0":
        msg = s(res.get("errorMessage") or res.get("CustomerMessage") or "Request rejected", 160)
        db().payments.update_one({"pid": p["pid"]}, {"$set": {"status": "failed", "result_desc": msg}})
        raise ApiError(msg, 502)
    db().payments.update_one({"pid": p["pid"]}, {"$set": {"checkout_id": res.get("CheckoutRequestID"), "merchant_id": res.get("MerchantRequestID")}})
    db().payments.update_one({"_id": o["_id"]}, {"$set": {"retried": True}})
    log_act("Retried payment", f"{p['phone']} KES {p['amount']}")
    return {"ok": True, "msg": "A new M-Pesa prompt was sent to " + p["phone"] + "."}


@adm.get("/api/revenue")
@need("payments")
def revenue():
    monthly = request.args.get("mode") == "monthly"
    now = local_now()
    if monthly:
        keys = []
        y, m = now.year, now.month
        for _ in range(12):
            keys.append(f"{y}-{m:02d}")
            m -= 1
            if m == 0:
                y, m = y - 1, 12
        keys.reverse()
        since = lc2utc(keys[0] + "-01")
    else:
        keys = [(now - timedelta(days=i)).strftime("%Y-%m-%d") for i in range(29, -1, -1)]
        since = lc2utc(keys[0])
    tot, cnt = dict.fromkeys(keys, 0), dict.fromkeys(keys, 0)
    for x in db().payments.find({"status": "success", "created": {"$gte": since}}):
        k = to_local(x.get("updated") or x["created"]).strftime("%Y-%m" if monthly else "%Y-%m-%d")
        if k in tot:
            tot[k] += int(x.get("amount", 0))
            cnt[k] += 1
    return {"ok": True, "mode": "monthly" if monthly else "daily", "points": [{"k": k, "amt": tot[k], "n": cnt[k]} for k in keys], "total": sum(tot.values()), "count": sum(cnt.values())}


# ---- analytics
@adm.get("/api/analytics")
@need("analytics")
def analytics():
    try:
        n = min(max(int(request.args.get("days", 30)), 7), 180)
    except ValueError:
        n = 30
    now = local_now()
    days = [(now - timedelta(days=i)).strftime("%Y-%m-%d") for i in range(2 * n - 1, -1, -1)]
    docs = {d["_id"]: d for d in db().stats.find({"_id": {"$in": days}})}
    cur, prev = days[n:], days[:n]

    def tot(ds, f):
        return sum(docs.get(d, {}).get(f, 0) for d in ds)

    def merge(field):
        m = {}
        for d in cur:
            for k, v in (docs.get(d, {}).get(field) or {}).items():
                m[unkey(k)] = m.get(unkey(k), 0) + v
        return sorted(({"k": k, "n": v} for k, v in m.items()), key=lambda r: -r["n"])[:12]

    clicks = merge("clicks")
    for c in clicks:
        c["label"] = CLICKS.get(c["k"], c["k"])
    secs = merge("secs")
    return {"ok": True, "days": n, "views": tot(cur, "views"), "uniques": tot(cur, "uniques"), "prev_views": tot(prev, "views"), "prev_uniques": tot(prev, "uniques"),
            "series": [{"d": d, "v": docs.get(d, {}).get("views", 0), "u": docs.get(d, {}).get("uniques", 0)} for d in cur],
            "pages": [{"k": "Home page", "n": tot(cur, "views")}] if tot(cur, "views") else [], "refs": merge("refs"), "countries": merge("countries"), "devices": merge("devices"),
            "clicks": clicks, "sections": secs}


# ---- team, roles, activity, security
@adm.get("/api/team")
@need("team")
def team():
    me = current_admin()
    items = [out_doc({k: v for k, v in a.items()}) for a in db().admins.find().sort("created", 1)]
    return {"ok": True, "owners": sorted(ADMIN_EMAILS), "items": items, "roles": {k: {"label": v["label"], "desc": v["desc"]} for k, v in ROLES.items()}, "me": me["email"]}


@adm.post("/api/team")
@need("team")
def team_add():
    d = jbody()
    email, role, name = s(d.get("email"), 120).lower(), d.get("role"), s(d.get("name"), 60)
    if not EMAIL_RE.match(email):
        raise ApiError("Enter a valid email address.")
    if role not in ROLES:
        raise ApiError("Choose a role.")
    if email in ADMIN_EMAILS:
        raise ApiError("That person is already an owner.")
    if db().admins.find_one({"email": email}):
        raise ApiError("That person is already on the team.")
    if db().admins.count_documents({}) >= 30:
        raise ApiError("Team is full.")
    db().admins.insert_one({"email": email, "name": name, "role": role, "active": True, "created": utcnow(), "added_by": current_admin()["email"]})
    send_mail(email, "You’ve been added to the GEOPRAM admin", f"<p>You can now sign in as <b>{H.escape(ROLES[role]['label'])}</b>.</p><p>Open <a href=\"{H.escape(BASE_URL + ADMIN_ROUTE)}\">{H.escape(BASE_URL + ADMIN_ROUTE)}</a>, type this email address and we’ll send you a 6-digit code.</p>", "Admin access")
    log_act("Added team member", f"{email} as {role}")
    return {"ok": True}


@adm.patch("/api/team/<i>")
@need("team")
def team_edit(i):
    d, upd = jbody(), {}
    if d.get("role") in ROLES:
        upd["role"] = d["role"]
    if "active" in d:
        upd["active"] = bool(d["active"])
    if "name" in d:
        upd["name"] = s(d["name"], 60)
    a = db().admins.find_one({"_id": oid(i)})
    if not a:
        raise ApiError("Not found.", 404)
    if upd:
        db().admins.update_one({"_id": a["_id"]}, {"$set": upd})
    if upd.get("active") is False or "role" in upd:
        db().admin_state.update_one({"_id": a["email"]}, {"$set": {"revoked_before": time.time()}}, upsert=True)
    log_act("Changed team member", f"{a['email']} {upd}")
    return {"ok": True}


@adm.delete("/api/team/<i>")
@need("team")
def team_del(i):
    a = db().admins.find_one({"_id": oid(i)})
    if a:
        db().admins.delete_one({"_id": a["_id"]})
        db().admin_state.update_one({"_id": a["email"]}, {"$set": {"revoked_before": time.time()}}, upsert=True)
        log_act("Removed team member", a["email"])
    return {"ok": True}


@adm.post("/api/team/<i>/signout")
@need("team")
def team_signout(i):
    a = db().admins.find_one({"_id": oid(i)})
    if not a:
        raise ApiError("Not found.", 404)
    db().admin_state.update_one({"_id": a["email"]}, {"$set": {"revoked_before": time.time()}}, upsert=True)
    log_act("Signed a team member out everywhere", a["email"])
    return {"ok": True}


@adm.get("/api/activity")
@need("team")
def activity():
    return {"ok": True, "items": [out_doc({k: v for k, v in x.items() if k != "expires_at"}) for x in db().activity.find().sort("time", -1).limit(200)]}


@adm.get("/api/security")
@need()
def security():
    me = current_admin()
    q = {} if "team" in me["perms"] else {"email": me["email"]}
    return {"ok": True, "logins": [out_doc({k: v for k, v in x.items() if k != "expires_at"}) for x in db().logins.find(q).sort("time", -1).limit(30)],
            "lock_after": LOCK_AFTER, "lock_minutes": LOCK_MINUTES, "session_hours": ADMIN_HOURS, "me": me["email"]}


@adm.post("/api/signout-all")
@need()
def signout_all():
    em = current_admin()["email"]
    log_act("Signed out of all devices")
    db().admin_state.update_one({"_id": em}, {"$set": {"revoked_before": time.time() + 1}}, upsert=True)
    session.clear()
    return {"ok": True}


# ---- backups (JSON = complete copy, XLSX = readable in Excel)
def bson_safe(v):
    if isinstance(v, ObjectId):
        return str(v)
    if isinstance(v, datetime):
        return v.replace(tzinfo=timezone.utc).isoformat()
    if isinstance(v, dict):
        return {k: bson_safe(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [bson_safe(x) for x in v]
    return v


def get_settings():
    d = db().settings.find_one({"_id": "backup"}) or {}
    default_to = (sorted(ADMIN_EMAILS) or [env("DOCS_EMAIL")])[0] if (ADMIN_EMAILS or env("DOCS_EMAIL")) else ""
    return {"email": d.get("email") or default_to, "freq": d.get("freq", "weekly"), "formats": d.get("formats") or ["json", "xlsx"],
            "last": d.get("last"), "last_status": d.get("last_status", "")}


def build_backup():
    d = db()
    strip = lambda rows: [bson_safe({k: v for k, v in r.items() if k not in ("ip", "expires_at")}) for r in rows]  # noqa: E731
    return {"meta": {"app": "GEOPRAM TECHNOLOGIES", "made": utcnow().replace(tzinfo=timezone.utc).isoformat(), "version": 1,
                     "note": "content = the live site. Use Backups > Restore in the admin to load content back as a draft."},
            "content": bson_safe({k: v for k, v in (d.site.find_one({"_id": "site"}) or {}).items() if k != "_id"}),
            "draft": bson_safe({k: v for k, v in (d.site.find_one({"_id": "draft"}) or {}).items() if k != "_id"}),
            "messages": strip(d.submissions.find().sort("created", 1)), "payments": strip(d.payments.find().sort("created", 1)),
            "team": strip(d.admins.find()), "analytics_daily": strip(d.stats.find().sort("_id", 1)), "settings": bson_safe(get_settings())}


def backup_json(b):
    return json.dumps(b, ensure_ascii=False, indent=1).encode()


def flat(v):
    return json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v


def backup_xlsx(b):
    sheets = []
    site = _merge(b["content"])
    sheets.append(("Page text", ["Key", "Value"], [[k, v] for k, v in site["texts"].items()]))
    for part, schema in LIST_SCHEMAS.items():
        cols = [f[0] for f in schema]
        sheets.append((part.replace("_", " ").title(), [f[1][:40] for f in schema], [[flat(i.get(c, "")) for c in cols] for i in site[part]]))

    def table(title, rows, skip=("id",)):
        cols = []
        for r in rows:
            cols += [k for k in r if k not in cols and k not in skip]
        sheets.append((title, cols or ["(empty)"], [[csv_safe(flat(r.get(c, ""))) if not isinstance(r.get(c), (int, float)) else r.get(c) for c in cols] for r in rows]))
    table("Messages", [{**r, "_id": None} for r in b["messages"]], ("_id", "id"))
    table("Payments", b["payments"], ("_id", "id"))
    table("Team", b["team"], ("_id", "id"))
    an = []
    for r in b["analytics_daily"]:
        an.append({"Date": r["_id"], "Views": r.get("views", 0), "Visitors": r.get("uniques", 0), "Clicks": sum((r.get("clicks") or {}).values()),
                   "Top sources": ", ".join(f"{unkey(k)} ({v})" for k, v in sorted((r.get("refs") or {}).items(), key=lambda x: -x[1])[:3])})
    table("Analytics", an)
    return xlsx_bytes(sheets)


def backup_files(formats):
    b, stamp, out = build_backup(), local_now().strftime("%Y-%m-%d"), []
    if "json" in formats:
        out.append((f"geopram-backup-{stamp}.json", backup_json(b), "application/json"))
    if "xlsx" in formats:
        out.append((f"geopram-backup-{stamp}.xlsx", backup_xlsx(b), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"))
    return out, b


def send_backup(reason):
    st = get_settings()
    if not st["email"]:
        return False, "No backup email set."
    files, b = backup_files(st["formats"])
    size = sum(len(f[1]) for f in files)
    big = size > 18 * 1024 * 1024
    inner = (f"<p>Your {reason} backup is {'attached' if not big else 'too large to attach. Download it from the admin (Backups)'}.</p>"
             + rows_html({"Messages": len(b["messages"]), "Payments": len(b["payments"]), "Analytics days": len(b["analytics_daily"]), "Team members": len(b["team"]),
                          "Files": ", ".join(f[0] for f in files)}) + "<p>Keep this email private: it contains customer phone numbers and emails.</p>")
    ok = send_mail(st["email"], f"[GEOPRAM] {reason.capitalize()} backup {local_now().strftime('%d %b %Y')}", inner, "Your backup", attachments=None if big else files)
    db().settings.update_one({"_id": "backup"}, {"$set": {"last": utcnow(), "last_status": "sent" if ok else "email failed"} if ok else {"last_status": "email failed"}}, upsert=True)
    return ok, "Backup emailed to " + st["email"] if ok else "Could not send the email. Check the SMTP settings."


@adm.get("/api/backup")
@need("backup")
def backup_info():
    st = get_settings()
    last = st.pop("last", None)
    st["last"] = to_local(last).strftime("%Y-%m-%d %H:%M") if last else None
    b = db()
    return {"ok": True, "settings": st, "counts": {"messages": b.submissions.count_documents({}), "payments": b.payments.count_documents({}), "team": b.admins.count_documents({})}}


@adm.get("/api/backup/download")
@need("backup")
def backup_download():
    fmt = "xlsx" if request.args.get("fmt") == "xlsx" else "json"
    b = build_backup()
    stamp = local_now().strftime("%Y-%m-%d")
    log_act("Downloaded backup", fmt)
    if fmt == "xlsx":
        return Response(backup_xlsx(b), mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", headers={"Content-Disposition": f"attachment; filename=geopram-backup-{stamp}.xlsx"})
    return Response(backup_json(b), mimetype="application/json", headers={"Content-Disposition": f"attachment; filename=geopram-backup-{stamp}.json"})


@adm.put("/api/backup/settings")
@need("backup")
def backup_settings():
    d = jbody()
    upd = {}
    if d.get("freq") in ("weekly", "daily", "monthly", "off"):
        upd["freq"] = d["freq"]
    fm = [f for f in (d.get("formats") or []) if f in ("json", "xlsx")]
    if "formats" in d:
        if not fm:
            raise ApiError("Pick at least one file format.")
        upd["formats"] = fm
    if upd:
        db().settings.update_one({"_id": "backup"}, {"$set": upd}, upsert=True)
        log_act("Changed backup settings", str(upd))
    return {"ok": True}


@adm.post("/api/backup/email/send")
@need("backup")
def backup_email_send():
    email = s(jbody().get("email"), 120).lower()
    if not EMAIL_RE.match(email):
        raise ApiError("Enter a valid email address.")
    limit("bk-em:" + current_admin()["email"], 6, 3600)
    if not otp_mail(email, issue_otp(email, "bkemail"), "backup email"):
        raise ApiError("Couldn’t send the code. Check the SMTP settings.", 502)
    return {"ok": True}


@adm.post("/api/backup/email/verify")
@need("backup")
def backup_email_verify():
    d = jbody()
    email = s(d.get("email"), 120).lower()
    if not EMAIL_RE.match(email) or not check_otp(email, "bkemail", d.get("code")):
        raise ApiError("That code is wrong or has expired.")
    db().settings.update_one({"_id": "backup"}, {"$set": {"email": email}}, upsert=True)
    log_act("Changed backup email", email)
    return {"ok": True}


@adm.post("/api/backup/send-now")
@need("backup")
def backup_send_now():
    limit("bk-now:" + current_admin()["email"], 5, 3600)
    ok, msg = send_backup("manual")
    log_act("Emailed a backup now", msg)
    if not ok:
        raise ApiError(msg, 502)
    return {"ok": True, "msg": msg}


@adm.post("/api/backup/restore")
@need("backup")
def backup_restore():
    c = jbody().get("content")
    if not isinstance(c, dict):
        raise ApiError("That file doesn’t look like a GEOPRAM backup.")
    ensure_draft()
    upd = {"texts": clean_texts(c.get("texts") or {})}
    for part in LIST_SCHEMAS:
        if isinstance(c.get(part), list):
            upd[part] = [clean_item(part, i) for i in c[part][:LIST_CAPS.get(part, 60)] if isinstance(i, dict)]
    db().site.update_one({"_id": "draft"}, {"$set": upd})
    log_act("Loaded a backup into the draft")
    return draft_reply("Backup loaded as a draft. Preview it, then publish.")


app.register_blueprint(adm)


@app.get("/api/cron/backup")
def cron_backup():
    """Called once a day by Vercel Cron (see vercel.json). Sends the emailed backup when it is due."""
    secret = env("CRON_SECRET")
    got = request.headers.get("Authorization", "")
    if len(secret) < 16 or not hmac.compare_digest(got, "Bearer " + secret):
        return jsonify(error="not found"), 404
    st = get_settings()
    gap = {"daily": 0.9, "weekly": 6.9, "monthly": 29.5}.get(st["freq"])
    if gap is None:
        return {"ok": True, "sent": False, "reason": "scheduled backups are off"}
    if st["last"] and (utcnow() - st["last"]).total_seconds() < gap * 86400:
        return {"ok": True, "sent": False, "reason": "not due yet"}
    ok, msg = send_backup(st["freq"])
    return {"ok": ok, "sent": ok, "msg": msg}


if __name__ == "__main__":
    app.run(debug=not PROD, port=int(env("PORT", "5000")))

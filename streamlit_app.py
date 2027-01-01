"""
Health Plus — Full-featured Streamlit application.

Ports all Health Plus Expo/React Native features (home companion, health pulse,
smart reminders, health journey timeline, appointments booking/management,
daily checkups & vitals trends, prescriptions & medicine alarms, hospital
directory with map & Haversine distance sorting, hospital/doctor registration,
and patient profile switching) so the app deploys cleanly on Streamlit
Community Cloud.
"""

from __future__ import annotations

import copy
import datetime as dt
import html
import json
import math
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

# ---------------------------------------------------------------------------
# Page Config & Theme Styling (matched to constants/colors.ts)
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Health Plus",
    page_icon="💚",
    layout="wide",
    initial_sidebar_state="expanded",
)

COLORS = {
    "primary": "#0F172A",
    "primary_light": "#1E293B",
    "accent": "#0D9488",
    "accent_light": "#14B8A6",
    "blue": "#0284C7",
    "blue_light": "#E0F2FE",
    "mint": "#CCFBF1",
    "background": "#F0F7F9",
    "surface": "#FFFFFF",
    "text": "#0F172A",
    "muted": "#64748B",
    "border": "#D1E5E9",
    "success": "#10B981",
    "warning": "#F59E0B",
    "danger": "#F43F5E",
}

SPECIALIZATIONS = [
    "Orthopedics",
    "Dermatology",
    "Gynecology",
    "Surgery",
    "Cardiology",
    "Pediatrics",
    "Neurology",
    "General Medicine",
]

SPECIALIZATION_BADGE_COLORS = {
    "Orthopedics": ("#2563EB", "#EFF6FF"),
    "Dermatology": ("#0D9488", "#CCFBF1"),
    "Gynecology": ("#DB2777", "#FCE7F3"),
    "Surgery": ("#7C3AED", "#F3E8FF"),
    "Cardiology": ("#E11D48", "#FFE4E6"),
    "Pediatrics": ("#D97706", "#FEF3C7"),
    "Neurology": ("#4F46E5", "#E0E7FF"),
    "General Medicine": ("#059669", "#D1FAE5"),
}

LOCATION_PRESETS = {
    "San Francisco Downtown": (37.7749, -122.4194),
    "Pacific Heights, SF": (37.7925, -122.4382),
    "Sunset District, SF": (37.7590, -122.4870),
    "SoMa / Financial District, SF": (37.7855, -122.4008),
    "Custom coordinates": None,
}

DEFAULT_DATA_PATHS = [
    Path(__file__).resolve().parent / "server" / "data.json",
    Path(__file__).resolve().parent / "data.json",
]

DEFAULT_HOSPITAL_IMG = (
    "https://images.unsplash.com/photo-1519494026892-80bbd2d6fd0d?w=800&auto=format&fit=crop&q=80"
)
DEFAULT_DOCTOR_AVATAR = (
    "https://images.unsplash.com/photo-1559839734-2b71ea197ec2?w=300&auto=format&fit=crop&q=80"
)
DEFAULT_USER_AVATAR = (
    "https://images.unsplash.com/photo-1544005313-94ddf0286df2?w=300&auto=format&fit=crop&q=80"
)


def inject_styles() -> None:
    st.markdown(
        f"""
        <style>
        .stApp {{
            background-color: {COLORS["background"]};
            color: {COLORS["text"]};
        }}
        .hp-card {{
            background: {COLORS["surface"]};
            border: 1px solid {COLORS["border"]};
            border-radius: 16px;
            padding: 18px 20px;
            margin-bottom: 14px;
            box-shadow: 0 2px 10px rgba(13, 148, 136, 0.05);
        }}
        .hp-hero {{
            background: linear-gradient(135deg, {COLORS["primary"]} 0%, #0F3D4E 60%, {COLORS["accent"]} 100%);
            color: #FFFFFF;
            border-radius: 20px;
            padding: 24px 26px;
            margin-bottom: 18px;
        }}
        .hp-hero h1 {{
            color: #FFFFFF;
            margin: 0 0 6px 0;
            font-size: 1.9rem;
            font-weight: 800;
        }}
        .hp-hero p {{
            color: #E2F1F3;
            margin: 0;
            font-size: 0.98rem;
        }}
        .hp-pulse-badge {{
            display: inline-block;
            padding: 5px 12px;
            border-radius: 999px;
            font-size: 0.8rem;
            font-weight: 700;
            margin-bottom: 8px;
        }}
        .hp-banner {{
            border-radius: 14px;
            padding: 14px 18px;
            margin-bottom: 14px;
            border-left: 5px solid {COLORS["blue"]};
            background: {COLORS["blue_light"]};
            color: {COLORS["primary"]};
        }}
        .hp-banner.warning {{
            border-left-color: {COLORS["warning"]};
            background: #FEF3C7;
        }}
        .hp-banner.success {{
            border-left-color: {COLORS["success"]};
            background: #D1FAE5;
        }}
        .hp-pill {{
            display: inline-block;
            padding: 3px 10px;
            border-radius: 999px;
            font-size: 0.78rem;
            font-weight: 700;
            margin-right: 6px;
            margin-bottom: 4px;
        }}
        .hp-timeline-item {{
            display: flex;
            gap: 12px;
            align-items: flex-start;
            background: {COLORS["surface"]};
            border: 1px solid {COLORS["border"]};
            border-radius: 14px;
            padding: 12px 16px;
            margin-bottom: 10px;
        }}
        .hp-dot {{
            width: 12px;
            height: 12px;
            border-radius: 50%;
            margin-top: 6px;
            flex-shrink: 0;
        }}
        .hp-muted {{
            color: {COLORS["muted"]};
            font-size: 0.88rem;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Seed Data (mirrored from store/useHealthStore.ts and server/data.json)
# ---------------------------------------------------------------------------
INITIAL_USERS: list[dict[str, Any]] = [
    {
        "id": "user-1",
        "name": "Sarah Johnson",
        "email": "sarah.j@healthplus.org",
        "avatar": "https://images.unsplash.com/photo-1544005313-94ddf0286df2?w=300&auto=format&fit=crop&q=80",
        "age": 32,
        "bloodGroup": "A+",
        "checkupTime": "10:00 AM",
        "remindersEnabled": True,
        "missedCheckupFollowUp": True,
    },
    {
        "id": "user-2",
        "name": "John Doe",
        "email": "john.doe@healthplus.org",
        "avatar": "https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=300&auto=format&fit=crop&q=80",
        "age": 45,
        "bloodGroup": "O+",
        "checkupTime": "09:00 AM",
        "remindersEnabled": True,
        "missedCheckupFollowUp": False,
    },
    {
        "id": "user-3",
        "name": "Alex Smith",
        "email": "alex.smith@healthplus.org",
        "avatar": "https://images.unsplash.com/photo-1500648767791-00dcc994a43e?w=300&auto=format&fit=crop&q=80",
        "age": 28,
        "bloodGroup": "B+",
        "checkupTime": "02:00 PM",
        "remindersEnabled": False,
        "missedCheckupFollowUp": True,
    },
]

INITIAL_HOSPITALS: list[dict[str, Any]] = [
    {
        "id": "hosp-1",
        "name": "Metro Orthopedic Center",
        "address": "789 Bones Blvd, Richmond Area, SF",
        "latitude": 37.7831,
        "longitude": -122.441,
        "specializations": ["Orthopedics"],
        "contactCall": "+1 (415) 555-0377",
        "contactEmail": "care@metroortho.com",
        "rating": 4.6,
        "image": "https://images.unsplash.com/photo-1586773860418-d3b3da96a362?w=800&auto=format&fit=crop&q=80",
        "doctors": [
            {
                "id": "doc-1",
                "name": "Dr. Michael Chen",
                "specialization": "Orthopedics",
                "experience": 10,
                "availability": "Wed-Fri: 11:00 AM - 5:00 PM",
                "contactCall": "+1 (415) 555-0301",
                "contactEmail": "m.chen@metroortho.com",
                "slots": ["11:00 AM", "01:00 PM", "03:00 PM", "04:30 PM"],
                "avatar": "https://images.unsplash.com/photo-1612349317150-e413f6a5b16d?w=300&auto=format&fit=crop&q=80",
            }
        ],
    },
    {
        "id": "hosp-2",
        "name": "Bay Dermatology Institute",
        "address": "220 Skin Care Lane, Pacific Heights, SF",
        "latitude": 37.7912,
        "longitude": -122.4358,
        "specializations": ["Dermatology"],
        "contactCall": "+1 (415) 555-0266",
        "contactEmail": "appointments@bayderm.org",
        "rating": 4.8,
        "image": "https://images.unsplash.com/photo-1576091160399-112ba8d25d1d?w=800&auto=format&fit=crop&q=80",
        "doctors": [
            {
                "id": "doc-2",
                "name": "Dr. Lisa Patel",
                "specialization": "Dermatology",
                "experience": 14,
                "availability": "Mon-Thu: 9:00 AM - 4:00 PM",
                "contactCall": "+1 (415) 555-0267",
                "contactEmail": "lisa.patel@bayderm.org",
                "slots": ["09:00 AM", "10:30 AM", "01:00 PM", "03:00 PM"],
                "avatar": "https://images.unsplash.com/photo-1559839734-2b71ea197ec2?w=300&auto=format&fit=crop&q=80",
            }
        ],
    },
    {
        "id": "hosp-3",
        "name": "Pacific Women's Health Center",
        "address": "415 Maternity Way, Nob Hill, SF",
        "latitude": 37.7928,
        "longitude": -122.4156,
        "specializations": ["Gynecology"],
        "contactCall": "+1 (415) 555-0333",
        "contactEmail": "info@pacificwomens.org",
        "rating": 4.9,
        "image": "https://images.unsplash.com/photo-1519494026892-80bbd2d6fd0d?w=800&auto=format&fit=crop&q=80",
        "doctors": [
            {
                "id": "doc-3",
                "name": "Dr. Emily Watson",
                "specialization": "Gynecology",
                "experience": 16,
                "availability": "Mon-Fri: 8:30 AM - 3:00 PM",
                "contactCall": "+1 (415) 555-0334",
                "contactEmail": "emily.watson@pacificwomens.org",
                "slots": ["08:30 AM", "10:00 AM", "12:00 PM", "02:00 PM"],
                "avatar": "https://images.unsplash.com/photo-1594824813573-246434de83fb?w=300&auto=format&fit=crop&q=80",
            }
        ],
    },
    {
        "id": "hosp-4",
        "name": "SF Surgical Associates",
        "address": "101 Operating Room Dr, Mission Valley, SF",
        "latitude": 37.7785,
        "longitude": -122.4192,
        "specializations": ["Surgery"],
        "contactCall": "+1 (415) 555-0488",
        "contactEmail": "contact@sfsurgical.com",
        "rating": 4.7,
        "image": "https://images.unsplash.com/photo-1502740479091-6398b7af799b?w=800&auto=format&fit=crop&q=80",
        "doctors": [
            {
                "id": "doc-4",
                "name": "Dr. David Kim",
                "specialization": "Surgery",
                "experience": 18,
                "availability": "Tue-Fri: 7:00 AM - 2:00 PM",
                "contactCall": "+1 (415) 555-0489",
                "contactEmail": "david.kim@sfsurgical.com",
                "slots": ["07:00 AM", "09:00 AM", "11:00 AM", "01:00 PM"],
                "avatar": "https://images.unsplash.com/photo-1537368910025-700350fe46c7?w=300&auto=format&fit=crop&q=80",
            }
        ],
    },
    {
        "id": "hosp-5",
        "name": "HeartCare Cardiovascular Institute",
        "address": "500 Pulse Way, Financial District, SF",
        "latitude": 37.79,
        "longitude": -122.4,
        "specializations": ["Cardiology"],
        "contactCall": "+1 (415) 555-0700",
        "contactEmail": "heart@heartcareinst.org",
        "rating": 4.9,
        "image": "https://images.unsplash.com/photo-1629909613654-28e377c37b09?w=800&auto=format&fit=crop&q=80",
        "doctors": [
            {
                "id": "doc-5",
                "name": "Dr. Sarah Jenkins",
                "specialization": "Cardiology",
                "experience": 15,
                "availability": "Mon-Thu: 9:00 AM - 5:00 PM",
                "contactCall": "+1 (415) 555-0701",
                "contactEmail": "s.jenkins@heartcareinst.org",
                "slots": ["09:00 AM", "11:30 AM", "02:00 PM", "04:00 PM"],
                "avatar": "https://images.unsplash.com/photo-1559839734-2b71ea197ec2?w=300&auto=format&fit=crop&q=80",
            }
        ],
    },
    {
        "id": "hosp-6",
        "name": "Sunshine Pediatric Hospital",
        "address": "120 Childrens Ave, Sunset District, SF",
        "latitude": 37.755,
        "longitude": -122.48,
        "specializations": ["Pediatrics"],
        "contactCall": "+1 (415) 555-0811",
        "contactEmail": "care@sunshinepediatrics.com",
        "rating": 4.8,
        "image": "https://images.unsplash.com/photo-1538108149393-fbbd81895907?w=800&auto=format&fit=crop&q=80",
        "doctors": [
            {
                "id": "doc-6",
                "name": "Dr. Robert Martinez",
                "specialization": "Pediatrics",
                "experience": 12,
                "availability": "Mon-Fri: 8:00 AM - 4:00 PM",
                "contactCall": "+1 (415) 555-0812",
                "contactEmail": "r.martinez@sunshinepediatrics.com",
                "slots": ["08:30 AM", "10:00 AM", "01:30 PM", "03:30 PM"],
                "avatar": "https://images.unsplash.com/photo-1622253692010-333f2da6031d?w=300&auto=format&fit=crop&q=80",
            }
        ],
    },
    {
        "id": "hosp-7",
        "name": "NeuroLife Brain & Spine Center",
        "address": "88 Mind Lane, SoMa District, SF",
        "latitude": 37.778,
        "longitude": -122.405,
        "specializations": ["Neurology"],
        "contactCall": "+1 (415) 555-0920",
        "contactEmail": "contact@neurolife.org",
        "rating": 4.7,
        "image": "https://images.unsplash.com/photo-1516549655169-df83a0774514?w=800&auto=format&fit=crop&q=80",
        "doctors": [
            {
                "id": "doc-7",
                "name": "Dr. Amanda Zhang",
                "specialization": "Neurology",
                "experience": 16,
                "availability": "Tue-Fri: 10:00 AM - 6:00 PM",
                "contactCall": "+1 (415) 555-0921",
                "contactEmail": "a.zhang@neurolife.org",
                "slots": ["10:00 AM", "12:30 PM", "03:00 PM", "05:00 PM"],
                "avatar": "https://images.unsplash.com/photo-1594824813573-246434de83fb?w=300&auto=format&fit=crop&q=80",
            }
        ],
    },
    {
        "id": "hosp-8",
        "name": "San Francisco General Wellness Center",
        "address": "350 Health Plaza, Marina District, SF",
        "latitude": 37.802,
        "longitude": -122.438,
        "specializations": ["General Medicine"],
        "contactCall": "+1 (415) 555-0100",
        "contactEmail": "info@sfwellness.org",
        "rating": 4.9,
        "image": "https://images.unsplash.com/photo-1586773860418-d3b3da96a362?w=800&auto=format&fit=crop&q=80",
        "doctors": [
            {
                "id": "doc-8",
                "name": "Dr. James Wilson",
                "specialization": "General Medicine",
                "experience": 14,
                "availability": "Mon-Sat: 8:00 AM - 6:00 PM",
                "contactCall": "+1 (415) 555-0101",
                "contactEmail": "j.wilson@sfwellness.org",
                "slots": ["08:30 AM", "11:00 AM", "02:00 PM", "04:30 PM"],
                "avatar": "https://images.unsplash.com/photo-1537368910025-700350fe46c7?w=300&auto=format&fit=crop&q=80",
            }
        ],
    },
]

INITIAL_PRESCRIPTIONS: list[dict[str, Any]] = [
    {
        "id": "rx-101",
        "userId": "user-1",
        "doctorName": "Dr. Sarah Jenkins",
        "doctorSpecialization": "Cardiology",
        "hospitalName": "HeartCare Cardiovascular Institute",
        "date": "2026-09-02",
        "diagnosis": "Mild Hypertension & Cardiovascular Maintenance",
        "refillStatus": "Active",
        "daysRemaining": 15,
        "medicines": [
            {
                "id": "med-1",
                "name": "Amlodipine Besylate",
                "dosage": "5 mg",
                "frequency": "1 tablet daily",
                "duration": "30 days",
                "instructions": "Take 1 tablet every morning after breakfast with water.",
                "reminderTimes": ["08:00 AM"],
                "soundEnabled": True,
                "lastTakenTime": None,
            },
            {
                "id": "med-2",
                "name": "Metoprolol Succinate",
                "dosage": "25 mg",
                "frequency": "1 tablet twice daily",
                "duration": "30 days",
                "instructions": "Take morning and evening with food. Monitor blood pressure.",
                "reminderTimes": ["08:00 AM", "08:00 PM"],
                "soundEnabled": True,
                "lastTakenTime": None,
            },
        ],
    },
    {
        "id": "rx-102",
        "userId": "user-1",
        "doctorName": "Dr. Lisa Patel",
        "doctorSpecialization": "Dermatology",
        "hospitalName": "Bay Dermatology Institute",
        "date": "2026-08-18",
        "diagnosis": "Acute Contact Dermatitis",
        "refillStatus": "Completed",
        "daysRemaining": 0,
        "medicines": [
            {
                "id": "med-3",
                "name": "Hydrocortisone Ointment 1%",
                "dosage": "Topical Cream",
                "frequency": "Apply twice daily",
                "duration": "14 days",
                "instructions": "Apply thin layer to affected skin area after washing.",
                "reminderTimes": ["09:00 AM", "09:00 PM"],
                "soundEnabled": False,
                "lastTakenTime": None,
            },
            {
                "id": "med-4",
                "name": "Cetirizine HCl",
                "dosage": "10 mg",
                "frequency": "1 tablet at bedtime",
                "duration": "10 days",
                "instructions": "Take at night before sleep. May cause mild drowsiness.",
                "reminderTimes": ["10:00 PM"],
                "soundEnabled": True,
                "lastTakenTime": None,
            },
        ],
    },
    {
        "id": "rx-201",
        "userId": "user-2",
        "doctorName": "Dr. James Wilson",
        "doctorSpecialization": "General Medicine",
        "hospitalName": "San Francisco General Wellness Center",
        "date": "2026-08-25",
        "diagnosis": "Seasonal Allergies & Mild Fatigue",
        "refillStatus": "Active",
        "daysRemaining": 20,
        "medicines": [
            {
                "id": "med-5",
                "name": "Loratadine",
                "dosage": "10 mg",
                "frequency": "1 tablet daily",
                "duration": "30 days",
                "instructions": "Take daily in morning with water.",
                "reminderTimes": ["09:00 AM"],
                "soundEnabled": True,
                "lastTakenTime": None,
            },
            {
                "id": "med-6",
                "name": "Multivitamin Complex",
                "dosage": "1 capsule",
                "frequency": "1 capsule daily",
                "duration": "60 days",
                "instructions": "Take daily with main meal.",
                "reminderTimes": ["01:00 PM"],
                "soundEnabled": True,
                "lastTakenTime": None,
            },
        ],
    },
    {
        "id": "rx-301",
        "userId": "user-3",
        "doctorName": "Dr. David Kim",
        "doctorSpecialization": "Surgery",
        "hospitalName": "SF Surgical Associates",
        "date": "2026-07-14",
        "diagnosis": "Post-op Minor Procedure Recovery",
        "refillStatus": "Completed",
        "daysRemaining": 0,
        "medicines": [
            {
                "id": "med-7",
                "name": "Amoxicillin Trihydrate",
                "dosage": "500 mg",
                "frequency": "1 capsule 3 times daily",
                "duration": "7 days",
                "instructions": "Complete full course of antibiotics with meals.",
                "reminderTimes": ["08:00 AM", "02:00 PM", "08:00 PM"],
                "soundEnabled": True,
                "lastTakenTime": None,
            },
            {
                "id": "med-8",
                "name": "Ibuprofen",
                "dosage": "400 mg",
                "frequency": "Every 6 hours as needed",
                "duration": "5 days",
                "instructions": "Take with food for pain relief.",
                "reminderTimes": ["09:00 AM"],
                "soundEnabled": False,
                "lastTakenTime": None,
            },
        ],
    },
]

INITIAL_APPOINTMENTS: list[dict[str, Any]] = [
    {
        "id": "appt-101",
        "userId": "user-1",
        "doctorId": "doc-1",
        "doctorName": "Dr. Michael Chen",
        "doctorAvatar": "https://images.unsplash.com/photo-1612349317150-e413f6a5b16d?w=300&auto=format&fit=crop&q=80",
        "specialization": "Orthopedics",
        "hospitalId": "hosp-1",
        "hospitalName": "Metro Orthopedic Center",
        "date": (dt.date.today() + dt.timedelta(days=2)).isoformat(),
        "time": "11:00 AM",
        "status": "upcoming",
        "notes": "Routine joint & spine flexibility checkup",
    },
    {
        "id": "appt-102",
        "userId": "user-1",
        "doctorId": "doc-5",
        "doctorName": "Dr. Sarah Jenkins",
        "doctorAvatar": "https://images.unsplash.com/photo-1559839734-2b71ea197ec2?w=300&auto=format&fit=crop&q=80",
        "specialization": "Cardiology",
        "hospitalId": "hosp-5",
        "hospitalName": "HeartCare Cardiovascular Institute",
        "date": (dt.date.today() - dt.timedelta(days=10)).isoformat(),
        "time": "09:00 AM",
        "status": "completed",
        "notes": "Annual ECG & BP monitoring session",
    },
    {
        "id": "appt-201",
        "userId": "user-2",
        "doctorId": "doc-3",
        "doctorName": "Dr. Emily Watson",
        "doctorAvatar": "https://images.unsplash.com/photo-1594824813573-246434de83fb?w=300&auto=format&fit=crop&q=80",
        "specialization": "Gynecology",
        "hospitalId": "hosp-3",
        "hospitalName": "Pacific Women's Health Center",
        "date": (dt.date.today() + dt.timedelta(days=4)).isoformat(),
        "time": "08:30 AM",
        "status": "upcoming",
        "notes": "General family medicine consultation",
    },
    {
        "id": "appt-301",
        "userId": "user-3",
        "doctorId": "doc-6",
        "doctorName": "Dr. Robert Martinez",
        "doctorAvatar": "https://images.unsplash.com/photo-1622253692010-333f2da6031d?w=300&auto=format&fit=crop&q=80",
        "specialization": "Pediatrics",
        "hospitalId": "hosp-6",
        "hospitalName": "Sunshine Pediatric Hospital",
        "date": (dt.date.today() + dt.timedelta(days=7)).isoformat(),
        "time": "01:30 PM",
        "status": "upcoming",
        "notes": "Preventative health assessment",
    },
]

INITIAL_CHECKUPS: list[dict[str, Any]] = [
    {
        "id": "chk-101",
        "userId": "user-1",
        "date": dt.date.today().isoformat(),
        "time": "10:00 AM",
        "status": "pending",
        "bloodPressure": "120/80",
        "heartRate": 72,
        "bloodSugar": 95,
        "oxygenLevel": 98,
        "notes": "Scheduled daily morning checkup",
    },
    {
        "id": "chk-102",
        "userId": "user-1",
        "date": (dt.date.today() - dt.timedelta(days=1)).isoformat(),
        "time": "10:05 AM",
        "status": "completed",
        "bloodPressure": "118/78",
        "heartRate": 70,
        "bloodSugar": 92,
        "oxygenLevel": 99,
        "notes": "Normal vital signs recorded",
    },
    {
        "id": "chk-103",
        "userId": "user-1",
        "date": (dt.date.today() - dt.timedelta(days=2)).isoformat(),
        "time": "10:00 AM",
        "status": "completed",
        "bloodPressure": "122/82",
        "heartRate": 74,
        "bloodSugar": 98,
        "oxygenLevel": 98,
        "notes": "Post-walk checkup readings",
    },
    {
        "id": "chk-201",
        "userId": "user-2",
        "date": dt.date.today().isoformat(),
        "time": "09:00 AM",
        "status": "completed",
        "bloodPressure": "125/82",
        "heartRate": 75,
        "bloodSugar": 102,
        "oxygenLevel": 97,
        "notes": "Morning routine checkup done",
    },
    {
        "id": "chk-301",
        "userId": "user-3",
        "date": dt.date.today().isoformat(),
        "time": "02:00 PM",
        "status": "pending",
        "bloodPressure": "120/80",
        "heartRate": 72,
        "bloodSugar": 95,
        "oxygenLevel": 98,
        "notes": "Afternoon scheduled health checkup",
    },
]


# ---------------------------------------------------------------------------
# Helpers & Persistence
# ---------------------------------------------------------------------------
def load_hospitals_from_disk() -> list[dict[str, Any]]:
    for path in DEFAULT_DATA_PATHS:
        if path.exists():
            try:
                raw = json.loads(path.read_text(encoding="utf-8"))
                hospitals = raw.get("hospitals")
                if isinstance(hospitals, list) and hospitals:
                    return hospitals
            except Exception:
                continue
    return copy.deepcopy(INITIAL_HOSPITALS)


def save_hospitals_to_disk(hospitals: list[dict[str, Any]]) -> None:
    """Best-effort persistence to data.json (safe on read-only cloud hosts)."""
    for path in DEFAULT_DATA_PATHS:
        if path.parent.exists():
            try:
                path.write_text(
                    json.dumps({"hospitals": hospitals}, indent=2), encoding="utf-8"
                )
                return
            except Exception:
                continue


def init_state(force: bool = False) -> None:
    if force or "users" not in st.session_state:
        st.session_state.users = copy.deepcopy(INITIAL_USERS)
    if force or "active_user_id" not in st.session_state:
        st.session_state.active_user_id = "user-1"
    if force or "hospitals" not in st.session_state:
        st.session_state.hospitals = load_hospitals_from_disk() if not force else copy.deepcopy(INITIAL_HOSPITALS)
    if force or "appointments" not in st.session_state:
        st.session_state.appointments = copy.deepcopy(INITIAL_APPOINTMENTS)
    if force or "prescriptions" not in st.session_state:
        st.session_state.prescriptions = copy.deepcopy(INITIAL_PRESCRIPTIONS)
    if force or "checkup_records" not in st.session_state:
        st.session_state.checkup_records = copy.deepcopy(INITIAL_CHECKUPS)
    if force or "medicine_logs" not in st.session_state:
        st.session_state.medicine_logs = []
    if force or "wellness" not in st.session_state:
        st.session_state.wellness = {}
    if force or "user_location" not in st.session_state:
        st.session_state.user_location = (37.7749, -122.4194)
    if force or "active_alarm" not in st.session_state:
        st.session_state.active_alarm = None


def get_active_user() -> dict[str, Any]:
    for u in st.session_state.users:
        if u["id"] == st.session_state.active_user_id:
            return u
    return st.session_state.users[0]


def get_distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Haversine formula ported from utils/distance.ts."""
    r = 6371.0
    d_lat = math.radians(lat2 - lat1)
    d_lon = math.radians(lon2 - lon1)
    a = (
        math.sin(d_lat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(d_lon / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return r * c


def format_distance(distance_km: float) -> str:
    if distance_km < 1:
        return f"{round(distance_km * 1000)} m"
    return f"{distance_km:.1f} km"


def get_greeting() -> str:
    hour = dt.datetime.now().hour
    if hour < 12:
        return "Good morning"
    if hour < 17:
        return "Good afternoon"
    return "Good evening"


def get_health_pulse_state(user_id: str) -> tuple[str, str, str]:
    today = dt.date.today().isoformat()
    today_record = next(
        (c for c in st.session_state.checkup_records if c["userId"] == user_id and c["date"] == today),
        None,
    )
    if today_record and today_record["status"] == "completed":
        return ("completed", "All Set for Today", "#10B981")
    if not today_record or today_record["status"] == "pending":
        return ("pending", "Daily Checkup Pending", "#F59E0B")
    has_upcoming = any(
        a["userId"] == user_id and a["status"] == "upcoming"
        for a in st.session_state.appointments
    )
    if has_upcoming:
        return ("upcoming_appointment", "Upcoming Appointment", "#0284C7")
    return ("idle", "Tracking Normally", "#0D9488")


def get_smart_reminder(user: dict[str, Any]) -> dict[str, str] | None:
    today = dt.date.today().isoformat()
    today_record = next(
        (c for c in st.session_state.checkup_records if c["userId"] == user["id"] and c["date"] == today),
        None,
    )
    if user.get("remindersEnabled") and (not today_record or today_record["status"] == "pending"):
        return {
            "type": "warning",
            "title": "Daily Checkup Pending 🩺",
            "message": f"Your usual checkup is scheduled for {user['checkupTime']}. Head to the Health tab to log your vitals today.",
        }
    upcoming = next(
        (a for a in st.session_state.appointments if a["userId"] == user["id"] and a["status"] == "upcoming"),
        None,
    )
    if upcoming:
        return {
            "type": "info",
            "title": "Upcoming Appointment 📅",
            "message": f"Scheduled with {upcoming['doctorName']} on {upcoming['date']} at {upcoming['time']} ({upcoming['hospitalName']}).",
        }
    return None


def get_health_journey(user_id: str) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    for c in st.session_state.checkup_records:
        if c["userId"] == user_id and c["status"] == "completed":
            events.append(
                {
                    "date": c["date"],
                    "title": "Daily Checkup Completed",
                    "subtitle": f"BP: {c['bloodPressure']} • HR: {c['heartRate']} bpm • SpO2: {c['oxygenLevel']}%",
                    "color": "#10B981",
                    "tag": "Checkup",
                }
            )
    for p in st.session_state.prescriptions:
        if p["userId"] == user_id:
            events.append(
                {
                    "date": p["date"],
                    "title": f"Prescription: {p['diagnosis']}",
                    "subtitle": f"{len(p['medicines'])} medicine(s) prescribed by {p['doctorName']}",
                    "color": "#0284C7",
                    "tag": "Prescription",
                }
            )
    for a in st.session_state.appointments:
        if a["userId"] == user_id:
            events.append(
                {
                    "date": a["date"],
                    "title": f"Appointment with {a['doctorName']} ({a['status'].title()})",
                    "subtitle": f"{a['specialization']} at {a['hospitalName']} • {a['time']}",
                    "color": "#0D9488",
                    "tag": "Appointment",
                }
            )
    for m in st.session_state.medicine_logs:
        if m["userId"] == user_id:
            events.append(
                {
                    "date": m["date"],
                    "title": f"Medicine Taken: {m['medicineName']}",
                    "subtitle": f"Dosage: {m['dosage']} • Logged at {m['takenAt']}",
                    "color": "#8B5CF6",
                    "tag": "Medicine",
                }
            )
    return sorted(events, key=lambda e: e["date"], reverse=True)


def render_alarm_chime_button(label: str = "🔊 Play Medicine Alarm Chime") -> None:
    """Plays a gentle Web Audio API chime directly in the user's browser."""
    safe_label = html.escape(label)
    chime_html = f"""
        <button id="playChime" style="
            background:#0D9488;color:#fff;border:none;border-radius:10px;
            padding:8px 14px;font-weight:700;cursor:pointer;font-family:system-ui;
            font-size:13px;">{safe_label}</button>
        <script>
        document.getElementById('playChime').onclick = function() {{
            try {{
                const AudioCtx = window.AudioContext || window.webkitAudioContext;
                const ctx = new AudioCtx();
                const notes = [523.25, 659.25, 783.99, 1046.50];
                notes.forEach((freq, idx) => {{
                    const osc = ctx.createOscillator();
                    const gain = ctx.createGain();
                    osc.type = 'sine';
                    osc.frequency.setValueAtTime(freq, ctx.currentTime + idx * 0.14);
                    gain.gain.setValueAtTime(0.001, ctx.currentTime + idx * 0.14);
                    gain.gain.exponentialRampToValueAtTime(0.22, ctx.currentTime + idx * 0.14 + 0.04);
                    gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + idx * 0.14 + 0.35);
                    osc.connect(gain);
                    gain.connect(ctx.destination);
                    osc.start(ctx.currentTime + idx * 0.14);
                    osc.stop(ctx.currentTime + idx * 0.14 + 0.38);
                }});
            }} catch (e) {{}}
        }};
        </script>
        """
    if hasattr(st, "iframe"):
        st.iframe(chime_html, height=46)
    else:
        components.html(chime_html, height=46)


def spec_pills_html(specs: list[str]) -> str:
    chips = []
    for s in specs:
        fg, bg = SPECIALIZATION_BADGE_COLORS.get(s, ("#0D9488", "#CCFBF1"))
        chips.append(
            f'<span class="hp-pill" style="color:{fg};background:{bg};">{html.escape(s)}</span>'
        )
    return "".join(chips)


WEEKDAY_MAP = {
    "mon": 0,
    "tue": 1,
    "wed": 2,
    "thu": 3,
    "fri": 4,
    "sat": 5,
    "sun": 6,
}


def parse_available_days(availability: str) -> set[int]:
    """Parse day ranges like 'Mon-Thu: 9 AM - 4 PM' or 'Mon, Wed, Fri' into weekday ints."""
    if not availability:
        return set(range(7))
    day_part = availability.split(":")[0].lower()
    days: set[int] = set()
    tokens = [t.strip() for t in day_part.replace("–", "-").split(",") if t.strip()]
    for token in tokens:
        if "-" in token:
            parts = [p.strip()[:3] for p in token.split("-") if p.strip()]
            if len(parts) == 2 and parts[0] in WEEKDAY_MAP and parts[1] in WEEKDAY_MAP:
                start, end = WEEKDAY_MAP[parts[0]], WEEKDAY_MAP[parts[1]]
                cur = start
                for _ in range(7):
                    days.add(cur)
                    if cur == end:
                        break
                    cur = (cur + 1) % 7
        else:
            key = token[:3]
            if key in WEEKDAY_MAP:
                days.add(WEEKDAY_MAP[key])
    return days if days else set(range(7))


def get_doctor_slot_status(doctor: dict[str, Any], date_iso: str) -> dict[str, Any]:
    """Return working-day status plus open vs. booked slots for a doctor on date_iso."""
    try:
        date_obj = dt.date.fromisoformat(date_iso)
    except ValueError:
        date_obj = dt.date.today()

    working_days = parse_available_days(doctor.get("availability", ""))
    is_working_day = date_obj.weekday() in working_days
    all_slots = list(doctor.get("slots") or ["09:00 AM", "11:00 AM", "02:00 PM", "04:00 PM"])

    booked_slots = [
        a["time"]
        for a in st.session_state.appointments
        if a["doctorId"] == doctor["id"]
        and a["date"] == date_iso
        and a["status"] == "upcoming"
    ]
    available_slots = [s for s in all_slots if s not in booked_slots] if is_working_day else []

    if not is_working_day:
        label = f"Off Duty ({date_obj.strftime('%a')})"
        color = "#64748B"
        bg = "#F1F5F9"
    elif available_slots:
        label = f"Available ({len(available_slots)}/{len(all_slots)} slots open)"
        color = "#059669"
        bg = "#D1FAE5"
    else:
        label = "Fully Booked"
        color = "#E11D48"
        bg = "#FFE4E6"

    return {
        "is_working_day": is_working_day,
        "weekday": date_obj.strftime("%A"),
        "all_slots": all_slots,
        "available_slots": available_slots,
        "booked_slots": booked_slots,
        "label": label,
        "color": color,
        "bg": bg,
    }


def slot_pills_html(status: dict[str, Any]) -> str:
    if not status["is_working_day"]:
        return (
            f'<span class="hp-pill" style="color:#64748B;background:#F1F5F9;">'
            f'Off duty on {html.escape(status["weekday"])}</span>'
        )
    chips = []
    booked = set(status["booked_slots"])
    for slot in status["all_slots"]:
        if slot in booked:
            chips.append(
                f'<span class="hp-pill" style="color:#E11D48;background:#FFE4E6;">'
                f'🔴 {html.escape(slot)} (Booked)</span>'
            )
        else:
            chips.append(
                f'<span class="hp-pill" style="color:#059669;background:#D1FAE5;">'
                f'🟢 {html.escape(slot)}</span>'
            )
    return "".join(chips)


def get_patient_medicine_history(user_id: str) -> list[dict[str, Any]]:
    """Flatten all medicines prescribed to a patient with doctor & disease metadata."""
    logs_by_med: dict[str, list[dict[str, Any]]] = {}
    for entry in st.session_state.medicine_logs:
        if entry["userId"] == user_id:
            logs_by_med.setdefault(entry["medicineId"], []).append(entry)

    rows: list[dict[str, Any]] = []
    for rx in st.session_state.prescriptions:
        if rx["userId"] != user_id:
            continue
        is_completed = rx.get("refillStatus") == "Completed"
        status_label = "Previous (Completed)" if is_completed else "Active"
        for med in rx.get("medicines", []):
            med_logs = logs_by_med.get(med["id"], [])
            last_taken = med.get("lastTakenTime")
            if not last_taken and med_logs:
                last_taken = f"{med_logs[0]['date']} {med_logs[0]['takenAt']}"
            rows.append(
                {
                    "medicine_id": med["id"],
                    "prescription_id": rx["id"],
                    "Medicine": med["name"],
                    "Dosage": med["dosage"],
                    "Disease / Diagnosis": rx["diagnosis"],
                    "Prescribed By": rx["doctorName"],
                    "Specialty": rx["doctorSpecialization"],
                    "Hospital": rx["hospitalName"],
                    "Status": status_label,
                    "Date Prescribed": rx["date"],
                    "Duration": med.get("duration", "—"),
                    "Frequency": med.get("frequency", "—"),
                    "Instructions": med.get("instructions", ""),
                    "Doses Logged": len(med_logs),
                    "Last Taken": last_taken or "—",
                }
            )
    return sorted(rows, key=lambda r: r["Date Prescribed"], reverse=True)


# ---------------------------------------------------------------------------
# Tab Renderers
# ---------------------------------------------------------------------------
def render_home_tab(user: dict[str, Any]) -> None:
    pulse_key, pulse_label, pulse_color = get_health_pulse_state(user["id"])
    greeting = get_greeting()

    st.markdown(
        f"""
        <div class="hp-hero">
            <div class="hp-pulse-badge" style="background:{pulse_color};color:#fff;">
                ● {html.escape(pulse_label)}
            </div>
            <h1>{greeting}, {html.escape(user["name"].split()[0])} 💚</h1>
            <p>Your Health Plus companion • Blood Group {html.escape(user["bloodGroup"])} • Age {user["age"]} • Daily checkup {html.escape(user["checkupTime"])}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    reminder = get_smart_reminder(user)
    if reminder:
        cls = "warning" if reminder["type"] == "warning" else ""
        st.markdown(
            f"""
            <div class="hp-banner {cls}">
                <strong>{html.escape(reminder["title"])}</strong><br/>
                {html.escape(reminder["message"])}
            </div>
            """,
            unsafe_allow_html=True,
        )

    # Top metrics row
    user_appts = [a for a in st.session_state.appointments if a["userId"] == user["id"]]
    upcoming_appts = [a for a in user_appts if a["status"] == "upcoming"]
    active_rxs = [p for p in st.session_state.prescriptions if p["userId"] == user["id"] and p["refillStatus"] == "Active"]
    active_meds_count = sum(len(p["medicines"]) for p in active_rxs)
    completed_checkups = [
        c for c in st.session_state.checkup_records if c["userId"] == user["id"] and c["status"] == "completed"
    ]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Today's Status", "Done" if pulse_key == "completed" else "Pending")
    c2.metric("Upcoming Appointments", len(upcoming_appts))
    c3.metric("Active Medicines", active_meds_count)
    c4.metric("Completed Checkups", len(completed_checkups))

    # Daily wellness check-in (preserves existing starter Streamlit feature)
    st.subheader("Daily Wellness Check-in")
    today = dt.date.today().isoformat()
    wellness_key = f"{user['id']}:{today}"
    saved_wellness = st.session_state.wellness.get(wellness_key, {"water": 0, "sleep": 0.0})

    w1, w2, w3 = st.columns([1, 1, 1])
    with w1:
        water = st.number_input(
            "Glasses of water today",
            min_value=0,
            max_value=30,
            value=int(saved_wellness["water"]),
            step=1,
            key=f"water_{wellness_key}",
        )
    with w2:
        sleep = st.number_input(
            "Hours of sleep last night",
            min_value=0.0,
            max_value=24.0,
            value=float(saved_wellness["sleep"]),
            step=0.5,
            key=f"sleep_{wellness_key}",
        )
    st.session_state.wellness[wellness_key] = {"water": water, "sleep": sleep}
    with w3:
        st.metric("Hydration & Rest", f"{water} glasses / {sleep:g} hrs")

    st.divider()

    left, right = st.columns([1.4, 1])
    with left:
        st.subheader("Health Journey Timeline")
        events = get_health_journey(user["id"])
        if not events:
            st.info("No health events logged yet.")
        else:
            for ev in events[:10]:
                st.markdown(
                    f"""
                    <div class="hp-timeline-item">
                        <div class="hp-dot" style="background:{ev["color"]};"></div>
                        <div>
                            <div style="font-weight:700;">{html.escape(ev["title"])}</div>
                            <div class="hp-muted">{html.escape(ev["subtitle"])}</div>
                            <div class="hp-muted" style="font-size:0.78rem;margin-top:2px;">{html.escape(ev["date"])} • {html.escape(ev["tag"])}</div>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    with right:
        st.subheader("Active Medicines Summary")
        if not active_rxs:
            st.info("No active prescriptions for this patient.")
        else:
            for rx in active_rxs:
                meds_html = "".join(
                    f"<li><strong>{html.escape(m['name'])}</strong> ({html.escape(m['dosage'])}) — {html.escape(m['frequency'])}</li>"
                    for m in rx["medicines"]
                )
                st.markdown(
                    f"""
                    <div class="hp-card">
                        <div style="font-weight:700;margin-bottom:4px;">{html.escape(rx["diagnosis"])}</div>
                        <div class="hp-muted" style="margin-bottom:8px;">{html.escape(rx["doctorName"])} • {rx.get("daysRemaining", 0)} days remaining</div>
                        <ul style="margin:0;padding-left:18px;font-size:0.9rem;">{meds_html}</ul>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

        st.subheader("Need a Doctor?")
        st.markdown(
            f"""
            <div class="hp-card">
                <div style="font-weight:700;">{len(st.session_state.hospitals)} Partner Hospitals Available</div>
                <div class="hp-muted" style="margin-top:4px;">
                    Switch to the <strong>Hospitals & Map</strong> tab to explore nearby clinics by distance and specialization, or open <strong>Appointments</strong> to book a slot.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_appointments_tab(user: dict[str, Any]) -> None:
    st.subheader("Book & Manage Appointments")

    hospitals = st.session_state.hospitals

    # Live Doctor Availability Checker across all hospitals
    with st.expander("🗓️ Check Doctor Availability Schedule", expanded=True):
        av1, av2 = st.columns([1.2, 1.2])
        check_date = av1.date_input(
            "Check availability on date",
            value=dt.date.today() + dt.timedelta(days=1),
            min_value=dt.date.today(),
            key="doc_avail_check_date",
        )
        av_spec = av2.selectbox(
            "Filter by specialization",
            ["All"] + SPECIALIZATIONS,
            key="doc_avail_spec_filter",
        )
        check_date_iso = check_date.isoformat()
        avail_rows = []
        for h in hospitals:
            for d in h.get("doctors", []):
                if av_spec != "All" and d["specialization"] != av_spec:
                    continue
                status = get_doctor_slot_status(d, check_date_iso)
                avail_rows.append(
                    {
                        "Doctor": d["name"],
                        "Specialization": d["specialization"],
                        "Hospital": h["name"],
                        "Working Hours": d.get("availability", "Mon-Fri: 9:00 AM - 5:00 PM"),
                        f"Status ({check_date.strftime('%a %b %d')})": status["label"],
                        "Open Slots": ", ".join(status["available_slots"]) if status["available_slots"] else "None",
                        "Booked Slots": ", ".join(status["booked_slots"]) if status["booked_slots"] else "None",
                    }
                )
        if avail_rows:
            st.dataframe(pd.DataFrame(avail_rows), hide_index=True, width="stretch")
        else:
            st.info("No doctors found for this specialization.")

    if hospitals:
        with st.expander("➕ Book a New Appointment", expanded=True):
            bc1, bc2 = st.columns(2)
            hosp_names = [h["name"] for h in hospitals]
            selected_hosp_name = bc1.selectbox("Select Hospital", hosp_names, key="appt_hosp_sel")
            selected_hosp = next(h for h in hospitals if h["name"] == selected_hosp_name)

            doctors = selected_hosp.get("doctors", [])
            if not doctors:
                st.warning("This hospital has no doctors registered yet. Add one in Hospitals & Map.")
            else:
                doc_labels = [
                    f"{d['name']} ({d['specialization']} • {d['experience']} yrs)" for d in doctors
                ]
                selected_doc_idx = bc2.selectbox(
                    "Select Doctor",
                    range(len(doctors)),
                    format_func=lambda i: doc_labels[i],
                    key=f"appt_doc_{selected_hosp['id']}",
                )
                doc = doctors[selected_doc_idx]

                appt_date = st.date_input(
                    "Appointment Date",
                    value=dt.date.today() + dt.timedelta(days=1),
                    min_value=dt.date.today(),
                    key=f"appt_date_{selected_hosp['id']}_{doc['id']}",
                )
                doc_status = get_doctor_slot_status(doc, appt_date.isoformat())

                # Live availability card for the selected doctor & date
                st.markdown(
                    f"""
                    <div class="hp-card" style="padding:12px 16px;">
                        <span class="hp-pill" style="color:{doc_status['color']};background:{doc_status['bg']};">
                            {html.escape(doc_status['label'])}
                        </span>
                        <div style="font-weight:700;margin-top:4px;">
                            {html.escape(doc['name'])} — {html.escape(doc.get('availability', 'Mon-Fri: 9:00 AM - 5:00 PM'))}
                        </div>
                        <div style="margin-top:6px;">{slot_pills_html(doc_status)}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                if not doc_status["available_slots"]:
                    st.warning(
                        f"{doc['name']} has no open slots on {appt_date.isoformat()} ({doc_status['weekday']}). Please pick another date."
                    )
                else:
                    with st.form(f"book_appt_form_{selected_hosp['id']}_{doc['id']}"):
                        appt_time = st.selectbox("Choose an Available Time Slot", doc_status["available_slots"])
                        notes = st.text_input("Reason / Notes", placeholder="Routine checkup or follow-up")
                        submitted = st.form_submit_button("Confirm Appointment", type="primary")
                        if submitted:
                            new_appt = {
                                "id": f"appt-{int(dt.datetime.now().timestamp() * 1000)}",
                                "userId": user["id"],
                                "doctorId": doc["id"],
                                "doctorName": doc["name"],
                                "doctorAvatar": doc.get("avatar", DEFAULT_DOCTOR_AVATAR),
                                "specialization": doc["specialization"],
                                "hospitalId": selected_hosp["id"],
                                "hospitalName": selected_hosp["name"],
                                "date": appt_date.isoformat(),
                                "time": appt_time,
                                "status": "upcoming",
                                "notes": notes.strip() or "Scheduled via Health Plus",
                            }
                            st.session_state.appointments.insert(0, new_appt)
                            st.success(
                                f"Appointment confirmed with {doc['name']} on {appt_date.isoformat()} at {appt_time}!"
                            )
                            st.rerun()

    st.divider()
    st.subheader("Your Appointments")

    filter_status = st.radio(
        "Filter by status",
        ["All", "Upcoming", "Completed", "Cancelled"],
        horizontal=True,
        key="appt_filter",
    )

    user_appts = [a for a in st.session_state.appointments if a["userId"] == user["id"]]
    if filter_status != "All":
        user_appts = [a for a in user_appts if a["status"] == filter_status.lower()]

    if not user_appts:
        st.info("No appointments match this filter.")
        return

    status_colors = {
        "upcoming": ("#0284C7", "#E0F2FE"),
        "completed": ("#059669", "#D1FAE5"),
        "cancelled": ("#E11D48", "#FFE4E6"),
    }

    for appt in user_appts:
        fg, bg = status_colors.get(appt["status"], ("#64748B", "#F1F5F9"))
        with st.container(border=True):
            top_l, top_r = st.columns([3, 1])
            with top_l:
                st.markdown(
                    f"""
                    <span class="hp-pill" style="color:{fg};background:{bg};">{appt["status"].upper()}</span>
                    <div style="font-size:1.05rem;font-weight:800;margin-top:4px;">{html.escape(appt["doctorName"])} — {html.escape(appt["specialization"])}</div>
                    <div class="hp-muted">{html.escape(appt["hospitalName"])} • {html.escape(appt["date"])} at {html.escape(appt["time"])}</div>
                    <div style="font-size:0.88rem;margin-top:4px;">Notes: {html.escape(appt.get("notes") or "—")}</div>
                    """,
                    unsafe_allow_html=True,
                )
            with top_r:
                if appt["status"] == "upcoming":
                    if st.button("✅ Complete", key=f"complete_{appt['id']}", width="stretch"):
                        appt["status"] = "completed"
                        st.toast("Appointment marked completed.")
                        st.rerun()
                    if st.button("✖ Cancel", key=f"cancel_{appt['id']}", width="stretch"):
                        appt["status"] = "cancelled"
                        st.toast("Appointment cancelled.")
                        st.rerun()

            if appt["status"] == "upcoming":
                with st.expander("Reschedule this appointment"):
                    r1, r2, r3 = st.columns([1.2, 1.2, 1])
                    try:
                        current_date = dt.date.fromisoformat(appt["date"])
                    except ValueError:
                        current_date = dt.date.today()
                    new_date = r1.date_input(
                        "New date",
                        value=max(current_date, dt.date.today()),
                        key=f"resched_d_{appt['id']}",
                    )
                    slot_options = ["08:30 AM", "09:00 AM", "10:30 AM", "11:00 AM", "01:00 PM", "02:00 PM", "03:30 PM", "04:30 PM"]
                    new_time = r2.selectbox("New time", slot_options, key=f"resched_t_{appt['id']}")
                    if r3.button("Save Schedule", key=f"resched_btn_{appt['id']}", width="stretch"):
                        appt["date"] = new_date.isoformat()
                        appt["time"] = new_time
                        st.success(f"Rescheduled to {new_date.isoformat()} at {new_time}.")
                        st.rerun()


def render_health_tab(user: dict[str, Any]) -> None:
    st.subheader("Daily Checkup & Vitals")

    left, right = st.columns([1.3, 1])
    with left:
        with st.container(border=True):
            st.markdown("#### 🩺 Log Today's Vitals")
            with st.form("log_checkup_form"):
                c1, c2 = st.columns(2)
                bp = c1.text_input("Blood Pressure (mmHg)", value="120/80")
                hr = c2.number_input("Heart Rate (bpm)", min_value=30, max_value=220, value=72, step=1)
                c3, c4 = st.columns(2)
                sugar = c3.number_input("Blood Sugar (mg/dL)", min_value=40, max_value=500, value=95, step=1)
                spo2 = c4.number_input("Oxygen Level SpO2 (%)", min_value=70, max_value=100, value=98, step=1)
                notes = st.text_area("Checkup Notes", placeholder="Feeling good, post-walk readings...")
                submitted = st.form_submit_button("Complete Today's Checkup", type="primary")
                if submitted:
                    today = dt.date.today().isoformat()
                    now_time = dt.datetime.now().strftime("%I:%M %p")
                    existing = next(
                        (c for c in st.session_state.checkup_records if c["userId"] == user["id"] and c["date"] == today),
                        None,
                    )
                    if existing:
                        existing.update(
                            {
                                "status": "completed",
                                "time": now_time,
                                "bloodPressure": bp.strip() or "120/80",
                                "heartRate": int(hr),
                                "bloodSugar": int(sugar),
                                "oxygenLevel": int(spo2),
                                "notes": notes.strip() or "Daily health checkup completed successfully",
                            }
                        )
                    else:
                        st.session_state.checkup_records.insert(
                            0,
                            {
                                "id": f"chk-{int(dt.datetime.now().timestamp() * 1000)}",
                                "userId": user["id"],
                                "date": today,
                                "time": now_time,
                                "status": "completed",
                                "bloodPressure": bp.strip() or "120/80",
                                "heartRate": int(hr),
                                "bloodSugar": int(sugar),
                                "oxygenLevel": int(spo2),
                                "notes": notes.strip() or "Daily health checkup completed successfully",
                            },
                        )
                    st.success(f"Checkup completed! BP: {bp}, HR: {hr} bpm, SpO2: {spo2}%.")
                    st.rerun()

    with right:
        with st.container(border=True):
            st.markdown("#### ⏰ Reminder Settings")
            time_options = [
                "07:00 AM", "08:00 AM", "09:00 AM", "10:00 AM", "11:00 AM",
                "12:00 PM", "02:00 PM", "04:00 PM", "06:00 PM", "08:00 PM",
            ]
            current_time = user.get("checkupTime", "10:00 AM")
            idx = time_options.index(current_time) if current_time in time_options else 3
            new_time = st.selectbox("Daily Checkup Time", time_options, index=idx, key=f"rem_time_{user['id']}")
            rem_enabled = st.toggle(
                "Enable Daily Reminders",
                value=bool(user.get("remindersEnabled", True)),
                key=f"rem_on_{user['id']}",
            )
            followup_enabled = st.toggle(
                "Missed Checkup Follow-Up",
                value=bool(user.get("missedCheckupFollowUp", True)),
                key=f"rem_fu_{user['id']}",
            )
            if st.button("Save Reminder Settings", type="primary", width="stretch"):
                user["checkupTime"] = new_time
                user["remindersEnabled"] = rem_enabled
                user["missedCheckupFollowUp"] = followup_enabled
                st.success(
                    f"Reminder saved for {new_time}." if rem_enabled else "Daily reminders disabled."
                )

    st.divider()
    st.subheader("Vitals Trends & History")

    user_checkups = sorted(
        [c for c in st.session_state.checkup_records if c["userId"] == user["id"]],
        key=lambda c: c["date"],
    )
    if not user_checkups:
        st.info("No checkup records found for this patient.")
        return

    df = pd.DataFrame(
        [
            {
                "Date": c["date"],
                "Time": c["time"],
                "Status": c["status"].title(),
                "Blood Pressure": c["bloodPressure"],
                "Heart Rate (bpm)": int(c["heartRate"]),
                "Blood Sugar (mg/dL)": int(c["bloodSugar"]) if str(c["bloodSugar"]).isdigit() else 95,
                "SpO2 (%)": int(c["oxygenLevel"]),
                "Notes": c.get("notes", ""),
            }
            for c in user_checkups
        ]
    )

    chart_df = df.set_index("Date")[["Heart Rate (bpm)", "Blood Sugar (mg/dL)", "SpO2 (%)"]]
    st.line_chart(chart_df)
    st.dataframe(df.iloc[::-1], hide_index=True, width="stretch")


def render_medicines_tab(user: dict[str, Any]) -> None:
    st.subheader("Prescriptions & Medicine Reminders")

    # Active alarm preview modal/card if triggered
    if st.session_state.active_alarm:
        alarm = st.session_state.active_alarm
        with st.container(border=True):
            st.warning(
                f"⏰ **Medicine Alarm:** Time to take **{alarm['name']}** ({alarm['dosage']}) — prescribed by {alarm['doctorName']}"
            )
            a1, a2, a3 = st.columns(3)
            if a1.button("✅ Mark Taken Now", type="primary", width="stretch", key="alarm_take"):
                _log_medicine_taken(user["id"], alarm["prescriptionId"], alarm["medicineId"], alarm["name"], alarm["dosage"])
                st.session_state.active_alarm = None
                st.rerun()
            if a2.button("😴 Snooze 10 min", width="stretch", key="alarm_snooze"):
                st.session_state.active_alarm = None
                st.info(f"Reminder for {alarm['name']} snoozed for 10 minutes.")
                st.rerun()
            if a3.button("Dismiss", width="stretch", key="alarm_dismiss"):
                st.session_state.active_alarm = None
                st.rerun()

    render_alarm_chime_button("🔊 Test Medicine Alarm Chime Sound")

    # ------------------------------------------------------------------
    # Previous Medicines Used + Prescribing Doctor + Disease / Diagnosis
    # ------------------------------------------------------------------
    st.markdown("### 📚 Medicine History — What Was Taken, Which Doctor & Which Disease")
    med_history = get_patient_medicine_history(user["id"])
    if not med_history:
        st.info("No medicine history recorded for this patient yet.")
    else:
        prev_count = sum(1 for r in med_history if r["Status"] == "Previous (Completed)")
        active_count = len(med_history) - prev_count
        unique_doctors = sorted({r["Prescribed By"] for r in med_history})
        unique_diseases = sorted({r["Disease / Diagnosis"] for r in med_history})

        mh1, mh2, mh3, mh4 = st.columns(4)
        mh1.metric("Total Medicines", len(med_history))
        mh2.metric("Previous (Completed)", prev_count)
        mh3.metric("Active Courses", active_count)
        mh4.metric("Doctors / Conditions", f"{len(unique_doctors)} / {len(unique_diseases)}")

        flt1, flt2, flt3, flt4 = st.columns([1.3, 1, 1.1, 1.2])
        mh_search = flt1.text_input(
            "Search medicine, doctor, or disease",
            placeholder="e.g., Cetirizine, Patel, Hypertension",
            key=f"mh_search_{user['id']}",
        )
        mh_status = flt2.selectbox(
            "Course Status",
            ["All", "Previous (Completed)", "Active"],
            key=f"mh_status_{user['id']}",
        )
        mh_doctor = flt3.selectbox(
            "Prescribed By",
            ["All Doctors"] + unique_doctors,
            key=f"mh_doc_{user['id']}",
        )
        mh_disease = flt4.selectbox(
            "Disease / Diagnosis",
            ["All Conditions"] + unique_diseases,
            key=f"mh_dis_{user['id']}",
        )

        filtered_mh = med_history
        if mh_status != "All":
            filtered_mh = [r for r in filtered_mh if r["Status"] == mh_status]
        if mh_doctor != "All Doctors":
            filtered_mh = [r for r in filtered_mh if r["Prescribed By"] == mh_doctor]
        if mh_disease != "All Conditions":
            filtered_mh = [r for r in filtered_mh if r["Disease / Diagnosis"] == mh_disease]
        if mh_search.strip():
            q = mh_search.strip().lower()
            filtered_mh = [
                r
                for r in filtered_mh
                if q in (
                    f"{r['Medicine']} {r['Disease / Diagnosis']} {r['Prescribed By']} "
                    f"{r['Specialty']} {r['Hospital']}"
                ).lower()
            ]

        if not filtered_mh:
            st.warning("No medicines match your filters.")
        else:
            mh_df = pd.DataFrame(
                [
                    {
                        "Medicine": r["Medicine"],
                        "Dosage": r["Dosage"],
                        "Disease / Diagnosis": r["Disease / Diagnosis"],
                        "Prescribed By": r["Prescribed By"],
                        "Specialty": r["Specialty"],
                        "Hospital": r["Hospital"],
                        "Status": r["Status"],
                        "Date Prescribed": r["Date Prescribed"],
                        "Duration": r["Duration"],
                        "Doses Logged": r["Doses Logged"],
                        "Last Taken": r["Last Taken"],
                    }
                    for r in filtered_mh
                ]
            )
            st.dataframe(mh_df, hide_index=True, width="stretch")

            with st.expander("View detailed medicine attribution cards"):
                for r in filtered_mh:
                    is_prev = r["Status"] == "Previous (Completed)"
                    p_fg, p_bg = ("#475569", "#E2E8F0") if is_prev else ("#059669", "#D1FAE5")
                    st.markdown(
                        f"""
                        <div class="hp-card" style="padding:14px 16px;">
                            <span class="hp-pill" style="color:{p_fg};background:{p_bg};">{html.escape(r['Status'])}</span>
                            <div style="font-size:1.05rem;font-weight:800;margin-top:4px;">
                                💊 {html.escape(r['Medicine'])} ({html.escape(r['Dosage'])})
                            </div>
                            <div style="margin-top:6px;font-size:0.92rem;">
                                <strong>For Disease / Condition:</strong> {html.escape(r['Disease / Diagnosis'])}<br/>
                                <strong>Prescribed By:</strong> {html.escape(r['Prescribed By'])} ({html.escape(r['Specialty'])}) • {html.escape(r['Hospital'])}<br/>
                                <strong>Schedule:</strong> {html.escape(r['Frequency'])} for {html.escape(r['Duration'])} (Prescribed {html.escape(r['Date Prescribed'])})<br/>
                                <span class="hp-muted">{html.escape(r['Instructions'])}</span>
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

    st.divider()

    # Add a new prescription (active or past/previous)
    with st.expander("➕ Add Prescription (Active or Previous)"):
        with st.form("add_rx_form"):
            c1, c2 = st.columns(2)
            diag = c1.text_input("Disease / Diagnosis *", placeholder="e.g., Vitamin D Deficiency")
            doc_name = c2.text_input("Prescribing Doctor Name *", placeholder="e.g., Dr. James Wilson")
            c3, c4, c5 = st.columns(3)
            hosp_name = c3.text_input("Hospital Name", value="San Francisco General Wellness Center")
            spec = c4.selectbox("Specialization", SPECIALIZATIONS)
            rx_status = c5.selectbox("Course Status", ["Active", "Completed"])
            rx_date = st.date_input("Date Prescribed", value=dt.date.today())
            st.markdown("**Medicine Details**")
            m1, m2, m3, m4 = st.columns(4)
            med_name = m1.text_input("Medicine Name *", placeholder="e.g., Vitamin D3")
            med_dosage = m2.text_input("Dosage", placeholder="e.g., 1000 IU")
            med_freq = m3.text_input("Frequency", value="1 tablet daily")
            med_dur = m4.text_input("Duration", value="30 days")
            med_inst = st.text_input("Instructions", value="Take after meal with water.")
            med_time = st.text_input("Reminder Time", value="08:00 AM")
            if st.form_submit_button("Save Prescription", type="primary"):
                if not diag.strip() or not med_name.strip():
                    st.error("Disease/Diagnosis and Medicine Name are required.")
                else:
                    ts = int(dt.datetime.now().timestamp() * 1000)
                    st.session_state.prescriptions.insert(
                        0,
                        {
                            "id": f"rx-{ts}",
                            "userId": user["id"],
                            "doctorName": doc_name.strip() or "Dr. On-Call",
                            "doctorSpecialization": spec,
                            "hospitalName": hosp_name.strip() or "Health Plus Clinic",
                            "date": rx_date.isoformat(),
                            "diagnosis": diag.strip(),
                            "refillStatus": rx_status,
                            "daysRemaining": 30 if rx_status == "Active" else 0,
                            "medicines": [
                                {
                                    "id": f"med-{ts}",
                                    "name": med_name.strip(),
                                    "dosage": med_dosage.strip() or "As directed",
                                    "frequency": med_freq.strip() or "Daily",
                                    "duration": med_dur.strip() or "30 days",
                                    "instructions": med_inst.strip(),
                                    "reminderTimes": [t.strip() for t in med_time.split(",") if t.strip()] or ["08:00 AM"],
                                    "soundEnabled": rx_status == "Active",
                                    "lastTakenTime": None,
                                }
                            ],
                        },
                    )
                    st.success(
                        f"Saved **{med_name}** prescribed by **{doc_name.strip() or 'Dr. On-Call'}** for **{diag}**."
                    )
                    st.rerun()

    st.markdown("### Prescriptions & Daily Reminders")
    user_rxs = [p for p in st.session_state.prescriptions if p["userId"] == user["id"]]
    if not user_rxs:
        st.info("No prescriptions on file for this patient.")
    else:
        for rx in user_rxs:
            badge_fg, badge_bg = (
                ("#059669", "#D1FAE5") if rx["refillStatus"] == "Active" else ("#64748B", "#F1F5F9")
            )
            with st.container(border=True):
                rx_h1, rx_h2 = st.columns([3.2, 1.1])
                with rx_h1:
                    st.markdown(
                        f"""
                        <span class="hp-pill" style="color:{badge_fg};background:{badge_bg};">{rx["refillStatus"].upper()}</span>
                        <div style="font-size:1.1rem;font-weight:800;margin-top:4px;">{html.escape(rx["diagnosis"])}</div>
                        <div class="hp-muted">{html.escape(rx["doctorName"])} ({html.escape(rx["doctorSpecialization"])}) • {html.escape(rx["hospitalName"])} • {html.escape(rx["date"])}</div>
                        """,
                        unsafe_allow_html=True,
                    )
                with rx_h2:
                    if rx["refillStatus"] == "Active":
                        if st.button(
                            "✔ Mark Completed",
                            key=f"rx_done_{rx['id']}",
                            width="stretch",
                        ):
                            rx["refillStatus"] = "Completed"
                            rx["daysRemaining"] = 0
                            st.toast(f"Moved '{rx['diagnosis']}' to previous medicines.")
                            st.rerun()
                    else:
                        if st.button(
                            "↺ Reactivate",
                            key=f"rx_react_{rx['id']}",
                            width="stretch",
                        ):
                            rx["refillStatus"] = "Active"
                            rx["daysRemaining"] = 30
                            st.rerun()
                for med in rx["medicines"]:
                    times_str = ", ".join(med.get("reminderTimes") or ["08:00 AM"])
                    sound_on = bool(med.get("soundEnabled", True))
                    last_taken = med.get("lastTakenTime") or "Not logged today"
                    m_left, m_right = st.columns([2.6, 1.4])
                    with m_left:
                        st.markdown(
                            f"**💊 {med['name']}** — {med['dosage']} • {med['frequency']} ({med['duration']})  \n"
                            f"*{med['instructions']}*  \n"
                            f"🔔 Reminders: `{times_str}` | Sound: **{'On' if sound_on else 'Muted'}** | Last taken: `{last_taken}`"
                        )
                    with m_right:
                        if st.button("✅ Mark Taken", key=f"take_{rx['id']}_{med['id']}", width="stretch"):
                            _log_medicine_taken(user["id"], rx["id"], med["id"], med["name"], med["dosage"])
                            st.rerun()
                        b1, b2 = st.columns(2)
                        if b1.button("⏰ Alarm", key=f"alarm_{rx['id']}_{med['id']}", width="stretch"):
                            st.session_state.active_alarm = {
                                "prescriptionId": rx["id"],
                                "medicineId": med["id"],
                                "name": med["name"],
                                "dosage": med["dosage"],
                                "doctorName": rx["doctorName"],
                            }
                            st.rerun()
                        if b2.button(
                            "🔇 Mute" if sound_on else "🔊 Unmute",
                            key=f"sound_{rx['id']}_{med['id']}",
                            width="stretch",
                        ):
                            med["soundEnabled"] = not sound_on
                            st.rerun()

                    with st.expander(f"Edit reminder schedule for {med['name']}"):
                        new_times = st.text_input(
                            "Reminder times (comma-separated)",
                            value=times_str,
                            key=f"rt_input_{rx['id']}_{med['id']}",
                        )
                        if st.button("Save Times", key=f"rt_save_{rx['id']}_{med['id']}"):
                            parsed = [t.strip() for t in new_times.split(",") if t.strip()]
                            if parsed:
                                med["reminderTimes"] = parsed
                                st.success(f"Updated reminder times to {', '.join(parsed)}.")
                                st.rerun()

    st.divider()
    st.subheader("Medicine Intake Log")
    user_logs = [m for m in st.session_state.medicine_logs if m["userId"] == user["id"]]
    if not user_logs:
        st.info("No medicine doses logged yet. Click **Mark Taken** on any medicine above.")
    else:
        st.dataframe(
            pd.DataFrame(
                [
                    {
                        "Date": m["date"],
                        "Time": m["takenAt"],
                        "Medicine": m["medicineName"],
                        "Dosage": m["dosage"],
                    }
                    for m in user_logs
                ]
            ),
            hide_index=True,
            width="stretch",
        )


def _log_medicine_taken(
    user_id: str, prescription_id: str, medicine_id: str, name: str, dosage: str
) -> None:
    today = dt.date.today().isoformat()
    now_time = dt.datetime.now().strftime("%I:%M %p")
    st.session_state.medicine_logs.insert(
        0,
        {
            "id": f"medlog-{int(dt.datetime.now().timestamp() * 1000)}",
            "medicineId": medicine_id,
            "medicineName": name,
            "dosage": dosage,
            "takenAt": now_time,
            "date": today,
            "userId": user_id,
        },
    )
    for rx in st.session_state.prescriptions:
        if rx["id"] == prescription_id:
            for med in rx["medicines"]:
                if med["id"] == medicine_id:
                    med["lastTakenTime"] = f"{today} {now_time}"
    st.toast(f"Logged {name} ({dosage}) at {now_time}!")


def render_hospitals_tab() -> None:
    st.subheader("Hospitals, Doctors & Map")

    f1, f2, f3 = st.columns([1.4, 1, 1])
    query = f1.text_input("Search hospital, doctor, address, or specialty", placeholder="e.g., Cardiology, SF...")
    spec_filter = f2.selectbox("Specialization", ["All"] + SPECIALIZATIONS)
    loc_preset = f3.selectbox("Your Reference Location", list(LOCATION_PRESETS.keys()))

    if LOCATION_PRESETS[loc_preset] is not None:
        user_lat, user_lon = LOCATION_PRESETS[loc_preset]
    else:
        lc1, lc2 = st.columns(2)
        user_lat = lc1.number_input("Your Latitude", value=float(st.session_state.user_location[0]), format="%.4f")
        user_lon = lc2.number_input("Your Longitude", value=float(st.session_state.user_location[1]), format="%.4f")
    st.session_state.user_location = (user_lat, user_lon)

    filtered = []
    q = query.strip().lower()
    for h in st.session_state.hospitals:
        if spec_filter != "All" and spec_filter not in h.get("specializations", []):
            continue
        if q:
            haystack = " ".join(
                [
                    h.get("name", ""),
                    h.get("address", ""),
                    " ".join(h.get("specializations", [])),
                    " ".join(d.get("name", "") for d in h.get("doctors", [])),
                ]
            ).lower()
            if q not in haystack:
                continue
        dist = get_distance_km(user_lat, user_lon, float(h["latitude"]), float(h["longitude"]))
        filtered.append((dist, h))

    filtered.sort(key=lambda pair: pair[0])

    # Interactive map
    if filtered:
        map_df = pd.DataFrame(
            [
                {
                    "lat": float(h["latitude"]),
                    "lon": float(h["longitude"]),
                    "name": h["name"],
                }
                for _, h in filtered
            ]
        )
        st.map(map_df, latitude="lat", longitude="lon", zoom=11)
    else:
        st.warning("No hospitals match your search criteria.")

    st.caption(f"Showing {len(filtered)} hospital(s), sorted nearest to your selected location.")
    hosp_avail_date = st.date_input(
        "Check doctor slot availability for date",
        value=dt.date.today() + dt.timedelta(days=1),
        min_value=dt.date.today(),
        key="hosp_avail_date",
    )
    hosp_avail_iso = hosp_avail_date.isoformat()

    for dist_km, h in filtered:
        with st.container(border=True):
            c_img, c_info = st.columns([1, 2.6])
            with c_img:
                img_url = h.get("image") or DEFAULT_HOSPITAL_IMG
                st.image(img_url, width="stretch")
            with c_info:
                st.markdown(
                    f"""
                    <div style="font-size:1.15rem;font-weight:800;">{html.escape(h["name"])} &nbsp;⭐ {h.get("rating", 4.8)}</div>
                    <div class="hp-muted" style="margin:2px 0 8px 0;">
                        📍 {html.escape(h["address"])} • <strong>{format_distance(dist_km)} away</strong><br/>
                        📞 {html.escape(h.get("contactCall", "—"))} • ✉️ {html.escape(h.get("contactEmail", "—"))}
                    </div>
                    {spec_pills_html(h.get("specializations", []))}
                    """,
                    unsafe_allow_html=True,
                )
                with st.expander(f"View Doctors & Availability ({len(h.get('doctors', []))})"):
                    if not h.get("doctors"):
                        st.info("No doctors registered yet.")
                    for d in h.get("doctors", []):
                        d_status = get_doctor_slot_status(d, hosp_avail_iso)
                        st.markdown(
                            f"""
                            <div style="margin-bottom:8px;">
                                <span class="hp-pill" style="color:{d_status['color']};background:{d_status['bg']};">
                                    {html.escape(d_status['label'])}
                                </span><br/>
                                <strong>{html.escape(d['name'])}</strong> — <em>{html.escape(d['specialization'])}</em> ({d['experience']} yrs exp)<br/>
                                🕒 {html.escape(d.get('availability', 'Mon-Fri: 9 AM - 5 PM'))}<br/>
                                📞 {html.escape(d.get('contactCall', '—'))} • ✉️ {html.escape(d.get('contactEmail', '—'))}<br/>
                                <div style="margin-top:4px;">Slots for {html.escape(hosp_avail_iso)}: {slot_pills_html(d_status)}</div>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )
                        st.divider()

    st.divider()
    reg_col1, reg_col2 = st.columns(2)

    with reg_col1:
        with st.expander("🏥 Register a New Hospital"):
            with st.form("register_hospital_form"):
                h_name = st.text_input("Hospital Name *")
                h_addr = st.text_input("Address *")
                cc1, cc2 = st.columns(2)
                h_lat = cc1.number_input("Latitude", value=37.7749, format="%.4f")
                h_lon = cc2.number_input("Longitude", value=-122.4194, format="%.4f")
                h_specs = st.multiselect("Specializations", SPECIALIZATIONS, default=["General Medicine"])
                h_phone = st.text_input("Phone", value="+1 (415) 555-0199")
                h_email = st.text_input("Email", value="contact@newhospital.org")
                if st.form_submit_button("Register Hospital", type="primary"):
                    if not h_name.strip() or not h_addr.strip():
                        st.error("Hospital name and address are required.")
                    else:
                        new_h = {
                            "id": f"hosp-{len(st.session_state.hospitals) + 1}-{int(dt.datetime.now().timestamp()) % 10000}",
                            "name": h_name.strip(),
                            "address": h_addr.strip(),
                            "latitude": float(h_lat),
                            "longitude": float(h_lon),
                            "specializations": h_specs or ["General Medicine"],
                            "contactCall": h_phone.strip(),
                            "contactEmail": h_email.strip(),
                            "rating": 5.0,
                            "image": DEFAULT_HOSPITAL_IMG,
                            "doctors": [],
                        }
                        st.session_state.hospitals.append(new_h)
                        save_hospitals_to_disk(st.session_state.hospitals)
                        st.success(f"Registered **{h_name}**!")
                        st.rerun()

    with reg_col2:
        with st.expander("👨‍⚕️ Add a Doctor to a Hospital"):
            if st.session_state.hospitals:
                with st.form("add_doctor_form"):
                    target_name = st.selectbox(
                        "Hospital",
                        [h["name"] for h in st.session_state.hospitals],
                    )
                    d_name = st.text_input("Doctor Name *", placeholder="Dr. Alex Rivera")
                    d_spec = st.selectbox("Specialization", SPECIALIZATIONS)
                    d_exp = st.number_input("Years of Experience", min_value=0, max_value=60, value=8)
                    d_avail = st.text_input("Availability", value="Mon-Fri: 9:00 AM - 5:00 PM")
                    d_slots = st.text_input("Time Slots (comma-separated)", value="09:00 AM, 11:00 AM, 02:00 PM, 04:00 PM")
                    d_phone = st.text_input("Phone", value="+1 (415) 555-0400")
                    d_email = st.text_input("Email", value="doctor@hospital.org")
                    if st.form_submit_button("Add Doctor", type="primary"):
                        if not d_name.strip():
                            st.error("Doctor name is required.")
                        else:
                            target_h = next(h for h in st.session_state.hospitals if h["name"] == target_name)
                            new_d = {
                                "id": f"doc-{len(target_h['doctors']) + 1}-{int(dt.datetime.now().timestamp()) % 10000}",
                                "name": d_name.strip(),
                                "specialization": d_spec,
                                "experience": int(d_exp),
                                "availability": d_avail.strip(),
                                "contactCall": d_phone.strip(),
                                "contactEmail": d_email.strip(),
                                "slots": [s.strip() for s in d_slots.split(",") if s.strip()] or ["09:00 AM", "11:00 AM"],
                                "avatar": DEFAULT_DOCTOR_AVATAR,
                            }
                            target_h["doctors"].append(new_d)
                            if d_spec not in target_h["specializations"]:
                                target_h["specializations"].append(d_spec)
                            save_hospitals_to_disk(st.session_state.hospitals)
                            st.success(f"Added **{d_name}** to {target_name}!")
                            st.rerun()


def render_profile_tab(user: dict[str, Any]) -> None:
    st.subheader("Patient Profile")

    p1, p2 = st.columns([1, 2.5])
    with p1:
        st.image(user.get("avatar") or DEFAULT_USER_AVATAR, width=140)
    with p2:
        st.markdown(f"### {user['name']}")
        st.caption(user["email"])
        b1, b2, b3 = st.columns(3)
        b1.metric("Blood Group", user["bloodGroup"])
        b2.metric("Age", f"{user['age']} yrs")
        b3.metric("Checkup Time", user["checkupTime"])

    st.divider()
    st.markdown("#### 💊 Previous & Active Medicines Summary")
    profile_meds = get_patient_medicine_history(user["id"])
    if not profile_meds:
        st.info("No medicine history recorded for this patient.")
    else:
        st.dataframe(
            pd.DataFrame(
                [
                    {
                        "Medicine": r["Medicine"],
                        "Dosage": r["Dosage"],
                        "Disease / Diagnosis": r["Disease / Diagnosis"],
                        "Prescribed By": r["Prescribed By"],
                        "Specialty": r["Specialty"],
                        "Status": r["Status"],
                        "Date Prescribed": r["Date Prescribed"],
                    }
                    for r in profile_meds
                ]
            ),
            hide_index=True,
            width="stretch",
        )

    st.divider()
    st.markdown("#### Switch Active Patient Profile")
    for u in st.session_state.users:
        is_active = u["id"] == st.session_state.active_user_id
        with st.container(border=True):
            c_l, c_r = st.columns([3, 1])
            c_l.markdown(
                f"**{u['name']}** {'✅ *(Active)*' if is_active else ''}  \n"
                f"<span class='hp-muted'>{html.escape(u['email'])} • {u['age']} yrs • Blood {html.escape(u['bloodGroup'])}</span>",
                unsafe_allow_html=True,
            )
            if not is_active:
                if c_r.button("Switch Profile", key=f"switch_{u['id']}", width="stretch"):
                    st.session_state.active_user_id = u["id"]
                    st.toast(f"Switched active profile to {u['name']}.")
                    st.rerun()

    with st.expander("➕ Register New Patient Profile"):
        with st.form("new_patient_form"):
            n_name = st.text_input("Full Name *")
            n_email = st.text_input("Email *")
            nc1, nc2, nc3 = st.columns(3)
            n_age = nc1.number_input("Age", min_value=1, max_value=120, value=30)
            n_blood = nc2.selectbox("Blood Group", ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"])
            n_time = nc3.selectbox("Checkup Time", ["08:00 AM", "09:00 AM", "10:00 AM", "02:00 PM", "06:00 PM"])
            if st.form_submit_button("Create Profile", type="primary"):
                if not n_name.strip() or not n_email.strip():
                    st.error("Name and email are required.")
                else:
                    new_u = {
                        "id": f"user-{int(dt.datetime.now().timestamp() * 1000)}",
                        "name": n_name.strip(),
                        "email": n_email.strip(),
                        "avatar": DEFAULT_USER_AVATAR,
                        "age": int(n_age),
                        "bloodGroup": n_blood,
                        "checkupTime": n_time,
                        "remindersEnabled": True,
                        "missedCheckupFollowUp": True,
                    }
                    st.session_state.users.append(new_u)
                    st.session_state.active_user_id = new_u["id"]
                    st.success(f"Profile created and switched to {new_u['name']}!")
                    st.rerun()

    st.divider()
    st.info(
        "🔒 **Demo Privacy Note:** Health Plus runs locally in your session on Streamlit. "
        "Data is stored in session state (and hospital/doctor additions are saved to `data.json` when the host filesystem is writable). "
        "This app is for personal tracking and demonstration—not medical advice."
    )
    if st.button("🔄 Reset Demo Data"):
        init_state(force=True)
        st.success("Demo data reset.")
        st.rerun()


# ---------------------------------------------------------------------------
# Main App
# ---------------------------------------------------------------------------
def main() -> None:
    inject_styles()
    init_state()

    user = get_active_user()

    # Sidebar
    with st.sidebar:
        st.markdown("## 💚 Health Plus")
        st.caption("Personal Health Companion")
        user_options = {u["id"]: f"{u['name']} ({u['bloodGroup']})" for u in st.session_state.users}
        selected_uid = st.selectbox(
            "Active Patient",
            options=list(user_options.keys()),
            format_func=lambda uid: user_options[uid],
            index=list(user_options.keys()).index(st.session_state.active_user_id),
        )
        if selected_uid != st.session_state.active_user_id:
            st.session_state.active_user_id = selected_uid
            st.rerun()

        st.divider()
        pulse_key, pulse_label, _ = get_health_pulse_state(user["id"])
        st.markdown(f"**Status:** {pulse_label}")
        st.markdown(f"**Checkup Time:** {user['checkupTime']}")
        st.markdown(f"**Reminders:** {'Enabled' if user['remindersEnabled'] else 'Disabled'}")
        st.divider()
        st.caption("For personal tracking only; not medical advice.")

    tab_home, tab_appts, tab_health, tab_meds, tab_hospitals, tab_profile = st.tabs(
        [
            "🏠 Home",
            "📅 Appointments",
            "🩺 Health",
            "💊 Medicines",
            "🏥 Hospitals & Map",
            "👤 Profile",
        ]
    )

    with tab_home:
        render_home_tab(user)
    with tab_appts:
        render_appointments_tab(user)
    with tab_health:
        render_health_tab(user)
    with tab_meds:
        render_medicines_tab(user)
    with tab_hospitals:
        render_hospitals_tab()
    with tab_profile:
        render_profile_tab(user)


if __name__ == "__main__":
    main()

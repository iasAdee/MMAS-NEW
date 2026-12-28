"""SQLite relational schema and 31-station DES/MES seed data (Python stdlib sqlite3)."""

from __future__ import annotations

import json
import os
import sqlite3
import threading
from typing import Any

from .security import add_days, hash_secret, now_utc_iso

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
os.makedirs(DATA_DIR, exist_ok=True)
DB_PATH = os.path.join(DATA_DIR, "mmas_py.sqlite")

DAILY_MESS_RATE = 500
_LOCAL = threading.local()

STATIONS_DATA: list[dict[str, Any]] = [
    {"id": "S01", "name": "DES Swabi M1 Motorway",             "short_name": "Swabi M1",           "city": "Swabi",            "region": "kpk_highland",      "province": "KP",          "lat": 34.12, "lon": 72.47, "elevation_m": 340, "is_coastal": 0, "climate_zone": "temperate_highland", "signal_quality": "good",   "distance_km": 2,  "price_index": 1.00, "personnel_count": 36, "local_staples": "Wheat, chapli kebab, daal mash, milk tea", "avg_temp_dec": 14, "humidity_dec": 54},
    {"id": "S02", "name": "DES Sehwan (Near Aral Bridge)",     "short_name": "Sehwan Aral",        "city": "Sehwan",           "region": "sindh_riverine",    "province": "Sindh",       "lat": 26.43, "lon": 67.86, "elevation_m": 40,  "is_coastal": 0, "climate_zone": "arid_extreme",       "signal_quality": "weak",   "distance_km": 12, "price_index": 0.98, "personnel_count": 32, "local_staples": "Wheat, rice, moong daal, milk tea", "avg_temp_dec": 20, "humidity_dec": 46},
    {"id": "S03", "name": "DES Taunsa",                        "short_name": "Taunsa",             "city": "Taunsa",           "region": "punjab_plains",     "province": "Punjab",      "lat": 30.70, "lon": 70.65, "elevation_m": 139, "is_coastal": 0, "climate_zone": "semi_arid_hot",      "signal_quality": "good",   "distance_km": 3,  "price_index": 0.97, "personnel_count": 34, "local_staples": "Atta, daal chana, chicken, milk tea", "avg_temp_dec": 17, "humidity_dec": 47},
    {"id": "S04", "name": "DES Hub (Mygarhi/ Chaleghezi Cut)", "short_name": "Hub Mygarhi",        "city": "Hub",              "region": "balochistan_arid",  "province": "Balochistan", "lat": 25.02, "lon": 66.89, "elevation_m": 32,  "is_coastal": 1, "climate_zone": "coastal_humid",      "signal_quality": "weak",   "distance_km": 6,  "price_index": 0.96, "personnel_count": 32, "local_staples": "Rice, coastal fish, lentils, milk tea", "avg_temp_dec": 22, "humidity_dec": 64},
    {"id": "S05", "name": "DES Khushal Garh",                  "short_name": "Khushal Garh",       "city": "Khushal Garh",     "region": "punjab_plains",     "province": "Punjab",      "lat": 33.47, "lon": 71.91, "elevation_m": 310, "is_coastal": 0, "climate_zone": "riverine_warm",      "signal_quality": "weak",   "distance_km": 8,  "price_index": 0.95, "personnel_count": 30, "local_staples": "Wheat, chana, beef karahi, milk tea", "avg_temp_dec": 14, "humidity_dec": 50},
    {"id": "S06", "name": "HQ-Indus Multan",                   "short_name": "HQ Multan",          "city": "Multan",           "region": "punjab_plains",     "province": "Punjab",      "lat": 30.15, "lon": 71.52, "elevation_m": 122, "is_coastal": 0, "climate_zone": "arid_extreme",       "signal_quality": "good",   "distance_km": 25, "price_index": 1.20, "personnel_count": 56, "local_staples": "Wheat, daal, chicken, lassi, milk tea", "avg_temp_dec": 17, "humidity_dec": 47},
    {"id": "S07", "name": "DES DIK-Bhakkar Road",              "short_name": "DIK-Bhakkar",        "city": "Dera Ismail Khan", "region": "kpk_highland",      "province": "KP",          "lat": 31.83, "lon": 70.90, "elevation_m": 166, "is_coastal": 0, "climate_zone": "semi_arid_hot",      "signal_quality": "good",   "distance_km": 4,  "price_index": 1.08, "personnel_count": 36, "local_staples": "Sohbat, wheat, lentils, milk tea", "avg_temp_dec": 17, "humidity_dec": 44},
    {"id": "S08", "name": "DES DIK-Hakla Motorway M-14 (CPEC)","short_name": "DIK-Hakla M-14",     "city": "Dera Ismail Khan", "region": "kpk_highland",      "province": "KP",          "lat": 32.05, "lon": 71.15, "elevation_m": 182, "is_coastal": 0, "climate_zone": "semi_arid_hot",      "signal_quality": "weak",   "distance_km": 14, "price_index": 1.12, "personnel_count": 38, "local_staples": "Naan, kabuli pulao, beef, milk tea", "avg_temp_dec": 16, "humidity_dec": 45},
    {"id": "S09", "name": "DES Zahir Pir",                     "short_name": "Zahir Pir",          "city": "Rahim Yar Khan",   "region": "punjab_plains",     "province": "Punjab",      "lat": 28.81, "lon": 70.52, "elevation_m": 88,  "is_coastal": 0, "climate_zone": "arid_extreme",       "signal_quality": "remote", "distance_km": 30, "price_index": 1.22, "personnel_count": 28, "local_staples": "Atta, rice, moong daal, milk tea", "avg_temp_dec": 18, "humidity_dec": 42},
    {"id": "S10", "name": "DES Chashma Bridge",                "short_name": "Chashma Bridge",     "city": "Mianwali",         "region": "punjab_plains",     "province": "Punjab",      "lat": 32.43, "lon": 71.38, "elevation_m": 198, "is_coastal": 0, "climate_zone": "riverine_warm",      "signal_quality": "remote", "distance_km": 55, "price_index": 1.30, "personnel_count": 34, "local_staples": "Wheat, rice, chicken, daal, milk tea", "avg_temp_dec": 15, "humidity_dec": 51},
    {"id": "S11", "name": "DES Ghazi Ghat",                    "short_name": "Ghazi Ghat",         "city": "Muzaffargarh",     "region": "punjab_plains",     "province": "Punjab",      "lat": 30.06, "lon": 70.85, "elevation_m": 120, "is_coastal": 0, "climate_zone": "semi_arid_hot",      "signal_quality": "good",   "distance_km": 2,  "price_index": 0.97, "personnel_count": 40, "local_staples": "Wheat, rice, chicken, daal chana, milk tea", "avg_temp_dec": 17, "humidity_dec": 46},
    {"id": "S12", "name": "DES Kashmore/Guddu",                "short_name": "Kashmore/Guddu",     "city": "Kashmore",         "region": "sindh_riverine",    "province": "Sindh",       "lat": 28.43, "lon": 69.58, "elevation_m": 72,  "is_coastal": 0, "climate_zone": "arid_extreme",       "signal_quality": "good",   "distance_km": 10, "price_index": 0.99, "personnel_count": 32, "local_staples": "Rice, wheat, daal, dates, milk tea", "avg_temp_dec": 19, "humidity_dec": 45},
    {"id": "S13", "name": "MES Tarbela",                       "short_name": "MES Tarbela",        "city": "Haripur",          "region": "kpk_highland",      "province": "KP",          "lat": 34.09, "lon": 72.70, "elevation_m": 440, "is_coastal": 0, "climate_zone": "temperate_highland", "signal_quality": "good",   "distance_km": 3,  "price_index": 0.94, "personnel_count": 38, "local_staples": "Maize, lobia, chicken, milk tea", "avg_temp_dec": 12, "humidity_dec": 56},
    {"id": "S14", "name": "DES Attock G.T. Road",              "short_name": "Attock G.T.",        "city": "Attock",           "region": "punjab_plains",     "province": "Punjab",      "lat": 33.76, "lon": 72.36, "elevation_m": 348, "is_coastal": 0, "climate_zone": "riverine_warm",      "signal_quality": "good",   "distance_km": 4,  "price_index": 0.95, "personnel_count": 38, "local_staples": "Wheat, daal chana, mustard greens, milk tea", "avg_temp_dec": 15, "humidity_dec": 52},
    {"id": "S15", "name": "DES Jinnah Bridge",                 "short_name": "Jinnah Bridge",      "city": "Sukkur",           "region": "sindh_riverine",    "province": "Sindh",       "lat": 27.70, "lon": 68.86, "elevation_m": 67,  "is_coastal": 0, "climate_zone": "arid_extreme",       "signal_quality": "good",   "distance_km": 5,  "price_index": 0.98, "personnel_count": 36, "local_staples": "Sindhi biryani, rice, wheat, milk tea", "avg_temp_dec": 19, "humidity_dec": 46},
    {"id": "S16", "name": "DES Kala Bagh Bridge",              "short_name": "Kala Bagh",          "city": "Mianwali",         "region": "punjab_plains",     "province": "Punjab",      "lat": 32.96, "lon": 71.55, "elevation_m": 212, "is_coastal": 0, "climate_zone": "riverine_warm",      "signal_quality": "weak",   "distance_km": 11, "price_index": 0.96, "personnel_count": 30, "local_staples": "Atta, daal, mutton, milk tea", "avg_temp_dec": 15, "humidity_dec": 49},
    {"id": "S17", "name": "MES Dadu Moro",                     "short_name": "Dadu Moro (MES)",    "city": "Dadu",             "region": "sindh_riverine",    "province": "Sindh",       "lat": 26.73, "lon": 67.78, "elevation_m": 42,  "is_coastal": 0, "climate_zone": "arid_extreme",       "signal_quality": "good",   "distance_km": 3,  "price_index": 1.00, "personnel_count": 34, "local_staples": "Rice, moong, saag, roti, milk tea", "avg_temp_dec": 20, "humidity_dec": 48},
    {"id": "S18", "name": "Sub-Office Karachi",                "short_name": "SO Karachi",         "city": "Karachi",          "region": "sindh_coastal",     "province": "Sindh",       "lat": 24.86, "lon": 67.00, "elevation_m": 10,  "is_coastal": 1, "climate_zone": "coastal_humid",      "signal_quality": "good",   "distance_km": 2,  "price_index": 1.04, "personnel_count": 46, "local_staples": "Rice, fresh fish, chicken, daal, milk tea", "avg_temp_dec": 23, "humidity_dec": 62},
    {"id": "S19", "name": "DES Sukkur Barrage",                "short_name": "Sukkur Barrage",     "city": "Sukkur",           "region": "sindh_riverine",    "province": "Sindh",       "lat": 27.69, "lon": 68.85, "elevation_m": 66,  "is_coastal": 0, "climate_zone": "arid_extreme",       "signal_quality": "remote", "distance_km": 28, "price_index": 1.15, "personnel_count": 42, "local_staples": "Rice, wheat, riverine daal, milk tea", "avg_temp_dec": 19, "humidity_dec": 47},
    {"id": "S20", "name": "DES Thakot Battagram",              "short_name": "Thakot Battagram",   "city": "Battagram",        "region": "northern_mountain", "province": "KP",          "lat": 34.78, "lon": 72.93, "elevation_m": 1120,"is_coastal": 0, "climate_zone": "cold_alpine",        "signal_quality": "good",   "distance_km": 3,  "price_index": 1.00, "personnel_count": 34, "local_staples": "Maize, atta, rajma, beef, milk tea", "avg_temp_dec": 9,  "humidity_dec": 58},
    {"id": "S21", "name": "Sub-Office Sukkur",                 "short_name": "SO Sukkur",          "city": "Sukkur",           "region": "sindh_riverine",    "province": "Sindh",       "lat": 27.72, "lon": 68.87, "elevation_m": 68,  "is_coastal": 0, "climate_zone": "arid_extreme",       "signal_quality": "weak",   "distance_km": 9,  "price_index": 1.03, "personnel_count": 36, "local_staples": "Wheat, rice, chicken, daal, milk tea", "avg_temp_dec": 19, "humidity_dec": 46},
    {"id": "S22", "name": "MES Larkana (Khairpur)",            "short_name": "MES Larkana",        "city": "Larkana",          "region": "sindh_riverine",    "province": "Sindh",       "lat": 27.56, "lon": 68.21, "elevation_m": 54,  "is_coastal": 0, "climate_zone": "arid_extreme",       "signal_quality": "weak",   "distance_km": 16, "price_index": 1.10, "personnel_count": 34, "local_staples": "Rice, daal, chicken, roti, milk tea", "avg_temp_dec": 20, "humidity_dec": 47},
    {"id": "S23", "name": "DES Qazi Ahmed-Amiri Bridge",       "short_name": "Qazi Ahmed",         "city": "Nawabshah",        "region": "sindh_riverine",    "province": "Sindh",       "lat": 26.28, "lon": 68.11, "elevation_m": 34,  "is_coastal": 0, "climate_zone": "arid_extreme",       "signal_quality": "remote", "distance_km": 60, "price_index": 1.33, "personnel_count": 28, "local_staples": "Rice, atta, lentils, milk tea", "avg_temp_dec": 20, "humidity_dec": 45},
    {"id": "S24", "name": "DES Kotri Bridge",                  "short_name": "Kotri Bridge",       "city": "Jamshoro",         "region": "sindh_riverine",    "province": "Sindh",       "lat": 25.36, "lon": 68.31, "elevation_m": 20,  "is_coastal": 0, "climate_zone": "riverine_warm",      "signal_quality": "weak",   "distance_km": 18, "price_index": 1.28, "personnel_count": 34, "local_staples": "Sindhi biryani, rice, moong, milk tea", "avg_temp_dec": 21, "humidity_dec": 55},
    {"id": "S25", "name": "DES Sukkar-Multan M5, Motorway",    "short_name": "M5 Motorway",        "city": "Sukkur",           "region": "sindh_riverine",    "province": "Sindh",       "lat": 27.95, "lon": 69.25, "elevation_m": 78,  "is_coastal": 0, "climate_zone": "arid_extreme",       "signal_quality": "remote", "distance_km": 45, "price_index": 1.38, "personnel_count": 26, "local_staples": "Atta, rice, daal, chicken, milk tea", "avg_temp_dec": 19, "humidity_dec": 44},
    {"id": "S26", "name": "DES Hub-Maochko",                   "short_name": "Hub-Maochko",        "city": "Hub",              "region": "balochistan_arid",  "province": "Balochistan", "lat": 24.91, "lon": 66.88, "elevation_m": 45,  "is_coastal": 1, "climate_zone": "coastal_humid",      "signal_quality": "weak",   "distance_km": 12, "price_index": 1.20, "personnel_count": 32, "local_staples": "Rice, coastal fish, daal, milk tea", "avg_temp_dec": 22, "humidity_dec": 66},
    {"id": "S27", "name": "DES Sehwan (Bhan Saeedabad-MES)",   "short_name": "Bhan Saeedabad",     "city": "Sehwan",           "region": "sindh_riverine",    "province": "Sindh",       "lat": 26.47, "lon": 67.68, "elevation_m": 46,  "is_coastal": 0, "climate_zone": "arid_extreme",       "signal_quality": "weak",   "distance_km": 10, "price_index": 1.15, "personnel_count": 30, "local_staples": "Wheat, daal, chicken, milk tea", "avg_temp_dec": 20, "humidity_dec": 46},
    {"id": "S28", "name": "DES HUB Bypass Road",               "short_name": "Hub Bypass",         "city": "Hub",              "region": "balochistan_arid",  "province": "Balochistan", "lat": 25.06, "lon": 66.91, "elevation_m": 38,  "is_coastal": 1, "climate_zone": "coastal_humid",      "signal_quality": "good",   "distance_km": 5,  "price_index": 1.10, "personnel_count": 32, "local_staples": "Fish curry, rice, lentils, milk tea", "avg_temp_dec": 22, "humidity_dec": 65},
    {"id": "S29", "name": "DES Hamdard",                       "short_name": "DES Hamdard",        "city": "Karachi",          "region": "sindh_coastal",     "province": "Sindh",       "lat": 25.09, "lon": 67.01, "elevation_m": 24,  "is_coastal": 1, "climate_zone": "coastal_humid",      "signal_quality": "good",   "distance_km": 3,  "price_index": 1.00, "personnel_count": 34, "local_staples": "Rice, coastal fish, chicken, milk tea", "avg_temp_dec": 23, "humidity_dec": 63},
    {"id": "S30", "name": "MES Dadu Moro",                     "short_name": "Dadu Moro (S30)",    "city": "Dadu",             "region": "sindh_riverine",    "province": "Sindh",       "lat": 26.67, "lon": 67.99, "elevation_m": 38,  "is_coastal": 0, "climate_zone": "arid_extreme",       "signal_quality": "weak",   "distance_km": 8,  "price_index": 1.05, "personnel_count": 32, "local_staples": "Rice, moong, bhindi, roti, milk tea", "avg_temp_dec": 20, "humidity_dec": 48},
    {"id": "S31", "name": "Sub-Office Hydrabad",               "short_name": "SO Hyderabad",       "city": "Hyderabad",        "region": "sindh_riverine",    "province": "Sindh",       "lat": 25.39, "lon": 68.36, "elevation_m": 13,  "is_coastal": 0, "climate_zone": "riverine_warm",      "signal_quality": "good",   "distance_km": 3,  "price_index": 0.97, "personnel_count": 42, "local_staples": "Rice, chicken, raita, lentils, milk tea", "avg_temp_dec": 22, "humidity_dec": 59},
]

FOOD_ITEMS: list[dict[str, Any]] = [
    {"id": "flour", "name": "Flour (atta)", "unit": "kg", "category": "ration", "standard_price": 115, "daily_norm_per_person": 0.32, "is_bulk_ration": 1},
    {"id": "rice", "name": "Rice", "unit": "kg", "category": "ration", "standard_price": 295, "daily_norm_per_person": 0.14, "is_bulk_ration": 1},
    {"id": "lentils", "name": "Lentils (daal)", "unit": "kg", "category": "ration", "standard_price": 310, "daily_norm_per_person": 0.08, "is_bulk_ration": 1},
    {"id": "oil", "name": "Cooking oil", "unit": "L", "category": "ration", "standard_price": 490, "daily_norm_per_person": 0.055, "is_bulk_ration": 1},
    {"id": "sugar", "name": "Sugar", "unit": "kg", "category": "ration", "standard_price": 155, "daily_norm_per_person": 0.045, "is_bulk_ration": 1},
    {"id": "tea", "name": "Tea", "unit": "kg", "category": "ration", "standard_price": 1650, "daily_norm_per_person": 0.008, "is_bulk_ration": 1},
    {"id": "chana", "name": "Chickpeas (chana)", "unit": "kg", "category": "ration", "standard_price": 280, "daily_norm_per_person": 0.04, "is_bulk_ration": 0},
    {"id": "chicken", "name": "Chicken", "unit": "kg", "category": "protein", "standard_price": 620, "daily_norm_per_person": 0.09, "is_bulk_ration": 0},
    {"id": "mutton", "name": "Mutton", "unit": "kg", "category": "protein", "standard_price": 1850, "daily_norm_per_person": 0.03, "is_bulk_ration": 0},
    {"id": "beef", "name": "Beef", "unit": "kg", "category": "protein", "standard_price": 980, "daily_norm_per_person": 0.04, "is_bulk_ration": 0},
    {"id": "fish", "name": "Fresh fish", "unit": "kg", "category": "protein", "standard_price": 760, "daily_norm_per_person": 0.02, "is_bulk_ration": 0},
    {"id": "eggs", "name": "Eggs (dozen)", "unit": "doz", "category": "protein", "standard_price": 330, "daily_norm_per_person": 0.08, "is_bulk_ration": 0},
    {"id": "vegetables", "name": "Seasonal vegetables", "unit": "kg", "category": "fresh", "standard_price": 135, "daily_norm_per_person": 0.22, "is_bulk_ration": 0},
    {"id": "potatoes", "name": "Potatoes", "unit": "kg", "category": "fresh", "standard_price": 95, "daily_norm_per_person": 0.10, "is_bulk_ration": 0},
    {"id": "onions", "name": "Onions & tomatoes", "unit": "kg", "category": "fresh", "standard_price": 140, "daily_norm_per_person": 0.11, "is_bulk_ration": 0},
    {"id": "milk", "name": "Milk", "unit": "L", "category": "dairy", "standard_price": 210, "daily_norm_per_person": 0.15, "is_bulk_ration": 0},
    {"id": "yogurt", "name": "Yogurt / curd", "unit": "kg", "category": "dairy", "standard_price": 240, "daily_norm_per_person": 0.06, "is_bulk_ration": 0},
    {"id": "spices", "name": "Mixed spices", "unit": "kg", "category": "spice", "standard_price": 1100, "daily_norm_per_person": 0.012, "is_bulk_ration": 0},
]

DISH_CATALOGUE: list[dict[str, Any]] = [
    # BREAKFAST (12)
    {"id": "b01", "name": "Paratha + milk tea", "meal_type": "breakfast", "main_protein_key": "wheat", "calories": 640, "protein_g": 14, "carbs_g": 84, "fat_g": 27, "fiber_g": 6, "iron_mg": 3.1, "sodium_mg": 520, "cost_rs": 78, "regions": ["all"], "coastal_only": 0, "seasons": ["winter", "autumn", "spring"], "weather_tags": ["cold_warming", "rain_comfort", "balanced"], "vegetarian": 1, "allergens": ["gluten", "dairy"], "ingredients": [{"item_id": "flour", "qty_per_person": 0.14}, {"item_id": "oil", "qty_per_person": 0.02}, {"item_id": "tea", "qty_per_person": 0.004}, {"item_id": "milk", "qty_per_person": 0.08}, {"item_id": "sugar", "qty_per_person": 0.02}], "nutrition_note": "High steady energy for cold morning duty"},
    {"id": "b02", "name": "Channa + paratha + milk tea", "meal_type": "breakfast", "main_protein_key": "chana", "calories": 760, "protein_g": 24, "carbs_g": 98, "fat_g": 28, "fiber_g": 11, "iron_mg": 5.2, "sodium_mg": 610, "cost_rs": 102, "regions": ["punjab_plains", "kpk_highland", "northern_mountain"], "coastal_only": 0, "seasons": ["all"], "weather_tags": ["cold_warming", "balanced"], "vegetarian": 1, "allergens": ["gluten", "dairy"], "ingredients": [{"item_id": "flour", "qty_per_person": 0.12}, {"item_id": "chana", "qty_per_person": 0.055}, {"item_id": "oil", "qty_per_person": 0.018}, {"item_id": "tea", "qty_per_person": 0.004}, {"item_id": "milk", "qty_per_person": 0.08}, {"item_id": "sugar", "qty_per_person": 0.02}], "nutrition_note": "Protein- and fiber-rich morning staple"},
    {"id": "b03", "name": "Keema paratha + milk tea", "meal_type": "breakfast", "main_protein_key": "beef", "calories": 810, "protein_g": 34, "carbs_g": 79, "fat_g": 36, "fiber_g": 5, "iron_mg": 6.1, "sodium_mg": 680, "cost_rs": 155, "regions": ["northern_mountain", "kpk_highland", "balochistan_arid", "punjab_plains"], "coastal_only": 0, "seasons": ["winter", "autumn"], "weather_tags": ["cold_warming"], "vegetarian": 0, "allergens": ["gluten", "dairy"], "ingredients": [{"item_id": "flour", "qty_per_person": 0.13}, {"item_id": "beef", "qty_per_person": 0.075}, {"item_id": "oil", "qty_per_person": 0.02}, {"item_id": "tea", "qty_per_person": 0.004}, {"item_id": "milk", "qty_per_person": 0.08}], "nutrition_note": "High calorie & iron for cold-weather stations"},
    {"id": "b04", "name": "Egg omelette + paratha + milk tea", "meal_type": "breakfast", "main_protein_key": "eggs", "calories": 620, "protein_g": 25, "carbs_g": 72, "fat_g": 24, "fiber_g": 5, "iron_mg": 3.8, "sodium_mg": 540, "cost_rs": 98, "regions": ["all"], "coastal_only": 0, "seasons": ["all"], "weather_tags": ["balanced", "humid_light", "rain_comfort"], "vegetarian": 1, "allergens": ["eggs", "gluten", "dairy"], "ingredients": [{"item_id": "eggs", "qty_per_person": 0.16}, {"item_id": "flour", "qty_per_person": 0.12}, {"item_id": "oil", "qty_per_person": 0.015}, {"item_id": "onions", "qty_per_person": 0.03}, {"item_id": "tea", "qty_per_person": 0.004}, {"item_id": "milk", "qty_per_person": 0.08}], "nutrition_note": "Complete amino acids, quick digest"},
    {"id": "b05", "name": "Halwa puri + channa", "meal_type": "breakfast", "main_protein_key": "chana", "calories": 860, "protein_g": 19, "carbs_g": 112, "fat_g": 36, "fiber_g": 8, "iron_mg": 4.1, "sodium_mg": 620, "cost_rs": 115, "regions": ["punjab_plains", "sindh_riverine", "sindh_coastal"], "coastal_only": 0, "seasons": ["winter", "spring", "autumn"], "weather_tags": ["cold_warming", "rain_comfort"], "vegetarian": 1, "allergens": ["gluten"], "ingredients": [{"item_id": "flour", "qty_per_person": 0.15}, {"item_id": "oil", "qty_per_person": 0.03}, {"item_id": "sugar", "qty_per_person": 0.04}, {"item_id": "chana", "qty_per_person": 0.045}], "nutrition_note": "Traditional Sunday morale breakfast"},
    {"id": "b06", "name": "Anda bhurji + tandoori roti + milk tea", "meal_type": "breakfast", "main_protein_key": "eggs", "calories": 590, "protein_g": 24, "carbs_g": 74, "fat_g": 21, "fiber_g": 6, "iron_mg": 4.1, "sodium_mg": 430, "cost_rs": 96, "regions": ["all"], "coastal_only": 0, "seasons": ["all"], "weather_tags": ["heat_cooling", "humid_light", "balanced"], "vegetarian": 1, "allergens": ["eggs", "gluten", "dairy"], "ingredients": [{"item_id": "eggs", "qty_per_person": 0.16}, {"item_id": "flour", "qty_per_person": 0.12}, {"item_id": "onions", "qty_per_person": 0.04}, {"item_id": "oil", "qty_per_person": 0.015}, {"item_id": "milk", "qty_per_person": 0.08}, {"item_id": "tea", "qty_per_person": 0.004}, {"item_id": "sugar", "qty_per_person": 0.015}], "nutrition_note": "Desi spiced scrambled eggs with roti & doodh patti"},
    {"id": "b07", "name": "Lassi + tandoori roti + yogurt", "meal_type": "breakfast", "main_protein_key": "dairy", "calories": 610, "protein_g": 20, "carbs_g": 88, "fat_g": 18, "fiber_g": 5, "iron_mg": 2.8, "sodium_mg": 390, "cost_rs": 85, "regions": ["punjab_plains", "sindh_riverine", "balochistan_arid"], "coastal_only": 0, "seasons": ["summer", "spring", "monsoon"], "weather_tags": ["heat_cooling", "humid_light"], "vegetarian": 1, "allergens": ["dairy", "gluten"], "ingredients": [{"item_id": "yogurt", "qty_per_person": 0.16}, {"item_id": "milk", "qty_per_person": 0.08}, {"item_id": "flour", "qty_per_person": 0.13}, {"item_id": "sugar", "qty_per_person": 0.02}], "nutrition_note": "Electrolyte hydration for hot stations"},
    {"id": "b08", "name": "Aloo paratha + dahi + milk tea", "meal_type": "breakfast", "main_protein_key": "potato", "calories": 685, "protein_g": 16, "carbs_g": 98, "fat_g": 25, "fiber_g": 8, "iron_mg": 3.4, "sodium_mg": 480, "cost_rs": 84, "regions": ["all"], "coastal_only": 0, "seasons": ["winter", "autumn", "spring"], "weather_tags": ["cold_warming", "rain_comfort", "balanced"], "vegetarian": 1, "allergens": ["gluten", "dairy"], "ingredients": [{"item_id": "flour", "qty_per_person": 0.13}, {"item_id": "potatoes", "qty_per_person": 0.12}, {"item_id": "yogurt", "qty_per_person": 0.07}, {"item_id": "oil", "qty_per_person": 0.018}, {"item_id": "milk", "qty_per_person": 0.08}, {"item_id": "tea", "qty_per_person": 0.004}, {"item_id": "sugar", "qty_per_person": 0.015}], "nutrition_note": "Potassium-rich desi comfort breakfast"},
    {"id": "b09", "name": "Suji halwa + boiled egg + milk tea", "meal_type": "breakfast", "main_protein_key": "eggs", "calories": 720, "protein_g": 18, "carbs_g": 96, "fat_g": 28, "fiber_g": 3, "iron_mg": 3.0, "sodium_mg": 280, "cost_rs": 94, "regions": ["northern_mountain", "kpk_highland", "balochistan_arid"], "coastal_only": 0, "seasons": ["winter", "autumn"], "weather_tags": ["cold_warming"], "vegetarian": 1, "allergens": ["eggs", "gluten", "dairy"], "ingredients": [{"item_id": "flour", "qty_per_person": 0.10}, {"item_id": "sugar", "qty_per_person": 0.045}, {"item_id": "oil", "qty_per_person": 0.02}, {"item_id": "eggs", "qty_per_person": 0.08}, {"item_id": "milk", "qty_per_person": 0.08}, {"item_id": "tea", "qty_per_person": 0.004}], "nutrition_note": "Warming desi winter nashta with milk tea"},
    {"id": "b10", "name": "Paya / light bone broth + naan", "meal_type": "breakfast", "main_protein_key": "beef", "calories": 790, "protein_g": 32, "carbs_g": 76, "fat_g": 39, "fiber_g": 3, "iron_mg": 5.4, "sodium_mg": 690, "cost_rs": 162, "regions": ["punjab_plains", "kpk_highland", "northern_mountain", "balochistan_arid"], "coastal_only": 0, "seasons": ["winter"], "weather_tags": ["cold_warming"], "vegetarian": 0, "allergens": ["gluten"], "ingredients": [{"item_id": "beef", "qty_per_person": 0.09}, {"item_id": "flour", "qty_per_person": 0.13}, {"item_id": "oil", "qty_per_person": 0.015}, {"item_id": "spices", "qty_per_person": 0.006}], "nutrition_note": "Winter collagen & slow-release energy"},
    {"id": "b11", "name": "Half-fry eggs (2) + tandoori roti + milk tea", "meal_type": "breakfast", "main_protein_key": "eggs", "calories": 580, "protein_g": 27, "carbs_g": 68, "fat_g": 20, "fiber_g": 6, "iron_mg": 3.6, "sodium_mg": 440, "cost_rs": 102, "regions": ["all"], "coastal_only": 0, "seasons": ["all"], "weather_tags": ["heat_cooling", "humid_light", "balanced"], "vegetarian": 1, "allergens": ["eggs", "gluten", "dairy"], "ingredients": [{"item_id": "eggs", "qty_per_person": 0.16}, {"item_id": "flour", "qty_per_person": 0.11}, {"item_id": "oil", "qty_per_person": 0.012}, {"item_id": "milk", "qty_per_person": 0.08}, {"item_id": "tea", "qty_per_person": 0.004}, {"item_id": "sugar", "qty_per_person": 0.015}], "nutrition_note": "Lean protein classic Pakistani nashta"},
    {"id": "b12", "name": "Besan chilla + dahi + milk tea", "meal_type": "breakfast", "main_protein_key": "chana", "calories": 560, "protein_g": 22, "carbs_g": 66, "fat_g": 21, "fiber_g": 9, "iron_mg": 4.5, "sodium_mg": 410, "cost_rs": 82, "regions": ["punjab_plains", "sindh_riverine", "sindh_coastal"], "coastal_only": 0, "seasons": ["all"], "weather_tags": ["heat_cooling", "humid_light", "rain_comfort"], "vegetarian": 1, "allergens": ["dairy"], "ingredients": [{"item_id": "chana", "qty_per_person": 0.075}, {"item_id": "yogurt", "qty_per_person": 0.08}, {"item_id": "oil", "qty_per_person": 0.015}, {"item_id": "onions", "qty_per_person": 0.04}, {"item_id": "milk", "qty_per_person": 0.08}, {"item_id": "tea", "qty_per_person": 0.004}], "nutrition_note": "Low-glycemic, light coastal morning option"},
    # LUNCH (14)
    {"id": "l01", "name": "Daal chana + roti (2) + salad", "meal_type": "lunch", "main_protein_key": "lentils", "calories": 980, "protein_g": 36, "carbs_g": 144, "fat_g": 25, "fiber_g": 18, "iron_mg": 7.4, "sodium_mg": 640, "cost_rs": 122, "regions": ["all"], "coastal_only": 0, "seasons": ["all"], "weather_tags": ["balanced", "humid_light", "heat_cooling"], "vegetarian": 1, "allergens": ["gluten"], "ingredients": [{"item_id": "chana", "qty_per_person": 0.09}, {"item_id": "flour", "qty_per_person": 0.18}, {"item_id": "oil", "qty_per_person": 0.02}, {"item_id": "vegetables", "qty_per_person": 0.09}, {"item_id": "onions", "qty_per_person": 0.04}], "nutrition_note": "High plant protein & fiber staple"},
    {"id": "l02", "name": "Khichri + mint raita", "meal_type": "lunch", "main_protein_key": "lentils", "calories": 920, "protein_g": 30, "carbs_g": 148, "fat_g": 20, "fiber_g": 11, "iron_mg": 5.8, "sodium_mg": 480, "cost_rs": 118, "regions": ["all"], "coastal_only": 0, "seasons": ["summer", "monsoon", "spring", "all"], "weather_tags": ["heat_cooling", "humid_light", "rain_comfort"], "vegetarian": 1, "allergens": ["dairy"], "ingredients": [{"item_id": "rice", "qty_per_person": 0.14}, {"item_id": "lentils", "qty_per_person": 0.07}, {"item_id": "yogurt", "qty_per_person": 0.10}, {"item_id": "oil", "qty_per_person": 0.015}], "nutrition_note": "Gentle digestion & cooling hydration"},
    {"id": "l03", "name": "Chicken karahi + roti (2)", "meal_type": "lunch", "main_protein_key": "chicken", "calories": 1140, "protein_g": 56, "carbs_g": 118, "fat_g": 46, "fiber_g": 7, "iron_mg": 5.9, "sodium_mg": 820, "cost_rs": 196, "regions": ["all"], "coastal_only": 0, "seasons": ["all"], "weather_tags": ["balanced", "cold_warming", "rain_comfort"], "vegetarian": 0, "allergens": ["gluten"], "ingredients": [{"item_id": "chicken", "qty_per_person": 0.15}, {"item_id": "flour", "qty_per_person": 0.18}, {"item_id": "onions", "qty_per_person": 0.08}, {"item_id": "oil", "qty_per_person": 0.025}, {"item_id": "spices", "qty_per_person": 0.006}], "nutrition_note": "High lean protein for physical duty"},
    {"id": "l04", "name": "Daal mash fry + jeera rice", "meal_type": "lunch", "main_protein_key": "lentils", "calories": 1020, "protein_g": 34, "carbs_g": 152, "fat_g": 27, "fiber_g": 14, "iron_mg": 6.9, "sodium_mg": 670, "cost_rs": 132, "regions": ["punjab_plains", "kpk_highland", "northern_mountain", "sindh_riverine"], "coastal_only": 0, "seasons": ["all"], "weather_tags": ["balanced", "cold_warming"], "vegetarian": 1, "allergens": [], "ingredients": [{"item_id": "lentils", "qty_per_person": 0.085}, {"item_id": "rice", "qty_per_person": 0.13}, {"item_id": "oil", "qty_per_person": 0.022}, {"item_id": "onions", "qty_per_person": 0.05}], "nutrition_note": "Complete rice-legume amino acid profile"},
    {"id": "l05", "name": "Sarson ka saag + makki roti + lassi", "meal_type": "lunch", "main_protein_key": "greens", "calories": 1040, "protein_g": 28, "carbs_g": 138, "fat_g": 38, "fiber_g": 16, "iron_mg": 9.2, "sodium_mg": 590, "cost_rs": 138, "regions": ["punjab_plains", "kpk_highland"], "coastal_only": 0, "seasons": ["winter"], "weather_tags": ["cold_warming"], "vegetarian": 1, "allergens": ["dairy"], "ingredients": [{"item_id": "vegetables", "qty_per_person": 0.24}, {"item_id": "flour", "qty_per_person": 0.16}, {"item_id": "oil", "qty_per_person": 0.025}, {"item_id": "yogurt", "qty_per_person": 0.08}], "nutrition_note": "Peak winter iron, folate & vitamin K"},
    {"id": "l06", "name": "Coastal fish curry + steamed rice", "meal_type": "lunch", "main_protein_key": "fish", "calories": 1060, "protein_g": 52, "carbs_g": 130, "fat_g": 33, "fiber_g": 5, "iron_mg": 4.8, "sodium_mg": 740, "cost_rs": 210, "regions": ["sindh_coastal", "balochistan_arid"], "coastal_only": 1, "seasons": ["all"], "weather_tags": ["humid_light", "heat_cooling", "balanced"], "vegetarian": 0, "allergens": ["fish"], "ingredients": [{"item_id": "fish", "qty_per_person": 0.15}, {"item_id": "rice", "qty_per_person": 0.14}, {"item_id": "oil", "qty_per_person": 0.02}, {"item_id": "onions", "qty_per_person": 0.06}], "nutrition_note": "Omega-3 rich coastal specialty"},
    {"id": "l07", "name": "Rajma chawal + kachumber", "meal_type": "lunch", "main_protein_key": "beans", "calories": 1090, "protein_g": 38, "carbs_g": 166, "fat_g": 24, "fiber_g": 19, "iron_mg": 8.1, "sodium_mg": 610, "cost_rs": 134, "regions": ["northern_mountain", "kpk_highland", "punjab_plains"], "coastal_only": 0, "seasons": ["winter", "autumn", "spring"], "weather_tags": ["cold_warming", "rain_comfort", "balanced"], "vegetarian": 1, "allergens": [], "ingredients": [{"item_id": "lentils", "qty_per_person": 0.09}, {"item_id": "rice", "qty_per_person": 0.14}, {"item_id": "vegetables", "qty_per_person": 0.08}, {"item_id": "oil", "qty_per_person": 0.02}], "nutrition_note": "Mountain staple rich in iron & fiber"},
    {"id": "l08", "name": "Sindhi chicken biryani + raita", "meal_type": "lunch", "main_protein_key": "chicken", "calories": 1180, "protein_g": 49, "carbs_g": 158, "fat_g": 38, "fiber_g": 6, "iron_mg": 5.5, "sodium_mg": 890, "cost_rs": 188, "regions": ["sindh_coastal", "sindh_riverine", "punjab_plains"], "coastal_only": 0, "seasons": ["all"], "weather_tags": ["balanced", "rain_comfort"], "vegetarian": 0, "allergens": ["dairy"], "ingredients": [{"item_id": "chicken", "qty_per_person": 0.13}, {"item_id": "rice", "qty_per_person": 0.15}, {"item_id": "yogurt", "qty_per_person": 0.07}, {"item_id": "potatoes", "qty_per_person": 0.06}, {"item_id": "oil", "qty_per_person": 0.022}], "nutrition_note": "Balanced carb load for high-activity days"},
    {"id": "l09", "name": "Aloo gobhi + roti (2) + dahi", "meal_type": "lunch", "main_protein_key": "veg", "calories": 940, "protein_g": 25, "carbs_g": 142, "fat_g": 28, "fiber_g": 14, "iron_mg": 5.2, "sodium_mg": 580, "cost_rs": 114, "regions": ["all"], "coastal_only": 0, "seasons": ["winter", "spring", "autumn"], "weather_tags": ["balanced", "cold_warming"], "vegetarian": 1, "allergens": ["gluten", "dairy"], "ingredients": [{"item_id": "vegetables", "qty_per_person": 0.18}, {"item_id": "potatoes", "qty_per_person": 0.10}, {"item_id": "flour", "qty_per_person": 0.18}, {"item_id": "yogurt", "qty_per_person": 0.06}, {"item_id": "oil", "qty_per_person": 0.02}], "nutrition_note": "Seasonal cruciferous vitamins & fiber"},
    {"id": "l10", "name": "Beef pulao + mint chutney", "meal_type": "lunch", "main_protein_key": "beef", "calories": 1230, "protein_g": 48, "carbs_g": 152, "fat_g": 45, "fiber_g": 5, "iron_mg": 7.2, "sodium_mg": 860, "cost_rs": 205, "regions": ["kpk_highland", "northern_mountain", "punjab_plains", "balochistan_arid"], "coastal_only": 0, "seasons": ["winter", "autumn", "spring"], "weather_tags": ["cold_warming", "balanced"], "vegetarian": 0, "allergens": [], "ingredients": [{"item_id": "beef", "qty_per_person": 0.11}, {"item_id": "rice", "qty_per_person": 0.15}, {"item_id": "oil", "qty_per_person": 0.025}, {"item_id": "onions", "qty_per_person": 0.06}, {"item_id": "spices", "qty_per_person": 0.006}], "nutrition_note": "Energy-dense iron & zinc recovery meal"},
    {"id": "l11", "name": "Bhindi masala + roti (2) + lassi", "meal_type": "lunch", "main_protein_key": "veg", "calories": 890, "protein_g": 22, "carbs_g": 132, "fat_g": 26, "fiber_g": 15, "iron_mg": 4.9, "sodium_mg": 510, "cost_rs": 118, "regions": ["sindh_riverine", "punjab_plains", "sindh_coastal"], "coastal_only": 0, "seasons": ["summer", "monsoon"], "weather_tags": ["heat_cooling", "humid_light"], "vegetarian": 1, "allergens": ["gluten", "dairy"], "ingredients": [{"item_id": "vegetables", "qty_per_person": 0.20}, {"item_id": "flour", "qty_per_person": 0.17}, {"item_id": "onions", "qty_per_person": 0.06}, {"item_id": "yogurt", "qty_per_person": 0.08}, {"item_id": "oil", "qty_per_person": 0.02}], "nutrition_note": "Summer light fiber & hydration boost"},
    {"id": "l12", "name": "Kadhi pakora + plain rice", "meal_type": "lunch", "main_protein_key": "chana", "calories": 1030, "protein_g": 29, "carbs_g": 146, "fat_g": 34, "fiber_g": 9, "iron_mg": 4.3, "sodium_mg": 720, "cost_rs": 126, "regions": ["punjab_plains", "sindh_riverine", "kpk_highland"], "coastal_only": 0, "seasons": ["monsoon", "summer", "all"], "weather_tags": ["rain_comfort", "heat_cooling"], "vegetarian": 1, "allergens": ["dairy"], "ingredients": [{"item_id": "yogurt", "qty_per_person": 0.12}, {"item_id": "chana", "qty_per_person": 0.06}, {"item_id": "rice", "qty_per_person": 0.14}, {"item_id": "oil", "qty_per_person": 0.025}], "nutrition_note": "Probiotic monsoon comfort dish"},
    {"id": "l13", "name": "Lobiyah (black-eyed peas) + roti (2)", "meal_type": "lunch", "main_protein_key": "beans", "calories": 970, "protein_g": 37, "carbs_g": 145, "fat_g": 23, "fiber_g": 17, "iron_mg": 7.0, "sodium_mg": 560, "cost_rs": 120, "regions": ["kpk_highland", "northern_mountain", "all"], "coastal_only": 0, "seasons": ["all"], "weather_tags": ["cold_warming", "balanced"], "vegetarian": 1, "allergens": ["gluten"], "ingredients": [{"item_id": "lentils", "qty_per_person": 0.09}, {"item_id": "flour", "qty_per_person": 0.18}, {"item_id": "onions", "qty_per_person": 0.05}, {"item_id": "oil", "qty_per_person": 0.018}], "nutrition_note": "High potassium & steady complex carbs"},
    {"id": "l14", "name": "Chicken vegetable stew + roti", "meal_type": "lunch", "main_protein_key": "chicken", "calories": 1010, "protein_g": 49, "carbs_g": 112, "fat_g": 35, "fiber_g": 10, "iron_mg": 5.4, "sodium_mg": 580, "cost_rs": 176, "regions": ["all"], "coastal_only": 0, "seasons": ["winter", "monsoon", "spring"], "weather_tags": ["cold_warming", "rain_comfort", "humid_light"], "vegetarian": 0, "allergens": ["gluten"], "ingredients": [{"item_id": "chicken", "qty_per_person": 0.13}, {"item_id": "vegetables", "qty_per_person": 0.16}, {"item_id": "flour", "qty_per_person": 0.15}, {"item_id": "oil", "qty_per_person": 0.018}], "nutrition_note": "Balanced immunity-support broth"},
    # DINNER (12)
    {"id": "d01", "name": "Mutton karahi + naan", "meal_type": "dinner", "main_protein_key": "mutton", "calories": 1080, "protein_g": 46, "carbs_g": 102, "fat_g": 50, "fiber_g": 5, "iron_mg": 6.4, "sodium_mg": 760, "cost_rs": 235, "regions": ["northern_mountain", "balochistan_arid", "kpk_highland", "punjab_plains"], "coastal_only": 0, "seasons": ["winter", "autumn", "spring"], "weather_tags": ["cold_warming", "balanced"], "vegetarian": 0, "allergens": ["gluten"], "ingredients": [{"item_id": "mutton", "qty_per_person": 0.095}, {"item_id": "flour", "qty_per_person": 0.16}, {"item_id": "onions", "qty_per_person": 0.06}, {"item_id": "oil", "qty_per_person": 0.022}], "nutrition_note": "High iron & thermal recovery for cold nights"},
    {"id": "d02", "name": "Egg curry + roti (2)", "meal_type": "dinner", "main_protein_key": "eggs", "calories": 870, "protein_g": 34, "carbs_g": 106, "fat_g": 31, "fiber_g": 7, "iron_mg": 5.0, "sodium_mg": 640, "cost_rs": 124, "regions": ["all"], "coastal_only": 0, "seasons": ["all"], "weather_tags": ["balanced", "rain_comfort", "cold_warming"], "vegetarian": 1, "allergens": ["eggs", "gluten"], "ingredients": [{"item_id": "eggs", "qty_per_person": 0.16}, {"item_id": "flour", "qty_per_person": 0.16}, {"item_id": "onions", "qty_per_person": 0.06}, {"item_id": "oil", "qty_per_person": 0.02}], "nutrition_note": "Cost-effective complete evening protein"},
    {"id": "d03", "name": "Chapli kebab + naan + salad", "meal_type": "dinner", "main_protein_key": "beef", "calories": 1040, "protein_g": 44, "carbs_g": 108, "fat_g": 44, "fiber_g": 8, "iron_mg": 6.6, "sodium_mg": 790, "cost_rs": 178, "regions": ["kpk_highland", "northern_mountain", "punjab_plains", "balochistan_arid"], "coastal_only": 0, "seasons": ["all"], "weather_tags": ["cold_warming", "balanced"], "vegetarian": 0, "allergens": ["gluten"], "ingredients": [{"item_id": "beef", "qty_per_person": 0.10}, {"item_id": "flour", "qty_per_person": 0.16}, {"item_id": "vegetables", "qty_per_person": 0.08}, {"item_id": "oil", "qty_per_person": 0.02}], "nutrition_note": "Regional KPK protein favorite"},
    {"id": "d04", "name": "Moong masoor daal + roti + pickle", "meal_type": "dinner", "main_protein_key": "lentils", "calories": 860, "protein_g": 33, "carbs_g": 132, "fat_g": 20, "fiber_g": 16, "iron_mg": 6.8, "sodium_mg": 590, "cost_rs": 108, "regions": ["all"], "coastal_only": 0, "seasons": ["all"], "weather_tags": ["heat_cooling", "humid_light", "balanced"], "vegetarian": 1, "allergens": ["gluten"], "ingredients": [{"item_id": "lentils", "qty_per_person": 0.08}, {"item_id": "flour", "qty_per_person": 0.16}, {"item_id": "oil", "qty_per_person": 0.016}, {"item_id": "onions", "qty_per_person": 0.04}], "nutrition_note": "Light sleep-friendly evening protein"},
    {"id": "d05", "name": "Chicken handi + chapati (2)", "meal_type": "dinner", "main_protein_key": "chicken", "calories": 990, "protein_g": 51, "carbs_g": 104, "fat_g": 39, "fiber_g": 6, "iron_mg": 4.9, "sodium_mg": 720, "cost_rs": 184, "regions": ["all"], "coastal_only": 0, "seasons": ["all"], "weather_tags": ["balanced", "cold_warming", "rain_comfort"], "vegetarian": 0, "allergens": ["gluten", "dairy"], "ingredients": [{"item_id": "chicken", "qty_per_person": 0.14}, {"item_id": "flour", "qty_per_person": 0.16}, {"item_id": "yogurt", "qty_per_person": 0.06}, {"item_id": "oil", "qty_per_person": 0.02}], "nutrition_note": "Balanced recovery dinner after patrol"},
    {"id": "d06", "name": "Mixed vegetable bhujia + roti + curd", "meal_type": "dinner", "main_protein_key": "veg", "calories": 790, "protein_g": 22, "carbs_g": 118, "fat_g": 23, "fiber_g": 15, "iron_mg": 4.7, "sodium_mg": 460, "cost_rs": 104, "regions": ["all"], "coastal_only": 0, "seasons": ["all"], "weather_tags": ["heat_cooling", "humid_light"], "vegetarian": 1, "allergens": ["gluten", "dairy"], "ingredients": [{"item_id": "vegetables", "qty_per_person": 0.22}, {"item_id": "flour", "qty_per_person": 0.15}, {"item_id": "yogurt", "qty_per_person": 0.06}, {"item_id": "oil", "qty_per_person": 0.016}], "nutrition_note": "Micronutrient dense & easy digestion"},
    {"id": "d07", "name": "Grilled fish + lemon rice + salad", "meal_type": "dinner", "main_protein_key": "fish", "calories": 910, "protein_g": 49, "carbs_g": 112, "fat_g": 26, "fiber_g": 6, "iron_mg": 4.2, "sodium_mg": 610, "cost_rs": 204, "regions": ["sindh_coastal", "balochistan_arid"], "coastal_only": 1, "seasons": ["all"], "weather_tags": ["humid_light", "heat_cooling"], "vegetarian": 0, "allergens": ["fish"], "ingredients": [{"item_id": "fish", "qty_per_person": 0.14}, {"item_id": "rice", "qty_per_person": 0.13}, {"item_id": "vegetables", "qty_per_person": 0.08}, {"item_id": "oil", "qty_per_person": 0.015}], "nutrition_note": "Coastal lean omega-3 evening meal"},
    {"id": "d08", "name": "Beef nihari + tandoori naan", "meal_type": "dinner", "main_protein_key": "beef", "calories": 1120, "protein_g": 48, "carbs_g": 116, "fat_g": 48, "fiber_g": 4, "iron_mg": 7.4, "sodium_mg": 860, "cost_rs": 210, "regions": ["punjab_plains", "sindh_coastal", "kpk_highland", "northern_mountain"], "coastal_only": 0, "seasons": ["winter", "autumn"], "weather_tags": ["cold_warming"], "vegetarian": 0, "allergens": ["gluten"], "ingredients": [{"item_id": "beef", "qty_per_person": 0.11}, {"item_id": "flour", "qty_per_person": 0.17}, {"item_id": "oil", "qty_per_person": 0.024}, {"item_id": "spices", "qty_per_person": 0.008}], "nutrition_note": "Deep-warming winter protein stew"},
    {"id": "d09", "name": "Palak chana + roti (2)", "meal_type": "dinner", "main_protein_key": "greens", "calories": 880, "protein_g": 31, "carbs_g": 114, "fat_g": 31, "fiber_g": 16, "iron_mg": 9.5, "sodium_mg": 540, "cost_rs": 132, "regions": ["all"], "coastal_only": 0, "seasons": ["winter", "spring", "autumn"], "weather_tags": ["cold_warming", "balanced"], "vegetarian": 1, "allergens": ["gluten", "dairy"], "ingredients": [{"item_id": "vegetables", "qty_per_person": 0.22}, {"item_id": "chana", "qty_per_person": 0.06}, {"item_id": "flour", "qty_per_person": 0.15}, {"item_id": "oil", "qty_per_person": 0.02}], "nutrition_note": "Iron-rich dark leafy greens dinner"},
    {"id": "d10", "name": "Chicken yakhni pulao + raita", "meal_type": "dinner", "main_protein_key": "chicken", "calories": 1010, "protein_g": 44, "carbs_g": 136, "fat_g": 29, "fiber_g": 5, "iron_mg": 4.5, "sodium_mg": 670, "cost_rs": 174, "regions": ["northern_mountain", "kpk_highland", "punjab_plains", "sindh_riverine"], "coastal_only": 0, "seasons": ["all"], "weather_tags": ["cold_warming", "rain_comfort", "balanced"], "vegetarian": 0, "allergens": ["dairy"], "ingredients": [{"item_id": "chicken", "qty_per_person": 0.13}, {"item_id": "rice", "qty_per_person": 0.14}, {"item_id": "yogurt", "qty_per_person": 0.07}, {"item_id": "oil", "qty_per_person": 0.018}], "nutrition_note": "Aromatic low-spice restorative broth rice"},
    {"id": "d11", "name": "Chana masala + roti (2) + onion salad", "meal_type": "dinner", "main_protein_key": "chana", "calories": 920, "protein_g": 34, "carbs_g": 140, "fat_g": 23, "fiber_g": 17, "iron_mg": 6.4, "sodium_mg": 610, "cost_rs": 112, "regions": ["all"], "coastal_only": 0, "seasons": ["all"], "weather_tags": ["balanced", "humid_light"], "vegetarian": 1, "allergens": ["gluten"], "ingredients": [{"item_id": "chana", "qty_per_person": 0.085}, {"item_id": "flour", "qty_per_person": 0.16}, {"item_id": "onions", "qty_per_person": 0.06}, {"item_id": "oil", "qty_per_person": 0.018}], "nutrition_note": "Heart-healthy legume dinner"},
    {"id": "d12", "name": "Tinda / lauki curry + roti + mint raita", "meal_type": "dinner", "main_protein_key": "veg", "calories": 760, "protein_g": 20, "carbs_g": 114, "fat_g": 22, "fiber_g": 12, "iron_mg": 3.9, "sodium_mg": 420, "cost_rs": 98, "regions": ["punjab_plains", "sindh_riverine", "sindh_coastal", "balochistan_arid"], "coastal_only": 0, "seasons": ["summer", "monsoon"], "weather_tags": ["heat_cooling", "humid_light"], "vegetarian": 1, "allergens": ["gluten", "dairy"], "ingredients": [{"item_id": "vegetables", "qty_per_person": 0.24}, {"item_id": "flour", "qty_per_person": 0.15}, {"item_id": "yogurt", "qty_per_person": 0.07}, {"item_id": "oil", "qty_per_person": 0.016}], "nutrition_note": "High-water gourd dish for summer cooling"},
]


def get_conn() -> sqlite3.Connection:
    conn = getattr(_LOCAL, "conn", None)
    if conn is None:
        conn = sqlite3.connect(DB_PATH, timeout=15.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode = WAL")
        conn.execute("PRAGMA foreign_keys = ON")
        _LOCAL.conn = conn
    return conn


def init_db() -> None:
    conn = get_conn()
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS stations (
          id TEXT PRIMARY KEY, name TEXT NOT NULL, short_name TEXT NOT NULL, city TEXT NOT NULL,
          region TEXT NOT NULL, province TEXT NOT NULL, lat REAL NOT NULL, lon REAL NOT NULL,
          elevation_m INTEGER NOT NULL, is_coastal INTEGER NOT NULL DEFAULT 0,
          climate_zone TEXT NOT NULL, signal_quality TEXT NOT NULL, distance_km INTEGER NOT NULL DEFAULT 0,
          price_index REAL NOT NULL DEFAULT 1.0, personnel_count INTEGER NOT NULL, local_staples TEXT NOT NULL,
          avg_temp_dec REAL NOT NULL, humidity_dec REAL NOT NULL,
          opening_cash_balance REAL NOT NULL DEFAULT 143200
        );
        CREATE TABLE IF NOT EXISTS users (
          id TEXT PRIMARY KEY, username TEXT UNIQUE NOT NULL, name TEXT NOT NULL,
          role TEXT NOT NULL, station_id TEXT, pin_hash TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS personnel (
          id TEXT PRIMARY KEY, station_id TEXT NOT NULL, name TEXT NOT NULL,
          rank TEXT NOT NULL, is_committee INTEGER NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS food_items (
          id TEXT PRIMARY KEY, name TEXT NOT NULL, unit TEXT NOT NULL, category TEXT NOT NULL,
          standard_price REAL NOT NULL, daily_norm_per_person REAL NOT NULL, is_bulk_ration INTEGER NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS dishes (
          id TEXT PRIMARY KEY, name TEXT NOT NULL, meal_type TEXT NOT NULL, main_protein_key TEXT NOT NULL,
          calories INTEGER NOT NULL, protein_g REAL NOT NULL, carbs_g REAL NOT NULL, fat_g REAL NOT NULL,
          fiber_g REAL NOT NULL, iron_mg REAL NOT NULL, sodium_mg REAL NOT NULL, cost_rs REAL NOT NULL,
          regions_json TEXT NOT NULL, coastal_only INTEGER NOT NULL, seasons_json TEXT NOT NULL,
          weather_tags_json TEXT NOT NULL, vegetarian INTEGER NOT NULL, allergens_json TEXT NOT NULL,
          ingredients_json TEXT NOT NULL, nutrition_note TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS attendance_records (
          id INTEGER PRIMARY KEY AUTOINCREMENT, station_id TEXT NOT NULL, date TEXT NOT NULL,
          person_id TEXT NOT NULL, status TEXT NOT NULL, approval_no TEXT,
          entered_by TEXT NOT NULL, device_id TEXT NOT NULL, created_at TEXT NOT NULL,
          supersedes_id INTEGER, is_current INTEGER NOT NULL DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS attendance_locks (
          station_id TEXT NOT NULL, date TEXT NOT NULL, locked_by TEXT NOT NULL,
          device_id TEXT NOT NULL, locked_at TEXT NOT NULL, count_temp_duty INTEGER NOT NULL DEFAULT 1,
          PRIMARY KEY (station_id, date)
        );
        CREATE TABLE IF NOT EXISTS attendance_corrections (
          id INTEGER PRIMARY KEY AUTOINCREMENT, station_id TEXT NOT NULL, date TEXT NOT NULL,
          person_id TEXT NOT NULL, person_name TEXT NOT NULL, old_status TEXT NOT NULL,
          new_status TEXT NOT NULL, approval_no TEXT, reason TEXT NOT NULL,
          requested_by TEXT NOT NULL, requested_at TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending',
          checked_by TEXT, checked_at TEXT, checker_note TEXT
        );
        CREATE TABLE IF NOT EXISTS fund_releases (
          id INTEGER PRIMARY KEY AUTOINCREMENT, station_id TEXT NOT NULL, week_start TEXT NOT NULL,
          person_days INTEGER NOT NULL, excluded_days INTEGER NOT NULL, daily_rate REAL NOT NULL,
          suggested_amount REAL NOT NULL, released_amount REAL NOT NULL, override_reason TEXT,
          approved_by TEXT NOT NULL, approved_at TEXT NOT NULL,
          balance_carried_in REAL NOT NULL DEFAULT 0, balance_carried_out REAL NOT NULL DEFAULT 0,
          UNIQUE (station_id, week_start)
        );
        CREATE TABLE IF NOT EXISTS suppliers (
          id INTEGER PRIMARY KEY AUTOINCREMENT, code TEXT UNIQUE NOT NULL, station_id TEXT NOT NULL,
          name TEXT NOT NULL, phone TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending',
          created_by TEXT NOT NULL, created_at TEXT NOT NULL, approved_by TEXT, approved_at TEXT
        );
        CREATE TABLE IF NOT EXISTS purchases (
          id INTEGER PRIMARY KEY AUTOINCREMENT, station_id TEXT NOT NULL, date TEXT NOT NULL,
          item_id TEXT NOT NULL, supplier_id INTEGER NOT NULL, qty REAL NOT NULL,
          unit_price REAL NOT NULL, usual_price REAL NOT NULL, total_amount REAL NOT NULL,
          proof_type TEXT NOT NULL, bill_no TEXT, voucher_no TEXT, photo_data TEXT, photo_hash TEXT,
          weak_proof INTEGER NOT NULL DEFAULT 0, no_bill_reason TEXT, second_checker TEXT,
          duplicate_confirmed INTEGER NOT NULL DEFAULT 0, is_repeated_flag INTEGER NOT NULL DEFAULT 0,
          entered_by TEXT NOT NULL, device_id TEXT NOT NULL, created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS ration_deliveries (
          id INTEGER PRIMARY KEY AUTOINCREMENT, station_id TEXT NOT NULL, date TEXT NOT NULL,
          item_id TEXT NOT NULL, qty_sent REAL NOT NULL, qty_weighed REAL NOT NULL,
          shortage_qty REAL NOT NULL, shortage_pct REAL NOT NULL, is_shortage_flag INTEGER NOT NULL DEFAULT 0,
          checker_1 TEXT NOT NULL, checker_2 TEXT NOT NULL, entered_by TEXT NOT NULL,
          device_id TEXT NOT NULL, created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS stock_baseline (
          station_id TEXT NOT NULL, item_id TEXT NOT NULL, opening_qty REAL NOT NULL,
          PRIMARY KEY (station_id, item_id)
        );
        CREATE TABLE IF NOT EXISTS waste_logs (
          id INTEGER PRIMARY KEY AUTOINCREMENT, station_id TEXT NOT NULL, date TEXT NOT NULL,
          item_id TEXT NOT NULL, qty REAL NOT NULL, reason TEXT NOT NULL,
          entered_by TEXT NOT NULL, created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS weekly_menus (
          id INTEGER PRIMARY KEY AUTOINCREMENT, station_id TEXT NOT NULL, week_start TEXT NOT NULL,
          status TEXT NOT NULL DEFAULT 'draft', target_calories INTEGER NOT NULL, budget_per_day REAL NOT NULL,
          location_importance TEXT NOT NULL, activity_profile TEXT NOT NULL, weather_mode TEXT NOT NULL,
          weather_summary_json TEXT NOT NULL, plan_json TEXT NOT NULL, shopping_list_json TEXT NOT NULL,
          stats_json TEXT NOT NULL, created_by TEXT NOT NULL, created_at TEXT NOT NULL,
          approved_by TEXT, approved_at TEXT,
          UNIQUE (station_id, week_start)
        );
        CREATE TABLE IF NOT EXISTS meal_logs (
          id INTEGER PRIMARY KEY AUTOINCREMENT, station_id TEXT NOT NULL, date TEXT NOT NULL,
          meal_type TEXT NOT NULL, planned_menu TEXT NOT NULL, served_as_planned INTEGER NOT NULL DEFAULT 1,
          actual_menu TEXT NOT NULL, deviation_reason TEXT, people_served INTEGER NOT NULL,
          people_present INTEGER NOT NULL, photo_data TEXT, photo_hash TEXT,
          photo_reused_flag INTEGER NOT NULL DEFAULT 0, entered_by TEXT NOT NULL,
          device_id TEXT NOT NULL, created_at TEXT NOT NULL,
          UNIQUE (station_id, date, meal_type)
        );
        CREATE TABLE IF NOT EXISTS meal_feedback (
          id INTEGER PRIMARY KEY AUTOINCREMENT, station_id TEXT NOT NULL,
          date TEXT NOT NULL, meal_type TEXT NOT NULL,
          rating INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5)
        );
        CREATE TABLE IF NOT EXISTS feedback_submissions (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          user_hash TEXT NOT NULL,
          date TEXT NOT NULL,
          meal_type TEXT NOT NULL,
          UNIQUE (user_hash, date, meal_type)
        );
        CREATE TABLE IF NOT EXISTS sunday_counts (
          id INTEGER PRIMARY KEY AUTOINCREMENT, station_id TEXT NOT NULL, week_start TEXT NOT NULL,
          book_cash REAL NOT NULL, counted_cash REAL NOT NULL, cash_diff REAL NOT NULL, cash_diff_pct REAL NOT NULL,
          book_stock_value REAL NOT NULL, counted_stock_value REAL NOT NULL, stock_diff REAL NOT NULL,
          stock_diff_pct REAL NOT NULL, items_json TEXT NOT NULL, signer_1 TEXT NOT NULL, signer_2 TEXT NOT NULL,
          on_time INTEGER NOT NULL DEFAULT 1, flagged_to_hq INTEGER NOT NULL DEFAULT 0, signed_at TEXT NOT NULL,
          UNIQUE (station_id, week_start)
        );
        CREATE TABLE IF NOT EXISTS audit_visits (
          id INTEGER PRIMARY KEY AUTOINCREMENT, station_id TEXT NOT NULL, visit_date TEXT NOT NULL,
          note TEXT, status TEXT NOT NULL DEFAULT 'scheduled', scheduled_by TEXT NOT NULL, created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS audit_findings (
          id INTEGER PRIMARY KEY AUTOINCREMENT, station_id TEXT NOT NULL, finding TEXT NOT NULL,
          severity TEXT NOT NULL, responsible_person TEXT NOT NULL, deadline TEXT NOT NULL,
          status TEXT NOT NULL DEFAULT 'open', created_by TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS sync_logs (
          id INTEGER PRIMARY KEY AUTOINCREMENT, local_uuid TEXT NOT NULL, station_id TEXT NOT NULL,
          record_type TEXT NOT NULL, payload_json TEXT NOT NULL, device_id TEXT NOT NULL,
          entered_by TEXT NOT NULL, entered_at TEXT NOT NULL, received_at TEXT NOT NULL,
          signal_quality TEXT NOT NULL, delay_hours REAL NOT NULL, is_late INTEGER NOT NULL DEFAULT 0,
          is_future_clock INTEGER NOT NULL DEFAULT 0, is_conflict INTEGER NOT NULL DEFAULT 0,
          conflict_note TEXT, status TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS audit_trail (
          id INTEGER PRIMARY KEY AUTOINCREMENT, actor TEXT NOT NULL, role TEXT NOT NULL,
          station_id TEXT, action TEXT NOT NULL, entity TEXT NOT NULL, details TEXT NOT NULL,
          device_id TEXT NOT NULL, created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS photo_registry (
          photo_hash TEXT PRIMARY KEY, station_id TEXT NOT NULL, context TEXT NOT NULL, created_at TEXT NOT NULL
        );
        """
    )
    count = conn.execute("SELECT COUNT(*) FROM stations").fetchone()[0]
    if count == 0:
        _seed(conn)
    conn.commit()


def _seed(conn: sqlite3.Connection) -> None:
    first_names = ["Ahmed", "Bilal", "Imran", "Qasim", "Hamza", "Usman", "Tariq", "Faisal", "Zain", "Naveed", "Sajid", "Kamran", "Danish", "Adnan", "Rizwan", "Waqas", "Salman", "Asif", "Noman", "Shahid"]
    last_names = ["Khan", "Shah", "Raza", "Malik", "Awan", "Abbasi", "Bhatti", "Qureshi", "Farooq", "Siddiqui", "Javed", "Mirza", "Niazi", "Yousuf", "Baloch", "Afridi", "Soomro", "Saeed", "Iqbal", "Chaudhry"]

    for s in STATIONS_DATA:
        base_cash = 143200 if s["id"] == "S11" else 110000 + int(s["id"][1:]) * 2800
        conn.execute(
            "INSERT INTO stations VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (s["id"], s["name"], s["short_name"], s["city"], s["region"], s["province"], s["lat"], s["lon"], s["elevation_m"], s["is_coastal"], s["climate_zone"], s["signal_quality"], s["distance_km"], s["price_index"], s["personnel_count"], s["local_staples"], s["avg_temp_dec"], s["humidity_dec"], base_cash),
        )

    pin_hash = hash_secret("1234")
    users = [
        ("U-SIC-S11", "incharge_s11", "Subedar Ahmed Khan", "station_in_charge", "S11", pin_hash),
        ("U-COOK-S11", "cook_s11", "Sepoy Bilal Shah", "cook", "S11", pin_hash),
        ("U-COM-1", "imran_raza", "Imran Raza (S11-P05)", "committee", "S11", pin_hash),
        ("U-COM-2", "hamza_awan", "Hamza Awan (S11-P06)", "committee", "S11", pin_hash),
        ("U-COM-3", "usman_malik", "Usman Malik (S11-P07)", "committee", "S11", pin_hash),
        ("U-ACC", "accounts_hq", "Tariq Mahmood", "accounts", None, pin_hash),
        ("U-HQ", "hq_officer", "DC Messing Adeel Javed", "hq", None, pin_hash),
        ("U-AUD", "auditor_hq", "Inspector Momina Sohail", "auditor", None, pin_hash),
    ]
    conn.executemany("INSERT INTO users VALUES (?,?,?,?,?,?)", users)

    for f in FOOD_ITEMS:
        conn.execute(
            "INSERT INTO food_items VALUES (?,?,?,?,?,?,?)",
            (f["id"], f["name"], f["unit"], f["category"], f["standard_price"], f["daily_norm_per_person"], f["is_bulk_ration"]),
        )

    for d in DISH_CATALOGUE:
        conn.execute(
            "INSERT INTO dishes VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (d["id"], d["name"], d["meal_type"], d["main_protein_key"], d["calories"], d["protein_g"], d["carbs_g"], d["fat_g"], d["fiber_g"], d["iron_mg"], d["sodium_mg"], d["cost_rs"], json.dumps(d["regions"]), d["coastal_only"], json.dumps(d["seasons"]), json.dumps(d["weather_tags"]), d["vegetarian"], json.dumps(d["allergens"]), json.dumps(d["ingredients"]), d["nutrition_note"]),
        )

    for si, s in enumerate(STATIONS_DATA):
        if s["id"] == "S11":
            fixed = [
                ("S11-P01", "S11", "Ahmed Khan", "Sepoy", 0),
                ("S11-P02", "S11", "Bilal Shah", "Sepoy", 0),
                ("S11-P03", "S11", "Qasim Malik", "Sepoy", 0),
                ("S11-P04", "S11", "Faisal Iqbal", "Havaldar", 0),
                ("S11-P05", "S11", "Imran Raza", "SI", 1),
                ("S11-P06", "S11", "Hamza Awan", "Naik", 1),
                ("S11-P07", "S11", "Usman Malik", "Sepoy", 1),
            ]
            conn.executemany("INSERT INTO personnel VALUES (?,?,?,?,?)", fixed)
            for i in range(8, 17):
                conn.execute("INSERT INTO personnel VALUES (?,?,?,?,?)", (f"S11-P{i:02d}", "S11", f"{first_names[(i+si)%20]} {last_names[(i*3+si)%20]}", "Naik" if i % 5 == 0 else "Sepoy", 0))
        else:
            roster_size = min(12, max(8, round(s["personnel_count"] / 4)))
            for i in range(1, roster_size + 1):
                conn.execute("INSERT INTO personnel VALUES (?,?,?,?,?)", (f"{s['id']}-P{i:02d}", s["id"], f"{first_names[(i*2+si)%20]} {last_names[(i+si*3)%20]}", "SI" if i == 1 else ("Naik" if i <= 3 else "Sepoy"), 1 if i <= 3 else 0))

    # Baseline stock (make S11 oil LOW & lentils AMBER as in PDF p. 22!)
    for si, s in enumerate(STATIONS_DATA):
        hc = s["personnel_count"]
        for f in FOOD_ITEMS:
            days = 6.5 + (si % 3)
            qty = round(hc * f["daily_norm_per_person"] * days, 1)
            if s["id"] == "S11":
                overrides = {"flour": 412, "rice": 160, "lentils": 9.8, "oil": 2.9, "sugar": 90, "tea": 9}
                if f["id"] in overrides:
                    qty = overrides[f["id"]]
            elif s["id"] == "S19" and f["id"] == "flour":
                qty = round(hc * f["daily_norm_per_person"] * 1.5, 1)
            conn.execute("INSERT INTO stock_baseline VALUES (?,?,?)", (s["id"], f["id"], qty))

    shop_ids: dict[str, list[int]] = {}
    for si, s in enumerate(STATIONS_DATA):
        ids = []
        c1 = conn.execute(
            "INSERT INTO suppliers (code, station_id, name, phone, status, created_by, created_at, approved_by, approved_at) VALUES (?,?,?,?,?,?,?,?,?)",
            (f"{s['id']}-SUP-01", s["id"], "Raza Traders 1" if s["id"] == "S11" else f"{s['short_name']} Provision Store", f"0300 {1234500+si*7}", "approved", "Subedar Ahmed Khan", "2026-11-10T09:00:00Z", "DC Messing Adeel Javed", "2026-11-11T11:00:00Z"),
        )
        ids.append(c1.lastrowid)
        c2 = conn.execute(
            "INSERT INTO suppliers (code, station_id, name, phone, status, created_by, created_at, approved_by, approved_at) VALUES (?,?,?,?,?,?,?,?,?)",
            (f"{s['id']}-SUP-02", s["id"], "Awan Traders 2" if s["id"] == "S11" else f"Al-Madina Mart {s['short_name']}", f"0312 {7654300+si*11}", "approved", "Subedar Ahmed Khan", "2026-11-12T10:00:00Z", "DC Messing Adeel Javed", "2026-11-13T12:00:00Z"),
        )
        ids.append(c2.lastrowid)
        if s["id"] == "S11" or si % 4 == 0:
            c3 = conn.execute(
                "INSERT INTO suppliers (code, station_id, name, phone, status, created_by, created_at) VALUES (?,?,?,?,?,?,?)",
                (f"{s['id']}-SUP-03", s["id"], "Gul Traders 5" if s["id"] == "S11" else f"Khan Grocers {s['short_name']}", f"0333 {5551200+si*5}", "pending", "Subedar Ahmed Khan", "2026-12-20T09:30:00Z"),
            )
            ids.append(c3.lastrowid)
        shop_ids[s["id"]] = ids

    for d_off in range(-7, 0):
        dt_str = add_days("2026-12-27", d_off)
        for si, s in enumerate(STATIONS_DATA):
            people = conn.execute("SELECT id FROM personnel WHERE station_id = ?", (s["id"],)).fetchall()
            for pi, p in enumerate(people):
                status = "Present"
                app_no = None
                if pi == 1 and d_off in (-2, -1):
                    status, app_no = "On leave", f"APR-{4410+si}"
                elif pi == 2 and d_off == -3:
                    status, app_no = "R&R", f"APR-{5120+si}"
                elif pi == 3 and d_off == -1 and si % 3 == 0:
                    status, app_no = "Temporary duty", f"TD-{2100+si}"
                conn.execute(
                    "INSERT INTO attendance_records (station_id, date, person_id, status, approval_no, entered_by, device_id, created_at, is_current) VALUES (?,?,?,?,?,?,?,?,1)",
                    (s["id"], dt_str, p["id"], status, app_no, "Station In-charge", f"DEV-{s['id']}-01", f"{dt_str}T07:45:00Z"),
                )
            conn.execute("INSERT INTO attendance_locks VALUES (?,?,?,?,?,1)", (s["id"], dt_str, "Station In-charge", f"DEV-{s['id']}-01", f"{dt_str}T08:05:00Z"))

    conn.execute(
        "INSERT INTO attendance_corrections (station_id, date, person_id, person_name, old_status, new_status, approval_no, reason, requested_by, requested_at, status) VALUES ('S11','2026-12-26','S11-P02','Bilal Shah','Present','On leave','APR-7781','On approved leave - marked in error','Subedar Ahmed Khan','2026-12-26T16:20:00Z','pending')"
    )

    for si, s in enumerate(STATIONS_DATA):
        pd = s["personnel_count"] * 6
        amt = pd * DAILY_MESS_RATE
        conn.execute(
            "INSERT INTO fund_releases (station_id, week_start, person_days, excluded_days, daily_rate, suggested_amount, released_amount, approved_by, approved_at, balance_carried_in, balance_carried_out) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (s["id"], "2026-12-14", pd, s["personnel_count"], DAILY_MESS_RATE, amt, amt, "Tariq Mahmood", "2026-12-14T11:30:00Z", 12000, 14500),
        )
        if si % 2 == 1 and s["id"] not in ("S13", "S19"):
            conn.execute(
                "INSERT INTO fund_releases (station_id, week_start, person_days, excluded_days, daily_rate, suggested_amount, released_amount, approved_by, approved_at, balance_carried_in, balance_carried_out) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (s["id"], "2026-12-21", pd, 6, DAILY_MESS_RATE, amt, amt, "Tariq Mahmood", "2026-12-21T10:15:00Z", 14500, 15200),
            )

    for si, s in enumerate(STATIONS_DATA):
        shops = shop_ids[s["id"]]
        s1, s2 = shops[0], (shops[1] if len(shops) > 1 else shops[0])
        pi = s["price_index"]
        conn.execute(
            "INSERT INTO purchases (station_id,date,item_id,supplier_id,qty,unit_price,usual_price,total_amount,proof_type,bill_no,weak_proof,is_repeated_flag,entered_by,device_id,created_at) VALUES (?,?,?,?,?,?,?,?,?,?,0,0,?,?,?)",
            (s["id"], "2026-12-23", "chicken", s1, 12, round(612 * pi), round(620 * pi), round(12 * 612 * pi), "printed", f"R-{4400+si}", "Subedar Ahmed Khan", f"DEV-{s['id']}-01", "2026-12-23T11:20:00Z"),
        )
        conn.execute(
            "INSERT INTO purchases (station_id,date,item_id,supplier_id,qty,unit_price,usual_price,total_amount,proof_type,bill_no,weak_proof,is_repeated_flag,entered_by,device_id,created_at) VALUES (?,?,?,?,?,?,?,?,?,?,0,0,?,?,?)",
            (s["id"], "2026-12-24", "vegetables", s2, 18, round(135 * pi), round(135 * pi), round(18 * 135 * pi), "handwritten", f"HW-{1200+si}", "Subedar Ahmed Khan", f"DEV-{s['id']}-01", "2026-12-24T10:15:00Z"),
        )
        if s["id"] == "S13":
            conn.execute("INSERT INTO purchases (station_id,date,item_id,supplier_id,qty,unit_price,usual_price,total_amount,proof_type,bill_no,weak_proof,is_repeated_flag,entered_by,device_id,created_at) VALUES ('S13','2026-12-25','chicken',?,16,860,620,13760,'printed','M-9012',0,0,'In-charge S13','DEV-S13-01','2026-12-25T10:00:00Z')", (s1,))
            conn.execute("INSERT INTO purchases (station_id,date,item_id,supplier_id,qty,unit_price,usual_price,total_amount,proof_type,bill_no,weak_proof,is_repeated_flag,entered_by,device_id,created_at) VALUES ('S13','2026-12-25','chicken',?,16,860,620,13760,'printed','M-9012',0,1,'In-charge S13','DEV-S13-01','2026-12-25T14:20:00Z')", (s1,))
            conn.execute("INSERT INTO purchases (station_id,date,item_id,supplier_id,qty,unit_price,usual_price,total_amount,proof_type,voucher_no,weak_proof,no_bill_reason,second_checker,is_repeated_flag,entered_by,device_id,created_at) VALUES ('S13','2026-12-26','mutton',?,10,2450,1850,24500,'no_bill','NBV-S13-0018',1,'Remote area no printed bills','Naik Tariq (S13-P02)',0,'In-charge S13','DEV-S13-01','2026-12-26T09:10:00Z')", (s1,))
            conn.execute("INSERT INTO purchases (station_id,date,item_id,supplier_id,qty,unit_price,usual_price,total_amount,proof_type,bill_no,weak_proof,is_repeated_flag,entered_by,device_id,created_at) VALUES ('S13','2026-12-26','oil',?,20,660,490,13200,'printed','M-9015',0,0,'In-charge S13','DEV-S13-01','2026-12-26T12:15:00Z')", (s1,))
        elif s["id"] in ("S07", "S22"):
            conn.execute("INSERT INTO purchases (station_id,date,item_id,supplier_id,qty,unit_price,usual_price,total_amount,proof_type,bill_no,weak_proof,is_repeated_flag,entered_by,device_id,created_at) VALUES (?,'2026-12-25','chicken',?,14,795,620,11130,'handwritten',?,0,0,?,?, '2026-12-25T11:00:00Z')", (s["id"], s1, f"HW-77{si}", f"In-charge {s['id']}", f"DEV-{s['id']}-01"))
            conn.execute("INSERT INTO purchases (station_id,date,item_id,supplier_id,qty,unit_price,usual_price,total_amount,proof_type,voucher_no,weak_proof,no_bill_reason,second_checker,is_repeated_flag,entered_by,device_id,created_at) VALUES (?,'2026-12-26','vegetables',?,15,140,135,2100,'no_bill',?,1,'Roadside seller has no receipt book',?,0,?,?,'2026-12-26T11:00:00Z')", (s["id"], s1, f"NBV-{s['id']}-0007", f"Naik {s['short_name']}", f"In-charge {s['id']}", f"DEV-{s['id']}-01"))
        elif s["id"] in ("S10", "S04"):
            conn.execute("INSERT INTO purchases (station_id,date,item_id,supplier_id,qty,unit_price,usual_price,total_amount,proof_type,bill_no,weak_proof,is_repeated_flag,entered_by,device_id,created_at) VALUES (?,'2026-12-26','eggs',?,12,430,330,5160,'handwritten',?,0,0,?,?,'2026-12-26T09:00:00Z')", (s["id"], s2, f"HW-41{si}", f"In-charge {s['id']}", f"DEV-{s['id']}-01"))
        elif s["id"] == "S11":
            conn.execute("INSERT INTO purchases (station_id,date,item_id,supplier_id,qty,unit_price,usual_price,total_amount,proof_type,voucher_no,weak_proof,no_bill_reason,second_checker,is_repeated_flag,entered_by,device_id,created_at) VALUES ('S11','2026-12-26','vegetables',?,9,135,135,1215,'no_bill','NBV-S11-0041',1,'Roadside seller has no receipt book','Imran Raza (S11-P05)',0,'Subedar Ahmed Khan','DEV-S11-01','2026-12-26T10:30:00Z')", (s1,))

    for s in STATIONS_DATA:
        sid = s["id"]
        if sid == "S19":
            conn.execute("INSERT INTO ration_deliveries (station_id,date,item_id,qty_sent,qty_weighed,shortage_qty,shortage_pct,is_shortage_flag,checker_1,checker_2,entered_by,device_id,created_at) VALUES ('S19','2026-12-24','flour',250,231.5,18.5,7.4,1,'SI Bilal (S19-P01)','Naik Asif (S19-P02)','In-charge S19','DEV-S19-01','2026-12-24T13:10:00Z')")
            conn.execute("INSERT INTO ration_deliveries (station_id,date,item_id,qty_sent,qty_weighed,shortage_qty,shortage_pct,is_shortage_flag,checker_1,checker_2,entered_by,device_id,created_at) VALUES ('S19','2026-12-25','oil',40,36.8,3.2,8.0,1,'SI Bilal (S19-P01)','Naik Asif (S19-P02)','In-charge S19','DEV-S19-01','2026-12-25T13:15:00Z')")
        elif sid == "S22":
            conn.execute("INSERT INTO ration_deliveries (station_id,date,item_id,qty_sent,qty_weighed,shortage_qty,shortage_pct,is_shortage_flag,checker_1,checker_2,entered_by,device_id,created_at) VALUES ('S22','2026-12-24','rice',120,115.1,4.9,4.1,1,'SI Kamran (S22-P01)','Naik Qasim (S22-P02)','In-charge S22','DEV-S22-01','2026-12-24T14:00:00Z')")
        elif sid == "S07":
            conn.execute("INSERT INTO ration_deliveries (station_id,date,item_id,qty_sent,qty_weighed,shortage_qty,shortage_pct,is_shortage_flag,checker_1,checker_2,entered_by,device_id,created_at) VALUES ('S07','2026-12-24','flour',200,193.6,6.4,3.2,1,'SI Salman (S07-P01)','Naik Danish (S07-P02)','In-charge S07','DEV-S07-01','2026-12-24T11:30:00Z')")
        elif sid == "S10":
            conn.execute("INSERT INTO ration_deliveries (station_id,date,item_id,qty_sent,qty_weighed,shortage_qty,shortage_pct,is_shortage_flag,checker_1,checker_2,entered_by,device_id,created_at) VALUES ('S10','2026-12-24','lentils',80,77.6,2.4,3.0,1,'SI Rizwan (S10-P01)','Naik Faisal (S10-P02)','In-charge S10','DEV-S10-01','2026-12-24T10:30:00Z')")
        elif sid == "S11":
            conn.execute("INSERT INTO ration_deliveries (station_id,date,item_id,qty_sent,qty_weighed,shortage_qty,shortage_pct,is_shortage_flag,checker_1,checker_2,entered_by,device_id,created_at) VALUES ('S11','2026-12-18','flour',200,199.5,0.5,0.25,0,'Imran Raza (S11-P05)','Hamza Awan (S11-P06)','Subedar Ahmed Khan','DEV-S11-01','2026-12-18T11:00:00Z')")
        else:
            conn.execute("INSERT INTO ration_deliveries (station_id,date,item_id,qty_sent,qty_weighed,shortage_qty,shortage_pct,is_shortage_flag,checker_1,checker_2,entered_by,device_id,created_at) VALUES (?,'2026-12-23','flour',200,199.4,0.6,0.3,0,?,?,?,?,'2026-12-23T12:00:00Z')", (sid, f"{s['short_name']} Checker 1", f"{s['short_name']} Checker 2", f"In-charge {sid}", f"DEV-{sid}-01"))

    s11_plan = {
        "Mon": {"breakfast": DISH_CATALOGUE[0], "lunch": DISH_CATALOGUE[12], "dinner": DISH_CATALOGUE[26]},
        "Tue": {"breakfast": DISH_CATALOGUE[1], "lunch": DISH_CATALOGUE[14], "dinner": DISH_CATALOGUE[27]},
        "Wed": {"breakfast": DISH_CATALOGUE[2], "lunch": DISH_CATALOGUE[13], "dinner": DISH_CATALOGUE[28]},
        "Thu": {"breakfast": DISH_CATALOGUE[3], "lunch": DISH_CATALOGUE[25], "dinner": DISH_CATALOGUE[29]},
        "Fri": {"breakfast": DISH_CATALOGUE[7], "lunch": DISH_CATALOGUE[19], "dinner": DISH_CATALOGUE[36]},
        "Sat": {"breakfast": DISH_CATALOGUE[5], "lunch": DISH_CATALOGUE[18], "dinner": DISH_CATALOGUE[30]},
        "Sun": {"breakfast": DISH_CATALOGUE[4], "lunch": DISH_CATALOGUE[21], "dinner": DISH_CATALOGUE[35]},
    }
    conn.execute(
        "INSERT INTO weekly_menus (station_id,week_start,status,target_calories,budget_per_day,location_importance,activity_profile,weather_mode,weather_summary_json,plan_json,shopping_list_json,stats_json,created_by,created_at,approved_by,approved_at) VALUES ('S11','2026-12-21','approved',2800,450,'balanced','standard','normal',?,?,?,?,?,?,?,?)",
        (json.dumps({"temp_c": 17, "humidity": 46, "condition": "Clear & Cool", "season": "winter", "source": "climate_profile"}), json.dumps(s11_plan), json.dumps([]), json.dumps({"avg_calories": 2792, "avg_cost": 428, "avg_protein_g": 94, "location_fit_pct": 82, "meat_days_count": 7}), "System", "2026-12-20T09:00:00Z", "DC Messing Adeel Javed", "2026-12-20T14:00:00Z"),
    )

    conn.execute("INSERT INTO meal_logs (station_id,date,meal_type,planned_menu,served_as_planned,actual_menu,people_served,people_present,photo_hash,photo_reused_flag,entered_by,device_id,created_at) VALUES ('S11','2026-12-27','breakfast','Paratha + milk tea',1,'Paratha + milk tea',36,36,'seed-hash-s11-bfast',0,'Sepoy Bilal Shah','DEV-S11-COOK','2026-12-27T08:40:00Z')")
    conn.execute("INSERT INTO photo_registry VALUES ('seed-hash-s11-bfast','S11','meal_log:2026-12-27:breakfast','2026-12-27T08:40:00Z')")
    conn.execute("INSERT INTO meal_logs (station_id,date,meal_type,planned_menu,served_as_planned,actual_menu,deviation_reason,people_served,people_present,photo_hash,photo_reused_flag,entered_by,device_id,created_at) VALUES ('S13','2026-12-26','lunch','Chicken karahi + roti (2)',0,'Daal chana + roti (2)','Gas supply interrupted',48,36,'seed-hash-s11-bfast',1,'Cook S13','DEV-S13-COOK','2026-12-26T13:50:00Z')")
    conn.execute("INSERT INTO meal_logs (station_id,date,meal_type,planned_menu,served_as_planned,actual_menu,deviation_reason,people_served,people_present,photo_reused_flag,entered_by,device_id,created_at) VALUES ('S22','2026-12-26','dinner','Egg curry + roti (2)',0,'Moong masoor daal + roti','Eggs not delivered',34,34,0,'Cook S22','DEV-S22-COOK','2026-12-26T20:10:00Z')")

    # Anonymous feedback (ZERO identifying fields!)
    for s in STATIONS_DATA:
        sid = s["id"]
        if sid == "S11":
            for r in (4, 5, 4):
                conn.execute("INSERT INTO meal_feedback (station_id,date,meal_type,rating) VALUES ('S11','2026-12-27','lunch',?)", (r,))
            for r in (4, 4, 5, 4, 3, 5):
                conn.execute("INSERT INTO meal_feedback (station_id,date,meal_type,rating) VALUES ('S11','2026-12-27','breakfast',?)", (r,))
        elif sid in ("S13", "S19"):
            for r in (2, 1, 2, 2, 3, 2, 1):
                conn.execute("INSERT INTO meal_feedback (station_id,date,meal_type,rating) VALUES (?,'2026-12-26','lunch',?)", (sid, r))
        else:
            for r in (4, 4, 5, 3, 4, 5):
                conn.execute("INSERT INTO meal_feedback (station_id,date,meal_type,rating) VALUES (?,'2026-12-26','lunch',?)", (sid, r))

    for si, s in enumerate(STATIONS_DATA):
        sid = s["id"]
        book_cash = 110000 + si * 2500
        counted_cash = book_cash
        book_stock = 61400
        counted_stock = book_stock
        on_time = 1 if si < 27 else 0
        flagged = 0
        if sid == "S19":
            counted_cash = round(book_cash * 0.91)
            counted_stock = round(book_stock * 0.92)
            flagged = 1
        elif sid == "S13":
            counted_cash = round(book_cash * 0.96)
            counted_stock = round(book_stock * 0.95)
            flagged = 1
        elif sid in ("S10", "S04"):
            counted_cash = round(book_cash * 0.985)
            flagged = 1
        cdiff = counted_cash - book_cash
        sdiff = counted_stock - book_stock
        if sid == "S11":
            conn.execute("INSERT INTO sunday_counts (station_id,week_start,book_cash,counted_cash,cash_diff,cash_diff_pct,book_stock_value,counted_stock_value,stock_diff,stock_diff_pct,items_json,signer_1,signer_2,on_time,flagged_to_hq,signed_at) VALUES ('S11','2026-12-14',143200,143000,-200,-0.14,61400,61160,-240,-0.39,?,'Imran Raza (S11-P05)','Hamza Awan (S11-P06)',1,0,'2026-12-14T18:20:00Z')", (json.dumps({"flour": 410, "rice": 160, "oil": 2.9}),))
        else:
            conn.execute(
                "INSERT INTO sunday_counts (station_id,week_start,book_cash,counted_cash,cash_diff,cash_diff_pct,book_stock_value,counted_stock_value,stock_diff,stock_diff_pct,items_json,signer_1,signer_2,on_time,flagged_to_hq,signed_at) VALUES (?,'2026-12-21',?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (sid, book_cash, counted_cash, cdiff, round((cdiff / book_cash) * 100, 2), book_stock, counted_stock, sdiff, round((sdiff / book_stock) * 100, 2), json.dumps({"flour": 240, "rice": 120, "oil": 25}), f"{s['short_name']} Member A", f"{s['short_name']} Member B", on_time, flagged, "2026-12-21T17:45:00Z" if on_time else "2026-12-23T11:10:00Z"),
            )

    conn.execute("INSERT INTO audit_visits (station_id,visit_date,note,status,scheduled_by,created_at) VALUES ('S13','2026-12-29','Verify supplier bills and price variance against local market rates','scheduled','DC Messing Adeel Javed','2026-12-26T15:00:00Z')")
    conn.execute("INSERT INTO audit_findings (station_id,finding,severity,responsible_person,deadline,status,created_by,created_at,updated_at) VALUES ('S13','Supplier prices 35-40% above local market average','high','Subedar Riaz (S13)','2027-01-04','open','Inspector Momina Sohail','2026-12-20T12:00:00Z','2026-12-20T12:00:00Z')")
    conn.execute("INSERT INTO audit_findings (station_id,finding,severity,responsible_person,deadline,status,created_by,created_at,updated_at) VALUES ('S19','Ration weighed short by 7.4%, no signed explanation note attached','high','Subedar Saleem (S19)','2026-12-24','overdue','Inspector Momina Sohail','2026-12-16T10:30:00Z','2026-12-25T09:00:00Z')")
    conn.execute("INSERT INTO audit_findings (station_id,finding,severity,responsible_person,deadline,status,created_by,created_at,updated_at) VALUES ('S11','Two handwritten receipts missing bill numbers','low','Subedar Ahmed Khan (S11)','2026-12-18','closed','Inspector Momina Sohail','2026-12-10T11:00:00Z','2026-12-17T14:20:00Z')")

    conn.execute(
        "INSERT INTO sync_logs (local_uuid,station_id,record_type,payload_json,device_id,entered_by,entered_at,received_at,signal_quality,delay_hours,is_late,is_future_clock,is_conflict,conflict_note,status) VALUES ('uuid-seed-001','S07','attendance',?,'DEV-S07-02','In-charge S07','2026-12-26T08:15:00Z','2026-12-26T22:10:00Z','weak',13.9,0,0,1,'Second device submitted attendance for the same station and date. Both versions retained.','flagged')",
        (json.dumps({"date": "2026-12-26", "note": "Duplicate attendance submission from backup tablet"}),),
    )
    conn.execute("INSERT INTO audit_trail (actor,role,station_id,action,entity,details,device_id,created_at) VALUES ('DC Messing Adeel Javed','hq','S13','schedule_visit','audit_visits','Scheduled surprise visit for DES: Mochko on 2026-12-29','HQ-WEB-01','2026-12-26T15:00:00Z')")
    conn.execute("INSERT INTO audit_trail (actor,role,station_id,action,entity,details,device_id,created_at) VALUES ('Subedar Ahmed Khan','station_in_charge','S11','request_correction','attendance_corrections','Requested change for Bilal Shah (2026-12-26): Present -> On leave (APR-7781)','DEV-S11-01','2026-12-26T16:20:00Z')")


def log_audit_trail(actor: str, role: str, station_id: str | None, action: str, entity: str, details: str, device_id: str = "WEB") -> None:
    conn = get_conn()
    conn.execute(
        "INSERT INTO audit_trail (actor,role,station_id,action,entity,details,device_id,created_at) VALUES (?,?,?,?,?,?,?,?)",
        (actor, role, station_id, action, entity, details, device_id, now_utc_iso()),
    )
    conn.commit()

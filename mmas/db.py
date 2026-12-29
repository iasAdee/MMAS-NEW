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
        CREATE TABLE IF NOT EXISTS stock_usage_logs (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          station_id TEXT NOT NULL,
          date TEXT NOT NULL,
          meal_log_id INTEGER,
          item_id TEXT NOT NULL,
          qty_used REAL NOT NULL,
          unit_cost REAL NOT NULL,
          total_cost REAL NOT NULL,
          dish_name TEXT NOT NULL,
          people_served INTEGER NOT NULL,
          created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS station_reports (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          station_id TEXT NOT NULL,
          week_start TEXT NOT NULL,
          week_end TEXT NOT NULL,
          title TEXT NOT NULL,
          notes TEXT,
          summary_json TEXT NOT NULL,
          proofs_json TEXT NOT NULL,
          status TEXT NOT NULL DEFAULT 'submitted',
          submitted_by TEXT NOT NULL,
          submitted_at TEXT NOT NULL,
          reviewed_by TEXT,
          reviewed_at TEXT,
          review_note TEXT,
          created_at TEXT NOT NULL
        );
        """
    )
    count = conn.execute("SELECT COUNT(*) FROM stations").fetchone()[0]
    if count == 0:
        _seed(conn)
    conn.commit()


def _seed(conn: sqlite3.Connection) -> None:
    first_names = ["Kashif", "Zeeshan", "Imran", "Qasim", "Hamza", "Usman", "Tariq", "Faisal", "Zain", "Naveed", "Sajid", "Kamran", "Danish", "Adnan", "Rizwan", "Waqas", "Salman", "Asif", "Noman", "Shahid", "Arslan", "Hammad", "Sana", "Hira", "Nadia", "Rehan", "Farhan", "Aamir"]
    last_names = ["Mehmood", "Akram", "Raza", "Malik", "Awan", "Abbasi", "Bhatti", "Qureshi", "Farooq", "Siddiqui", "Anwar", "Mirza", "Niazi", "Yousuf", "Baloch", "Afridi", "Soomro", "Saeed", "Iqbal", "Chaudhry"]

    for s in STATIONS_DATA:
        base_cash = 143200 if s["id"] == "S11" else 110000 + int(s["id"][1:]) * 2800
        conn.execute(
            "INSERT INTO stations VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (s["id"], s["name"], s["short_name"], s["city"], s["region"], s["province"], s["lat"], s["lon"], s["elevation_m"], s["is_coastal"], s["climate_zone"], s["signal_quality"], s["distance_km"], s["price_index"], s["personnel_count"], s["local_staples"], s["avg_temp_dec"], s["humidity_dec"], base_cash),
        )

    pin_hash = hash_secret("1234")
    users = [
        ("U-SIC-S11", "incharge_s11", "SI Kashif Mehmood", "station_in_charge", "S11", pin_hash),
        ("U-COOK-S11", "cook_s11", "Sepoy Zeeshan Akram", "cook", "S11", pin_hash),
        ("U-COM-1", "imran_raza", "SI Imran Raza (S11-P05)", "committee", "S11", pin_hash),
        ("U-COM-2", "hamza_awan", "MIS Officer Hamza Awan (S11-P06)", "committee", "S11", pin_hash),
        ("U-COM-3", "usman_malik", "Sepoy Usman Malik (S11-P07)", "committee", "S11", pin_hash),
        ("U-ACC", "accounts_hq", "Account Officer Salman Qureshi", "accounts", None, pin_hash),
        ("U-HQ", "hq_officer", "DC Rashid Anwar", "hq", None, pin_hash),
        ("U-AUD", "auditor_hq", "MIS Officer Sana Tariq", "auditor", None, pin_hash),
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

    # Exact full employee rosters matching stations.personnel_count (1,086 total across 31 stations)
    # Using ONLY designations: Sepoy, SI, MIS Officer, Account Officer, DC
    designations_pool = ["Sepoy", "Sepoy", "Sepoy", "SI", "MIS Officer", "Account Officer", "Sepoy", "Sepoy", "SI", "Sepoy", "MIS Officer", "DC"]
    personnel_batch: list[tuple] = []
    for si, s in enumerate(STATIONS_DATA):
        target_cnt = int(s["personnel_count"])
        if s["id"] == "S11":
            fixed = [
                ("S11-P01", "S11", "Kashif Mehmood", "SI", 0),
                ("S11-P02", "S11", "Zeeshan Akram", "Sepoy", 0),
                ("S11-P03", "S11", "Qasim Malik", "Sepoy", 0),
                ("S11-P04", "S11", "Faisal Iqbal", "Account Officer", 0),
                ("S11-P05", "S11", "Imran Raza", "SI", 1),
                ("S11-P06", "S11", "Hamza Awan", "MIS Officer", 1),
                ("S11-P07", "S11", "Usman Malik", "Sepoy", 1),
                ("S11-P08", "S11", "Arslan Siddiqui", "DC", 0),
            ]
            personnel_batch.extend(fixed)
            for i in range(9, target_cnt + 1):
                des = designations_pool[(i + si) % len(designations_pool)]
                if des == "DC":
                    des = "Sepoy"
                personnel_batch.append((f"S11-P{i:02d}", "S11", f"{first_names[(i+si)%len(first_names)]} {last_names[(i*3+si)%len(last_names)]}", des, 0))
        else:
            for i in range(1, target_cnt + 1):
                if i == 1:
                    des = "SI"
                elif i == 2:
                    des = "MIS Officer"
                elif i == 3:
                    des = "Account Officer"
                elif i == 4 and si % 5 == 0:
                    des = "DC"
                else:
                    des = "Sepoy"
                personnel_batch.append((f"{s['id']}-P{i:02d}", s["id"], f"{first_names[(i*2+si)%len(first_names)]} {last_names[(i+si*3)%len(last_names)]}", des, 1 if i <= 3 else 0))
    conn.executemany("INSERT INTO personnel VALUES (?,?,?,?,?)", personnel_batch)

    # Baseline stock (current week opening balance; generous enough for 1 week of meals,
    # while intentionally low on demo alert items so low-stock warnings appear cleanly)
    for si, s in enumerate(STATIONS_DATA):
        hc = s["personnel_count"]
        for f in FOOD_ITEMS:
            days = 11.0 + (si % 3)
            qty = round(hc * f["daily_norm_per_person"] * days, 1)
            if s["id"] == "S11":
                overrides = {
                    "flour": 280.0, "rice": 120.0, "lentils": 11.5, "oil": 3.8, "sugar": 75.0,
                    "tea": 12.0, "chicken": 36.0, "beef": 28.0, "mutton": 18.0, "vegetables": 55.0,
                    "potatoes": 42.0, "onions": 34.0, "milk": 50.0, "yogurt": 24.0, "chana": 26.0,
                    "eggs": 32.0, "spices": 8.0,
                }
                if f["id"] in overrides:
                    qty = overrides[f["id"]]
            elif s["id"] == "S19" and f["id"] == "flour":
                qty = round(hc * f["daily_norm_per_person"] * 1.8, 1)
            elif s["id"] == "S26" and f["id"] == "oil":
                qty = round(hc * f["daily_norm_per_person"] * 1.5, 1)
            elif s["id"] == "S10" and f["id"] == "rice":
                qty = round(hc * f["daily_norm_per_person"] * 2.8, 1)
            conn.execute("INSERT INTO stock_baseline VALUES (?,?,?)", (s["id"], f["id"], qty))

    # Suppliers (2 approved per station + 3 pending HQ approval)
    shop_ids: dict[str, list[int]] = {}
    for si, s in enumerate(STATIONS_DATA):
        ids = []
        c1 = conn.execute(
            "INSERT INTO suppliers (code, station_id, name, phone, status, created_by, created_at, approved_by, approved_at) VALUES (?,?,?,?,?,?,?,?,?)",
            (f"{s['id']}-SUP-01", s["id"], "Raza Traders 1" if s["id"] == "S11" else f"{s['short_name']} Provision Store", f"0300 {1234500+si*7}", "approved", "SI Kashif Mehmood" if s["id"] == "S11" else f"SI {s['short_name']}", "2026-12-21T08:00:00Z", "DC Rashid Anwar", "2026-12-21T09:00:00Z"),
        )
        ids.append(c1.lastrowid)
        c2 = conn.execute(
            "INSERT INTO suppliers (code, station_id, name, phone, status, created_by, created_at, approved_by, approved_at) VALUES (?,?,?,?,?,?,?,?,?)",
            (f"{s['id']}-SUP-02", s["id"], "Awan Traders 2" if s["id"] == "S11" else f"Al-Madina Mart {s['short_name']}", f"0312 {7654300+si*11}", "approved", "SI Kashif Mehmood" if s["id"] == "S11" else f"SI {s['short_name']}", "2026-12-21T08:30:00Z", "DC Rashid Anwar", "2026-12-21T09:30:00Z"),
        )
        ids.append(c2.lastrowid)
        if s["id"] in ("S11", "S19", "S26"):
            pend_name = {"S11": "Gul Traders 5", "S19": "Indus Wholesale Depot", "S26": "Coastal Foods Mart"}[s["id"]]
            pend_phone = {"S11": "0333 5551234", "S19": "0301 8844221", "S26": "0321 7744990"}[s["id"]]
            c3 = conn.execute(
                "INSERT INTO suppliers (code, station_id, name, phone, status, created_by, created_at) VALUES (?,?,?,?,?,?,?)",
                (f"{s['id']}-SUP-03", s["id"], pend_name, pend_phone, "pending", "SI Kashif Mehmood" if s["id"] == "S11" else f"SI {s['short_name']}", "2026-12-23T09:30:00Z"),
            )
            ids.append(c3.lastrowid)
        shop_ids[s["id"]] = ids

    # Strictly 1 week of attendance data (Mon 2026-12-21 .. Sat 2026-12-26; Sun Dec 27 open for live entry)
    att_batch: list[tuple] = []
    lock_batch: list[tuple] = []
    people_by_station: dict[str, list[str]] = {}
    for row in conn.execute("SELECT id, station_id FROM personnel ORDER BY station_id, id").fetchall():
        people_by_station.setdefault(row["station_id"], []).append(row["id"])
    for d_off in range(-6, 0):
        dt_str = add_days("2026-12-27", d_off)
        for si, s in enumerate(STATIONS_DATA):
            actor = "SI Kashif Mehmood" if s["id"] == "S11" else f"SI {s['short_name']}"
            dev = f"DEV-{s['id']}-01"
            for pi, pid in enumerate(people_by_station.get(s["id"], [])):
                status = "Present"
                app_no = None
                if pi == 1 and d_off in (-2, -1):
                    status, app_no = "On leave", f"APR-{4410+si}"
                elif pi == 2 and d_off == -3:
                    status, app_no = "R&R", f"APR-{5120+si}"
                elif pi == 3 and d_off == -1 and si % 3 == 0:
                    status, app_no = "Temporary duty", f"TD-{2100+si}"
                att_batch.append((s["id"], dt_str, pid, status, app_no, actor, dev, f"{dt_str}T07:45:00Z"))
            lock_batch.append((s["id"], dt_str, actor, dev, f"{dt_str}T08:05:00Z"))
    conn.executemany(
        "INSERT INTO attendance_records (station_id, date, person_id, status, approval_no, entered_by, device_id, created_at, is_current) VALUES (?,?,?,?,?,?,?,?,1)",
        att_batch,
    )
    conn.executemany("INSERT INTO attendance_locks VALUES (?,?,?,?,?,1)", lock_batch)

    # Attendance corrections (pending, approved, rejected)
    conn.execute(
        "INSERT INTO attendance_corrections (station_id, date, person_id, person_name, old_status, new_status, approval_no, reason, requested_by, requested_at, status) "
        "VALUES ('S11','2026-12-26','S11-P02','Zeeshan Akram','Present','On leave','APR-7781','On approved leave - marked in error','SI Kashif Mehmood','2026-12-26T16:20:00Z','pending')"
    )
    conn.execute(
        "INSERT INTO attendance_corrections (station_id, date, person_id, person_name, old_status, new_status, approval_no, reason, requested_by, requested_at, status, checked_by, checked_at, checker_note) "
        "VALUES ('S06','2026-12-24','S06-P03','Faisal Qureshi','Absent','Temporary duty','TD-3302','Sent to HQ inspection duty','SI Multan','2026-12-24T13:10:00Z','approved','MIS Officer Sana Tariq','2026-12-24T15:00:00Z','Movement order verified')"
    )
    conn.execute(
        "INSERT INTO attendance_corrections (station_id, date, person_id, person_name, old_status, new_status, approval_no, reason, requested_by, requested_at, status, checked_by, checked_at, checker_note) "
        "VALUES ('S19','2026-12-25','S19-P02','Naveed Soomro','Present','On leave','APR-9114','Paper slip submitted late','SI Sukkur Barrage','2026-12-25T17:40:00Z','rejected','MIS Officer Hamza Awan','2026-12-26T09:15:00Z','Approval signature missing')"
    )

    # 1 week of fund releases (week 2026-12-21 only: 28 approved, 3 waiting for Account Officer)
    station_map = {s["id"]: s for s in STATIONS_DATA}
    waiting_funds = {"S09", "S16", "S24"}
    for si, s in enumerate(STATIONS_DATA):
        if s["id"] in waiting_funds:
            continue
        pd = s["personnel_count"] * 6
        amt = pd * DAILY_MESS_RATE
        carried = 14500 if s["id"] == "S11" else 11000 + si * 400
        conn.execute(
            "INSERT INTO fund_releases (station_id, week_start, person_days, excluded_days, daily_rate, suggested_amount, released_amount, approved_by, approved_at, balance_carried_in, balance_carried_out) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (s["id"], "2026-12-21", pd, 6, DAILY_MESS_RATE, amt, amt, "Account Officer Salman Qureshi", "2026-12-21T10:15:00Z", carried, carried),
        )

    # Risk profiles for realistic High / Medium / Low warning distribution across all 4 provinces
    high_stations = {"S19", "S25", "S10", "S13", "S26", "S23"}
    med_stations = {"S02", "S04", "S07", "S08", "S09", "S16", "S22", "S24"}

    def add_purchase(
        sid: str, dt_str: str, item_id: str, sup_id: int, qty: float, unit_p: float, usual_p: float,
        proof_type: str, bill_no: str | None, weak_proof: int, repeated: int,
        no_bill_reason: str | None = None, second_checker: str | None = None, voucher_no: str | None = None,
        tm: str = "11:20:00Z",
    ) -> None:
        st_name = "SI Kashif Mehmood" if sid == "S11" else f"SI {station_map[sid]['short_name']}"
        conn.execute(
            "INSERT INTO purchases (station_id,date,item_id,supplier_id,qty,unit_price,usual_price,total_amount,proof_type,bill_no,voucher_no,weak_proof,no_bill_reason,second_checker,is_repeated_flag,entered_by,device_id,created_at) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (sid, dt_str, item_id, sup_id, qty, round(unit_p, 2), round(usual_p, 2), round(qty * unit_p, 2), proof_type, bill_no, voucher_no, weak_proof, no_bill_reason, second_checker, repeated, st_name, f"DEV-{sid}-01", f"{dt_str}T{tm}"),
        )

    # 1 week of purchases (2026-12-21 .. 2026-12-27) covering printed, handwritten, no-bill, overpriced & repeated bills
    for si, s in enumerate(STATIONS_DATA):
        sid = s["id"]
        shops = shop_ids[sid]
        s1, s2 = shops[0], shops[1]
        pi = s["price_index"]
        hc = s["personnel_count"]
        q_chk = max(8.0, round(hc * 0.35, 1))
        q_veg = max(12.0, round(hc * 0.45, 1))

        if sid == "S11":
            add_purchase("S11", "2026-12-23", "chicken", s1, 14, 612, 620, "printed", "R-4410", 0, 0, tm="11:20:00Z")
            add_purchase("S11", "2026-12-24", "vegetables", s2, 18, 135, 135, "handwritten", "HW-1210", 0, 0, tm="10:15:00Z")
            add_purchase("S11", "2026-12-26", "milk", s1, 15, 208, 210, "printed", "R-4488", 0, 0, tm="08:50:00Z")
        elif sid == "S19":  # HIGH: overpriced + no-bill vouchers + repeated bill
            add_purchase(sid, "2026-12-22", "chicken", s1, 22, round(820 * pi), round(620 * pi), "no_bill", None, 1, 0, "Remote vendor had no receipt book", "MIS Officer S19", "VCH-S19-01", "10:10:00Z")
            add_purchase(sid, "2026-12-23", "oil", s1, 18, round(730 * pi), round(540 * pi), "printed", "R-1901", 0, 1, tm="11:05:00Z")
            add_purchase(sid, "2026-12-24", "oil", s1, 18, round(730 * pi), round(540 * pi), "printed", "R-1902", 0, 1, tm="11:40:00Z")
            add_purchase(sid, "2026-12-25", "vegetables", s1, 26, round(185 * pi), round(135 * pi), "no_bill", None, 1, 0, "Roadside mandi purchase", "Account Officer S19", "VCH-S19-02", "09:45:00Z")
        elif sid == "S25":  # HIGH: single-shop concentration + repeated bills + overpriced >25% + weak proofs
            add_purchase(sid, "2026-12-22", "chicken", s1, 24, round(845 * pi), round(620 * pi), "printed", "R-2501", 0, 1, tm="10:30:00Z")
            add_purchase(sid, "2026-12-23", "chicken", s1, 24, round(845 * pi), round(620 * pi), "printed", "R-2502", 0, 1, tm="10:45:00Z")
            add_purchase(sid, "2026-12-24", "beef", s1, 18, round(1490 * pi), round(1120 * pi), "handwritten", "HW-2503", 0, 0, tm="12:10:00Z")
            add_purchase(sid, "2026-12-26", "vegetables", s1, 28, round(195 * pi), round(135 * pi), "no_bill", None, 1, 0, "Motorway stall no bill", "MIS Officer S25", "VCH-S25-01", "11:20:00Z")
        elif sid == "S10":  # HIGH: overpriced >25% + repeated bill + single shop
            add_purchase(sid, "2026-12-22", "chicken", s1, 20, round(830 * pi), round(620 * pi), "printed", "R-1001", 0, 0, tm="11:15:00Z")
            add_purchase(sid, "2026-12-23", "rice", s1, 35, round(410 * pi), round(300 * pi), "handwritten", "HW-1004", 0, 1, tm="12:00:00Z")
            add_purchase(sid, "2026-12-24", "rice", s1, 35, round(410 * pi), round(300 * pi), "handwritten", "HW-1005", 0, 1, tm="12:25:00Z")
            add_purchase(sid, "2026-12-26", "mutton", s1, 10, round(2480 * pi), round(1850 * pi), "printed", "R-1009", 0, 0, tm="10:05:00Z")
        elif sid == "S13":  # HIGH: repeated bill + overpriced + weak proof
            add_purchase(sid, "2026-12-22", "chicken", s1, 14, round(815 * pi), round(620 * pi), "printed", "R-1301", 0, 1, tm="10:40:00Z")
            add_purchase(sid, "2026-12-23", "chicken", s1, 14, round(815 * pi), round(620 * pi), "printed", "R-1302", 0, 1, tm="11:10:00Z")
            add_purchase(sid, "2026-12-25", "potatoes", s2, 22, round(135 * pi), round(95 * pi), "no_bill", None, 1, 0, "Local village market", "Sepoy S13", "VCH-S13-01", "09:55:00Z")
        elif sid == "S26":  # HIGH: high no-bill share + overpriced >25% + single shop
            add_purchase(sid, "2026-12-22", "chicken", s1, 18, round(835 * pi), round(620 * pi), "no_bill", None, 1, 0, "Market power outage, no bill", "MIS Officer S26", "VCH-S26-01", "10:20:00Z")
            add_purchase(sid, "2026-12-24", "oil", s1, 15, round(725 * pi), round(540 * pi), "no_bill", None, 1, 0, "Vendor out of printed books", "Account Officer S26", "VCH-S26-02", "11:00:00Z")
            add_purchase(sid, "2026-12-25", "vegetables", s1, 20, round(190 * pi), round(135 * pi), "handwritten", "HW-2603", 0, 0, tm="12:15:00Z")
        elif sid == "S23":  # HIGH: repeated bill + overpriced + single shop
            add_purchase(sid, "2026-12-22", "beef", s1, 15, round(1480 * pi), round(1120 * pi), "printed", "R-2301", 0, 1, tm="09:40:00Z")
            add_purchase(sid, "2026-12-23", "beef", s1, 15, round(1480 * pi), round(1120 * pi), "printed", "R-2302", 0, 1, tm="10:15:00Z")
            add_purchase(sid, "2026-12-25", "oil", s1, 12, round(710 * pi), round(540 * pi), "no_bill", None, 1, 0, "Emergency bridge purchase", "MIS Officer S23", "VCH-S23-01", "13:00:00Z")
        elif sid in med_stations:  # MEDIUM: targeted 1-2 flags per station
            over_mult = 1.32 if sid in ("S08", "S09", "S24", "S02") else 1.04
            add_purchase(sid, "2026-12-22", "chicken", s1, q_chk, round(620 * pi * over_mult), round(620 * pi), "printed", f"R-{4100+si}", 0, 0, tm="10:30:00Z")
            if sid in ("S04", "S07", "S16", "S22"):
                add_purchase(sid, "2026-12-24", "vegetables", s1, q_veg, round(138 * pi), round(135 * pi), "no_bill", None, 1, 0, "Local shop had no receipt pad", f"MIS Officer {sid}", f"VCH-{sid}-01", "11:20:00Z")
            else:
                add_purchase(sid, "2026-12-24", "vegetables", s1, q_veg, round(138 * pi), round(135 * pi), "handwritten", f"HW-{5100+si}", 0, 0, tm="11:20:00Z")
            add_purchase(sid, "2026-12-26", "milk", s1 if sid in ("S09", "S24") else s2, 16, round(210 * pi), round(210 * pi), "printed", f"R-{4200+si}", 0, 0, tm="08:40:00Z")
        else:  # LOW / Healthy
            add_purchase(sid, "2026-12-23", "chicken", s1, q_chk, round(612 * pi), round(620 * pi), "printed", f"R-{4400+si}", 0, 0, tm="11:20:00Z")
            add_purchase(sid, "2026-12-25", "vegetables", s2, q_veg, round(134 * pi), round(135 * pi), "handwritten", f"HW-{4600+si}", 0, 0, tm="10:15:00Z")

    # Bulk ration deliveries (clean + flagged >1% shortages across week)
    deliveries_seed = [
        ("S11", "2026-12-22", "flour", 100.0, 99.6, "SI Imran Raza (S11-P05)", "MIS Officer Hamza Awan (S11-P06)"),
        ("S01", "2026-12-22", "rice", 60.0, 59.8, "SI S01", "MIS Officer S01"),
        ("S03", "2026-12-23", "flour", 80.0, 79.7, "SI S03", "Account Officer S03"),
        ("S06", "2026-12-22", "flour", 180.0, 179.4, "SI S06", "MIS Officer S06"),
        ("S08", "2026-12-23", "flour", 100.0, 96.8, "SI S08", "MIS Officer S08"),     # 3.2% short
        ("S10", "2026-12-22", "flour", 120.0, 114.2, "SI S10", "MIS Officer S10"),    # 4.8% short
        ("S12", "2026-12-24", "sugar", 40.0, 39.8, "SI S12", "Account Officer S12"),
        ("S13", "2026-12-23", "rice", 60.0, 59.7, "SI S13", "MIS Officer S13"),
        ("S16", "2026-12-24", "oil", 50.0, 48.5, "SI S16", "Account Officer S16"),      # 3.0% short
        ("S18", "2026-12-22", "flour", 90.0, 89.9, "SI S18", "MIS Officer S18"),
        ("S19", "2026-12-22", "flour", 150.0, 138.9, "SI S19", "MIS Officer S19"),    # 7.4% short (HIGH)
        ("S22", "2026-12-23", "lentils", 45.0, 43.7, "SI S22", "Account Officer S22"),  # 2.9% short
        ("S23", "2026-12-24", "rice", 80.0, 77.6, "SI S23", "MIS Officer S23"),       # 3.0% short
        ("S25", "2026-12-23", "flour", 140.0, 134.1, "SI S25", "MIS Officer S25"),    # 4.2% short
        ("S26", "2026-12-22", "oil", 60.0, 56.3, "SI S26", "Account Officer S26"),      # 6.2% short (HIGH)
        ("S29", "2026-12-24", "flour", 70.0, 69.8, "SI S29", "MIS Officer S29"),
    ]
    for sid, dt_str, iid, sent, weighed, c1, c2 in deliveries_seed:
        diff = round(sent - weighed, 2)
        pct = round((diff / sent) * 100, 2) if sent > 0 else 0.0
        flag = 1 if pct > 1.0 else 0
        st_name = "SI Kashif Mehmood" if sid == "S11" else f"SI {station_map[sid]['short_name']}"
        conn.execute(
            "INSERT INTO ration_deliveries (station_id,date,item_id,qty_sent,qty_weighed,shortage_qty,shortage_pct,is_shortage_flag,checker_1,checker_2,entered_by,device_id,created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (sid, dt_str, iid, sent, weighed, diff, pct, flag, c1, c2, st_name, f"DEV-{sid}-01", f"{dt_str}T11:00:00Z"),
        )

    # Waste logs (within week 2026-12-21..2026-12-27)
    waste_seed = [
        ("S11", "2026-12-24", "vegetables", 1.8, "Trimming & wilted greens", "Sepoy Zeeshan Akram"),
        ("S19", "2026-12-23", "flour", 6.5, "Moisture damage in store room", "SI Sukkur Barrage"),
        ("S10", "2026-12-25", "rice", 3.2, "Spillage during delivery transfer", "SI Chashma Bridge"),
        ("S25", "2026-12-24", "tomatoes", 2.0, "Heat spoilage", "SI Sukkar-Multan M5"),
        ("S13", "2026-12-25", "milk", 2.5, "Soured before boiling", "Sepoy S13"),
        ("S26", "2026-12-26", "potatoes", 3.0, "Bruised sacks on arrival", "SI Hub-Maochko"),
    ]
    for sid, dt_str, iid, qty, reason, actor in waste_seed:
        # Ensure valid item_id ('tomatoes' maps to 'vegetables')
        valid_iid = "vegetables" if iid == "tomatoes" else iid
        conn.execute(
            "INSERT INTO waste_logs (station_id,date,item_id,qty,reason,entered_by,created_at) VALUES (?,?,?,?,?,?,?)",
            (sid, dt_str, valid_iid, qty, reason, actor, f"{dt_str}T17:15:00Z"),
        )

    # HQ-approved weekly menus (week 2026-12-21; milk tea only, desi breakfasts, daily meat)
    std_plan = {
        "Mon": {"breakfast": DISH_CATALOGUE[0], "lunch": DISH_CATALOGUE[12], "dinner": DISH_CATALOGUE[26]},
        "Tue": {"breakfast": DISH_CATALOGUE[1], "lunch": DISH_CATALOGUE[14], "dinner": DISH_CATALOGUE[27]},
        "Wed": {"breakfast": DISH_CATALOGUE[2], "lunch": DISH_CATALOGUE[13], "dinner": DISH_CATALOGUE[28]},
        "Thu": {"breakfast": DISH_CATALOGUE[3], "lunch": DISH_CATALOGUE[25], "dinner": DISH_CATALOGUE[29]},
        "Fri": {"breakfast": DISH_CATALOGUE[7], "lunch": DISH_CATALOGUE[19], "dinner": DISH_CATALOGUE[36]},
        "Sat": {"breakfast": DISH_CATALOGUE[5], "lunch": DISH_CATALOGUE[18], "dinner": DISH_CATALOGUE[30]},
        "Sun": {"breakfast": DISH_CATALOGUE[4], "lunch": DISH_CATALOGUE[21], "dinner": DISH_CATALOGUE[35]},
    }
    for sid in ("S11", "S01", "S04", "S06", "S10", "S13", "S18", "S19", "S23", "S25", "S26"):
        st = station_map[sid]
        conn.execute(
            "INSERT INTO weekly_menus (station_id,week_start,status,target_calories,budget_per_day,location_importance,activity_profile,weather_mode,weather_summary_json,plan_json,shopping_list_json,stats_json,created_by,created_at,approved_by,approved_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                sid, "2026-12-21", "approved", 2800, 450, "balanced", "standard", "normal",
                json.dumps({"temp_c": st["avg_temp_dec"], "humidity": st["humidity_dec"], "condition": "Clear & Cool", "season": "winter", "source": "climate_profile", "advisory": "Desi winter comfort meals with daily meat and milk tea."}),
                json.dumps(std_plan), json.dumps([]),
                json.dumps({"avg_calories": 2792, "avg_cost": 428, "avg_protein_g": 94, "location_fit_pct": 82, "meat_days_count": 7}),
                "DC Rashid Anwar", "2026-12-21T08:00:00Z", "DC Rashid Anwar", "2026-12-21T09:00:00Z",
            ),
        )

    # Meal service logs with real stock_usage_logs deductions across ALL 31 stations
    # Includes deviations, headcount mismatches (>15%), and reused meal photo hashes (S10, S13)
    food_price = {f["id"]: float(f["standard_price"]) for f in FOOD_ITEMS}

    def log_seed_meal(
        sid: str, dt_str: str, meal_type: str, dish: dict, served: int, present: int,
        as_planned: int = 1, actual_name: str | None = None, dev_reason: str | None = None,
        photo_hash: str | None = None, reused: int = 0, tm: str = "13:15:00Z",
    ) -> None:
        actual = actual_name or dish["name"]
        actor = "Sepoy Zeeshan Akram" if sid == "S11" else f"Sepoy {station_map[sid]['short_name']}"
        ph = photo_hash or f"seed-{sid}-{dt_str}-{meal_type}"
        cur = conn.execute(
            "INSERT INTO meal_logs (station_id,date,meal_type,planned_menu,served_as_planned,actual_menu,deviation_reason,people_served,people_present,photo_hash,photo_reused_flag,entered_by,device_id,created_at) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (sid, dt_str, meal_type, dish["name"], as_planned, actual, dev_reason, served, present, ph, reused, actor, f"DEV-{sid}-COOK", f"{dt_str}T{tm}"),
        )
        ml_id = cur.lastrowid
        for ing in dish["ingredients"]:
            iid = ing["item_id"]
            q_used = round(served * float(ing["qty_per_person"]), 2)
            u_cost = food_price.get(iid, 100.0)
            conn.execute(
                "INSERT INTO stock_usage_logs (station_id,date,meal_log_id,item_id,qty_used,unit_cost,total_cost,dish_name,people_served,created_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
                (sid, dt_str, ml_id, iid, q_used, u_cost, round(q_used * u_cost, 2), actual, served, f"{dt_str}T{tm}"),
            )
        if not reused:
            conn.execute("INSERT OR IGNORE INTO photo_registry VALUES (?,?,?,?)", (ph, sid, f"meal_log:{dt_str}:{meal_type}", f"{dt_str}T{tm}"))

    for s in STATIONS_DATA:
        sid = s["id"]
        hc = s["personnel_count"]
        if sid == "S11":
            # Matches exact S11 saved attendance: 39 present on Dec 26 (1 On leave), 40 on Dec 27 roster
            log_seed_meal("S11", "2026-12-26", "lunch", DISH_CATALOGUE[18], 38, 39, tm="13:20:00Z")
            log_seed_meal("S11", "2026-12-27", "breakfast", DISH_CATALOGUE[4], 40, 40, tm="08:40:00Z")
        elif sid == "S10":  # Reused photo + deviation + headcount mismatch
            log_seed_meal(sid, "2026-12-24", "lunch", DISH_CATALOGUE[13], hc, hc, photo_hash="seed-reuse-s10-lunch", tm="13:10:00Z")
            log_seed_meal(sid, "2026-12-25", "lunch", DISH_CATALOGUE[25], round(hc * 0.72), hc, as_planned=0, actual_name="Daal chana + roti (2)", dev_reason="Chicken delivery delayed", photo_hash="seed-reuse-s10-lunch", reused=1, tm="13:25:00Z")
            log_seed_meal(sid, "2026-12-26", "dinner", DISH_CATALOGUE[30], round(hc * 0.95), hc, tm="20:10:00Z")
        elif sid == "S13":  # Reused photo + headcount mismatch + deviation
            log_seed_meal(sid, "2026-12-23", "lunch", DISH_CATALOGUE[13], hc, hc, photo_hash="seed-reuse-s13-lunch", tm="13:05:00Z")
            log_seed_meal(sid, "2026-12-25", "dinner", DISH_CATALOGUE[29], round(hc * 0.68), hc, as_planned=0, actual_name="Egg curry + roti (2)", dev_reason="Short gas pressure", photo_hash="seed-reuse-s13-lunch", reused=1, tm="20:20:00Z")
        elif sid == "S23":  # Deviations + headcount mismatch
            log_seed_meal(sid, "2026-12-24", "lunch", DISH_CATALOGUE[25], round(hc * 0.70), hc, as_planned=0, actual_name="Aloo matar + roti (2)", dev_reason="Local market closed", tm="13:30:00Z")
            log_seed_meal(sid, "2026-12-26", "dinner", DISH_CATALOGUE[30], round(hc * 0.76), hc, as_planned=0, actual_name="Moong masoor daal + rice", dev_reason="Cook substituted menu", tm="20:15:00Z")
        elif sid == "S19":
            log_seed_meal(sid, "2026-12-24", "lunch", DISH_CATALOGUE[25], round(hc * 0.75), hc, as_planned=0, actual_name="Daal chana + roti (2)", dev_reason="Flour stock running low", tm="13:15:00Z")
            log_seed_meal(sid, "2026-12-26", "dinner", DISH_CATALOGUE[30], hc, hc, tm="20:05:00Z")
        elif sid == "S25":
            log_seed_meal(sid, "2026-12-24", "lunch", DISH_CATALOGUE[25], round(hc * 0.78), hc, as_planned=0, actual_name="Mixed sabzi + roti (2)", dev_reason="Supplier short", tm="13:20:00Z")
            log_seed_meal(sid, "2026-12-26", "dinner", DISH_CATALOGUE[30], hc, hc, tm="20:20:00Z")
        elif sid == "S26":
            log_seed_meal(sid, "2026-12-25", "lunch", DISH_CATALOGUE[19], round(hc * 0.74), hc, as_planned=0, actual_name="Daal mash + roti (2)", dev_reason="Gas cylinder ran out", tm="13:35:00Z")
        elif sid in ("S07", "S08", "S22", "S24"):
            log_seed_meal(sid, "2026-12-25", "lunch", DISH_CATALOGUE[19], hc, hc, as_planned=0, actual_name="Daal chana + roti (2)", dev_reason="Adjusted due to weekend duty", tm="13:15:00Z")
            log_seed_meal(sid, "2026-12-26", "breakfast", DISH_CATALOGUE[0], max(1, hc - 1), hc, tm="08:25:00Z")
        else:
            log_seed_meal(sid, "2026-12-26", "lunch", DISH_CATALOGUE[18], max(1, hc - 1), hc, tm="13:15:00Z")

    # Anonymous feedback (ZERO identifying columns!) — mix of >=5 (low & high) and <5 (hidden privacy test)
    fb_seed = {
        "S11": [("2026-12-27", "breakfast", [4, 5, 4, 4, 5]), ("2026-12-26", "lunch", [4, 5, 3])],
        "S06": [("2026-12-26", "lunch", [5, 5, 4, 5, 4, 5])],
        "S01": [("2026-12-26", "lunch", [4, 4, 5, 4, 4])],
        "S18": [("2026-12-26", "lunch", [5, 4, 5, 4, 5])],
        "S19": [("2026-12-25", "lunch", [2, 2, 3, 2, 1, 2])],       # Low avg 2.0
        "S25": [("2026-12-25", "lunch", [2, 1, 2, 3, 2, 2])],       # Low avg 2.0
        "S13": [("2026-12-25", "dinner", [2, 2, 2, 1, 3])],         # Low avg 2.0
        "S10": [("2026-12-25", "lunch", [2, 3, 2, 2, 3])],          # Low avg 2.4
        "S26": [("2026-12-25", "lunch", [3, 2, 2, 2, 3])],          # Low avg 2.4
        "S08": [("2026-12-25", "lunch", [3, 2, 3, 2, 2])],          # Low avg 2.4
        "S04": [("2026-12-26", "lunch", [4, 3, 4])],                # <5 (hidden)
        "S22": [("2026-12-25", "lunch", [3, 3, 4, 3])],             # <5 (hidden)
    }
    for sid, groups in fb_seed.items():
        for dt_str, mt, ratings in groups:
            for r in ratings:
                conn.execute("INSERT INTO meal_feedback (station_id,date,meal_type,rating) VALUES (?,?,?,?)", (sid, dt_str, mt, r))

    # Sunday counts for week 2026-12-21 (28 done, 3 pending including S11 for live demo)
    pending_counts = {"S11", "S09", "S04"}
    variance_specs = {
        "S19": (5.4, 4.3, 0),   # cash 5.4%, stock 4.3%, late
        "S25": (3.8, 2.9, 1),   # cash 3.8%, stock 2.9%, on time
        "S10": (3.6, 3.1, 1),   # cash 3.6%, stock 3.1%, on time
        "S13": (2.8, 4.1, 1),   # cash 2.8%, stock 4.1%, on time
        "S26": (4.2, 3.5, 0),   # cash 4.2%, stock 3.5%, late
        "S23": (4.9, 5.2, 1),   # cash 4.9%, stock 5.2%, on time
        "S08": (1.8, 2.4, 0),   # medium, late
        "S22": (0.8, 2.7, 1),   # stock variance
    }
    for si, s in enumerate(STATIONS_DATA):
        sid = s["id"]
        if sid in pending_counts:
            continue
        base_cash = float(conn.execute("SELECT opening_cash_balance FROM stations WHERE id = ?", (sid,)).fetchone()[0])
        funds_sum = float(conn.execute("SELECT COALESCE(SUM(released_amount),0) FROM fund_releases WHERE station_id = ?", (sid,)).fetchone()[0])
        pur_sum = float(conn.execute("SELECT COALESCE(SUM(total_amount),0) FROM purchases WHERE station_id = ?", (sid,)).fetchone()[0])
        book_cash = round(base_cash + funds_sum - pur_sum, 2)
        book_stock = round(s["personnel_count"] * 4200.0, 2)
        c_pct, s_pct, on_time = variance_specs.get(sid, (0.2 if si % 2 == 0 else -0.1, 0.3 if si % 3 == 0 else 0.0, 1))
        cash_diff = round(-(book_cash * c_pct / 100.0), 2)
        stock_diff = round(-(book_stock * s_pct / 100.0), 2)
        flagged = 1 if (abs(c_pct) > 1.0 or abs(s_pct) > 2.0) else 0
        signed_at = "2026-12-27T21:30:00Z" if on_time == 0 else "2026-12-27T11:45:00Z"
        conn.execute(
            "INSERT INTO sunday_counts (station_id,week_start,book_cash,counted_cash,cash_diff,cash_diff_pct,book_stock_value,counted_stock_value,stock_diff,stock_diff_pct,items_json,signer_1,signer_2,on_time,flagged_to_hq,signed_at) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                sid, "2026-12-21", book_cash, round(book_cash + cash_diff, 2), cash_diff, -abs(c_pct) if c_pct else 0.0,
                book_stock, round(book_stock + stock_diff, 2), stock_diff, -abs(s_pct) if s_pct else 0.0,
                json.dumps([{"item_id": "flour", "book": 250, "counted": round(250 * (1 - s_pct / 100.0), 1)}]),
                f"SI {s['short_name']}", f"MIS Officer {s['short_name']}", on_time, flagged, signed_at,
            ),
        )

    # Offline sync logs (flagged delays, clock skew & conflicts + clean synced entries)
    sync_seed = [
        ("UUID-S19-01", "S19", "purchase", '{"item":"oil","qty":18}', "DEV-S19-01", "SI Sukkur Barrage", "2026-12-23T06:00:00Z", "2026-12-27T08:30:00Z", "remote", 98.5, 1, 0, 1, "Submitted after locked week cut-off", "flagged"),
        ("UUID-S25-01", "S25", "meal_log", '{"meal":"lunch","served":48}', "DEV-S25-COOK", "Sepoy S25", "2026-12-28T09:00:00Z", "2026-12-27T07:20:00Z", "remote", 0.0, 0, 1, 0, "Device clock set +25h ahead", "flagged"),
        ("UUID-S13-01", "S13", "attendance", '{"date":"2026-12-25","present":29}', "DEV-S13-01", "SI Tarbela", "2026-12-25T07:40:00Z", "2026-12-26T18:50:00Z", "good", 35.2, 1, 0, 1, "Delayed >24h on good signal + edit conflict", "flagged"),
        ("UUID-S10-01", "S10", "purchase", '{"item":"rice","qty":35}', "DEV-S10-01", "SI Chashma Bridge", "2026-12-24T05:00:00Z", "2026-12-27T12:00:00Z", "remote", 79.0, 1, 0, 0, "Duplicate ref entered offline", "flagged"),
        ("UUID-S08-01", "S08", "meal_log", '{"meal":"dinner","served":26}', "DEV-S08-COOK", "Sepoy S08", "2026-12-23T19:00:00Z", "2026-12-27T02:00:00Z", "weak", 79.0, 1, 0, 0, "Exceeded 72h weak-signal threshold", "flagged"),
        ("UUID-S01-01", "S01", "meal_log", '{"meal":"lunch","served":31}', "DEV-S01-COOK", "Sepoy S01", "2026-12-26T13:15:00Z", "2026-12-26T13:22:00Z", "good", 0.1, 0, 0, 0, None, "synced"),
        ("UUID-S14-01", "S14", "purchase", '{"item":"chicken","qty":12}', "DEV-S14-01", "SI Attock", "2026-12-23T11:20:00Z", "2026-12-23T11:28:00Z", "good", 0.1, 0, 0, 0, None, "synced"),
    ]
    conn.executemany(
        "INSERT INTO sync_logs (local_uuid,station_id,record_type,payload_json,device_id,entered_by,entered_at,received_at,signal_quality,delay_hours,is_late,is_future_clock,is_conflict,conflict_note,status) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        sync_seed,
    )

    # Audit visits & findings (open, overdue, closed)
    conn.executemany(
        "INSERT INTO audit_visits (station_id,visit_date,note,status,scheduled_by,created_at) VALUES (?,?,?,?,?,?)",
        [
            ("S19", "2026-12-29", "Verify 7.4% flour weighing shortage & cash variance", "scheduled", "DC Rashid Anwar", "2026-12-27T09:10:00Z"),
            ("S25", "2026-12-30", "Inspect duplicate chicken bills & single-shop spend", "scheduled", "DC Rashid Anwar", "2026-12-27T09:20:00Z"),
            ("S10", "2026-12-31", "Check reused meal photo & overpriced rice bills", "scheduled", "DC Rashid Anwar", "2026-12-27T09:30:00Z"),
            ("S13", "2026-12-26", "Unannounced stock & photo audit completed", "completed", "DC Rashid Anwar", "2026-12-24T08:00:00Z"),
        ],
    )
    conn.executemany(
        "INSERT INTO audit_findings (station_id,finding,severity,responsible_person,deadline,status,created_by,created_at,updated_at) VALUES (?,?,?,?,?,?,?,?,?)",
        [
            ("S19", "Flour delivery weighed 7.4% below delivery note without supplier credit note", "high", "SI Sukkur Barrage", "2026-12-31", "open", "MIS Officer Sana Tariq", "2026-12-23T15:00:00Z", "2026-12-23T15:00:00Z"),
            ("S25", "Repeated chicken invoices R-2501/R-2502 from same supplier 36% above usual price", "high", "SI Sukkar-Multan M5", "2026-12-26", "overdue", "MIS Officer Sana Tariq", "2026-12-24T11:30:00Z", "2026-12-27T08:00:00Z"),
            ("S10", "Reused lunch meal photo fingerprint detected between Dec 24 and Dec 25", "high", "SI Chashma Bridge", "2027-01-02", "open", "MIS Officer Sana Tariq", "2026-12-26T10:00:00Z", "2026-12-26T10:00:00Z"),
            ("S13", "Sunday stock count differed by 4.1% and upload arrived 35h late", "medium", "SI Tarbela", "2026-12-30", "open", "MIS Officer Sana Tariq", "2026-12-27T12:15:00Z", "2026-12-27T12:15:00Z"),
            ("S26", "2 of 3 purchases lacked printed bills (weak-proof vouchers)", "medium", "SI Hub-Maochko", "2026-12-25", "overdue", "MIS Officer Sana Tariq", "2026-12-23T16:00:00Z", "2026-12-27T08:00:00Z"),
            ("S06", "Minor handwritten receipt date formatting corrected on filing", "low", "SI Multan", "2026-12-24", "closed", "MIS Officer Sana Tariq", "2026-12-22T14:00:00Z", "2026-12-24T09:00:00Z"),
        ],
    )

    # Pre-built Station Reports (all statuses: submitted, approved, returned, audit_flagged;
    # S11 left unsubmitted so SI can generate & send a live report immediately)
    def seed_station_report(sid: str, title: str, notes: str, status: str, rev_by: str | None = None, rev_at: str | None = None, rev_note: str | None = None, sub_at: str = "2026-12-27T12:00:00Z") -> None:
        st = station_map[sid]
        p_rows = conn.execute(
            "SELECT p.*, f.name as item_name, f.unit, sp.name as supplier_name FROM purchases p "
            "JOIN food_items f ON f.id = p.item_id JOIN suppliers sp ON sp.id = p.supplier_id "
            "WHERE p.station_id = ? AND p.date BETWEEN '2026-12-21' AND '2026-12-27' ORDER BY p.date, p.id",
            (sid,),
        ).fetchall()
        exp_list, proofs = [], []
        for pr in p_rows:
            d = dict(pr)
            ref = d.get("voucher_no") or d.get("bill_no") or "—"
            d.pop("photo_data", None)
            exp_list.append({**d, "has_photo": False, "proof_ref": ref})
            proofs.append({
                "kind": "purchase", "date": d["date"],
                "title": f"{d['item_name']} — {d['supplier_name']} ({round(float(d['total_amount'])):,} Rs)",
                "proof_type": d["proof_type"], "reference": ref, "weak_proof": bool(d["weak_proof"]),
                "photo_hash": d.get("photo_hash"), "photo_data": None, "second_checker": d.get("second_checker"),
            })
        ml_rows = conn.execute("SELECT * FROM meal_logs WHERE station_id = ? AND date BETWEEN '2026-12-21' AND '2026-12-27' ORDER BY date, id", (sid,)).fetchall()
        meal_list = []
        for mr in ml_rows:
            md = dict(mr)
            md.pop("photo_data", None)
            ded = [dict(x) for x in conn.execute("SELECT u.*, f.name as item_name, f.unit FROM stock_usage_logs u JOIN food_items f ON f.id = u.item_id WHERE u.meal_log_id = ?", (md["id"],)).fetchall()]
            mc = round(sum(float(x["total_cost"]) for x in ded), 2)
            meal_list.append({**md, "has_photo": False, "stock_items_used": len(ded), "meal_stock_cost": mc, "deductions": ded})
            proofs.append({
                "kind": "meal_photo", "date": md["date"],
                "title": f"{md['meal_type'].title()} meal log — {md['actual_menu']} ({md['people_served']} served)",
                "proof_type": "reused_flag" if md["photo_reused_flag"] else "meal_photo",
                "reference": (md.get("photo_hash") or "")[:16], "weak_proof": bool(md["photo_reused_flag"]),
                "photo_hash": md.get("photo_hash"), "photo_data": None, "second_checker": None,
            })
        del_rows = [dict(x) for x in conn.execute("SELECT d.*, f.name as item_name, f.unit FROM ration_deliveries d JOIN food_items f ON f.id = d.item_id WHERE d.station_id = ? AND d.date BETWEEN '2026-12-21' AND '2026-12-27'", (sid,)).fetchall()]
        for dr in del_rows:
            proofs.append({
                "kind": "ration_weighing", "date": dr["date"],
                "title": f"{dr['item_name']} weighing (sent {dr['qty_sent']} / weighed {dr['qty_weighed']} {dr['unit']})",
                "proof_type": "shortage_flag" if dr["is_shortage_flag"] else "dual_checked",
                "reference": f"{dr['checker_1']} + {dr['checker_2']}", "weak_proof": bool(dr["is_shortage_flag"]),
                "photo_hash": None, "photo_data": None, "second_checker": dr["checker_2"],
            })
        opening_cash = float(st["opening_cash_balance"] if "opening_cash_balance" in st else conn.execute("SELECT opening_cash_balance FROM stations WHERE id = ?", (sid,)).fetchone()[0])
        funds_alloc = float(conn.execute("SELECT COALESCE(SUM(released_amount),0) FROM fund_releases WHERE station_id = ?", (sid,)).fetchone()[0])
        exp_total = round(sum(float(x["total_amount"]) for x in exp_list), 2)
        meal_cost = round(sum(float(x["meal_stock_cost"]) for x in meal_list), 2)
        # Lightweight stock snapshot using current baseline/deliveries/purchases/usage/waste
        items = conn.execute("SELECT * FROM food_items ORDER BY is_bulk_ration DESC, name ASC").fetchall()
        stocks_snap = []
        total_sv = 0.0
        for fi in items:
            iid = fi["id"]
            op = float((conn.execute("SELECT opening_qty FROM stock_baseline WHERE station_id=? AND item_id=?", (sid, iid)).fetchone() or [0])[0])
            dl = float(conn.execute("SELECT COALESCE(SUM(qty_weighed),0) FROM ration_deliveries WHERE station_id=? AND item_id=?", (sid, iid)).fetchone()[0])
            pu = float(conn.execute("SELECT COALESCE(SUM(qty),0) FROM purchases WHERE station_id=? AND item_id=?", (sid, iid)).fetchone()[0])
            us = float(conn.execute("SELECT COALESCE(SUM(qty_used),0) FROM stock_usage_logs WHERE station_id=? AND item_id=?", (sid, iid)).fetchone()[0])
            wa = float(conn.execute("SELECT COALESCE(SUM(qty),0) FROM waste_logs WHERE station_id=? AND item_id=?", (sid, iid)).fetchone()[0])
            rem = max(0.0, round(op + dl + pu - us - wa, 2))
            need = max(0.1, round(st["personnel_count"] * float(fi["daily_norm_per_person"]), 2))
            doc = round(rem / need, 1)
            sv = round(rem * float(fi["standard_price"]), 2)
            total_sv += sv
            stocks_snap.append({
                "item_id": iid, "name": fi["name"], "unit": fi["unit"], "category": fi["category"],
                "standard_price": float(fi["standard_price"]), "opening_qty": op, "deliveries_qty": dl,
                "purchases_qty": pu, "food_used_qty": us, "waste_qty": wa, "remaining_qty": rem,
                "stock_value": sv, "daily_need": need, "days_of_cover": doc,
                "status": "low" if doc < 2 else ("amber" if doc < 4 else "enough"),
                "label": "Low - reorder now" if doc < 2 else ("Getting low" if doc < 4 else "Enough"),
            })
        fb_rows = conn.execute("SELECT meal_type, rating FROM meal_feedback WHERE station_id = ? AND date BETWEEN '2026-12-21' AND '2026-12-27'", (sid,)).fetchall()
        fb_cnt = len(fb_rows)
        fb_avg = round(sum(int(r["rating"]) for r in fb_rows) / fb_cnt, 2) if fb_cnt >= 5 else None
        summary = {
            "station": {"id": sid, "name": st["name"], "short_name": st["short_name"], "city": st["city"], "province": st["province"], "personnel_count": st["personnel_count"]},
            "week_start": "2026-12-21", "week_end": "2026-12-27",
            "budget": {"station_id": sid, "opening_balance": opening_cash, "funds_allocated": funds_alloc, "total_allocated": opening_cash + funds_alloc, "total_purchases": exp_total, "remaining_budget": opening_cash + funds_alloc - exp_total, "meal_stock_cost": meal_cost, "current_stock_value": round(total_sv, 2)},
            "expenses": exp_list, "expenses_total": exp_total, "weak_proof_count": sum(1 for x in exp_list if x["weak_proof"]),
            "deliveries": del_rows, "stocks": stocks_snap, "meals": meal_list,
            "meals_total_served": sum(int(m["people_served"]) for m in meal_list), "meals_total_cost": meal_cost,
            "feedback": {"total_count": fb_cnt, "avg_rating": fb_avg, "hidden_reason": None if fb_cnt >= 5 else "Shown only when at least 5 anonymous ratings exist"},
            "proofs": proofs,
        }
        conn.execute(
            "INSERT INTO station_reports (station_id,week_start,week_end,title,notes,summary_json,proofs_json,status,submitted_by,submitted_at,reviewed_by,reviewed_at,review_note,created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (sid, "2026-12-21", "2026-12-27", title, notes, json.dumps(summary), json.dumps(proofs), status, f"SI {st['short_name']}", sub_at, rev_by, rev_at, rev_note, sub_at),
        )

    seed_station_report("S19", "Weekly Report — DES Sukkur Barrage (21–27 Dec)", "Includes flour weighing note and two remote no-bill vouchers.", "audit_flagged", "MIS Officer Sana Tariq", "2026-12-27T14:20:00Z", "Flagged: 7.4% flour shortage, duplicate oil bill, and 5.4% cash diff.", "2026-12-27T11:30:00Z")
    seed_station_report("S25", "Weekly Report — DES Sukkar-Multan M5 (21–27 Dec)", "All week purchases and meal logs attached.", "submitted", sub_at="2026-12-27T12:15:00Z")
    seed_station_report("S10", "Weekly Report — DES Chashma Bridge (21–27 Dec)", "Submitted with rice/chicken bills.", "returned", "DC Rashid Anwar", "2026-12-27T15:00:00Z", "Please attach original printed bill for HW-1004/HW-1005 and retake Dec 25 lunch photo.", "2026-12-27T11:00:00Z")
    seed_station_report("S13", "Weekly Report — MES Tarbela (21–27 Dec)", "Weekly expenses, stock usage, and feedback bundle.", "submitted", sub_at="2026-12-27T12:45:00Z")
    seed_station_report("S06", "Weekly Report — HQ-Indus Multan (21–27 Dec)", "Clean week with full printed bills and balanced count.", "approved", "DC Rashid Anwar", "2026-12-27T14:00:00Z", "Verified against ledger and proofs.", "2026-12-27T10:30:00Z")
    seed_station_report("S18", "Weekly Report — Sub-Office Karachi (21–27 Dec)", "Balanced week with coastal menu compliance.", "approved", "DC Rashid Anwar", "2026-12-27T14:10:00Z", "Approved — all proofs complete.", "2026-12-27T10:45:00Z")

    # Immutable 1-week audit trail
    conn.executemany(
        "INSERT INTO audit_trail (actor,role,station_id,action,entity,details,device_id,created_at) VALUES (?,?,?,?,?,?,?,?)",
        [
            ("DC Rashid Anwar", "hq", "S11", "save_menu", "weekly_menus", "Approved weekly menu for DES Ghazi Ghat (week 2026-12-21)", "HQ-WEB-01", "2026-12-21T09:00:00Z"),
            ("Account Officer Salman Qureshi", "accounts", "S11", "approve_funds", "fund_releases", "Approved weekly funds for 28 stations (week 2026-12-21)", "ACC-WEB-01", "2026-12-21T10:15:00Z"),
            ("MIS Officer Sana Tariq", "auditor", "S19", "add_finding", "audit_findings", "Logged high finding: 7.4% flour shortage at DES Sukkur Barrage", "AUD-WEB-01", "2026-12-23T15:00:00Z"),
            ("MIS Officer Sana Tariq", "auditor", "S25", "add_finding", "audit_findings", "Logged high finding: repeated overpriced chicken bills at M5 Motorway", "AUD-WEB-01", "2026-12-24T11:30:00Z"),
            ("SI Kashif Mehmood", "station_in_charge", "S11", "request_correction", "attendance_corrections", "Requested change for Zeeshan Akram (2026-12-26): Present -> On leave (APR-7781)", "DEV-S11-01", "2026-12-26T16:20:00Z"),
            ("DC Rashid Anwar", "hq", "S19", "schedule_visit", "audit_visits", "Scheduled surprise visit for DES Sukkur Barrage on 2026-12-29", "HQ-WEB-01", "2026-12-27T09:10:00Z"),
            ("DC Rashid Anwar", "hq", "S06", "report_approved", "station_reports", "Approved weekly report for HQ-Indus Multan", "HQ-WEB-01", "2026-12-27T14:00:00Z"),
            ("MIS Officer Sana Tariq", "auditor", "S19", "report_audit_flagged", "station_reports", "Flagged DES Sukkur Barrage weekly report for audit inspection", "AUD-WEB-01", "2026-12-27T14:20:00Z"),
        ],
    )


def log_audit_trail(actor: str, role: str, station_id: str | None, action: str, entity: str, details: str, device_id: str = "WEB") -> None:
    conn = get_conn()
    conn.execute(
        "INSERT INTO audit_trail (actor,role,station_id,action,entity,details,device_id,created_at) VALUES (?,?,?,?,?,?,?,?)",
        (actor, role, station_id, action, entity, details, device_id, now_utc_iso()),
    )
    conn.commit()

"""SQLite relational schema and 23-station DES-only seed data (Python stdlib sqlite3)."""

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
    {"id": "S07", "name": "DES DIK-Bhakkar Road",              "short_name": "DIK-Bhakkar",        "city": "Dera Ismail Khan", "region": "kpk_highland",      "province": "KP",          "lat": 31.83, "lon": 70.90, "elevation_m": 166, "is_coastal": 0, "climate_zone": "semi_arid_hot",      "signal_quality": "good",   "distance_km": 4,  "price_index": 1.08, "personnel_count": 36, "local_staples": "Sohbat, wheat, lentils, milk tea", "avg_temp_dec": 17, "humidity_dec": 44},
    {"id": "S08", "name": "DES DIK-Hakla Motorway M-14 (CPEC)","short_name": "DIK-Hakla M-14",     "city": "Dera Ismail Khan", "region": "kpk_highland",      "province": "KP",          "lat": 32.05, "lon": 71.15, "elevation_m": 182, "is_coastal": 0, "climate_zone": "semi_arid_hot",      "signal_quality": "weak",   "distance_km": 14, "price_index": 1.12, "personnel_count": 38, "local_staples": "Naan, kabuli pulao, beef, milk tea", "avg_temp_dec": 16, "humidity_dec": 45},
    {"id": "S09", "name": "DES Zahir Pir",                     "short_name": "Zahir Pir",          "city": "Rahim Yar Khan",   "region": "punjab_plains",     "province": "Punjab",      "lat": 28.81, "lon": 70.52, "elevation_m": 88,  "is_coastal": 0, "climate_zone": "arid_extreme",       "signal_quality": "remote", "distance_km": 30, "price_index": 1.22, "personnel_count": 28, "local_staples": "Atta, rice, moong daal, milk tea", "avg_temp_dec": 18, "humidity_dec": 42},
    {"id": "S10", "name": "DES Chashma Bridge",                "short_name": "Chashma Bridge",     "city": "Mianwali",         "region": "punjab_plains",     "province": "Punjab",      "lat": 32.43, "lon": 71.38, "elevation_m": 198, "is_coastal": 0, "climate_zone": "riverine_warm",      "signal_quality": "remote", "distance_km": 55, "price_index": 1.30, "personnel_count": 34, "local_staples": "Wheat, rice, chicken, daal, milk tea", "avg_temp_dec": 15, "humidity_dec": 51},
    {"id": "S11", "name": "DES Ghazi Ghat",                    "short_name": "Ghazi Ghat",         "city": "Muzaffargarh",     "region": "punjab_plains",     "province": "Punjab",      "lat": 30.06, "lon": 70.85, "elevation_m": 120, "is_coastal": 0, "climate_zone": "semi_arid_hot",      "signal_quality": "good",   "distance_km": 2,  "price_index": 0.97, "personnel_count": 40, "local_staples": "Wheat, rice, chicken, daal chana, milk tea", "avg_temp_dec": 17, "humidity_dec": 46},
    {"id": "S12", "name": "DES Kashmore/Guddu",                "short_name": "Kashmore/Guddu",     "city": "Kashmore",         "region": "sindh_riverine",    "province": "Sindh",       "lat": 28.43, "lon": 69.58, "elevation_m": 72,  "is_coastal": 0, "climate_zone": "arid_extreme",       "signal_quality": "good",   "distance_km": 10, "price_index": 0.99, "personnel_count": 32, "local_staples": "Rice, wheat, daal, dates, milk tea", "avg_temp_dec": 19, "humidity_dec": 45},
    {"id": "S14", "name": "DES Attock G.T. Road",              "short_name": "Attock G.T.",        "city": "Attock",           "region": "punjab_plains",     "province": "Punjab",      "lat": 33.76, "lon": 72.36, "elevation_m": 348, "is_coastal": 0, "climate_zone": "riverine_warm",      "signal_quality": "good",   "distance_km": 4,  "price_index": 0.95, "personnel_count": 38, "local_staples": "Wheat, daal chana, mustard greens, milk tea", "avg_temp_dec": 15, "humidity_dec": 52},
    {"id": "S15", "name": "DES Jinnah Bridge",                 "short_name": "Jinnah Bridge",      "city": "Sukkur",           "region": "sindh_riverine",    "province": "Sindh",       "lat": 27.70, "lon": 68.86, "elevation_m": 67,  "is_coastal": 0, "climate_zone": "arid_extreme",       "signal_quality": "good",   "distance_km": 5,  "price_index": 0.98, "personnel_count": 36, "local_staples": "Sindhi biryani, rice, wheat, milk tea", "avg_temp_dec": 19, "humidity_dec": 46},
    {"id": "S16", "name": "DES Kala Bagh Bridge",              "short_name": "Kala Bagh",          "city": "Mianwali",         "region": "punjab_plains",     "province": "Punjab",      "lat": 32.96, "lon": 71.55, "elevation_m": 212, "is_coastal": 0, "climate_zone": "riverine_warm",      "signal_quality": "weak",   "distance_km": 11, "price_index": 0.96, "personnel_count": 30, "local_staples": "Atta, daal, mutton, milk tea", "avg_temp_dec": 15, "humidity_dec": 49},
    {"id": "S19", "name": "DES Sukkur Barrage",                "short_name": "Sukkur Barrage",     "city": "Sukkur",           "region": "sindh_riverine",    "province": "Sindh",       "lat": 27.69, "lon": 68.85, "elevation_m": 66,  "is_coastal": 0, "climate_zone": "arid_extreme",       "signal_quality": "remote", "distance_km": 28, "price_index": 1.15, "personnel_count": 42, "local_staples": "Rice, wheat, riverine daal, milk tea", "avg_temp_dec": 19, "humidity_dec": 47},
    {"id": "S20", "name": "DES Thakot Battagram",              "short_name": "Thakot Battagram",   "city": "Battagram",        "region": "northern_mountain", "province": "KP",          "lat": 34.78, "lon": 72.93, "elevation_m": 1120,"is_coastal": 0, "climate_zone": "cold_alpine",        "signal_quality": "good",   "distance_km": 3,  "price_index": 1.00, "personnel_count": 34, "local_staples": "Maize, atta, rajma, beef, milk tea", "avg_temp_dec": 9,  "humidity_dec": 58},
    {"id": "S23", "name": "DES Qazi Ahmed-Amiri Bridge",       "short_name": "Qazi Ahmed",         "city": "Nawabshah",        "region": "sindh_riverine",    "province": "Sindh",       "lat": 26.28, "lon": 68.11, "elevation_m": 34,  "is_coastal": 0, "climate_zone": "arid_extreme",       "signal_quality": "remote", "distance_km": 60, "price_index": 1.33, "personnel_count": 28, "local_staples": "Rice, atta, lentils, milk tea", "avg_temp_dec": 20, "humidity_dec": 45},
    {"id": "S24", "name": "DES Kotri Bridge",                  "short_name": "Kotri Bridge",       "city": "Jamshoro",         "region": "sindh_riverine",    "province": "Sindh",       "lat": 25.36, "lon": 68.31, "elevation_m": 20,  "is_coastal": 0, "climate_zone": "riverine_warm",      "signal_quality": "weak",   "distance_km": 18, "price_index": 1.28, "personnel_count": 34, "local_staples": "Sindhi biryani, rice, moong, milk tea", "avg_temp_dec": 21, "humidity_dec": 55},
    {"id": "S25", "name": "DES Sukkar-Multan M5, Motorway",    "short_name": "M5 Motorway",        "city": "Sukkur",           "region": "sindh_riverine",    "province": "Sindh",       "lat": 27.95, "lon": 69.25, "elevation_m": 78,  "is_coastal": 0, "climate_zone": "arid_extreme",       "signal_quality": "remote", "distance_km": 45, "price_index": 1.38, "personnel_count": 26, "local_staples": "Atta, rice, daal, chicken, milk tea", "avg_temp_dec": 19, "humidity_dec": 44},
    {"id": "S26", "name": "DES Hub-Maochko",                   "short_name": "Hub-Maochko",        "city": "Hub",              "region": "balochistan_arid",  "province": "Balochistan", "lat": 24.91, "lon": 66.88, "elevation_m": 45,  "is_coastal": 1, "climate_zone": "coastal_humid",      "signal_quality": "weak",   "distance_km": 12, "price_index": 1.20, "personnel_count": 32, "local_staples": "Rice, coastal fish, daal, milk tea", "avg_temp_dec": 22, "humidity_dec": 66},
    {"id": "S27", "name": "DES Sehwan (Bhan Saeedabad-MES)",   "short_name": "Bhan Saeedabad",     "city": "Sehwan",           "region": "sindh_riverine",    "province": "Sindh",       "lat": 26.47, "lon": 67.68, "elevation_m": 46,  "is_coastal": 0, "climate_zone": "arid_extreme",       "signal_quality": "weak",   "distance_km": 10, "price_index": 1.15, "personnel_count": 30, "local_staples": "Wheat, daal, chicken, milk tea", "avg_temp_dec": 20, "humidity_dec": 46},
    {"id": "S28", "name": "DES HUB Bypass Road",               "short_name": "Hub Bypass",         "city": "Hub",              "region": "balochistan_arid",  "province": "Balochistan", "lat": 25.06, "lon": 66.91, "elevation_m": 38,  "is_coastal": 1, "climate_zone": "coastal_humid",      "signal_quality": "good",   "distance_km": 5,  "price_index": 1.10, "personnel_count": 32, "local_staples": "Fish curry, rice, lentils, milk tea", "avg_temp_dec": 22, "humidity_dec": 65},
    {"id": "S29", "name": "DES Hamdard",                       "short_name": "DES Hamdard",        "city": "Karachi",          "region": "sindh_coastal",     "province": "Sindh",       "lat": 25.09, "lon": 67.01, "elevation_m": 24,  "is_coastal": 1, "climate_zone": "coastal_humid",      "signal_quality": "good",   "distance_km": 3,  "price_index": 1.00, "personnel_count": 34, "local_staples": "Rice, coastal fish, chicken, milk tea", "avg_temp_dec": 23, "humidity_dec": 63},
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
          opening_cash_balance REAL NOT NULL DEFAULT 14500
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
          week_start TEXT, note TEXT, status TEXT NOT NULL DEFAULT 'scheduled',
          scheduled_by TEXT NOT NULL, completed_by TEXT, completed_at TEXT, findings_summary TEXT,
          created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS audit_findings (
          id INTEGER PRIMARY KEY AUTOINCREMENT, station_id TEXT NOT NULL, week_start TEXT,
          source_type TEXT, finding TEXT NOT NULL, severity TEXT NOT NULL,
          responsible_person TEXT NOT NULL, deadline TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'open',
          created_by TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
          resolved_by TEXT, resolved_at TEXT, resolution_note TEXT
        );
        CREATE TABLE IF NOT EXISTS sync_logs (
          id INTEGER PRIMARY KEY AUTOINCREMENT, local_uuid TEXT NOT NULL, station_id TEXT NOT NULL,
          record_type TEXT NOT NULL, payload_json TEXT NOT NULL, device_id TEXT NOT NULL,
          entered_by TEXT NOT NULL, entered_at TEXT NOT NULL, received_at TEXT NOT NULL,
          signal_quality TEXT NOT NULL, delay_hours REAL NOT NULL, is_late INTEGER NOT NULL DEFAULT 0,
          is_future_clock INTEGER NOT NULL DEFAULT 0, is_conflict INTEGER NOT NULL DEFAULT 0,
          conflict_note TEXT, status TEXT NOT NULL, resolved_by TEXT, resolved_at TEXT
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
    non_des = conn.execute("SELECT COUNT(*) FROM stations WHERE name NOT LIKE 'DES%'").fetchone()[0]
    if count == 0 or non_des > 0:
        if non_des > 0:
            for tbl in (
                "audit_trail", "station_reports", "audit_findings", "audit_visits",
                "sync_logs", "sunday_counts", "meal_feedback", "photo_registry",
                "stock_usage_logs", "meal_logs", "weekly_menus", "waste_logs",
                "ration_deliveries", "fund_releases", "purchases",
                "attendance_corrections", "attendance_locks", "attendance_records",
                "suppliers", "stock_baseline", "personnel", "dishes", "food_items",
                "users", "stations",
            ):
                conn.execute(f"DELETE FROM {tbl}")
        _seed(conn)
    conn.commit()


def _seed(conn: sqlite3.Connection) -> None:
    first_names = ["Kashif", "Zeeshan", "Imran", "Qasim", "Hamza", "Usman", "Tariq", "Faisal", "Zain", "Naveed", "Sajid", "Kamran", "Danish", "Adnan", "Rizwan", "Waqas", "Salman", "Asif", "Noman", "Shahid", "Arslan", "Hammad", "Sana", "Hira", "Nadia", "Rehan", "Farhan", "Aamir"]
    last_names = ["Mehmood", "Akram", "Raza", "Malik", "Awan", "Abbasi", "Bhatti", "Qureshi", "Farooq", "Siddiqui", "Anwar", "Mirza", "Niazi", "Yousuf", "Baloch", "Afridi", "Soomro", "Saeed", "Iqbal", "Chaudhry"]

    for si, s in enumerate(STATIONS_DATA):
        # Realistic prior-week carry-forward working cash float (~Rs 9,500–24,000 per station)
        if s["id"] == "S11":
            base_cash = 14400.0
        elif s["id"] in ("S10", "S19", "S23", "S25"):
            base_cash = float(round(s["personnel_count"] * 480 + (si % 3) * 1500, -2))
        else:
            base_cash = float(round(s["personnel_count"] * 340 + (si % 5) * 1100, -2))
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

    # Exact full employee rosters matching stations.personnel_count across 23 DES stations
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

    # Baseline stock (opening balance on Mon 2026-12-21): realistic 4.5-7 days bulk cover,
    # 2.5-4 days fresh/protein/dairy cover (NOT 14-16 days bloated warehouse stock).
    # Intentional low/amber items at S11, S19, S26, S10 so low-stock warnings remain active.
    bulk_ids = {f["id"] for f in FOOD_ITEMS if f["is_bulk_ration"]}
    fresh_ids = {"vegetables", "potatoes", "onions", "milk", "yogurt", "eggs"}
    for si, s in enumerate(STATIONS_DATA):
        hc = s["personnel_count"]
        for f in FOOD_ITEMS:
            fid = f["id"]
            if fid in ("sugar", "tea", "spices"):
                days = 6.2 + (si % 3) * 0.5
            elif fid == "chana":
                days = 10.5 + (si % 2) * 0.8
            elif fid in ("fish", "mutton"):
                days = 4.6 + (si % 2) * 0.5
            elif fid in bulk_ids:
                days = 4.6 + (si % 3) * 0.5
            elif fid in fresh_ids:
                days = 2.6 + (si % 3) * 0.4
            else:
                days = 3.2 + (si % 3) * 0.4
            qty = round(hc * f["daily_norm_per_person"] * days, 1)
            if s["id"] == "S11":
                overrides = {
                    "flour": 78.0, "rice": 26.0, "lentils": 7.0, "oil": 11.5, "sugar": 10.5,
                    "tea": 2.4, "chicken": 10.5, "beef": 5.5, "mutton": 4.8, "vegetables": 16.0,
                    "potatoes": 8.0, "onions": 11.0, "milk": 12.0, "yogurt": 8.0, "chana": 16.0,
                    "eggs": 10.5, "spices": 2.8, "fish": 3.5,
                }
                if fid in overrides:
                    qty = overrides[fid]
            elif s["id"] == "S19" and fid == "flour":
                qty = round(hc * f["daily_norm_per_person"] * 1.4, 1)
            elif s["id"] == "S26" and fid == "oil":
                qty = round(hc * f["daily_norm_per_person"] * 1.2, 1)
            elif s["id"] == "S10" and fid == "rice":
                qty = round(hc * f["daily_norm_per_person"] * 2.1, 1)
            elif s["id"] == "S04" and fid == "fish":
                qty = round(hc * f["daily_norm_per_person"] * 2.0, 1)
            conn.execute("INSERT INTO stock_baseline VALUES (?,?,?)", (s["id"], fid, qty))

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

    # COMPLETE 1-WEEK ATTENDANCE (ALL 7 DAYS: Mon 2026-12-21 .. Sun 2026-12-27 across ALL 23 DES stations)
    # Current week (2026-12-28 .. 2027-01-03) starts fresh for live entry!
    WEEK_START = "2026-12-21"
    WEEK_END = "2026-12-27"
    WEEK_DATES = [add_days(WEEK_START, i) for i in range(7)]
    att_batch: list[tuple] = []
    lock_batch: list[tuple] = []
    daily_present_map: dict[tuple[str, str], int] = {}
    people_by_station: dict[str, list[str]] = {}
    for row in conn.execute("SELECT id, station_id FROM personnel ORDER BY station_id, id").fetchall():
        people_by_station.setdefault(row["station_id"], []).append(row["id"])

    for d_idx, dt_str in enumerate(WEEK_DATES):
        for si, s in enumerate(STATIONS_DATA):
            actor = "SI Kashif Mehmood" if s["id"] == "S11" else f"SI {s['short_name']}"
            dev = f"DEV-{s['id']}-01"
            present_cnt = 0
            for pi, pid in enumerate(people_by_station.get(s["id"], [])):
                status = "Present"
                app_no = None
                if pi == 1 and d_idx in (4, 5):  # Fri-Sat On leave
                    status, app_no = "On leave", f"APR-{4410+si}"
                elif pi == 2 and d_idx == 3:     # Thu R&R
                    status, app_no = "R&R", f"APR-{5120+si}"
                elif pi == 3 and d_idx == 5 and si % 3 == 0:  # Sat Temporary duty (counted)
                    status, app_no = "Temporary duty", f"TD-{2100+si}"
                elif pi == 4 and d_idx == 6 and si % 4 == 0:  # Sun On leave
                    status, app_no = "On leave", f"APR-{6200+si}"
                if status in ("Present", "Temporary duty"):
                    present_cnt += 1
                att_batch.append((s["id"], dt_str, pid, status, app_no, actor, dev, f"{dt_str}T07:45:00Z"))
            daily_present_map[(s["id"], dt_str)] = present_cnt
            lock_batch.append((s["id"], dt_str, actor, dev, f"{dt_str}T08:05:00Z"))
    conn.executemany(
        "INSERT INTO attendance_records (station_id, date, person_id, status, approval_no, entered_by, device_id, created_at, is_current) VALUES (?,?,?,?,?,?,?,?,1)",
        att_batch,
    )
    conn.executemany("INSERT INTO attendance_locks VALUES (?,?,?,?,?,1)", lock_batch)

    # Attendance corrections within week 2026-12-21 (pending, approved, rejected)
    conn.execute(
        "INSERT INTO attendance_corrections (station_id, date, person_id, person_name, old_status, new_status, approval_no, reason, requested_by, requested_at, status) "
        "VALUES ('S11','2026-12-26','S11-P02','Zeeshan Akram','Present','On leave','APR-7781','On approved leave - marked in error','SI Kashif Mehmood','2026-12-26T16:20:00Z','pending')"
    )
    conn.execute(
        "INSERT INTO attendance_corrections (station_id, date, person_id, person_name, old_status, new_status, approval_no, reason, requested_by, requested_at, status, checked_by, checked_at, checker_note) "
        "VALUES ('S14','2026-12-24','S14-P03','Faisal Qureshi','Absent','Temporary duty','TD-3302','Sent to inspection duty','SI Attock G.T.','2026-12-24T13:10:00Z','approved','MIS Officer Sana Tariq','2026-12-24T15:00:00Z','Movement order verified')"
    )
    conn.execute(
        "INSERT INTO attendance_corrections (station_id, date, person_id, person_name, old_status, new_status, approval_no, reason, requested_by, requested_at, status, checked_by, checked_at, checker_note) "
        "VALUES ('S19','2026-12-25','S19-P02','Naveed Soomro','Present','On leave','APR-9114','Paper slip submitted late','SI Sukkur Barrage','2026-12-25T17:40:00Z','rejected','MIS Officer Hamza Awan','2026-12-26T09:15:00Z','Approval signature missing')"
    )

    station_map = {s["id"]: s for s in STATIONS_DATA}
    med_stations = {"S02", "S04", "S07", "S08", "S09", "S16", "S24"}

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

    # Realistic full 1-week purchase baskets (2026-12-21 .. 2026-12-27) across ALL 23 DES stations!
    # Mirrors real Pakistani mess spending:
    # - Compliant stations spend ~81%–93% of weekly AO allocation (split ~52/48 across 2 approved shops)
    # - Cautious/under-spending stations (S03, S05, S14, S20) spend ~68%–76% (drawing down stock buffer)
    # - Flagged High stations (S10, S19, S23, S25) overspend ~102%–112% due to >25% overpriced/repeated bills
    # - Flagged stations keep single-shop concentration (>75%), no-bill share (>15%), and duplicate invoices
    food_std = {f["id"]: float(f["standard_price"]) for f in FOOD_ITEMS}
    under_spend_stations = {"S03", "S05", "S14", "S20"}

    for si, s in enumerate(STATIONS_DATA):
        sid = s["id"]
        shops = shop_ids[sid]
        s1, s2 = shops[0], shops[1]
        pi = float(s["price_index"])
        hc = int(s["personnel_count"])

        # Estimate weekly station AO allocation (person_days * DAILY_MESS_RATE)
        pd_est = hc * 7 - 3
        alloc_est = pd_est * DAILY_MESS_RATE

        # Scale multiplier per station profile so spend ratios show natural real-world variance
        if sid in under_spend_stations:
            qty_scale = 0.72 + (si % 3) * 0.03
        elif sid == "S11":
            qty_scale = 0.96
        elif sid in ("S10", "S19", "S23", "S25"):
            qty_scale = 1.00
        elif sid == "S26":
            qty_scale = 0.95
        elif sid in med_stations:
            qty_scale = 0.90 + (si % 3) * 0.03
        else:
            qty_scale = 0.87 + (si % 4) * 0.03

        # Base realistic 7-day mess basket at standard prices (scales linearly with headcount)
        # Roughly ~Rs 445/person/day before local price_index -> ~86%-92% of Rs 500/day allocation
        basket_base: list[tuple[str, str, float, str]] = [
            ("2026-12-21", "flour",      round(hc * 1.45, 1), "10:10:00Z"),
            ("2026-12-21", "oil",        round(hc * 0.36, 1), "10:25:00Z"),
            ("2026-12-22", "chicken",    round(hc * 0.78, 1), "10:40:00Z"),
            ("2026-12-22", "vegetables", round(hc * 0.65, 1), "11:15:00Z"),
            ("2026-12-22", "onions",     round(hc * 0.55, 1), "11:30:00Z"),
            ("2026-12-23", "rice",       round(hc * 0.62, 1), "10:05:00Z"),
            ("2026-12-23", "lentils",    round(hc * 0.28, 1), "10:35:00Z"),
            ("2026-12-23", "chana",      round(hc * 0.28, 1), "10:50:00Z"),
            ("2026-12-24", "beef",       round(hc * 0.34, 1), "09:50:00Z"),
            ("2026-12-24", "eggs",       round(hc * 0.50, 1), "10:15:00Z"),
            ("2026-12-24", "potatoes",   round(hc * 0.35, 1), "11:05:00Z"),
            ("2026-12-25", "mutton",     round(hc * 0.14, 1), "09:40:00Z"),
            ("2026-12-25", "spices",     round(hc * 0.04, 2), "11:20:00Z"),
            ("2026-12-26", "milk",       round(hc * 0.62, 1), "08:30:00Z"),
            ("2026-12-26", "yogurt",     round(hc * 0.38, 1), "08:45:00Z"),
            ("2026-12-27", "sugar",      round(hc * 0.14, 1), "09:30:00Z"),
            ("2026-12-27", "tea",        round(hc * 0.03, 2), "09:45:00Z"),
        ]

        # Select realistic weekly items for each station (including sugar/tea pantry refills)
        kept_items = [
            "flour", "oil", "chicken", "vegetables", "onions",
            "rice", "lentils", "beef", "eggs", "potatoes",
            "milk", "yogurt", "sugar", "tea",
        ]
        if si % 2 == 0:
            kept_items.append("mutton")
        else:
            kept_items.append("chana")
        if sid in ("S11", "S14", "S20", "S28"):
            kept_items.append("spices")

        basket = [row for row in basket_base if row[1] in kept_items]
        # Base cost of the selected basket at station's local price_index
        est_cost = sum(q * food_std[iid] * pi for _, iid, q, _ in basket)
        target_ratio = {
            "S19": 1.05, "S25": 1.06, "S10": 1.04, "S23": 1.05,
            "S26": 0.99, "S11": 0.88,
            "S02": 0.89, "S08": 0.90, "S09": 0.91, "S24": 0.90,
        }.get(sid, qty_scale)
        norm_factor = ((alloc_est * target_ratio) / est_cost) if est_cost > 0 else 1.0
        if sid in ("S23", "S25"):
            norm_factor *= 0.72
        elif sid in ("S10", "S19"):
            norm_factor *= 0.78
        elif sid == "S26":
            norm_factor *= 0.82
        elif sid in ("S02", "S08", "S09", "S24"):
            norm_factor *= 0.92

        for b_idx, (dt_str, iid, q_raw, tm) in enumerate(basket):
            usual_p = round(food_std[iid] * pi, 2)
            # Keep qty physically sensible (never below actual menu draw for proteins/staples)
            qty = round(max(1.0, q_raw * norm_factor), 1)
            unit_p = round(usual_p * (0.985 + (b_idx % 3) * 0.015), 2)
            proof_type = "printed" if b_idx % 3 != 1 else "handwritten"
            bill_no = (f"R-{4000+si*20+b_idx}" if proof_type == "printed" else f"HW-{5000+si*20+b_idx}")
            voucher_no = None
            weak_proof = 0
            repeated = 0
            no_bill_reason = None
            second_checker = None
            # Clean stations alternate suppliers evenly (~52/48) to stay below 70% single-shop limit
            sup_id = s1 if b_idx % 2 == 0 else s2

            # Intentional anomalies on HIGH stations (preserve exact warning checks!)
            if sid == "S19":
                sup_id = s1 if b_idx < 10 else s2  # >80% single-shop
                if iid in ("chicken", "oil", "vegetables", "beef"):
                    unit_p = round(usual_p * 1.34, 2)  # >25% overpriced
                if iid == "oil":
                    repeated = 1
                if iid in ("chicken", "vegetables", "potatoes"):
                    proof_type, bill_no, voucher_no, weak_proof = "no_bill", None, f"VCH-S19-{b_idx:02d}", 1
                    no_bill_reason = "Remote mandi vendor had no receipt book"
                    second_checker = "MIS Officer S19" if b_idx % 2 == 0 else "Account Officer S19"
            elif sid == "S25":
                sup_id = s1 if b_idx < 11 else s2  # >85% single-shop
                if iid in ("chicken", "beef", "vegetables", "oil"):
                    unit_p = round(usual_p * 1.35, 2)
                if iid == "chicken":
                    repeated = 1
                if iid in ("vegetables", "onions", "eggs"):
                    proof_type, bill_no, voucher_no, weak_proof = "no_bill", None, f"VCH-S25-{b_idx:02d}", 1
                    no_bill_reason = "Motorway stall no printed receipt"
                    second_checker = "MIS Officer S25"
            elif sid == "S10":
                sup_id = s1 if b_idx < 10 else s2  # >80% single-shop
                if iid in ("chicken", "rice", "beef", "oil"):
                    unit_p = round(usual_p * 1.34, 2)
                if iid == "rice":
                    repeated = 1
                if iid in ("potatoes", "onions"):
                    proof_type, bill_no, voucher_no, weak_proof = "no_bill", None, f"VCH-S10-{b_idx:02d}", 1
                    no_bill_reason = "Village trader cash slip missing"
                    second_checker = "Account Officer S10"
            elif sid == "S26":
                sup_id = s1 if b_idx < 10 else s2  # >80% single-shop
                if iid in ("chicken", "oil", "vegetables", "fish"):
                    unit_p = round(usual_p * 1.33, 2)
                if iid in ("chicken", "oil", "vegetables"):
                    proof_type, bill_no, voucher_no, weak_proof = "no_bill", None, f"VCH-S26-{b_idx:02d}", 1
                    no_bill_reason = "Market outage — vendor out of bill books"
                    second_checker = "MIS Officer S26" if b_idx % 2 == 0 else "Account Officer S26"
            elif sid == "S23":
                sup_id = s1 if b_idx < 10 else s2  # >80% single-shop
                if iid in ("beef", "oil", "chicken"):
                    unit_p = round(usual_p * 1.33, 2)
                if iid == "beef":
                    repeated = 1
                if iid in ("oil", "vegetables", "potatoes"):
                    proof_type, bill_no, voucher_no, weak_proof = "no_bill", None, f"VCH-S23-{b_idx:02d}", 1
                    no_bill_reason = "Emergency bridge purchase without bill"
                    second_checker = "MIS Officer S23"
            elif sid in med_stations:
                if sid in ("S08", "S09", "S24", "S02") and iid in ("chicken", "oil"):
                    unit_p = round(usual_p * 1.30, 2)
                if sid in ("S04", "S07", "S16") and iid in ("vegetables", "potatoes", "onions"):
                    proof_type, bill_no, voucher_no, weak_proof = "no_bill", None, f"VCH-{sid}-{b_idx:02d}", 1
                    no_bill_reason = "Local shop had no receipt pad"
                    second_checker = f"MIS Officer {sid}"
                if sid in ("S09", "S24") and b_idx < 9:
                    sup_id = s1

            # Realistic small rounding for printed/handwritten bills
            add_purchase(
                sid, dt_str, iid, sup_id, qty, unit_p, usual_p,
                proof_type, bill_no, weak_proof, repeated,
                no_bill_reason=no_bill_reason, second_checker=second_checker,
                voucher_no=voucher_no, tm=tm,
            )

        # Add one explicit duplicate-bill invoice on repeat-bill flagged stations so the audit trail
        # clearly shows the back-to-back repeated invoice pair
        if sid in ("S19", "S25", "S10", "S23"):
            dup_spec = {
                "S19": ("2026-12-24", "oil", 10.0, "R-1902"),
                "S25": ("2026-12-23", "chicken", 12.0, "R-2502"),
                "S10": ("2026-12-24", "rice", 14.0, "HW-1005"),
                "S23": ("2026-12-23", "beef", 8.0, "R-2302"),
            }
            d_dt, d_iid, d_qty, d_bill = dup_spec[sid]
            d_usual = round(food_std[d_iid] * pi, 2)
            add_purchase(
                sid, d_dt, d_iid, s1, d_qty, round(d_usual * 1.34, 2), d_usual,
                "printed" if d_bill.startswith("R-") else "handwritten",
                d_bill, 0, 1, tm="11:45:00Z",
            )

    # Fund releases for ALL 23 DES stations (week 2026-12-21) computed DIRECTLY from exact saved attendance!
    # Reconciles balance_carried_out = opening_cash + released_amount - total_week_purchases to the rupee.
    for si, s in enumerate(STATIONS_DATA):
        sid = s["id"]
        att_rows = conn.execute(
            "SELECT status FROM attendance_records WHERE station_id = ? AND date BETWEEN ? AND ? AND is_current = 1",
            (sid, WEEK_START, WEEK_END),
        ).fetchall()
        pd = sum(1 for a in att_rows if a["status"] in ("Present", "Temporary duty"))
        excl = len(att_rows) - pd
        amt = pd * DAILY_MESS_RATE
        opening_cash = float(conn.execute("SELECT opening_cash_balance FROM stations WHERE id = ?", (sid,)).fetchone()[0])
        wk_spent = float(conn.execute("SELECT COALESCE(SUM(total_amount),0) FROM purchases WHERE station_id = ? AND date BETWEEN ? AND ?", (sid, WEEK_START, WEEK_END)).fetchone()[0])
        carried_out = round(opening_cash + amt - wk_spent, 2)
        conn.execute(
            "INSERT INTO fund_releases (station_id, week_start, person_days, excluded_days, daily_rate, suggested_amount, released_amount, approved_by, approved_at, balance_carried_in, balance_carried_out) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (sid, WEEK_START, pd, excl, DAILY_MESS_RATE, amt, amt, "Account Officer Salman Qureshi", "2026-12-21T10:15:00Z", opening_cash, carried_out),
        )

    # Bulk ration deliveries for ALL 23 DES stations (2 realistic depot dispatches per station, sized
    # to cover ~3–4 days of staple draw; preserves all 7 flagged >1% shortages)
    shortage_overrides = {
        "S08": ("flour", 60.0, 58.1),    # 3.2% short
        "S10": ("flour", 60.0, 57.1),    # 4.8% short
        "S16": ("oil", 14.0, 13.58),     # 3.0% short
        "S19": ("flour", 65.0, 60.2),    # 7.4% short (HIGH)
        "S23": ("rice", 24.0, 23.28),    # 3.0% short
        "S25": ("flour", 50.0, 47.9),    # 4.2% short
        "S26": ("oil", 15.0, 14.07),     # 6.2% short (HIGH)
    }
    second_bulk_cycle = ["rice", "oil", "lentils", "sugar"]
    for si, s in enumerate(STATIONS_DATA):
        sid = s["id"]
        dt_str = add_days(WEEK_START, 1 + (si % 3))
        c1 = "SI Imran Raza (S11-P05)" if sid == "S11" else f"SI {s['short_name']}"
        c2 = "MIS Officer Hamza Awan (S11-P06)" if sid == "S11" else (f"MIS Officer {s['short_name']}" if si % 2 == 0 else f"Account Officer {s['short_name']}")
        st_name = "SI Kashif Mehmood" if sid == "S11" else f"SI {s['short_name']}"
        hc = s["personnel_count"]

        if sid in shortage_overrides:
            iid, sent, weighed = shortage_overrides[sid]
        else:
            iid = "flour"
            sent = float(max(30, round(hc * 1.4)))
            weighed = round(sent - (0.2 if si % 2 == 0 else 0.1), 1)
        diff = round(sent - weighed, 2)
        pct = round((diff / sent) * 100, 2) if sent > 0 else 0.0
        flag = 1 if pct > 1.0 else 0
        conn.execute(
            "INSERT INTO ration_deliveries (station_id,date,item_id,qty_sent,qty_weighed,shortage_qty,shortage_pct,is_shortage_flag,checker_1,checker_2,entered_by,device_id,created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (sid, dt_str, iid, sent, weighed, diff, pct, flag, c1, c2, st_name, f"DEV-{sid}-01", f"{dt_str}T11:00:00Z"),
        )

        # Second dry-ration depot dispatch on Wed/Thu so every station tracks realistic bulk replenishment
        iid2 = second_bulk_cycle[si % len(second_bulk_cycle)]
        if sid in shortage_overrides and shortage_overrides[sid][0] == iid2:
            iid2 = "lentils" if iid2 != "lentils" else "sugar"
        per_head_2 = {"rice": 0.45, "oil": 0.22, "lentils": 0.22, "sugar": 0.09}[iid2]
        sent2 = round(max(2.5, hc * per_head_2), 1)
        weighed2 = round(sent2 - 0.1, 1)
        diff2 = round(sent2 - weighed2, 2)
        pct2 = round((diff2 / sent2) * 100, 2) if sent2 > 0 else 0.0
        dt_str2 = add_days(WEEK_START, 3 + (si % 2))
        conn.execute(
            "INSERT INTO ration_deliveries (station_id,date,item_id,qty_sent,qty_weighed,shortage_qty,shortage_pct,is_shortage_flag,checker_1,checker_2,entered_by,device_id,created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (sid, dt_str2, iid2, sent2, weighed2, diff2, pct2, 0, c1, c2, st_name, f"DEV-{sid}-01", f"{dt_str2}T11:30:00Z"),
        )

    # Waste logs (within week 2026-12-21..2026-12-27)
    waste_seed = [
        ("S11", "2026-12-24", "vegetables", 1.8, "Trimming & wilted greens", "Sepoy Zeeshan Akram"),
        ("S19", "2026-12-23", "flour", 6.5, "Moisture damage in store room", "SI Sukkur Barrage"),
        ("S10", "2026-12-25", "rice", 3.2, "Spillage during delivery transfer", "SI Chashma Bridge"),
        ("S25", "2026-12-24", "vegetables", 2.0, "Heat spoilage", "SI Sukkar-Multan M5"),
        ("S26", "2026-12-26", "potatoes", 3.0, "Bruised sacks on arrival", "SI Hub-Maochko"),
    ]
    for sid, dt_str, iid, qty, reason, actor in waste_seed:
        conn.execute(
            "INSERT INTO waste_logs (station_id,date,item_id,qty,reason,entered_by,created_at) VALUES (?,?,?,?,?,?,?)",
            (sid, dt_str, iid, qty, reason, actor, f"{dt_str}T17:15:00Z"),
        )

    # HQ-approved weekly menus for ALL 23 DES stations (week 2026-12-21; milk tea only, desi breakfasts, daily meat)
    std_plan = {
        "Mon": {"breakfast": DISH_CATALOGUE[0], "lunch": DISH_CATALOGUE[12], "dinner": DISH_CATALOGUE[26]},
        "Tue": {"breakfast": DISH_CATALOGUE[1], "lunch": DISH_CATALOGUE[14], "dinner": DISH_CATALOGUE[27]},
        "Wed": {"breakfast": DISH_CATALOGUE[2], "lunch": DISH_CATALOGUE[13], "dinner": DISH_CATALOGUE[28]},
        "Thu": {"breakfast": DISH_CATALOGUE[3], "lunch": DISH_CATALOGUE[25], "dinner": DISH_CATALOGUE[29]},
        "Fri": {"breakfast": DISH_CATALOGUE[7], "lunch": DISH_CATALOGUE[19], "dinner": DISH_CATALOGUE[36]},
        "Sat": {"breakfast": DISH_CATALOGUE[5], "lunch": DISH_CATALOGUE[18], "dinner": DISH_CATALOGUE[30]},
        "Sun": {"breakfast": DISH_CATALOGUE[4], "lunch": DISH_CATALOGUE[21], "dinner": DISH_CATALOGUE[35]},
    }
    DAY_KEYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    for s in STATIONS_DATA:
        sid = s["id"]
        conn.execute(
            "INSERT INTO weekly_menus (station_id,week_start,status,target_calories,budget_per_day,location_importance,activity_profile,weather_mode,weather_summary_json,plan_json,shopping_list_json,stats_json,created_by,created_at,approved_by,approved_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                sid, WEEK_START, "approved", 2800, 450, "balanced", "standard", "normal",
                json.dumps({"temp_c": s["avg_temp_dec"], "humidity": s["humidity_dec"], "condition": "Clear & Cool", "season": "winter", "source": "climate_profile", "advisory": "Desi winter comfort meals with daily meat and milk tea."}),
                json.dumps(std_plan), json.dumps([]),
                json.dumps({"avg_calories": 2792, "avg_cost": 428, "avg_protein_g": 94, "location_fit_pct": 82, "meat_days_count": 7}),
                "DC Rashid Anwar", "2026-12-21T08:00:00Z", "DC Rashid Anwar", "2026-12-21T09:00:00Z",
            ),
        )

    # COMPLETE 1-WEEK MEAL LOGS (23 DES stations × 7 days × 3 meals = 483 meals) + exact stock_usage_logs!
    # Every meal's people_present matches the EXACT saved attendance for that station & date!
    food_price = {f["id"]: float(f["standard_price"]) for f in FOOD_ITEMS}
    usage_batch: list[tuple] = []
    photo_batch: list[tuple] = []

    for s in STATIONS_DATA:
        sid = s["id"]
        actor = "Sepoy Zeeshan Akram" if sid == "S11" else f"Sepoy {s['short_name']}"
        dev = f"DEV-{sid}-COOK"
        for d_idx, dt_str in enumerate(WEEK_DATES):
            day_key = DAY_KEYS[d_idx]
            hc = daily_present_map[(sid, dt_str)]
            for mt, tm in (("breakfast", "08:30:00Z"), ("lunch", "13:15:00Z"), ("dinner", "20:10:00Z")):
                dish = std_plan[day_key][mt]
                served = hc
                as_planned = 1
                actual_name = dish["name"]
                dev_reason = None
                ph = f"seed-{sid}-{dt_str}-{mt}"
                reused = 0

                # Preserve realistic warning flags across stations
                if sid == "S10" and dt_str == "2026-12-24" and mt == "lunch":
                    ph = "seed-reuse-s10-lunch"
                elif sid == "S10" and dt_str == "2026-12-25" and mt == "lunch":
                    served, as_planned, actual_name, dev_reason = max(1, round(hc * 0.72)), 0, "Daal chana + roti (2)", "Chicken delivery delayed"
                    ph, reused = "seed-reuse-s10-lunch", 1
                elif sid == "S23" and dt_str == "2026-12-24" and mt == "lunch":
                    served, as_planned, actual_name, dev_reason = max(1, round(hc * 0.70)), 0, "Aloo matar + roti (2)", "Local market closed"
                elif sid == "S23" and dt_str == "2026-12-26" and mt == "dinner":
                    served, as_planned, actual_name, dev_reason = max(1, round(hc * 0.76)), 0, "Moong masoor daal + rice", "Cook substituted menu"
                elif sid == "S19" and dt_str == "2026-12-24" and mt == "lunch":
                    served, as_planned, actual_name, dev_reason = max(1, round(hc * 0.75)), 0, "Daal chana + roti (2)", "Flour stock running low"
                elif sid == "S25" and dt_str == "2026-12-24" and mt == "lunch":
                    served, as_planned, actual_name, dev_reason = max(1, round(hc * 0.78)), 0, "Mixed sabzi + roti (2)", "Supplier short"
                elif sid == "S26" and dt_str == "2026-12-25" and mt == "lunch":
                    served, as_planned, actual_name, dev_reason = max(1, round(hc * 0.74)), 0, "Daal mash + roti (2)", "Gas cylinder ran out"
                elif sid in ("S07", "S08", "S24") and dt_str == "2026-12-25" and mt == "lunch":
                    as_planned, actual_name, dev_reason = 0, "Daal chana + roti (2)", "Adjusted due to duty rotation"
                elif mt == "lunch" and d_idx == 5:
                    served = max(1, hc - 1)

                cur = conn.execute(
                    "INSERT INTO meal_logs (station_id,date,meal_type,planned_menu,served_as_planned,actual_menu,deviation_reason,people_served,people_present,photo_hash,photo_reused_flag,entered_by,device_id,created_at) "
                    "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (sid, dt_str, mt, dish["name"], as_planned, actual_name, dev_reason, served, hc, ph, reused, actor, dev, f"{dt_str}T{tm}"),
                )
                ml_id = cur.lastrowid
                for ing in dish["ingredients"]:
                    iid = ing["item_id"]
                    q_used = round(served * float(ing["qty_per_person"]), 2)
                    u_cost = food_price.get(iid, 100.0)
                    usage_batch.append((sid, dt_str, ml_id, iid, q_used, u_cost, round(q_used * u_cost, 2), actual_name, served, f"{dt_str}T{tm}"))
                if not reused:
                    photo_batch.append((ph, sid, f"meal_log:{dt_str}:{mt}", f"{dt_str}T{tm}"))
    conn.executemany(
        "INSERT INTO stock_usage_logs (station_id,date,meal_log_id,item_id,qty_used,unit_cost,total_cost,dish_name,people_served,created_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
        usage_batch,
    )
    conn.executemany("INSERT OR IGNORE INTO photo_registry VALUES (?,?,?,?)", photo_batch)

    # Anonymous feedback across ALL 23 DES stations (ZERO user identifiers!)
    # Low ratings on high-risk stations; S04 intentionally <5 to verify privacy threshold
    fb_overrides = {
        "S19": [2, 2, 3, 2, 1, 2],
        "S25": [2, 1, 2, 3, 2, 2],
        "S10": [2, 3, 2, 2, 3],
        "S26": [3, 2, 2, 2, 3],
        "S08": [3, 2, 3, 2, 2],
        "S04": [4, 3, 4],        # <5 hidden
    }
    fb_batch: list[tuple] = []
    for si, s in enumerate(STATIONS_DATA):
        sid = s["id"]
        if sid in fb_overrides:
            for r in fb_overrides[sid]:
                fb_batch.append((sid, "2026-12-25", "lunch", r))
        else:
            ratings = [4, 5, 4, 4, 5, 5] if si % 2 == 0 else [4, 4, 5, 4, 5]
            for idx_r, r in enumerate(ratings):
                mt = ("breakfast", "lunch", "dinner")[idx_r % 3]
                dt_str = add_days(WEEK_START, 3 + (idx_r % 4))
                fb_batch.append((sid, dt_str, mt, r))
    conn.executemany("INSERT INTO meal_feedback (station_id,date,meal_type,rating) VALUES (?,?,?,?)", fb_batch)

    # Pre-compute actual closing bulk stock value per station so Sunday Counts reconcile cleanly!
    food_items_rows = conn.execute("SELECT * FROM food_items ORDER BY is_bulk_ration DESC, name ASC").fetchall()

    def _calc_station_stock(sid: str, hc: int) -> tuple[list[dict[str, Any]], float, float]:
        b_map = {r["item_id"]: float(r["opening_qty"]) for r in conn.execute("SELECT item_id, opening_qty FROM stock_baseline WHERE station_id=?", (sid,)).fetchall()}
        dl_map = {r["item_id"]: float(r["t"] or 0) for r in conn.execute("SELECT item_id, SUM(qty_weighed) as t FROM ration_deliveries WHERE station_id=? AND date<=? GROUP BY item_id", (sid, WEEK_END)).fetchall()}
        pu_map = {r["item_id"]: float(r["t"] or 0) for r in conn.execute("SELECT item_id, SUM(qty) as t FROM purchases WHERE station_id=? AND date<=? GROUP BY item_id", (sid, WEEK_END)).fetchall()}
        us_map = {r["item_id"]: float(r["t"] or 0) for r in conn.execute("SELECT item_id, SUM(qty_used) as t FROM stock_usage_logs WHERE station_id=? AND date<=? GROUP BY item_id", (sid, WEEK_END)).fetchall()}
        wa_map = {r["item_id"]: float(r["t"] or 0) for r in conn.execute("SELECT item_id, SUM(qty) as t FROM waste_logs WHERE station_id=? AND date<=? GROUP BY item_id", (sid, WEEK_END)).fetchall()}
        snaps = []
        total_sv = 0.0
        bulk_sv = 0.0
        for fi in food_items_rows:
            iid = fi["id"]
            op, dl, pu, us, wa = b_map.get(iid, 0.0), dl_map.get(iid, 0.0), pu_map.get(iid, 0.0), round(us_map.get(iid, 0.0), 2), wa_map.get(iid, 0.0)
            rem = max(0.0, round(op + dl + pu - us - wa, 2))
            need = max(0.1, round(hc * float(fi["daily_norm_per_person"]), 2))
            doc = round(rem / need, 1)
            sv = round(rem * float(fi["standard_price"]), 2)
            total_sv += sv
            if fi["is_bulk_ration"]:
                bulk_sv += sv
            snaps.append({
                "item_id": iid, "name": fi["name"], "unit": fi["unit"], "category": fi["category"],
                "standard_price": float(fi["standard_price"]), "opening_qty": op, "deliveries_qty": dl,
                "purchases_qty": pu, "food_used_qty": us, "waste_qty": wa, "remaining_qty": rem,
                "stock_value": sv, "daily_need": need, "days_of_cover": doc,
                "status": "low" if doc < 2 else ("amber" if doc < 4 else "enough"),
                "label": "Low - reorder now" if doc < 2 else ("Getting low" if doc < 4 else "Enough"),
                "is_bulk_ration": bool(fi["is_bulk_ration"]),
            })
        return snaps, round(total_sv, 2), round(bulk_sv, 2)

    station_stock_cache: dict[str, tuple[list[dict[str, Any]], float, float]] = {}
    for s in STATIONS_DATA:
        station_stock_cache[s["id"]] = _calc_station_stock(s["id"], s["personnel_count"])

    # COMPLETE Sunday counts for ALL 23 DES stations (week 2026-12-21) reconciled to REAL book cash & stock!
    variance_specs = {
        "S19": (5.4, 4.3, 0),
        "S25": (3.8, 2.9, 1),
        "S10": (3.6, 3.1, 1),
        "S26": (4.2, 3.5, 0),
        "S23": (4.9, 5.2, 1),
        "S08": (1.8, 2.4, 0),
    }
    for si, s in enumerate(STATIONS_DATA):
        sid = s["id"]
        rel = conn.execute("SELECT balance_carried_out FROM fund_releases WHERE station_id = ? AND week_start = ?", (sid, WEEK_START)).fetchone()
        book_cash = round(float(rel[0]) if rel else 0.0, 2)
        snaps, _total_sv, bulk_sv = station_stock_cache[sid]
        c_pct, s_pct, on_time = variance_specs.get(sid, (0.2 if si % 2 == 0 else -0.1, 0.3 if si % 3 == 0 else 0.0, 1))
        cash_diff = round(-(book_cash * c_pct / 100.0), 2)
        stock_diff = round(-(bulk_sv * s_pct / 100.0), 2)
        flagged = 1 if (abs(c_pct) > 1.0 or abs(s_pct) > 2.0) else 0
        signed_at = "2026-12-27T21:30:00Z" if on_time == 0 else "2026-12-27T11:45:00Z"
        flour_book = next((x["remaining_qty"] for x in snaps if x["item_id"] == "flour"), 200.0)
        s1_name = "SI Imran Raza (S11-P05)" if sid == "S11" else f"SI {s['short_name']}"
        s2_name = "MIS Officer Hamza Awan (S11-P06)" if sid == "S11" else f"MIS Officer {s['short_name']}"
        conn.execute(
            "INSERT INTO sunday_counts (station_id,week_start,book_cash,counted_cash,cash_diff,cash_diff_pct,book_stock_value,counted_stock_value,stock_diff,stock_diff_pct,items_json,signer_1,signer_2,on_time,flagged_to_hq,signed_at) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                sid, WEEK_START, book_cash, round(book_cash + cash_diff, 2), cash_diff, -abs(c_pct) if c_pct else 0.0,
                bulk_sv, round(bulk_sv + stock_diff, 2), stock_diff, -abs(s_pct) if s_pct else 0.0,
                json.dumps([{"item_id": "flour", "book": flour_book, "counted": round(flour_book * (1 - s_pct / 100.0), 1)}]),
                s1_name, s2_name, on_time, flagged, signed_at,
            ),
        )

    # Offline sync logs (flagged pending + flagged resolved by HQ + clean synced)
    sync_seed = [
        ("UUID-S19-01", "S19", "purchase", '{"item":"oil","qty":18}', "DEV-S19-01", "SI Sukkur Barrage", "2026-12-23T06:00:00Z", "2026-12-27T08:30:00Z", "remote", 98.5, 1, 0, 1, "Submitted after locked week cut-off", "flagged", None, None),
        ("UUID-S25-01", "S25", "meal_log", '{"meal":"lunch","served":48}', "DEV-S25-COOK", "Sepoy S25", "2026-12-28T09:00:00Z", "2026-12-27T07:20:00Z", "remote", 0.0, 0, 1, 0, "Device clock set +25h ahead", "flagged", None, None),
        ("UUID-S10-01", "S10", "purchase", '{"item":"rice","qty":35}', "DEV-S10-01", "SI Chashma Bridge", "2026-12-24T05:00:00Z", "2026-12-27T12:00:00Z", "remote", 79.0, 1, 0, 0, "Duplicate ref entered offline | Resolution: Verified single dispatch receipt", "reviewed", "DC Rashid Anwar", "2026-12-27T16:10:00Z"),
        ("UUID-S08-01", "S08", "meal_log", '{"meal":"dinner","served":26}', "DEV-S08-COOK", "Sepoy S08", "2026-12-23T19:00:00Z", "2026-12-27T02:00:00Z", "weak", 79.0, 1, 0, 0, "Exceeded 72h weak-signal threshold | Resolution: Confirmed tower outage", "reviewed", "MIS Officer Sana Tariq", "2026-12-27T15:30:00Z"),
        ("UUID-S01-01", "S01", "meal_log", '{"meal":"lunch","served":31}', "DEV-S01-COOK", "Sepoy S01", "2026-12-26T13:15:00Z", "2026-12-26T13:22:00Z", "good", 0.1, 0, 0, 0, None, "synced", None, None),
        ("UUID-S14-01", "S14", "purchase", '{"item":"chicken","qty":12}', "DEV-S14-01", "SI Attock", "2026-12-23T11:20:00Z", "2026-12-23T11:28:00Z", "good", 0.1, 0, 0, 0, None, "synced", None, None),
    ]
    conn.executemany(
        "INSERT INTO sync_logs (local_uuid,station_id,record_type,payload_json,device_id,entered_by,entered_at,received_at,signal_quality,delay_hours,is_late,is_future_clock,is_conflict,conflict_note,status,resolved_by,resolved_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        sync_seed,
    )

    # Inspector visits (completed inside week 2026-12-21 + scheduled follow-ups in current week 2026-12-28!)
    conn.executemany(
        "INSERT INTO audit_visits (station_id,visit_date,week_start,note,status,scheduled_by,completed_by,completed_at,findings_summary,created_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
        [
            ("S14", "2026-12-23", WEEK_START, "Routine DES stock & bill check", "completed", "DC Rashid Anwar", "MIS Officer Sana Tariq", "2026-12-23T15:00:00Z", "Cash/stock balanced; minor receipt date formatting closed on spot.", "2026-12-21T09:00:00Z"),
            ("S04", "2026-12-24", WEEK_START, "Coastal fish supplier & menu audit", "completed", "DC Rashid Anwar", "MIS Officer Sana Tariq", "2026-12-24T17:10:00Z", "All printed bills verified; cold storage temperature compliant.", "2026-12-22T09:00:00Z"),
            ("S08", "2026-12-26", WEEK_START, "Verify flour weighing replacement sack", "completed", "DC Rashid Anwar", "MIS Officer Sana Tariq", "2026-12-26T16:30:00Z", "Replacement 1.9 kg flour weighed & signed by two checkers.", "2026-12-24T08:00:00Z"),
            ("S19", "2026-12-29", "2026-12-28", "Verify 7.4% flour weighing shortage & cash variance", "scheduled", "DC Rashid Anwar", None, None, None, "2026-12-27T09:10:00Z"),
            ("S25", "2026-12-30", "2026-12-28", "Inspect duplicate chicken bills & single-shop spend", "scheduled", "DC Rashid Anwar", None, None, None, "2026-12-27T09:20:00Z"),
            ("S10", "2026-12-31", "2026-12-28", "Check reused meal photo & overpriced rice bills", "scheduled", "DC Rashid Anwar", None, None, None, "2026-12-27T09:30:00Z"),
        ],
    )

    # Audit findings: flags raised AND solved/closed by HQ + open/overdue findings being tracked
    conn.executemany(
        "INSERT INTO audit_findings (station_id,week_start,source_type,finding,severity,responsible_person,deadline,status,created_by,created_at,updated_at,resolved_by,resolved_at,resolution_note) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        [
            ("S19", WEEK_START, "ration_shortage", "Flour delivery weighed 7.4% below delivery note without supplier credit note", "high", "SI Sukkur Barrage", "2026-12-31", "open", "MIS Officer Sana Tariq", "2026-12-23T15:00:00Z", "2026-12-23T15:00:00Z", None, None, None),
            ("S25", WEEK_START, "repeated_bill", "Repeated chicken invoices R-4482/R-2502 from same supplier 35% above usual price", "high", "SI Sukkar-Multan M5", "2026-12-26", "overdue", "MIS Officer Sana Tariq", "2026-12-24T11:30:00Z", "2026-12-27T08:00:00Z", None, None, None),
            ("S10", WEEK_START, "photo_reuse", "Reused lunch meal photo fingerprint detected between Dec 24 and Dec 25", "high", "SI Chashma Bridge", "2027-01-02", "open", "MIS Officer Sana Tariq", "2026-12-26T10:00:00Z", "2026-12-26T10:00:00Z", None, None, None),
            ("S26", WEEK_START, "no_bill_voucher", "3 of 15 purchases lacked printed bills (20% weak-proof vouchers)", "medium", "SI Hub-Maochko", "2026-12-25", "overdue", "MIS Officer Sana Tariq", "2026-12-23T16:00:00Z", "2026-12-27T08:00:00Z", None, None, None),
            ("S23", WEEK_START, "report_flag", "Sunday cash variance 4.9% and stock variance 5.2% flagged in weekly report", "high", "SI Qazi Ahmed", "2027-01-03", "open", "DC Rashid Anwar", "2026-12-27T15:10:00Z", "2026-12-27T15:10:00Z", None, None, None),
            ("S14", WEEK_START, "inspection", "Minor handwritten receipt date formatting needed correction on filing", "low", "SI Attock G.T.", "2026-12-24", "closed", "MIS Officer Sana Tariq", "2026-12-22T14:00:00Z", "2026-12-24T09:00:00Z", "DC Rashid Anwar", "2026-12-24T09:00:00Z", "Corrected receipt scan verified and filed."),
            ("S04", WEEK_START, "inspection", "Fish purchase invoice missing cold-chain delivery time stamp", "low", "SI Hub Mygarhi", "2026-12-25", "closed", "MIS Officer Sana Tariq", "2026-12-23T11:00:00Z", "2026-12-24T17:30:00Z", "DC Rashid Anwar", "2026-12-24T17:30:00Z", "Vendor provided signed delivery timestamp; closed."),
            ("S08", WEEK_START, "ration_shortage", "Flour weighing 3.2% short on Dec 23 delivery", "medium", "SI DIK-Hakla M-14", "2026-12-27", "closed", "MIS Officer Sana Tariq", "2026-12-23T14:30:00Z", "2026-12-27T14:00:00Z", "DC Rashid Anwar", "2026-12-27T14:00:00Z", "Replacement 1.9 kg flour weighed & signed by two checkers."),
        ],
    )

    # COMPLETE Weekly Station Reports for ALL 23 DES stations (week 2026-12-21)
    # Realistic status mix: approved (16), submitted (3), returned (2), audit_flagged (2)
    report_status_map = {
        "S19": ("audit_flagged", "MIS Officer Sana Tariq", "2026-12-27T14:20:00Z", "Flagged: 7.4% flour shortage, duplicate oil bill, overspend vs release, and 5.4% cash diff."),
        "S23": ("audit_flagged", "MIS Officer Sana Tariq", "2026-12-27T15:05:00Z", "Flagged: 4.9% cash diff, 5.2% stock diff, repeated beef invoices, and overspend vs release."),
        "S10": ("returned", "DC Rashid Anwar", "2026-12-27T15:00:00Z", "Attach original printed bill for HW-1005 and retake Dec 25 lunch photo."),
        "S26": ("returned", "DC Rashid Anwar", "2026-12-27T15:15:00Z", "Explain 3 of 15 weak-proof no-bill vouchers (20%) and 6.2% oil weighing shortage."),
        "S11": ("submitted", None, None, None),
        "S25": ("submitted", None, None, None),
        "S09": ("submitted", None, None, None),
    }

    for s in STATIONS_DATA:
        sid = s["id"]
        p_rows = conn.execute(
            "SELECT p.*, f.name as item_name, f.unit, sp.name as supplier_name FROM purchases p "
            "JOIN food_items f ON f.id = p.item_id JOIN suppliers sp ON sp.id = p.supplier_id "
            "WHERE p.station_id = ? AND p.date BETWEEN ? AND ? ORDER BY p.date, p.id",
            (sid, WEEK_START, WEEK_END),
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
        ml_rows = conn.execute("SELECT * FROM meal_logs WHERE station_id = ? AND date BETWEEN ? AND ? ORDER BY date, id", (sid, WEEK_START, WEEK_END)).fetchall()
        meal_list = []
        for mr in ml_rows:
            md = dict(mr)
            md.pop("photo_data", None)
            ded = [dict(x) for x in conn.execute("SELECT u.*, f.name as item_name, f.unit FROM stock_usage_logs u JOIN food_items f ON f.id = u.item_id WHERE u.meal_log_id = ?", (md["id"],)).fetchall()]
            mc = round(sum(float(x["total_cost"]) for x in ded), 2)
            meal_list.append({**md, "has_photo": False, "stock_items_used": len(ded), "meal_stock_cost": mc, "deductions": ded})
            if md["photo_reused_flag"] or md["date"] == "2026-12-27":
                proofs.append({
                    "kind": "meal_photo", "date": md["date"],
                    "title": f"{md['meal_type'].title()} meal log — {md['actual_menu']} ({md['people_served']} served)",
                    "proof_type": "reused_flag" if md["photo_reused_flag"] else "meal_photo",
                    "reference": (md.get("photo_hash") or "")[:16], "weak_proof": bool(md["photo_reused_flag"]),
                    "photo_hash": md.get("photo_hash"), "photo_data": None, "second_checker": None,
                })
        del_rows = [dict(x) for x in conn.execute("SELECT d.*, f.name as item_name, f.unit FROM ration_deliveries d JOIN food_items f ON f.id = d.item_id WHERE d.station_id = ? AND d.date BETWEEN ? AND ?", (sid, WEEK_START, WEEK_END)).fetchall()]
        for dr in del_rows:
            proofs.append({
                "kind": "ration_weighing", "date": dr["date"],
                "title": f"{dr['item_name']} weighing (sent {dr['qty_sent']} / weighed {dr['qty_weighed']} {dr['unit']})",
                "proof_type": "shortage_flag" if dr["is_shortage_flag"] else "dual_checked",
                "reference": f"{dr['checker_1']} + {dr['checker_2']}", "weak_proof": bool(dr["is_shortage_flag"]),
                "photo_hash": None, "photo_data": None, "second_checker": dr["checker_2"],
            })
        rel_row = conn.execute("SELECT person_days, excluded_days, released_amount, balance_carried_in, balance_carried_out FROM fund_releases WHERE station_id=? AND week_start=?", (sid, WEEK_START)).fetchone()
        opening_cash = float(rel_row[3])
        funds_alloc = float(rel_row[2])
        exp_total = round(sum(float(x["total_amount"]) for x in exp_list), 2)
        meal_cost = round(sum(float(x["meal_stock_cost"]) for x in meal_list), 2)
        stocks_snap, total_sv, bulk_sv = station_stock_cache[sid]
        fb_rows = conn.execute("SELECT meal_type, rating FROM meal_feedback WHERE station_id = ? AND date BETWEEN ? AND ?", (sid, WEEK_START, WEEK_END)).fetchall()
        fb_cnt = len(fb_rows)
        fb_avg = round(sum(int(r["rating"]) for r in fb_rows) / fb_cnt, 2) if fb_cnt >= 5 else None
        status, rev_by, rev_at, rev_note = report_status_map.get(sid, ("approved", "DC Rashid Anwar", "2026-12-27T14:10:00Z", "Verified against attendance, funds, stocks & proofs."))
        summary = {
            "station": {"id": sid, "name": s["name"], "short_name": s["short_name"], "city": s["city"], "province": s["province"], "personnel_count": s["personnel_count"]},
            "week_start": WEEK_START, "week_end": WEEK_END,
            "attendance_summary": {"days_logged": 7, "person_days": int(rel_row[0]), "excluded_days": int(rel_row[1])},
            "fund_release": {"person_days": int(rel_row[0]), "excluded_days": int(rel_row[1]), "daily_rate": DAILY_MESS_RATE, "released_amount": funds_alloc, "approved_by": "Account Officer Salman Qureshi"},
            "budget": {"station_id": sid, "opening_balance": opening_cash, "funds_allocated": funds_alloc, "total_allocated": opening_cash + funds_alloc, "total_purchases": exp_total, "remaining_budget": round(opening_cash + funds_alloc - exp_total, 2), "meal_stock_cost": meal_cost, "current_stock_value": total_sv, "bulk_stock_value": bulk_sv},
            "expenses": exp_list, "expenses_total": exp_total, "weak_proof_count": sum(1 for x in exp_list if x["weak_proof"]),
            "deliveries": del_rows, "stocks": stocks_snap, "meals": meal_list,
            "meals_total_served": sum(int(m["people_served"]) for m in meal_list), "meals_total_cost": meal_cost,
            "feedback": {"total_count": fb_cnt, "avg_rating": fb_avg, "hidden_reason": None if fb_cnt >= 5 else "Shown only when at least 5 anonymous ratings exist"},
            "proofs": proofs,
        }
        conn.execute(
            "INSERT INTO station_reports (station_id,week_start,week_end,title,notes,summary_json,proofs_json,status,submitted_by,submitted_at,reviewed_by,reviewed_at,review_note,created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                sid, WEEK_START, WEEK_END,
                f"Weekly Report — {s['name']} (21–27 Dec)",
                "Complete 7-day attendance, expenses, stocks, meals, funds & anonymous feedback bundle.",
                json.dumps(summary), json.dumps(proofs), status,
                "SI Kashif Mehmood" if sid == "S11" else f"SI {s['short_name']}",
                "2026-12-27T11:30:00Z", rev_by, rev_at, rev_note, "2026-12-27T11:30:00Z",
            ),
        )

    # Immutable 1-week audit trail spanning Mon 2026-12-21 .. Sun 2026-12-27 across all roles
    conn.executemany(
        "INSERT INTO audit_trail (actor,role,station_id,action,entity,details,device_id,created_at) VALUES (?,?,?,?,?,?,?,?)",
        [
            ("DC Rashid Anwar", "hq", "ALL", "save_menu", "weekly_menus", "Approved weekly desi menus for all 23 DES stations (week 2026-12-21)", "HQ-WEB-01", "2026-12-21T09:00:00Z"),
            ("Account Officer Salman Qureshi", "accounts", "ALL", "approve_funds", "fund_releases", "Released weekly funds linked to exact 7-day attendance for all 23 DES stations (week 2026-12-21)", "ACC-WEB-01", "2026-12-21T10:15:00Z"),
            ("MIS Officer Sana Tariq", "auditor", "S19", "add_finding", "audit_findings", "Logged high finding: 7.4% flour shortage at DES Sukkur Barrage", "AUD-WEB-01", "2026-12-23T15:00:00Z"),
            ("DC Rashid Anwar", "hq", "S14", "resolve_finding", "audit_findings", "Closed S14 receipt date formatting finding after verification", "HQ-WEB-01", "2026-12-24T09:00:00Z"),
            ("MIS Officer Sana Tariq", "auditor", "S25", "add_finding", "audit_findings", "Logged high finding: repeated overpriced chicken bills at M5 Motorway", "AUD-WEB-01", "2026-12-24T11:30:00Z"),
            ("DC Rashid Anwar", "hq", "S04", "resolve_finding", "audit_findings", "Closed S04 cold-chain delivery timestamp finding", "HQ-WEB-01", "2026-12-24T17:30:00Z"),
            ("MIS Officer Sana Tariq", "auditor", "S08", "update_visit", "audit_visits", "Completed inspection at DES DIK-Hakla M-14", "AUD-WEB-01", "2026-12-26T16:30:00Z"),
            ("SI Kashif Mehmood", "station_in_charge", "S11", "request_correction", "attendance_corrections", "Requested change for Zeeshan Akram (2026-12-26): Present -> On leave (APR-7781)", "DEV-S11-01", "2026-12-26T16:20:00Z"),
            ("DC Rashid Anwar", "hq", "S08", "resolve_finding", "audit_findings", "Closed S08 flour weighing shortage after replacement sack weighed", "HQ-WEB-01", "2026-12-27T14:00:00Z"),
            ("DC Rashid Anwar", "hq", "S14", "report_approved", "station_reports", "Approved weekly reports for 16 compliant DES stations (week 2026-12-21)", "HQ-WEB-01", "2026-12-27T14:10:00Z"),
            ("MIS Officer Sana Tariq", "auditor", "S19", "report_audit_flagged", "station_reports", "Flagged S19 and S23 weekly reports for audit inspection", "AUD-WEB-01", "2026-12-27T14:20:00Z"),
            ("MIS Officer Sana Tariq", "auditor", "S08", "resolve_sync", "sync_logs", "Reviewed and cleared delayed weak-signal sync entry at S08", "AUD-WEB-01", "2026-12-27T15:30:00Z"),
            ("DC Rashid Anwar", "hq", "S10", "resolve_sync", "sync_logs", "Reviewed and cleared offline duplicate ref entry at S10", "HQ-WEB-01", "2026-12-27T16:10:00Z"),
            ("DC Rashid Anwar", "hq", "S19", "schedule_visit", "audit_visits", "Scheduled follow-up visits for S19, S25 & S10 in week 2026-12-28", "HQ-WEB-01", "2026-12-27T09:10:00Z"),
        ],
    )


def log_audit_trail(actor: str, role: str, station_id: str | None, action: str, entity: str, details: str, device_id: str = "WEB") -> None:
    conn = get_conn()
    conn.execute(
        "INSERT INTO audit_trail (actor,role,station_id,action,entity,details,device_id,created_at) VALUES (?,?,?,?,?,?,?,?)",
        (actor, role, station_id, action, entity, details, device_id, now_utc_iso()),
    )
    conn.commit()

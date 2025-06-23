from dotenv import load_dotenv
import os
import ast


load_dotenv(".env")

PB_URL = os.getenv("PB_URL")
DB_PATH_PB_TABLE = os.getenv("DB_PATH_PB_TABLE")
DB_PATH_STATIC = os.getenv("DB_PATH_STATIC")
DB_PATH_REALTIME = os.getenv("DB_PATH_REALTIME")
DB_PATH_REALTIME_TEMP = os.getenv("DB_PATH_REALTIME_TEMP")
NEXT_TRIP_URL = os.getenv("NEXT_TRIP_URL")
SEGMENT_SPEED_URL = os.getenv("SEGMENT_SPEED_URL")
CALCULATE_NEXT_TRIP = ast.literal_eval(os.getenv("CALCULATE_NEXT_TRIP", "False"))
DROP_TIME = ast.literal_eval(os.getenv("DROP_TIME", "300"))
MIN_ETA = ast.literal_eval(os.getenv("MIN_ETA", "1"))
MAX_ETA = ast.literal_eval(os.getenv("MAX_ETA", "60"))
X_API_KEY = ast.literal_eval(os.getenv("X-API-KEY", "[]"))

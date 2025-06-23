# set logging level in case of dev
import json
import logging
import os
import sys

from pythonjsonlogger import jsonlogger
from dotenv import load_dotenv

# LOG_FILE_NAME = str(os.getenv("LOG_FILE_NAME"))
# file_handler = logging.FileHandler(filename=LOG_FILE_NAME)

# LOG_FILE_NAME_OVERWRITE = f"logs/w_{LOG_FILE_NAME}"
# file_handler_overwrite_mode = logging.FileHandler(filename=LOG_FILE_NAME_OVERWRITE, mode='w')

load_dotenv('.env')
LOGGING_LEVEL = os.getenv('LOGGING_LEVEL', 'INFO')

# set logging level
logging_level = logging.INFO
if LOGGING_LEVEL.upper() == "CRITICAL":
    logging_level = logging.CRITICAL
elif LOGGING_LEVEL.upper() == "ERROR":
    logging_level = logging.ERROR
elif LOGGING_LEVEL.upper() == "WARNING":
    logging_level = logging.WARNING
elif LOGGING_LEVEL.upper() == "INFO":
    logging_level = logging.INFO
elif LOGGING_LEVEL.upper() == "DEBUG":
    logging_level = logging.DEBUG
elif LOGGING_LEVEL.upper() == "DEBUGV":
    logging_level = 9
elif LOGGING_LEVEL.upper() == "NOTSET":
    logging_level = logging.NOTSET


# init the logger as usual

# logging.basicConfig(
#     # level=logging_level,
#     format='%(asctime)s - %(levelname)s - %(message)s',
#     datefmt='%d-%b-%y %H:%M:%S'
# )

logger = logging.getLogger('django')

logHandler = logging.StreamHandler(sys.stdout)
formatter = jsonlogger.JsonFormatter()
logHandler.setFormatter(formatter)
# file_handler.setFormatter(formatter)
logger.addHandler(logHandler)
# logger.addHandler(file_handler)
# logger.addHandler(file_handler_overwrite_mode)

logger.setLevel(logging_level)
logger.info("test logging statement")


def make_vehicle_log_from_exception(e):
    try:
        log_dict = {"vid": e['vehicle_id'], "comment": e['comment'], 'type': 'PIS_DEBUG'}
        logger.info(log_dict)
    except Exception as e:
        logger.error(e)


if __name__ == "__main__":
    pass
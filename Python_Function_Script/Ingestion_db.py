import os
import pandas as pd
from sqlalchemy import create_engine
import logging
import time


os.makedirs("Data/data/logs", exist_ok=True)

logging.basicConfig(
    filename="Data/data/logs/ingestion_db.log",
    level=logging.DEBUG,
    format="%(asctime)s - %(levelname)s - %(message)s",
    filemode="a"
)

from sqlalchemy import create_engine

engine = create_engine(
    "postgresql+psycopg2://postgres:Pmac0007@localhost:5432/inventory"
) 

def ingest_db(df , table_name , engine):
    df.to_sql(table_name , con = engine , if_exists = 'replace' , index = False) 

def load_raw_data():
    start = time.time()
    for file in os.listdir('data'):
        if '.csv' in file:
            df = pd.read_csv('data/' + file)
            logging.info(f'Ingesting {file} in db')
            ingest_db(df , file[:-4] , engine)
    end = time.time()
    total_time = (end - start)/60
    logging.info('---------------Ingestion Complete------------')
    logging.info(f'\nTotal Time Taken : {total_time}minutes')

if __name__ == '__main__' :
    load_raw_data()
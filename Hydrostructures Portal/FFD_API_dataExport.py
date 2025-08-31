#!/usr/bin/env python
# coding: utf-8

# In[1]:


#import required package
import requests
import csv
from datetime import datetime
import os
import sys


# In[2]:


#API KEY
API_KEY = "PM_PORT_API_1a2b9c6d5e4f"
API_URL = "https://ffd.pmd.gov.pk/api/pm-dashboard"


# In[3]:


#define mapping of structure name to river
name_to_river = {
    "Skardu": "Indus",
    "Partab Bridge (Bunji)": "Indus",
    "Besham": "Indus",
    "Tarbela Dam": "Indus",
    "Kalabagh": "Indus",
    "Chashma": "Indus",
    "Taunsa": "Indus",
    "Guddu": "Indus",
    "Sukkur": "Indus",
    "Kotri": "Indus",
    "KABUL": "Kabul",
    "Panjnad": "Chenab",
    "Marala": "Chenab",
    "Khanki": "Chenab",
    "Q.Abad": "Chenab",
    "Trimmu": "Chenab",
    "Muzaffarabad":"Jehlum",
    "Mangla Dam": "Jehlum",
    "Domel": "Jehlum",
    "Chattar Klass": "Jehlum",
    "Azad Pattan": "Jehlum",
    "Kotli": "Jehlum",
    "Rasul": "Jehlum",
    "Jassar": "Ravi",
    "Shahdara": "Ravi",
    "Balloki": "Ravi",
    "Sidhnai": "Ravi",
    "Ganda Singh Wala": "Sutlej",
    "Sulemanki": "Sutlej",
    "Islam": "Sutlej"
}


# In[4]:


#define function for fetching data from API
def auto_update():
    print("Fetching data from the API...")

    form_data = {
        "API_KEY": API_KEY
    }

    try:
        response = requests.post(API_URL, data=form_data) #can use verify=False (bad practice) 
                                                          #or also use verify="cacert.pem" qfter downloading and adding cacert file in folder
        response.raise_for_status()  #raise the error exception for HTTP errors
        response_data = response.json()
        print("API Response received successfully.")
        parse_data(response_data.get("data", []))
    except requests.exceptions.RequestException as e:
        print("Error:", e)


# In[5]:


def parse_data(data):
    if not data:
        print("No data found in the response.")
        return

    #define the required data fields for the export
    fieldnames = [
        "Name of Structure",
        "Inflow_Discharge",
        "Outflow_Discharge",
        "River",
        "Date",
    ]
    
    #define date-time of data extraction from API
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    #write data to CSV
    csv_filename = r"./pm_dashboard_data.csv"
    try:
        #append data if file already exist, otherwise write with header
        file_exists = os.path.isfile(csv_filename)

        with open(csv_filename, mode="a", newline="", encoding="utf-8") as csv_file:
            writer = csv.DictWriter(csv_file, fieldnames=fieldnames)

            if not file_exists:
                writer.writeheader()

            for item in data:
                name = item.get("name", "").strip()
                inflow = item.get("inflow_discharge", "")
                outflow = item.get("outflow_discharge", "")

                row = {
                    "Name of Structure": name,
                    "Inflow_Discharge": inflow,
                    "Outflow_Discharge": outflow,
                    "River": name_to_river.get(name, ""),
                    "Date": timestamp
                }

                writer.writerow(row)

        print(f"Data successfully written to {csv_filename}")
    except Exception as e:
        print("Error writing CSV:", e)


# In[6]:


#run function
auto_update()
sys.exit(0)


# In[ ]:





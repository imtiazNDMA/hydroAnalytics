
"""
Data Extractor Module for PM Dashboard API
Handles fetching, parsing, and storing river discharge data
"""

import requests
import csv
from datetime import datetime
import os
import sys
from typing import Dict, List, Optional, Any


class RiverMapping:
    """Handles mapping of structure names to rivers"""
    
    def __init__(self):
        self._name_to_river = {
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
            "Muzaffarabad": "Jehlum",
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
    
    def get_river(self, structure_name: str) -> str:
        """Get river name for a given structure name"""
        return self._name_to_river.get(structure_name.strip(), "")
    
    def add_mapping(self, structure_name: str, river_name: str) -> None:
        """Add a new structure to river mapping"""
        self._name_to_river[structure_name] = river_name
    
    def get_all_mappings(self) -> Dict[str, str]:
        """Get all structure to river mappings"""
        return self._name_to_river.copy()


class APIClient:
    """Handles API communication"""
    
    def __init__(self, api_key: str, api_url: str):
        self.api_key = api_key
        self.api_url = api_url
    
    def fetch_data(self) -> Optional[List[Dict[str, Any]]]:
        """
        Fetch data from the PM Dashboard API
        
        Returns:
            List of data dictionaries or None if error occurs
        """
        print("Fetching data from the API...")
        
        form_data = {"API_KEY": self.api_key}
        
        try:
            response = requests.post(self.api_url, data=form_data)
            response.raise_for_status()
            response_data = response.json()
            print("API Response received successfully.")
            return response_data.get("data", [])
        
        except requests.exceptions.RequestException as e:
            print(f"API Error: {e}")
            return None
        except ValueError as e:
            print(f"JSON parsing error: {e}")
            return None


class CSVExporter:
    """Handles CSV file operations"""
    
    def __init__(self, filename: str = "./pm_dashboard_data.csv"):
        self.filename = filename
        self.fieldnames = [
            "Name of Structure",
            "Inflow_Discharge", 
            "Outflow_Discharge",
            "River",
            "Date"
        ]
    
    def write_data(self, data: List[Dict[str, Any]], river_mapper: RiverMapping) -> bool:
        """
        Write data to CSV file
        
        Args:
            data: List of data dictionaries
            river_mapper: RiverMapping instance for structure-to-river mapping
            
        Returns:
            True if successful, False otherwise
        """
        if not data:
            print("No data to write.")
            return False
        
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        try:
            file_exists = os.path.isfile(self.filename)
            
            with open(self.filename, mode="a", newline="", encoding="utf-8") as csv_file:
                writer = csv.DictWriter(csv_file, fieldnames=self.fieldnames)
                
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
                        "River": river_mapper.get_river(name),
                        "Date": timestamp
                    }
                    
                    writer.writerow(row)
            
            print(f"Data successfully written to {self.filename}")
            return True
            
        except Exception as e:
            print(f"Error writing CSV: {e}")
            return False


class DataExtractor:
    """Main data extraction orchestrator"""
    
    def __init__(self, api_key: str, api_url: str, csv_filename: str = "./pm_dashboard_data.csv"):
        self.api_client = APIClient(api_key, api_url)
        self.river_mapper = RiverMapping()
        self.csv_exporter = CSVExporter(csv_filename)
    
    def extract_and_save(self) -> bool:
        """
        Main method to extract data from API and save to CSV
        
        Returns:
            True if successful, False otherwise
        """
        # Fetch data from API
        data = self.api_client.fetch_data()
        
        if data is None:
            print("Failed to fetch data from API.")
            return False
        
        if not data:
            print("No data found in the API response.")
            return False
        
        # Save data to CSV
        success = self.csv_exporter.write_data(data, self.river_mapper)
        return success
    
    def add_structure_mapping(self, structure_name: str, river_name: str) -> None:
        """Add a new structure to river mapping"""
        self.river_mapper.add_mapping(structure_name, river_name)
    
    def get_river_mappings(self) -> Dict[str, str]:
        """Get all structure to river mappings"""
        return self.river_mapper.get_all_mappings()


def main():
    """Main function for standalone execution"""
    # Configuration
    API_KEY = "PM_PORT_API_1a2b9c6d5e4f"
    API_URL = "https://ffd.pmd.gov.pk/api/pm-dashboard"
    
    # Create extractor instance
    extractor = DataExtractor(API_KEY, API_URL)
    
    # Extract and save data
    success = extractor.extract_and_save()
    
    if success:
        print("Data extraction completed successfully.")
        sys.exit(0)
    else:
        print("Data extraction failed.")
        sys.exit(1)


if __name__ == "__main__":
    main()
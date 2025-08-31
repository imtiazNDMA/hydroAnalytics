import pandas as pd 
import numpy as np 


class DataExtractor: 
    def __init__(self, data): 
        self.data = data
        self.extracted_data = None
    
    def scrapper(self, source): 

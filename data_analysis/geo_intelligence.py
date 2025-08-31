# /MONEY LOUNDERING/data_analysis/geo_intelligence.py

import requests
import pandas as pd

IP_API_URL = "http://ip-api.com/json/"
ip_cache = {}

def get_geo_data(df):
    """Enriches the DataFrame with geographical data from IP addresses."""
    print("Fetching geographical data for IP addresses...")
    
    locations = []
    for ip in df['ip_address']:
        if ip in ip_cache:
            locations.append(ip_cache[ip])
            continue
        try:
            response = requests.get(f"{IP_API_URL}{ip}?fields=status,city,country")
            data = response.json()
            location_data = {'city': data.get('city', 'Unknown'), 'country': data.get('country', 'Unknown')} if data.get('status') == 'success' else {'city': 'Private/Invalid', 'country': 'Unknown'}
        except requests.RequestException:
            location_data = {'city': 'Error', 'country': 'Error'}
        
        ip_cache[ip] = location_data
        locations.append(location_data)

    geo_df = pd.DataFrame(locations)
    df = pd.concat([df.reset_index(drop=True), geo_df], axis=1)

    print("✅ Geographical data fetched.")
    return df
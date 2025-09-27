import requests
import json

# Test the actual API endpoint
url = 'http://localhost:5000/api/weather/KJFK'
params = {
    'metar': 'true',
    'taf': 'true', 
    'pirep': 'true',
    'sigmet': 'true',
    'airmet': 'true',
    'notam': 'true'
}

print('Testing API endpoint with all parameters...')
print(f'URL: {url}')
print(f'Params: {params}')

try:
    response = requests.get(url, params=params, timeout=15)
    print(f'Status Code: {response.status_code}')
    if response.status_code == 200:
        data = response.json()
        print('Response keys:', list(data.keys()))
        
        # Check for each data type
        if 'pireps' in data:
            print(f'PIREPs found: {data["pireps"]}')
        else:
            print('No PIREPs in response')
            
        if 'sigmets' in data:
            print(f'SIGMETs found: {data["sigmets"]}')
        else:
            print('No SIGMETs in response')
            
        if 'airmets' in data:
            print(f'AIRMETs found: {data["airmets"]}')
        else:
            print('No AIRMETs in response')
            
        if 'notams' in data:
            print(f'NOTAMs found: {data["notams"]}')
        else:
            print('No NOTAMs in response')
            
        # Check TAF
        if 'weather' in data and 'taf' in data['weather']:
            taf = data['weather']['taf']
            print(f'TAF available: {taf.get("available", "unknown")}')
            if taf.get('raw_text'):
                print(f'TAF text: {taf["raw_text"][:100]}...')
        else:
            print('No TAF in response')
            
    else:
        print('Error:', response.text[:200])
except Exception as e:
    print(f'Error: {e}')